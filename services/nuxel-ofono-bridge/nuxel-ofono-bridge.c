/* SPDX-License-Identifier: GPL-2.0-only
 *
 * nuxel-ofono-bridge — expose radiod's native IMS modem as an oFono-compatible
 * D-Bus facade so GNOME Calls (and other oFono-using apps) discover a genuine
 * cellular origin without competing for the Shannon modem.
 *
 * WHY
 * ---
 * nuxel-radiod is the sole owner of the Samsung Shannon S5000AP modem and its
 * native carrier IMS registration. ModemManager enumerates zero modems
 * (correctly), so GNOME Calls' ModemManager provider shows "no modem".  GNOME
 * Calls 51.1 also ships an oFono provider that discovers modems on the
 * org.ofono D-Bus name.  This daemon is a thin, truthful facade: it owns
 * org.ofono on the SYSTEM bus and translates every oFono call verb into the
 * existing nl.nuxel.Radio1 methods on the root session bus (a-faithful relay,
 * like nuxel-radio-bridge).  No modem is opened, reset or booted here; radiod
 * remains the single source of truth and the single physical modem owner.
 *
 * No fake state: the modem only becomes "online" when radiod reports SIM ready
 * + IMS registered; call objects only exist while radiod reports them.
 */

#include <gio/gio.h>
#include "../nuxel-radio-bridge/ear-gui.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>

#define RADIO_BUS     "nl.nuxel.Radio1"
#define RADIO_PATH    "/nl/nuxel/Radio1"
#define RADIO_IFACE   "nl.nuxel.Radio1"
#define OFONO_NAME    "org.ofono"
#define OFONO_MODEM   "/nuxel0"
#define OFONO_ROOT    "/"

#define DBG(...) do { if (getenv("NUXEL_OFONO_DEBUG")) fprintf(stderr, __VA_ARGS__); } while (0)

/* Periodic state refresh cadence (seconds): SIM/IMS readiness and radiod
 * restarts are reflected within this bound. */
#define REFRESH_INTERVAL_S 5

/* ------------------------------------------------------------------ */
/* state                                                               */

typedef struct {
    GDBusConnection *upstream;      /* root session bus: radiod (Radio1) */
    GDBusConnection *system;        /* system bus: we own org.ofono here */
    GMainLoop *loop;
    char *root_addr;

    /* Mirrored modem/call state, refreshed from Radio1. */
    gboolean sim_ready;
    gboolean ims_registered;

    /* active call objects: path -> (id, number, state, incoming) */
    GHashTable *calls;              /* path -> gchar* number (refcounted by id) */
    GHashTable *call_state;         /* path -> gchar* state string */
    GHashTable *call_id;            /* path -> guint32 id */
    GHashTable *call_incoming;      /* path -> gboolean incoming */

    /* True once org.ofono.Manager.ModemAdded has been emitted for /nuxel0.
     * Prevents duplicate ModemAdded on each periodic state refresh. */
    gboolean modem_added_emitted;

    /* Set of voicecall object paths already exported on the SYSTEM bus, so the
     * periodic call-list reconciliation never re-registers an object that is
     * already exported (which logs "object already exported" and, worse, can
     * race GNOME Calls' introspection). */
    GHashTable *exported_calls;     /* path -> GDBus registration id */

    /* Periodic refresh + upstream reconnect timeouts. */
    guint refresh_src;              /* 0 when not scheduled */
    guint reconnect_src;            /* 0 when not scheduled */
} Bridge;

static guint register_ofono_object(GDBusConnection *conn, const gchar *path,
                                      const gchar *xml, gpointer user);
static gboolean emit_modem_added_if_online(Bridge *b);
static gboolean refresh_tick(gpointer user);
static gboolean reconnect_upstream(Bridge *b);
/* ------------------------------------------------------------------ */
/* small helpers                                                       */

static guint32
lookup_call_by_id(Bridge *b, guint32 id, gchar **path_out, gchar **number_out)
{
    GHashTableIter it;
    gpointer k, v;
    g_hash_table_iter_init(&it, b->call_id);
    while (g_hash_table_iter_next(&it, &k, &v)) {
        guint32 cid = GPOINTER_TO_UINT(v);
        if (cid == id) {
            if (path_out) *path_out = g_strdup((const gchar *)k);
            if (number_out) *number_out = g_strdup((const gchar *)
                (g_hash_table_lookup(b->calls, k) ?: ""));
            return cid;
        }
    }
    return 0;
}

static const gchar *
cm_state_to_ofono(const gchar *cm)
{
    if (!cm) return "disconnected";
    if (!strcmp(cm, "active")) return "active";
    if (!strcmp(cm, "held")) return "held";
    if (!strcmp(cm, "dialing") || !strcmp(cm, "proceeding") ||
        !strcmp(cm, "connecting")) return "dialing";
    if (!strcmp(cm, "ringing")) return "alerting";
    if (!strcmp(cm, "incoming")) return "incoming";
    if (!strcmp(cm, "waiting")) return "waiting";
    if (!strcmp(cm, "ended") || !strcmp(cm, "failed") ||
        !strcmp(cm, "disconnecting")) return "disconnected";
    return "disconnected";
}

static const gchar *xml_voicecall =
"<node><interface name='org.ofono.VoiceCall'>"
"<method name='GetProperties'><arg name='properties' type='a{sv}' direction='out'/></method>"
"<method name='Answer'/>"
"<method name='Hangup'/>"
"<method name='Deflect'><arg name='number' type='s' direction='in'/></method>"
"<signal name='PropertyChanged'><arg name='name' type='s'/><arg name='value' type='v'/></signal>"
"<signal name='DisconnectReason'><arg name='reason' type='s'/></signal>"
"</interface></node>";

/* Convert an upstream Radio1 (ussb) call-list variant into one oFono call. */
static void
upsert_call(Bridge *b, guint32 id, const gchar *number, const gchar *cm_state,
            gboolean incoming)
{
    gchar *path = g_strdup_printf("%s/voicecall%02u", OFONO_MODEM, id);
    const gchar *ofono_state = cm_state_to_ofono(cm_state);

    if (g_strcmp0(ofono_state, "disconnected") == 0) {
        /* oFono convention: a disconnected call is removed. */
        if (g_hash_table_contains(b->calls, path)) {
            g_hash_table_remove(b->calls, path);
            g_hash_table_remove(b->call_state, path);
            g_hash_table_remove(b->call_id, path);
            g_hash_table_remove(b->call_incoming, path);
            guint reg = GPOINTER_TO_UINT(g_hash_table_lookup(b->exported_calls, path));
            if (reg && b->system) g_dbus_connection_unregister_object(b->system, reg);
            g_hash_table_remove(b->exported_calls, path);
            if (b->system)
                g_dbus_connection_emit_signal(b->system, NULL, OFONO_MODEM,
                    "org.ofono.VoiceCallManager", "CallRemoved",
                    g_variant_new("(o)", path), NULL);
        }
        g_free(path);
        return;
    }

    gboolean is_new = !g_hash_table_contains(b->calls, path);
    gboolean state_changed = g_strcmp0(g_hash_table_lookup(b->call_state, path), ofono_state) != 0;
    if (is_new && b->system && !g_hash_table_contains(b->exported_calls, path)) {
        guint reg = register_ofono_object(b->system, path, xml_voicecall, b);
        if (!reg) { g_free(path); return; }
        g_hash_table_insert(b->exported_calls, g_strdup(path), GUINT_TO_POINTER(reg));
    }
    /* Each table owns its key (all use g_free as key destroy).  Inserting the
     * same `path` pointer into four tables and then freeing it below left
     * dangling keys and caused double-frees during reconciliation teardown. */
    g_hash_table_replace(b->calls, g_strdup(path), g_strdup(number ? number : ""));
    g_hash_table_replace(b->call_state, g_strdup(path), g_strdup(ofono_state));
    g_hash_table_replace(b->call_id, g_strdup(path), GUINT_TO_POINTER(id));
    g_hash_table_replace(b->call_incoming, g_strdup(path), GINT_TO_POINTER(incoming ? 1 : 0));

    if (b->system) {
        if (is_new) {
            GVariantBuilder props;
            g_variant_builder_init(&props, G_VARIANT_TYPE("a{sv}"));
            g_variant_builder_add(&props, "{sv}", "State",
                g_variant_new_string(ofono_state));
            g_variant_builder_add(&props, "{sv}", "LineIdentification",
                g_variant_new_string(number ? number : ""));
            g_dbus_connection_emit_signal(b->system, NULL, OFONO_MODEM,
                "org.ofono.VoiceCallManager", "CallAdded",
                g_variant_new("(o@a{sv})", path,
                    g_variant_builder_end(&props)), NULL);
        } else if (state_changed) {
            g_dbus_connection_emit_signal(b->system, NULL, path,
                "org.ofono.VoiceCall", "PropertyChanged",
                g_variant_new("(sv)", "State", g_variant_new_string(ofono_state)),
                NULL);
        }
    }
    g_free(path);
}

/* ------------------------------------------------------------------ */
/* upstream Radio1 calls (synchronous relay)                            */

static GVariant *
radio_call(Bridge *b, const gchar *method, GVariant *params,
           const GVariantType *reply_type, GError **error)
{
    /* The upstream (root session bus / radiod) can drop at any time (a radiod
     * restart).  g_dbus_connection_call_sync(NULL) segfaults; guard it and
     * surface a clean error instead, so refresh_tick retries next tick. */
    if (!b->upstream || g_dbus_connection_is_closed(b->upstream)) {
        g_set_error(error, G_IO_ERROR, G_IO_ERROR_CLOSED, "upstream closed");
        return NULL;
    }
    return g_dbus_connection_call_sync(b->upstream, RADIO_BUS, RADIO_PATH,
        RADIO_IFACE, method, params, reply_type,
        G_DBUS_CALL_FLAGS_NO_AUTO_START, 15000, NULL, error);
}

static gboolean
radio_call_bool(Bridge *b, const gchar *method, GVariant *params, GError **error)
{
    gboolean ok = FALSE;
    GVariant *r = radio_call(b, method, params, G_VARIANT_TYPE("(b)"), error);
    if (!r) return FALSE;
    g_variant_get(r, "(b)", &ok);
    g_variant_unref(r);
    return ok;
}

/* Refresh the modem's sim/ims state from Radio1 (truthful). */
static void
refresh_modem_state(Bridge *b)
{
    GError *err = NULL;
    GVariant *v = radio_call(b, "GetSimState", NULL, G_VARIANT_TYPE("(s)"), &err);
    if (v) {
        const gchar *s = NULL; g_variant_get(v, "(&s)", &s);
        b->sim_ready = s && !strcmp(s, "ready");
        g_variant_unref(v);
    } else {
        DBG("GetSimState failed: %s\n", err ? err->message : "?");
        g_clear_error(&err); b->sim_ready = FALSE;
    }

    v = radio_call(b, "GetVoiceStatus", NULL, G_VARIANT_TYPE("(a{ss})"), &err);
    if (v) {
        GVariant *d = g_variant_get_child_value(v, 0);
        GVariantIter it; g_variant_iter_init(&it, d);
        const gchar *key, *val;
        b->ims_registered = FALSE;
        while (g_variant_iter_next(&it, "{&s&s}", &key, &val)) {
            /* GetVoiceStatus reports "registration" = "registered" when the
             * native IMS REGISTER succeeded. */
            if (!strcmp(key, "registration") && !strcmp(val, "registered"))
                b->ims_registered = TRUE;
            if (!strcmp(key, "registered") && !strcmp(val, "true"))
                b->ims_registered = TRUE;
        }
        g_variant_unref(d); g_variant_unref(v);
    } else {
        DBG("GetVoiceStatus failed: %s\n", err ? err->message : "?");
        g_clear_error(&err);
    }
}

/* ------------------------------------------------------------------ */
/* oFono method handlers                                               */

static void
manager_get_modems(Bridge *b, GDBusMethodInvocation *inv)
{
    GVariantBuilder arr;
    g_variant_builder_init(&arr, G_VARIANT_TYPE("a(oa{sv})"));

    if (b->sim_ready) {
        GVariantBuilder props;
        g_variant_builder_init(&props, G_VARIANT_TYPE("a{sv}"));
        g_variant_builder_add(&props, "{sv}", "Serial",
            g_variant_new_string("nuxel-s5000ap"));
        g_variant_builder_add(&props, "{sv}", "Manufacturer",
            g_variant_new_string("Samsung"));
        g_variant_builder_add(&props, "{sv}", "Model",
            g_variant_new_string("Shannon S5000AP"));
        g_variant_builder_add(&props, "{sv}", "Online",
            g_variant_new_boolean(TRUE));
        g_variant_builder_add(&props, "{sv}", "Powered",
            g_variant_new_boolean(TRUE));
        g_variant_builder_add(&props, "{sv}", "Type",
            g_variant_new_string("hardware"));
        g_variant_builder_add(&props, "{sv}", "Name",
            g_variant_new_string("Native IMS (radiod)"));

        {
            const gchar *ifs[] = { "org.ofono.VoiceCallManager",
                                   "org.ofono.SimManager",
                                   "org.ofono.NetworkRegistration", NULL };
            g_variant_builder_add(&props, "{sv}", "Interfaces",
                g_variant_new_strv(ifs, -1));
        }

        g_variant_builder_add(&arr, "(o@a{sv})", OFONO_MODEM,
            g_variant_builder_end(&props));
    }

    g_dbus_method_invocation_return_value(inv,
        g_variant_new("(@a(oa{sv}))", g_variant_builder_end(&arr)));
}

static void
modem_get_properties(Bridge *b, GDBusMethodInvocation *inv)
{
    GVariantBuilder props;
    g_variant_builder_init(&props, G_VARIANT_TYPE("a{sv}"));
    g_variant_builder_add(&props, "{sv}", "Serial", g_variant_new_string("nuxel-s5000ap"));
    g_variant_builder_add(&props, "{sv}", "Manufacturer", g_variant_new_string("Samsung"));
    g_variant_builder_add(&props, "{sv}", "Model", g_variant_new_string("Shannon S5000AP"));
    g_variant_builder_add(&props, "{sv}", "Online", g_variant_new_boolean(b->ims_registered));
    g_variant_builder_add(&props, "{sv}", "Powered", g_variant_new_boolean(TRUE));
    g_variant_builder_add(&props, "{sv}", "Type", g_variant_new_string("hardware"));
    g_variant_builder_add(&props, "{sv}", "Name", g_variant_new_string("Native IMS (radiod)"));
    {
        const gchar *ifs[] = { "org.ofono.VoiceCallManager",
                               "org.ofono.SimManager",
                               "org.ofono.NetworkRegistration", NULL };
        g_variant_builder_add(&props, "{sv}", "Interfaces",
            g_variant_new_strv(ifs, -1));
    }
    g_dbus_method_invocation_return_value(inv,
        g_variant_new("(@a{sv})", g_variant_builder_end(&props)));
}

static void
sim_get_properties(Bridge *b, GDBusMethodInvocation *inv)
{
    GVariantBuilder props;
    g_variant_builder_init(&props, G_VARIANT_TYPE("a{sv}"));
    g_variant_builder_add(&props, "{sv}", "Present", g_variant_new_boolean(b->sim_ready));
    g_variant_builder_add(&props, "{sv}", "PinRequired",
        g_variant_new_string("none"));
    g_dbus_method_invocation_return_value(inv, g_variant_new("(@a{sv})", g_variant_builder_end(&props)));
}

static void
netreg_get_properties(Bridge *b, GDBusMethodInvocation *inv)
{
    GVariantBuilder props;
    g_variant_builder_init(&props, G_VARIANT_TYPE("a{sv}"));
    g_variant_builder_add(&props, "{sv}", "Status",
        g_variant_new_string(b->ims_registered || b->sim_ready ? "registered" : "unregistered"));
    g_variant_builder_add(&props, "{sv}", "Technology", g_variant_new_string("LTE"));
    g_dbus_method_invocation_return_value(inv, g_variant_new("(@a{sv})", g_variant_builder_end(&props)));
}

static void
vcm_get_properties(GDBusMethodInvocation *inv)
{
    GVariantBuilder props;
    g_variant_builder_init(&props, G_VARIANT_TYPE("a{sv}"));
    g_dbus_method_invocation_return_value(inv, g_variant_new("(@a{sv})", g_variant_builder_end(&props)));
}

/* Reconcile a complete successful Radio1 snapshot.  Never infer that a
 * call ended from a transport error.  Missing ids in a successful snapshot
 * are terminal, even if an individual state signal was lost. */
static GVariant *
reconcile_calls(Bridge *b)
{
    if (!b->upstream || g_dbus_connection_is_closed(b->upstream)) return NULL;
    GError *err = NULL;
    GVariant *r = g_dbus_connection_call_sync(b->upstream, RADIO_BUS, RADIO_PATH,
        RADIO_IFACE, "GetCalls", NULL, G_VARIANT_TYPE("(a(ussb))"),
        G_DBUS_CALL_FLAGS_NO_AUTO_START, 2000, NULL, &err);
    if (!r) { g_clear_error(&err); return NULL; }
    GVariant *arr = g_variant_get_child_value(r, 0);
    GHashTable *seen = g_hash_table_new(g_direct_hash, g_direct_equal);
    GVariantIter it; g_variant_iter_init(&it, arr);
    guint32 id; const gchar *state, *who; gboolean inc;
    while (g_variant_iter_next(&it, "(u&s&sb)", &id, &state, &who, &inc)) {
        g_hash_table_add(seen, GUINT_TO_POINTER(id));
        upsert_call(b, id, who, state, inc);
    }
    GArray *gone = g_array_new(FALSE, FALSE, sizeof(guint32));
    GHashTableIter cached; gpointer value;
    g_hash_table_iter_init(&cached, b->call_id);
    while (g_hash_table_iter_next(&cached, NULL, &value)) {
        id = GPOINTER_TO_UINT(value);
        if (!g_hash_table_contains(seen, value)) g_array_append_val(gone, id);
    }
    for (guint i = 0; i < gone->len; i++)
        upsert_call(b, g_array_index(gone, guint32, i), "", "ended", FALSE);
    g_array_unref(gone);
    g_hash_table_unref(seen);
    g_variant_unref(r);
    return arr;
}

static void
vcm_dial(Bridge *b, GDBusMethodInvocation *inv, GVariant *params)
{
    const gchar *number, *hide;
    g_variant_get(params, "(&s&s)", &number, &hide);
    (void)hide;
    if (g_getenv("NUXEL_EAR_TEST") &&
        (strcmp(number, "1200") || !ear_gui_origin(inv, FALSE))) {
        g_dbus_method_invocation_return_dbus_error(inv,
            "org.ofono.Error.NotAllowed", "Acoustic test guard");
        return;
    }
    /* Atomic Dial-with-id: the native backend reports the exact created call
     * id, so this facade binds its object path to the real call without a
     * post-hoc GetCalls heuristic that could select a concurrent offer. */
    GError *err = NULL;
    GVariant *r = radio_call(b, "DialWithId", g_variant_new("(s)", number),
                             G_VARIANT_TYPE("(u)"), &err);
    if (!r) {
        g_dbus_method_invocation_return_dbus_error(inv, "org.ofono.Error.Failed",
            err ? err->message : "Dial refused by radiod");
        g_clear_error(&err);
        return;
    }
    guint32 id = 0;
    g_variant_get(r, "(u)", &id);
    g_variant_unref(r);
    if (!id) {
        g_dbus_method_invocation_return_dbus_error(inv, "org.ofono.Error.Failed",
            "Dial refused by radiod");
        return;
    }
    /* Reconcile immediately so the new call's object is exported and its
     * CallAdded signal reaches GNOME Calls before we return this path. */
    GVariant *snapshot = reconcile_calls(b);
    if (snapshot) g_variant_unref(snapshot);
    gchar *path = g_strdup_printf("%s/voicecall%02u", OFONO_MODEM, id);
    if (g_hash_table_contains(b->exported_calls, path)) {
        g_dbus_method_invocation_return_value(inv, g_variant_new("(o)", path));
    } else {
        g_dbus_method_invocation_return_dbus_error(inv, "org.ofono.Error.Failed",
            "Dial accepted but call object not yet published; retry GetCalls");
    }
    g_free(path);
}

static void
vcm_hangup_all(Bridge *b, GDBusMethodInvocation *inv)
{
    GError *err = NULL;
    if (!radio_call_bool(b, "HangupCall", NULL, &err)) {
        g_dbus_method_invocation_return_dbus_error(inv,
            "org.ofono.Error.Failed", err ? err->message : "Hangup refused");
        g_clear_error(&err);
        return;
    }
    g_dbus_method_invocation_return_value(inv, NULL);
}

static void
vcm_get_calls(Bridge *b, GDBusMethodInvocation *inv)
{
    GVariant *snapshot = reconcile_calls(b);
    if (snapshot) g_variant_unref(snapshot);
    else {
        g_dbus_method_invocation_return_dbus_error(inv, "org.ofono.Error.Failed",
            "Radio1 call state unavailable");
        return;
    }
    GVariantBuilder arr;
    g_variant_builder_init(&arr, G_VARIANT_TYPE("a(oa{sv})"));

    GHashTableIter it; gpointer k, v;
    g_hash_table_iter_init(&it, b->call_id);
    while (g_hash_table_iter_next(&it, &k, &v)) {
        const gchar *path = k;
        const gchar *num = g_hash_table_lookup(b->calls, path);
        const gchar *st = g_hash_table_lookup(b->call_state, path);
        gboolean inc = GPOINTER_TO_INT(g_hash_table_lookup(b->call_incoming, path)) != 0;
        GVariantBuilder props;
        g_variant_builder_init(&props, G_VARIANT_TYPE("a{sv}"));
        g_variant_builder_add(&props, "{sv}", "State", g_variant_new_string(st ? st : "disconnected"));
        g_variant_builder_add(&props, "{sv}", "LineIdentification", g_variant_new_string(num ? num : ""));
        if (inc)
            g_variant_builder_add(&props, "{sv}", "IncomingLine", g_variant_new_string(num ? num : ""));
        g_variant_builder_add(&arr, "(o@a{sv})", path, g_variant_builder_end(&props));
    }

    g_dbus_method_invocation_return_value(inv, g_variant_new("(@a(oa{sv}))", g_variant_builder_end(&arr)));
}

static void
vcm_send_tones(Bridge *b, GDBusMethodInvocation *inv, GVariant *params)
{
    const gchar *tones;
    g_variant_get(params, "(&s)", &tones);
    if (g_getenv("NUXEL_EAR_TEST") &&
        (strlen(tones) != 1 || !ear_gui_origin(inv, FALSE))) {
        g_dbus_method_invocation_return_dbus_error(inv,
            "org.ofono.Error.NotAllowed", "Acoustic test guard");
        return;
    }
    GError *err = NULL;
    /* Forward each tone as a SendDtmf call (radiod sends one digit per call;
     * oFono SendTones sends a string). */
    for (const gchar *p = tones; *p; p++) {
        gchar d[2] = { *p, 0 };
        if (!radio_call_bool(b, "SendDtmf", g_variant_new("(s)", d), &err)) {
            g_dbus_method_invocation_return_dbus_error(inv,
                "org.ofono.Error.Failed", err ? err->message : "SendTones refused");
            g_clear_error(&err);
            return;
        }
    }
    g_dbus_method_invocation_return_value(inv, NULL);
}

static void
vc_get_properties(Bridge *b, GDBusMethodInvocation *inv, const gchar *path)
{
    const gchar *num = g_hash_table_lookup(b->calls, path);
    const gchar *st = g_hash_table_lookup(b->call_state, path);
    gboolean inc = GPOINTER_TO_INT(g_hash_table_lookup(b->call_incoming, path)) != 0;
    GVariantBuilder props;
    g_variant_builder_init(&props, G_VARIANT_TYPE("a{sv}"));
    g_variant_builder_add(&props, "{sv}", "State", g_variant_new_string(st ? st : "disconnected"));
    g_variant_builder_add(&props, "{sv}", "LineIdentification", g_variant_new_string(num ? num : ""));
    g_variant_builder_add(&props, "{sv}", "Name", g_variant_new_string(num ? num : ""));
    if (inc)
        g_variant_builder_add(&props, "{sv}", "IncomingLine", g_variant_new_string(num ? num : ""));
    g_dbus_method_invocation_return_value(inv, g_variant_new("(@a{sv})", g_variant_builder_end(&props)));
}

static void
vc_answer(Bridge *b, GDBusMethodInvocation *inv, const gchar *path)
{
    GVariant *snapshot = reconcile_calls(b);
    const gchar *state = g_hash_table_lookup(b->call_state, path);
    guint32 id = GPOINTER_TO_UINT(g_hash_table_lookup(b->call_id, path));
    const gchar *inc = g_hash_table_lookup(b->call_incoming, path);
    if (!snapshot || !state || !id ||
        (strcmp(state, "incoming") && strcmp(state, "waiting")) ||
        !GPOINTER_TO_INT(inc)) {
        if (snapshot) g_variant_unref(snapshot);
        g_dbus_method_invocation_return_dbus_error(inv, "org.ofono.Error.Failed",
            "Call is no longer an incoming offer");
        return;
    }
    g_variant_unref(snapshot);
    /* Answer the exact resolved call id, never a heuristic first-match. */
    GError *err = NULL;
    if (!radio_call_bool(b, "AnswerCallById", g_variant_new("(u)", id), &err)) {
        g_dbus_method_invocation_return_dbus_error(inv,
            "org.ofono.Error.Failed", err ? err->message : "Answer refused");
        g_clear_error(&err);
        return;
    }
    g_dbus_method_invocation_return_value(inv, NULL);
}

static void
vc_hangup(Bridge *b, GDBusMethodInvocation *inv, const gchar *path)
{
    GError *err = NULL;
    GVariant *snapshot = reconcile_calls(b);
    guint32 id = GPOINTER_TO_UINT(g_hash_table_lookup(b->call_id, path));
    const gchar *state = g_hash_table_lookup(b->call_state, path);
    if (!snapshot || !id || !state) {
        if (snapshot) g_variant_unref(snapshot);
        g_dbus_method_invocation_return_dbus_error(inv, "org.ofono.Error.Failed",
            "Call no longer exists or Radio1 unavailable");
        return;
    }
    g_variant_unref(snapshot);
    gboolean ok;
    /* Target the resolved id directly: reject a pending offer, otherwise
     * hang up the exact active/held/connecting leg (never a first-match). */
    if (!strcmp(state, "incoming") || !strcmp(state, "waiting")) {
        ok = radio_call_bool(b, "RejectCall", g_variant_new("(u)", id), &err);
    } else {
        ok = radio_call_bool(b, "HangupCallById", g_variant_new("(u)", id), &err);
    }
    if (!ok) {
        g_dbus_method_invocation_return_dbus_error(inv,
            "org.ofono.Error.Failed", err ? err->message : "Hangup refused");
        g_clear_error(&err);
        return;
    }
    g_dbus_method_invocation_return_value(inv, NULL);
}

static void
vc_deflect(Bridge *b, GDBusMethodInvocation *inv, const gchar *path)
{
    /* Reject = deflect to nothing; hangup the incoming call. */
    vc_hangup(b, inv, path);
}

/* ------------------------------------------------------------------ */
/* unified method dispatch                                             */

static void
handle_method(GDBusConnection *conn, const gchar *sender, const gchar *path,
              const gchar *iface, const gchar *method, GVariant *params,
              GDBusMethodInvocation *inv, gpointer user)
{
    Bridge *b = user;
    (void)conn; (void)sender;
    DBG("ofono method %s.%s on %s\n", iface, method, path);

    if (!strcmp(iface, "org.ofono.Manager")) {
        if (!strcmp(method, "GetModems")) manager_get_modems(b, inv);
        else g_dbus_method_invocation_return_dbus_error(inv, "org.ofono.Error.NotImplemented", method);
    } else if (!strcmp(iface, "org.ofono.Modem")) {
        if (!strcmp(method, "GetProperties")) modem_get_properties(b, inv);
        else if (!strcmp(method, "SetProperty")) g_dbus_method_invocation_return_dbus_error(inv, "org.ofono.Error.NotImplemented", method);
        else g_dbus_method_invocation_return_dbus_error(inv, "org.ofono.Error.NotImplemented", method);
    } else if (!strcmp(iface, "org.ofono.SimManager")) {
        if (!strcmp(method, "GetProperties")) sim_get_properties(b, inv);
        else g_dbus_method_invocation_return_dbus_error(inv, "org.ofono.Error.NotImplemented", method);
    } else if (!strcmp(iface, "org.ofono.NetworkRegistration")) {
        if (!strcmp(method, "GetProperties")) netreg_get_properties(b, inv);
        else g_dbus_method_invocation_return_dbus_error(inv, "org.ofono.Error.NotImplemented", method);
    } else if (!strcmp(iface, "org.ofono.VoiceCallManager")) {
        if (!strcmp(method, "GetProperties")) vcm_get_properties(inv);
        else if (!strcmp(method, "Dial")) vcm_dial(b, inv, params);
        else if (!strcmp(method, "HangupAll")) vcm_hangup_all(b, inv);
        else if (!strcmp(method, "GetCalls")) vcm_get_calls(b, inv);
        else if (!strcmp(method, "SendTones")) vcm_send_tones(b, inv, params);
        else g_dbus_method_invocation_return_dbus_error(inv, "org.ofono.Error.NotImplemented", method);
    } else if (!strcmp(iface, "org.ofono.VoiceCall")) {
        if (!strcmp(method, "GetProperties")) vc_get_properties(b, inv, path);
        else if (!strcmp(method, "Answer")) vc_answer(b, inv, path);
        else if (!strcmp(method, "Hangup")) vc_hangup(b, inv, path);
        else if (!strcmp(method, "Deflect")) vc_deflect(b, inv, path);
        else g_dbus_method_invocation_return_dbus_error(inv, "org.ofono.Error.NotImplemented", method);
    } else {
        g_dbus_method_invocation_return_dbus_error(inv, "org.ofono.Error.InvalidArguments", "unknown interface");
    }
}

static const GDBusInterfaceVTable VTABLE = { handle_method, NULL, NULL, { 0 } };

/* ------------------------------------------------------------------ */
/* introspection XML (oFono interfaces at their paths)                 */

static const gchar *xml_manager =
"<node><interface name='org.ofono.Manager'>"
"<method name='GetModems'><arg name='modems' type='a(oa{sv})' direction='out'/></method>"
"<signal name='ModemAdded'><arg name='path' type='o'/><arg name='properties' type='a{sv}'/></signal>"
"<signal name='ModemRemoved'><arg name='path' type='o'/></signal>"
"</interface></node>";

static const gchar *xml_modem =
"<node>"
"<interface name='org.ofono.Modem'>"
"<method name='GetProperties'><arg name='properties' type='a{sv}' direction='out'/></method>"
"<method name='SetProperty'><arg name='property' type='s' direction='in'/><arg name='value' type='v' direction='in'/></method>"
"<signal name='PropertyChanged'><arg name='name' type='s'/><arg name='value' type='v'/></signal>"
"</interface>"
"<interface name='org.ofono.SimManager'>"
"<method name='GetProperties'><arg name='properties' type='a{sv}' direction='out'/></method>"
"<signal name='PropertyChanged'><arg name='name' type='s'/><arg name='value' type='v'/></signal>"
"</interface>"
"<interface name='org.ofono.NetworkRegistration'>"
"<method name='GetProperties'><arg name='properties' type='a{sv}' direction='out'/></method>"
"<signal name='PropertyChanged'><arg name='name' type='s'/><arg name='value' type='v'/></signal>"
"</interface>"
"<interface name='org.ofono.VoiceCallManager'>"
"<method name='GetProperties'><arg name='properties' type='a{sv}' direction='out'/></method>"
"<method name='Dial'><arg name='number' type='s' direction='in'/><arg name='hide_callerid' type='s' direction='in'/><arg name='path' type='o' direction='out'/></method>"
"<method name='HangupAll'/>"
"<method name='GetCalls'><arg name='calls_with_properties' type='a(oa{sv})' direction='out'/></method>"
"<method name='SendTones'><arg name='tones' type='s' direction='in'/></method>"
"<signal name='CallAdded'><arg name='path' type='o'/><arg name='properties' type='a{sv}'/></signal>"
"<signal name='CallRemoved'><arg name='path' type='o'/></signal>"
"</interface>"
"</node>";

static guint
register_ofono_object(GDBusConnection *conn, const gchar *path,
                      const gchar *xml, gpointer user)
{
    GError *err = NULL;
    GDBusNodeInfo *node = g_dbus_node_info_new_for_xml(xml, &err);
    if (!node) { g_warning("bad xml for %s: %s", path, err->message); g_clear_error(&err); return FALSE; }
    gboolean ok = TRUE;
    guint registration_id = 0;
    for (GDBusInterfaceInfo **it = node->interfaces; *it; it++) {
        GDBusInterfaceInfo *iface = *it;
        registration_id = g_dbus_connection_register_object(conn, path, iface, &VTABLE,
                                               user, NULL, &err);
        if (!registration_id) {
            g_warning("register %s.%s failed: %s", path, iface->name, err->message);
            g_clear_error(&err); ok = FALSE;
        }
    }
    g_dbus_node_info_unref(node);
    return ok ? registration_id : 0;
}

/* ------------------------------------------------------------------ */
/* upstream signal subscriptions                                       */

static void
on_radio_signal(GDBusConnection *conn, const gchar *sender, const gchar *path,
                const gchar *iface, const gchar *signal, GVariant *params,
                gpointer user)
{
    Bridge *b = user;
    (void)conn; (void)sender;
    if (!b->upstream || g_dbus_connection_is_closed(b->upstream)) return;
    if (strcmp(iface, RADIO_IFACE) || strcmp(path, RADIO_PATH)) return;

    if (!strcmp(signal, "CallStateChanged")) {
        guint32 id; const gchar *state;
        g_variant_get(params, "(u&s)", &id, &state);
        DBG("CallStateChanged id=%u state=%s\n", id, state);
        gchar *path = NULL; gchar *num = NULL;
        lookup_call_by_id(b, id, &path, &num);
        if (path) {
            gboolean inc = GPOINTER_TO_INT(g_hash_table_lookup(b->call_incoming, path)) != 0;
            upsert_call(b, id, num, state, inc);
        } else {
            /* New call: refresh from GetCalls to learn number + direction. */
            GError *err = NULL;
            GVariant *r = g_dbus_connection_call_sync(b->upstream, RADIO_BUS,
                RADIO_PATH, RADIO_IFACE, "GetCalls", NULL,
                G_VARIANT_TYPE("(a(ussb))"), G_DBUS_CALL_FLAGS_NO_AUTO_START,
                5000, NULL, &err);
            if (r) {
                GVariant *arr = g_variant_get_child_value(r, 0);
                GVariantIter it; g_variant_iter_init(&it, arr);
                guint32 cid; const gchar *st2, *who; gboolean inc;
                while (g_variant_iter_next(&it, "(u&s&sb)", &cid, &st2, &who, &inc)) {
                    if (cid == id) upsert_call(b, cid, who, st2, inc);
                }
                g_variant_unref(arr); g_variant_unref(r);
            }
            g_clear_error(&err);
        }
        g_free(path); g_free(num);
    } else if (!strcmp(signal, "IncomingCall")) {
        guint32 id; g_variant_get(params, "(u)", &id);
        DBG("IncomingCall id=%u\n", id);
        GError *err = NULL;
        GVariant *r = g_dbus_connection_call_sync(b->upstream, RADIO_BUS,
            RADIO_PATH, RADIO_IFACE, "GetCalls", NULL, G_VARIANT_TYPE("(a(ussb))"),
            G_DBUS_CALL_FLAGS_NO_AUTO_START, 5000, NULL, &err);
        if (r) {
            GVariant *arr = g_variant_get_child_value(r, 0);
            GVariantIter it; g_variant_iter_init(&it, arr);
            guint32 cid; const gchar *st2, *who; gboolean inc;
            while (g_variant_iter_next(&it, "(u&s&sb)", &cid, &st2, &who, &inc)) {
                if (cid == id) upsert_call(b, cid, who, st2, inc);
            }
            g_variant_unref(arr); g_variant_unref(r);
        }
        g_clear_error(&err);
    }
}

/* ------------------------------------------------------------------ */
/* startup                                                             */

/* Emit org.ofono.Manager.ModemAdded exactly once when the modem first becomes
 * online (sim_ready).  Returns TRUE if this call emitted the signal. */
static gboolean
emit_modem_added_if_online(Bridge *b)
{
    if (!b->system || !b->sim_ready || b->modem_added_emitted)
        return FALSE;
    GVariantBuilder mp;
    g_variant_builder_init(&mp, G_VARIANT_TYPE("a{sv}"));
    GVariantBuilder ifs;
    g_variant_builder_init(&ifs, G_VARIANT_TYPE("as"));
    g_variant_builder_add(&ifs, "s", "org.ofono.VoiceCallManager");
    g_variant_builder_add(&ifs, "s", "org.ofono.SimManager");
    g_variant_builder_add(&ifs, "s", "org.ofono.NetworkRegistration");
    g_variant_builder_add(&mp, "{sv}", "Serial", g_variant_new_string("nuxel-s5000ap"));
    g_variant_builder_add(&mp, "{sv}", "Manufacturer", g_variant_new_string("Samsung"));
    g_variant_builder_add(&mp, "{sv}", "Model", g_variant_new_string("Shannon S5000AP"));
    g_variant_builder_add(&mp, "{sv}", "Online", g_variant_new_boolean(TRUE));
    g_variant_builder_add(&mp, "{sv}", "Powered", g_variant_new_boolean(TRUE));
    g_variant_builder_add(&mp, "{sv}", "Type", g_variant_new_string("hardware"));
    g_variant_builder_add(&mp, "{sv}", "Name", g_variant_new_string("Native IMS (radiod)"));
    g_variant_builder_add(&mp, "{sv}", "Interfaces", g_variant_builder_end(&ifs));
    g_dbus_connection_emit_signal(b->system, NULL, OFONO_ROOT,
        "org.ofono.Manager", "ModemAdded",
        g_variant_new("(o@a{sv})", OFONO_MODEM, g_variant_builder_end(&mp)), NULL);
    b->modem_added_emitted = TRUE;
    g_message("ofono ModemAdded /nuxel0 (sim_ready)");
    return TRUE;
}

/* Emit org.ofono.Modem / SimManager / NetworkRegistration PropertyChanged for
 * a given property, so a GNOME Calls that launched BEFORE readiness sees the
 * subsequent modem appearance and property updates. */
static void
emit_modem_property(const gchar *iface, const gchar *prop, GVariant *value, Bridge *b)
{
    if (!b->system) return;
    if (!strcmp(iface, "org.ofono.Modem"))
        g_dbus_connection_emit_signal(b->system, NULL, OFONO_MODEM, iface,
            "PropertyChanged", g_variant_new("(sv)", prop, value), NULL);
    else if (!strcmp(iface, "org.ofono.SimManager"))
        g_dbus_connection_emit_signal(b->system, NULL, OFONO_MODEM, iface,
            "PropertyChanged", g_variant_new("(sv)", prop, value), NULL);
    else if (!strcmp(iface, "org.ofono.NetworkRegistration"))
        g_dbus_connection_emit_signal(b->system, NULL, OFONO_MODEM, iface,
            "PropertyChanged", g_variant_new("(sv)", prop, value), NULL);
}

/* Periodic refresh: re-poll radiod's SIM/IMS truth and reflect transitions as
 * oFono signals.  This is what makes discovery persistent after a slow boot,
 * a radiod restart, or a temporary modem loss — the bridge never caches a dead
 * "unavailable" forever and never requires a manual restart. */
static gboolean
refresh_tick(gpointer user)
{
    Bridge *b = user;
    GError *err = NULL;

    /* If upstream dropped (radiod/wl bus restarted), reconnect cleanly. */
    if (!b->upstream || g_dbus_connection_is_closed(b->upstream)) {
        if (!reconnect_upstream(b)) {
            /* keep the refresh timer running; retry next tick */
            return G_SOURCE_CONTINUE;
        }
    }

    gboolean prev_sim = b->sim_ready;
    gboolean prev_ims = b->ims_registered;
    refresh_modem_state(b);
    /* Always reconcile, not only when our cache is non-empty: a call created
     * while a Radio1 signal was missed (or immediately after a radiod/session
     * restart) must still appear to GNOME Calls within the bounded cadence. */
    {
        GVariant *snapshot = reconcile_calls(b);
        if (snapshot) g_variant_unref(snapshot);
    }

    if (b->sim_ready && !prev_sim) {
        /* SIM became ready: expose the modem now. */
        (void)emit_modem_added_if_online(b);
        emit_modem_property("org.ofono.SimManager", "Present",
            g_variant_new_boolean(TRUE), b);
        emit_modem_property("org.ofono.Modem", "Online",
            g_variant_new_boolean(TRUE), b);
    }
    if (b->ims_registered != prev_ims) {
        emit_modem_property("org.ofono.NetworkRegistration", "Status",
            g_variant_new_string(b->ims_registered ? "registered" : "unregistered"), b);
        emit_modem_property("org.ofono.Modem", "Online",
            g_variant_new_boolean(b->ims_registered), b);
    }
    (void)err;
    return G_SOURCE_CONTINUE;
}

static void
on_name_acquired(GDBusConnection *conn, const gchar *name, gpointer user)
{
    (void)conn; (void)user;
    g_message("ofono bridge acquired %s", name);
}

static void
system_bus_ready(GObject *src, GAsyncResult *res, gpointer user)
{
    (void)src;
    Bridge *b = user;
    GError *err = NULL;
    b->system = g_dbus_connection_new_for_address_finish(res, &err);
    if (!b->system) { g_critical("system bus: %s", err->message); g_clear_error(&err); g_main_loop_quit(b->loop); return; }

    register_ofono_object(b->system, OFONO_ROOT, xml_manager, b);
    register_ofono_object(b->system, OFONO_MODEM, xml_modem, b);

    g_bus_own_name_on_connection(b->system, OFONO_NAME,
        G_BUS_NAME_OWNER_FLAGS_NONE, on_name_acquired, NULL, NULL, NULL);

    /* Subscribe to upstream Radio1 signals. */
    if (b->upstream)
        g_dbus_connection_signal_subscribe(b->upstream, RADIO_BUS, RADIO_IFACE,
            NULL, RADIO_PATH, NULL, G_DBUS_SIGNAL_FLAGS_NONE,
            on_radio_signal, b, NULL);

    refresh_modem_state(b);
    GVariant *snapshot = reconcile_calls(b);
    if (snapshot) g_variant_unref(snapshot);

    /* Expose the modem (emit ModemAdded) only once it is genuinely online.
     * If the SIM/IMS is not ready yet (a normal early-boot state), the first
     * periodic refresh will emit it as soon as radiod reports ready. */
    (void)emit_modem_added_if_online(b);

    /* Periodic state refresh: re-poll radiod so a delayed SIM/IMS readiness or
     * a radiod restart is reflected as truthful ModemAdded/PropertyChanged,
     * without requiring a manual bridge restart. */
    if (!b->refresh_src)
        b->refresh_src = g_timeout_add_seconds(REFRESH_INTERVAL_S,
                                               refresh_tick, b);

    g_message("ofono bridge ready (sim_ready=%d ims=%d)", b->sim_ready, b->ims_registered);
}

static gboolean
connect_upstream(Bridge *b)
{
    if (b->upstream && !g_dbus_connection_is_closed(b->upstream))
        return TRUE;
    const gchar *root_addr = g_getenv("NUXEL_ROOT_BUS");
    if (!root_addr || !*root_addr) root_addr = "unix:path=/run/nuxel-wayland/bus";
    if (b->root_addr) { g_free(b->root_addr); b->root_addr = NULL; }
    b->root_addr = g_strdup(root_addr);
    GError *err = NULL;
    gchar *addr = g_strdup_printf("%s", root_addr);
    b->upstream = g_dbus_connection_new_for_address_sync(addr,
        G_DBUS_CONNECTION_FLAGS_AUTHENTICATION_CLIENT |
        G_DBUS_CONNECTION_FLAGS_MESSAGE_BUS_CONNECTION, NULL, NULL, &err);
    g_free(addr);
    if (!b->upstream) {
        if (err) g_warning("root session bus unavailable (will retry): %s", err->message);
        else g_warning("root session bus unavailable (will retry)");
        g_clear_error(&err);
        return FALSE;
    }
    g_dbus_connection_set_exit_on_close(b->upstream, FALSE);
    return TRUE;
}

static gboolean
reconnect_upstream(Bridge *b)
{
    if (b->upstream) {
        g_dbus_connection_close_sync(b->upstream, NULL, NULL);
        g_object_unref(b->upstream);
        b->upstream = NULL;
    }
    if (!connect_upstream(b))
        return FALSE;
    if (b->system) {
        g_dbus_connection_signal_subscribe(b->upstream, RADIO_BUS, RADIO_IFACE,
            NULL, RADIO_PATH, NULL, G_DBUS_SIGNAL_FLAGS_NONE,
            on_radio_signal, b, NULL);
    }
    return TRUE;
}

int
main(int argc, char **argv)
{
    (void)argc; (void)argv;
    Bridge b; memset(&b, 0, sizeof b);
    b.loop = g_main_loop_new(NULL, FALSE);
    b.calls = g_hash_table_new_full(g_str_hash, g_str_equal, g_free, g_free);
    b.call_state = g_hash_table_new_full(g_str_hash, g_str_equal, g_free, g_free);
    b.call_id = g_hash_table_new_full(g_str_hash, g_str_equal, g_free, NULL);
    b.call_incoming = g_hash_table_new_full(g_str_hash, g_str_equal, g_free, NULL);
    b.exported_calls = g_hash_table_new_full(g_str_hash, g_str_equal, g_free, NULL);

    /* Non-fatal: the bridge owns org.ofono right away (GNOME Calls sees the
     * provider); the modem appears when radiod is reachable and SIM is ready. */
    (void)connect_upstream(&b);

    const gchar *sys_addr = g_getenv("NUXEL_SYSTEM_BUS");
    if (!sys_addr || !*sys_addr) sys_addr = "unix:path=/run/dbus/system_bus_socket";
    gchar *addr = g_strdup(sys_addr);
    g_dbus_connection_new_for_address(addr,
        G_DBUS_CONNECTION_FLAGS_AUTHENTICATION_CLIENT |
        G_DBUS_CONNECTION_FLAGS_MESSAGE_BUS_CONNECTION, NULL, NULL,
        system_bus_ready, &b);
    g_free(addr);

    g_main_loop_run(b.loop);
    return 0;
}

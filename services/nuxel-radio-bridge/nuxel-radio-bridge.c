/*
 * nuxel-radio-bridge — expose nl.nuxel.Radio1 on the per-user session bus.
 *
 * Why this exists
 * ---------------
 * nuxel-radiod owns nl.nuxel.Radio1 on the ROOT session bus
 * (unix:path=/run/nuxel-wayland/bus).  The Home launcher starts the native
 * session-user apps (nuxel-messages, nuxel-dialer, nuxel-contacts) on the
 * REAL per-user bus (unix:path=/run/user/1000/bus), because that is where
 * dconf, xdg-desktop-portal and the desktop notifier live.  A uid-1000 app
 * therefore could not see the radio at all: Messages showed
 * "Native SMS unavailable" and an empty inbox even though Radio1 held the
 * SMS store and could submit.
 *
 * This bridge is a small, explicit D-Bus forwarder:
 *   - it connects to the root session bus and the SYSTEM bus;
 *   - it owns nl.nuxel.Radio1Bridge on the system bus (radiod already owns
 *     nl.nuxel.Radio1 there with a small mobile-only vtable);
 *   - every method call it receives is checked against the allow-list below
 *     and answered from the root bus;
 *   - Radio1 signals (SmsReceived/SmsStateChanged/...) are re-emitted on the
 *     system bus.
 *
 * Rationale: the two session buses authenticate with EXTERNAL (peer UID), so
 * root cannot join /run/user/1000/bus and uid nuxel cannot join the root
 * compositor bus.  The system bus is the only bus both identities can join;
 * its policy files restrict nl.nuxel.Radio1 to root (own the bridge) and
 * nuxel-bridge (the HTTP bridge) so ordinary apps cannot call it.
 *
 * It never re-implements radio logic and does not cache state.  It only
 * forwards the read/SMS/call methods listed below; data-session, network
 * selection and NV writes stay on the root bus.  Dictionary payloads (GetSms,
 * GetSmsStatus, GetImsStatus, ...) are forwarded byte-for-byte, so new keys
 * such as GetSms "created" need no bridge change.
 *
 * Build: gcc -O2 -Wall -Wextra -Werror $(pkg-config --cflags gio-2.0) \
 *            -o nuxel-radio-bridge nuxel-radio-bridge.c \
 *            $(pkg-config --libs gio-2.0)
 */
#include <gio/gio.h>
#include <string.h>

#define UPSTREAM_BUS "nl.nuxel.Radio1"      /* radiod on the root session bus */
#define BUS_NAME     "nl.nuxel.Radio1Bridge" /* what this bridge owns */
#define OBJ_PATH     "/nl/nuxel/Radio1"
#define IFACE        "nl.nuxel.Radio1"

static const char *const IFACE_XML =
    "<node>"
    "  <interface name='nl.nuxel.Radio1'>"
    "    <method name='SendSms'><arg name='peer' type='s' direction='in'/>"
    "      <arg name='text' type='s' direction='in'/><arg name='id' type='u' direction='out'/></method>"
    "    <method name='ResolveSms'><arg name='id' type='u' direction='in'/>"
    "      <arg name='state' type='s' direction='in'/><arg name='ok' type='b' direction='out'/></method>"
    "    <method name='ListSms'><arg name='ids' type='au' direction='out'/></method>"
    "    <method name='GetSms'><arg name='id' type='u' direction='in'/>"
    "      <arg name='sms' type='a{ss}' direction='out'/></method>"
    "    <method name='GetSmsStatus'><arg name='status' type='a{ss}' direction='out'/></method>"
    "    <method name='GetImsStatus'><arg name='status' type='a{ss}' direction='out'/></method>"
    "    <method name='GetDataSessionState'><arg name='status' type='a{ss}' direction='out'/></method>"
    "    <method name='GetSignalInfo'><arg name='rsrp' type='i' direction='out'/>"
    "      <arg name='rsrq' type='i' direction='out'/><arg name='sinr' type='i' direction='out'/>"
    "      <arg name='valid' type='b' direction='out'/></method>"
    "    <method name='GetSimState'><arg name='state' type='s' direction='out'/></method>"
    "    <method name='GetIpInfo'><arg name='info' type='a{ss}' direction='out'/></method>"
    "    <method name='GetVoiceStatus'><arg name='status' type='a{ss}' direction='out'/></method>"
    "    <method name='Dial'><arg name='peer' type='s' direction='in'/>"
    "      <arg name='ok' type='b' direction='out'/></method>"
    "    <method name='AnswerCall'><arg name='ok' type='b' direction='out'/></method>"
    "    <method name='HangupCall'><arg name='ok' type='b' direction='out'/></method>"
    "    <method name='RejectCall'><arg name='call' type='u' direction='in'/>"
    "      <arg name='ok' type='b' direction='out'/></method>"
    "    <method name='HoldCall'><arg name='ok' type='b' direction='out'/></method>"
    "    <method name='ResumeCall'><arg name='ok' type='b' direction='out'/></method>"
    "    <method name='SendDtmf'><arg name='digit' type='s' direction='in'/>"
    "      <arg name='ok' type='b' direction='out'/></method>"
    "    <method name='SetMute'><arg name='mute' type='b' direction='in'/>"
    "      <arg name='ok' type='b' direction='out'/></method>"
    "    <method name='SetAudioRoute'><arg name='route' type='s' direction='in'/>"
    "      <arg name='ok' type='b' direction='out'/></method>"
    "    <method name='GetCalls'><arg name='calls' type='a(ussb)' direction='out'/></method>"
    "    <method name='GetDiagnostics'><arg name='diag' type='a{st}' direction='out'/></method>"
    "    <method name='GetPacketStats'><arg name='rx_bytes' type='t' direction='out'/>"
    "      <arg name='tx_bytes' type='t' direction='out'/><arg name='valid' type='b' direction='out'/></method>"
    "    <method name='GetPdpProfiles'><arg name='profiles' type='a(yysyy)' direction='out'/></method>"
    "    <method name='RefreshStatus'><arg name='ok' type='b' direction='out'/></method>"
    "    <property name='CpState' type='s' access='read'/>"
    "    <property name='DaemonState' type='s' access='read'/>"
    "    <property name='DevicePresent' type='b' access='read'/>"
    "    <property name='RadioState' type='s' access='read'/>"
    "    <property name='Registered' type='b' access='read'/>"
    "    <property name='SimPinRequired' type='b' access='read'/>"
    "    <property name='SimPresent' type='b' access='read'/>"
    "    <property name='Version' type='u' access='read'/>"
    "    <property name='ApiRevision' type='s' access='read'/>"
    "    <signal name='SmsReceived'><arg name='id' type='u'/></signal>"
    "    <signal name='SmsStateChanged'><arg name='id' type='u'/><arg name='state' type='s'/></signal>"
    "    <signal name='CallStateChanged'><arg name='id' type='u'/><arg name='state' type='s'/></signal>"
    "    <signal name='IncomingCall'><arg name='id' type='u'/></signal>"
    "    <signal name='CpReset'/>"
    "  </interface>"
    "</node>";

/* Methods the SMS app and the dialer use.  Anything else (data sessions,
 * network selection, NV writes) stays on the root bus only. */
static const char *const ALLOWED_METHODS[] = {
    "SendSms", "ResolveSms", "ListSms", "GetSms", "GetSmsStatus",
    "GetImsStatus", "GetDataSessionState", "GetSignalInfo", "GetSimState", "GetIpInfo",
    "GetVoiceStatus", "Dial", "AnswerCall", "HangupCall", "RejectCall",
    "HoldCall", "ResumeCall", "SendDtmf", "SetMute", "SetAudioRoute",
    "GetCalls",
    "GetDiagnostics", "GetPacketStats",
    "GetPdpProfiles", "RefreshStatus",
    NULL,
};

typedef struct {
    GDBusConnection *upstream;   /* root session bus: radiod lives here */
    GDBusConnection *local;      /* system bus: the bridge is published here */
    gboolean         upstream_ready; /* radiod currently owns nl.nuxel.Radio1 */
    guint            upstream_watch; /* NameOwnerChanged for nl.nuxel.Radio1 */
    guint            upstream_track; /* NameOwnerChanged for this bridge name */
    guint            name_owner;     /* our own name registration */
    guint            local_watch;    /* system-bus Closed */
    GMainLoop *loop;
} Bridge;

/* Forward decl so the method/property paths can lazily (re)connect. The root
 * wayland session bus is created by nuxel-wayland a moment after its unit is
 * "started", so the bridge can win the race and find no socket at exec time.
 * Reconnecting on demand (and on a 2s timer) makes that self-heal instead of
 * leaving every native app with "root session bus is not connected" until a
 * manual restart. */
static void connect_upstream(Bridge *b);
static gboolean register_local(gpointer user);
static void local_closed(GDBusConnection *connection, gboolean remote_peer_vanished, GError *error, gpointer user);
static void refresh_upstream_owner(Bridge *b);
static void upstream_name_owner(GDBusConnection *connection, const char *sender,
    const char *object_path, const char *interface_name, const char *signal_name,
    GVariant *parameters, gpointer user_data);
static gboolean upstream_retry_cb(gpointer data);
static void ensure_upstream(Bridge *b)
{
    if (!b->upstream) connect_upstream(b);
}

/* Methods that change state or disclose subscriber content.  The bridge
 * forwards them as root, so nuxel-radiod's own EUID check cannot see the real
 * caller.  The bridge therefore re-checks the caller identity itself. */
static gboolean
method_is_sensitive(const char *method)
{
    return !strcmp(method, "SendSms") || !strcmp(method, "ResolveSms") ||
           !strcmp(method, "Dial") || !strcmp(method, "HangupCall") ||
           !strcmp(method, "AnswerCall") || !strcmp(method, "RejectCall") ||
           !strcmp(method, "HoldCall") || !strcmp(method, "ResumeCall") ||
           !strcmp(method, "SendDtmf") || !strcmp(method, "SetMute") ||
           !strcmp(method, "SetAudioRoute");
}

/* Allowed caller identities (EUID).  This is the real kernel-verified bus
 * credential, not a caller-supplied app id. */
static gboolean
caller_privileged(GDBusConnection *system_bus, const char *sender,
                  GDBusMethodInvocation *invocation)
{
    GError *error = NULL;
    GVariant *reply = g_dbus_connection_call_sync(system_bus,
        "org.freedesktop.DBus", "/org/freedesktop/DBus",
        "org.freedesktop.DBus", "GetConnectionUnixUser",
        g_variant_new("(s)", sender), G_VARIANT_TYPE("(u)"),
        G_DBUS_CALL_FLAGS_NONE, 3000, NULL, &error);
    if (!reply) {
        g_dbus_method_invocation_return_dbus_error(invocation,
            "nl.nuxel.Radio1.Error.AccessDenied", "caller identity unavailable");
        if (error) { g_warning("GetConnectionUnixUser: %s", error->message); g_clear_error(&error); }
        return FALSE;
    }
    guint32 uid = 0;
    g_variant_get(reply, "(u)", &uid);
    g_variant_unref(reply);
    if (uid == 0 || uid == 1000)
        return TRUE;
    g_dbus_method_invocation_return_dbus_error(invocation,
        "nl.nuxel.Radio1.Error.AccessDenied",
        "only the Nuxel session owner may submit SMS or control calls");
    return FALSE;
}

static gboolean
method_allowed(const char *method)
{
    for (const char *const *m = ALLOWED_METHODS; *m; m++)
        if (strcmp(*m, method) == 0)
            return TRUE;
    return FALSE;
}

static void
upstream_done(GObject *source, GAsyncResult *result, gpointer user)
{
    GDBusMethodInvocation *invocation = user;
    GError *error = NULL;
    GVariant *reply = g_dbus_connection_call_finish(G_DBUS_CONNECTION(source),
                                                    result, &error);
    if (reply) {
        g_dbus_method_invocation_return_value(invocation, reply);
        g_variant_unref(reply);
    } else {
        g_dbus_method_invocation_return_gerror(invocation, error);
        g_clear_error(&error);
    }
    g_object_unref(invocation);
}

static void
handle_method_call(GDBusConnection *connection, const char *sender,
                   const char *object_path, const char *interface_name,
                   const char *method_name, GVariant *parameters,
                   GDBusMethodInvocation *invocation, gpointer user_data)
{
    Bridge *b = user_data;
    (void)object_path; (void)interface_name;
    ensure_upstream(b);
    if (b->upstream && !b->upstream_ready) refresh_upstream_owner(b);
    if (!b->upstream || !b->upstream_ready) {
        g_dbus_method_invocation_return_dbus_error(invocation,
            "nl.nuxel.Radio1.Error.UpstreamDown",
            "The radio daemon does not own nl.nuxel.Radio1 yet");
        return;
    }
    if (!method_allowed(method_name)) {
        g_dbus_method_invocation_return_dbus_error(invocation,
            "nl.nuxel.Radio1.Error.NotAllowed",
            "This method is not forwarded by the per-user radio bridge");
        return;
    }
    if (method_is_sensitive(method_name) &&
        !caller_privileged(connection, sender, invocation))
        return;
    g_dbus_connection_call(b->upstream, UPSTREAM_BUS, OBJ_PATH, IFACE, method_name,
                           parameters, NULL, G_DBUS_CALL_FLAGS_NO_AUTO_START,
                           -1, NULL, upstream_done,
                           g_object_ref(invocation));
}

static GVariant *
handle_get_property(GDBusConnection *connection, const char *sender,
                    const char *object_path, const char *interface_name,
                    const char *property_name, GError **error,
                    gpointer user_data)
{
    Bridge *b = user_data;
    (void)connection; (void)sender; (void)object_path;
    GVariant *v;
    ensure_upstream(b);
    if (!b->upstream) {
        g_set_error(error, G_IO_ERROR, G_IO_ERROR_NOT_CONNECTED,
                    "root session bus not connected");
        return NULL;
    }
    v = g_dbus_connection_call_sync(b->upstream, UPSTREAM_BUS, OBJ_PATH,
            "org.freedesktop.DBus.Properties", "Get",
            g_variant_new("(ss)", interface_name, property_name),
            G_VARIANT_TYPE("(v)"), G_DBUS_CALL_FLAGS_NO_AUTO_START,
            -1, NULL, error);
    if (!v) return NULL;
    GVariant *out = g_variant_get_child_value(v, 0);
    g_variant_unref(v);
    return out;
}

static const GDBusInterfaceVTable VTABLE = {
    handle_method_call, handle_get_property, NULL, { 0 }
};

static void
upstream_signal(GDBusConnection *connection, const char *sender,
                const char *object_path, const char *interface_name,
                const char *signal_name, GVariant *parameters, gpointer user_data)
{
    Bridge *b = user_data;
    (void)connection; (void)sender;
    if (strcmp(interface_name, IFACE) != 0) return;
    if (strcmp(object_path, OBJ_PATH) != 0) return;
    if (!b->local) return;
    /* Emit from the bridge's own name, not a NULL sender: GDBusProxy's
     * g-signal handler drops senderless signals, and apps match on the
     * well-known name anyway. */
    g_dbus_connection_emit_signal(b->local, BUS_NAME, OBJ_PATH, IFACE,
                                  signal_name, parameters, NULL);
}

static void
on_name_acquired(GDBusConnection *connection, const char *name, gpointer user)
{
    (void)connection; (void)user;
    g_message("radio bridge owns %s on the system bus", name);
}

/* Synchronous (re)connection of the SYSTEM bus + name registration.  Used by
 * the async first connect and by the reconnect timer after a bus restart. */
static gboolean
register_local(gpointer user)
{
    Bridge *b = user;
    if (b->local) return G_SOURCE_REMOVE;
    GError *error = NULL;
    b->local = g_dbus_connection_new_for_address_sync(
        "unix:path=/run/dbus/system_bus_socket",
        G_DBUS_CONNECTION_FLAGS_AUTHENTICATION_CLIENT |
        G_DBUS_CONNECTION_FLAGS_MESSAGE_BUS_CONNECTION,
        NULL, NULL, &error);
    if (!b->local) {
        g_warning("system bus unavailable: %s; retrying", error ? error->message : "?");
        g_clear_error(&error);
        return G_SOURCE_CONTINUE;
    }
    g_dbus_connection_set_exit_on_close(b->local, FALSE);
    GDBusNodeInfo *node = g_dbus_node_info_new_for_xml(IFACE_XML, &error);
    if (!node) {
        g_critical("interface XML invalid: %s", error->message);
        g_clear_error(&error);
        g_main_loop_quit(b->loop);
        return G_SOURCE_REMOVE;
    }
    GDBusInterfaceInfo *iface = g_dbus_node_info_lookup_interface(node, IFACE);
    if (!g_dbus_connection_register_object(b->local, OBJ_PATH, iface, &VTABLE,
                                           b, NULL, &error)) {
        g_critical("cannot register %s: %s", OBJ_PATH, error->message);
        g_clear_error(&error);
        g_dbus_node_info_unref(node);
        g_main_loop_quit(b->loop);
        return G_SOURCE_REMOVE;
    }
    g_dbus_node_info_unref(node);
    b->name_owner = g_bus_own_name_on_connection(b->local, BUS_NAME,
        G_BUS_NAME_OWNER_FLAGS_NONE, on_name_acquired, NULL, NULL, NULL);
    b->local_watch = g_signal_connect(b->local, "closed", G_CALLBACK(local_closed), b);
    return G_SOURCE_REMOVE;
}

static void
on_bus_ready(GObject *source, GAsyncResult *result, gpointer user)
{
    (void)source;
    Bridge *b = user;
    GError *error = NULL;
    b->local = g_dbus_connection_new_for_address_finish(result, &error);
    if (!b->local) {
        g_critical("system bus unavailable: %s", error->message);
        g_clear_error(&error);
        g_main_loop_quit(b->loop);
        return;
    }
    g_dbus_connection_set_exit_on_close(b->local, FALSE);

    GDBusNodeInfo *node = g_dbus_node_info_new_for_xml(IFACE_XML, &error);
    if (!node) {
        g_critical("interface XML invalid: %s", error->message);
        g_clear_error(&error);
        g_main_loop_quit(b->loop);
        return;
    }
    GDBusInterfaceInfo *iface = g_dbus_node_info_lookup_interface(node, IFACE);
    if (!g_dbus_connection_register_object(b->local, OBJ_PATH, iface, &VTABLE,
                                           b, NULL, &error)) {
        g_critical("cannot register %s: %s", OBJ_PATH, error->message);
        g_clear_error(&error);
        g_dbus_node_info_unref(node);
        g_main_loop_quit(b->loop);
        return;
    }
    g_dbus_node_info_unref(node);

    if (!b->name_owner)
        b->name_owner = g_bus_own_name_on_connection(b->local, BUS_NAME,
            G_BUS_NAME_OWNER_FLAGS_NONE, on_name_acquired, NULL, NULL, NULL);
    if (!b->local_watch)
        b->local_watch = g_signal_connect(b->local, "closed",
                                          G_CALLBACK(local_closed), b);
}

static void connect_upstream(Bridge *b);
static void on_bus_ready(GObject *source, GAsyncResult *result, gpointer user);
static gboolean register_local(gpointer user);
static void local_closed(GDBusConnection *connection, gboolean remote_peer_vanished, GError *error, gpointer user);
static void on_name_acquired(GDBusConnection *connection, const char *name, gpointer user);
static gboolean register_local(gpointer user);
static void local_closed(GDBusConnection *connection, gboolean remote_peer_vanished, GError *error, gpointer user);

/* Undo every subscription made on an upstream connection before replacing or
 * dropping it.  Without this, each reconnect left a dead subscription behind
 * (and a reconnect loop could stack callbacks). */
static void
release_upstream(Bridge *b)
{
    if (b->upstream_watch) {
        g_dbus_connection_signal_unsubscribe(b->upstream, b->upstream_watch);
        b->upstream_watch = 0;
    }
    if (b->upstream_track) {
        g_dbus_connection_signal_unsubscribe(b->upstream, b->upstream_track);
        b->upstream_track = 0;
    }
    if (b->upstream) {
        g_dbus_connection_set_exit_on_close(b->upstream, TRUE);
        g_object_unref(b->upstream);
        b->upstream = NULL;
    }
    b->upstream_ready = FALSE;
}

/* System-bus connection closed (bus restart).  Tear the published side down
 * and re-register from scratch so a restarted system bus gets the same
 * Radio1 bridge instead of every native app losing the radio until reboot. */
static void
local_closed(GDBusConnection *connection, gboolean remote_peer_vanished,
             GError *error, gpointer user)
{
    (void)connection; (void)error;
    Bridge *b = user;
    if (!remote_peer_vanished) return;
    g_warning("system bus connection closed; re-registering the radio bridge");
    if (b->name_owner) { g_bus_unown_name(b->name_owner); b->name_owner = 0; }
    if (b->local) {
        g_dbus_connection_set_exit_on_close(b->local, TRUE);
        g_object_unref(b->local);
        b->local = NULL;
    }
    g_timeout_add(1000, register_local, b);
}

/* Real reconnect for the ROOT SESSION bus (radiod's bus).  The 2 s timer used
 * to only refresh a name owner on an existing connection: after a session or
 * compositor restart the old connection stayed "open enough" to answer
 * GetNameOwner via a cached socket while every method call failed, so the
 * bridge answered UpstreamDown forever (owner: "native call service
 * unavailable" / "Checking native VoLTE…").  Closing and reconnecting is the
 * only state that guarantees the forwarded calls land on the live bus. */
static void
reconnect_upstream(Bridge *b)
{
    release_upstream(b);
    connect_upstream(b);
}

static void
connect_upstream(Bridge *b)
{
    const char *root_addr = g_getenv("NUXEL_ROOT_BUS");
    if (!root_addr || !*root_addr) root_addr = "unix:path=/run/nuxel-wayland/bus";
    GError *error = NULL;
    b->upstream = g_dbus_connection_new_for_address_sync(root_addr,
        G_DBUS_CONNECTION_FLAGS_AUTHENTICATION_CLIENT |
        G_DBUS_CONNECTION_FLAGS_MESSAGE_BUS_CONNECTION,
        NULL, NULL, &error);
    if (!b->upstream) {
        /* radiod/session may not be up yet; calls report UpstreamDown. */
        g_warning("root session bus %s not reachable: %s", root_addr, error->message);
        g_clear_error(&error);
        return;
    }
    g_dbus_connection_set_exit_on_close(b->upstream, FALSE);
    b->upstream_watch =
        g_dbus_connection_signal_subscribe(b->upstream, UPSTREAM_BUS, IFACE, NULL, OBJ_PATH,
        NULL, G_DBUS_SIGNAL_FLAGS_NONE, upstream_signal, b, NULL);
    /* D-REG-3: the root bus connection is NOT enough. After a radiod restart
     * or boot ordering, the bus accepts calls but nl.nuxel.Radio1 is not yet
     * owned; GDBusProxy then reports "The name ... was not provided by any
     * .service files" (exactly the endgame reconnect failure). Track the
     * well-known owner and answer UpstreamDown until radiod actually owns it. */
    b->upstream_track =
        g_dbus_connection_signal_subscribe(b->upstream, "org.freedesktop.DBus",
        "org.freedesktop.DBus", "NameOwnerChanged", "/org/freedesktop/DBus",
        UPSTREAM_BUS, G_DBUS_SIGNAL_FLAGS_NONE, upstream_name_owner, b, NULL);
    refresh_upstream_owner(b);
}

/* NameOwnerChanged on the root bus: radiod acquired/released nl.nuxel.Radio1. */
static void
upstream_name_owner(GDBusConnection *connection, const char *sender,
                    const char *object_path, const char *interface_name,
                    const char *signal_name, GVariant *parameters, gpointer user_data)
{
    (void)connection; (void)sender; (void)object_path; (void)interface_name;
    (void)signal_name;
    Bridge *b = user_data;
    const char *name = NULL, *old_owner = NULL, *new_owner = NULL;
    g_variant_get(parameters, "(&s&s&s)", &name, &old_owner, &new_owner);
    if (name && !strcmp(name, UPSTREAM_BUS))
        b->upstream_ready = (new_owner && *new_owner);
}

/* Ask the root bus whether radiod currently owns the well-known name. */
static void
refresh_upstream_owner(Bridge *b)
{
    if (!b->upstream) { b->upstream_ready = FALSE; return; }
    GError *error = NULL;
    GVariant *v = g_dbus_connection_call_sync(b->upstream,
        "org.freedesktop.DBus", "/org/freedesktop/DBus",
        "org.freedesktop.DBus", "GetNameOwner",
        g_variant_new("(s)", UPSTREAM_BUS), G_VARIANT_TYPE("(s)"),
        G_DBUS_CALL_FLAGS_NO_AUTO_START, 1000, NULL, &error);
    if (v) {
        const char *owner = NULL;
        g_variant_get(v, "(&s)", &owner);
        b->upstream_ready = (owner && *owner);
        g_variant_unref(v);
    } else {
        b->upstream_ready = FALSE;
        g_clear_error(&error);
    }
}

static gboolean
upstream_retry_cb(gpointer data)
{
    Bridge *b = data;
    /* A closed upstream connection is ALWAYS replaced: keep the same root
     * session-bus socket identity only while it is still the live bus. */
    if (!b->upstream || (b->upstream && g_dbus_connection_is_closed(b->upstream)))
        reconnect_upstream(b);
    else if (!b->upstream_ready) refresh_upstream_owner(b);
    return G_SOURCE_CONTINUE;
}

int
main(void)
{
    Bridge bridge = { 0 };
    connect_upstream(&bridge);
    g_timeout_add_seconds(2, upstream_retry_cb, &bridge);

    bridge.loop = g_main_loop_new(NULL, FALSE);
    g_dbus_connection_new_for_address("unix:path=/run/dbus/system_bus_socket",
        G_DBUS_CONNECTION_FLAGS_AUTHENTICATION_CLIENT |
        G_DBUS_CONNECTION_FLAGS_MESSAGE_BUS_CONNECTION,
        NULL, NULL, on_bus_ready, &bridge);
    g_main_loop_run(bridge.loop);
    g_main_loop_unref(bridge.loop);
    if (bridge.local) g_object_unref(bridge.local);
    if (bridge.upstream) g_object_unref(bridge.upstream);
    return 0;
}

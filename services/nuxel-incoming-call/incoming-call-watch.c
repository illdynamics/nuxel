/* SPDX-License-Identifier: GPL-2.0-only
 *
 * nuxel-incoming-call-watch — make an incoming call audible even when the
 * Phone app is not open.
 *
 * Problem observed by the owner (2026-12-01): a call arriving while the Phone
 * app was closed produced no ring tone and no way to answer, even though
 * radiod had the offer and the call log showed it.  radiod's ring tone plays
 * on the call audio sink, which only exists while an IMS call dialog is up;
 * the Phone app owns the ringing UI.  Nothing else consumed IncomingCall.
 *
 * This watcher:
 *   - subscribes to nl.nuxel.Radio1 IncomingCall + CallStateChanged on the
 *     authoritative compositor session bus;
 *   - lazily opens a notifications-only PipeWire/Pulse playback stream on the
 *     canonical system default output and plays the installed Nuxel Wonky
 *     ringtone (WAV), with a 425 Hz cadence as a missing-asset/player fallback,
 *     until the offer ends or is answered/rejected;
 *   - posts a freedesktop notification (org.freedesktop.Notifications) and
 *     uses the authenticated Home launcher to present Phone when unlocked;
 *     leaves answering on the locked device to restricted lockscreen controls.
 *
 * It never touches SIP/RTP and never answers a call by itself.  If audio or
 * notifications are unavailable it degrades silently (logged once).
 *
 * Build: gcc -O2 -Wall -Wextra -Werror $(pkg-config --cflags gio-2.0 libpulse-simple) \
 *            -o nuxel-incoming-call-watch incoming-call-watch.c \
 *            $(pkg-config --libs gio-2.0 libpulse-simple) -lm
 */
#include <gio/gio.h>
#include <pulse/simple.h>
#include <pulse/error.h>
#include <math.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define UPSTREAM_BUS  "nl.nuxel.Radio1"
#define OBJ_PATH      "/nl/nuxel/Radio1"
#define IFACE         "nl.nuxel.Radio1"
#define CONTROL_NAME  "nl.nuxel.Radio1Control"
#define BUS_NAME      "nl.nuxel.IncomingCallWatch"
#define BUS_PATH      "/nl/nuxel/IncomingCallWatch"
#define BUS_IFACE     "nl.nuxel.IncomingCallWatch"
#define DEFAULT_PULSE "unix:/run/nuxel-wayland/pulse/native"
#define RING_WAV "/usr/share/nuxel/assets/nuxel-wonky-ringtone.wav"
#define RING_PLAYER "/usr/bin/pw-play"
#define RING_WORKER "/usr/libexec/nuxel/nuxel-incoming-call-watch"
#define PHONE_PRESENTER "/usr/libexec/nuxel/nuxel-present-incoming-phone"
#define LOCK_STATE "/run/nuxel/security/lock-state.json"

#define RING_FREQ_HZ  425.0
#define RING_AMP      6000
#define RING_RATE     48000u
#define FRAME_MS      20u
#define FRAME_SAMPLES (RING_RATE / 1000u * FRAME_MS)

typedef struct {
    GMainLoop *loop;
    GDBusConnection *bus;
    pa_simple *pa;
    guint pa_watch;
    guint tick_id;
    GPid ring_pid;
    guint ring_restart_id;
    gboolean ring_use_asset;
    guint note_serial;
    gboolean note_pending;
    guint note_generation;
    gboolean subscribed;
    gboolean ringing;
    gboolean call_active;
    guint offer_id;
    guint presented_id;
    guint presentation_id;
    guint presentation_generation;
    GPid presentation_pid;
    gint64 presentation_retry_at;
    gboolean locked_presentation;
    gboolean reconcile_inflight;
    gboolean reconcile_again;
    guint radio_generation;
    gboolean logged_pa;
    gboolean logged_note;
    guint64 ring_step;
    double phase;
} Watcher;

static Watcher W;

/* ---- ring tone ---- */
static gboolean ring_tick(gpointer user)
{
    (void)user;
    if (!W.ringing) return G_SOURCE_CONTINUE;
    if (!W.pa) {
        int err = 0;
        pa_sample_spec ss = { .format = PA_SAMPLE_S16LE, .rate = RING_RATE, .channels = 1 };
        const char *srv = getenv("PULSE_SERVER");
        if (!srv || !*srv) srv = DEFAULT_PULSE;
        W.pa = pa_simple_new(srv, "nuxel-call-watch", PA_STREAM_PLAYBACK, NULL,
                             "nuxel-ring", &ss, NULL, NULL, &err);
        if (!W.pa) {
            if (!W.logged_pa) {
                fprintf(stderr, "{\"svc\":\"incoming-call-watch\",\"event\":\"ring_audio_unavailable\",\"err\":%d}\n", err);
                W.logged_pa = TRUE;
            }
            return G_SOURCE_CONTINUE;
        }
        fprintf(stderr, "{\"svc\":\"incoming-call-watch\",\"event\":\"ring_audio_open\"}\n");
    }
    static int16_t pcm[FRAME_SAMPLES];
    unsigned t = (unsigned)(W.ring_step++ * FRAME_MS);
    gboolean on = (t % 4000u) < 1000u;
    double step = 2.0 * 3.14159265358979323846 * RING_FREQ_HZ / (double)RING_RATE;
    for (unsigned i = 0; i < FRAME_SAMPLES; i++) {
        W.phase += step;
        if (W.phase >= 6.28318530717958647692) W.phase -= 6.28318530717958647692;
        pcm[i] = on ? (int16_t)(RING_AMP * sin(W.phase)) : 0;
    }
    int err = 0;
    if (pa_simple_write(W.pa, pcm, sizeof pcm, &err) < 0) {
        fprintf(stderr, "{\"svc\":\"incoming-call-watch\",\"event\":\"ring_audio_write_failed\",\"err\":%d}\n", err);
        pa_simple_free(W.pa);
        W.pa = NULL;
    }
    return G_SOURCE_CONTINUE;
}

static void ring_spawn(void);

static gboolean ring_restart(gpointer user)
{
    (void)user;
    W.ring_restart_id = 0;
    if (W.ringing && !W.ring_pid) ring_spawn();
    return G_SOURCE_REMOVE;
}

static void ring_child_exit(GPid pid, gint status, gpointer user)
{
    (void)user;
    if (W.ring_pid == pid) {
        W.ring_pid = 0;
        if (W.ringing && W.ring_use_asset) {
            if (!g_spawn_check_wait_status(status, NULL)) {
                fprintf(stderr, "ring asset playback failed; using cadence fallback\n");
                W.ring_use_asset = FALSE;
            }
            W.ring_restart_id = g_timeout_add(1000, ring_restart, NULL);
        } else {
            W.ringing = FALSE;
        }
    }
    g_spawn_close_pid(pid);
}

static void ring_spawn(void)
{
    /* Neither WAV playback nor the fallback PCM writes may block Radio1
     * state/stop/answer handling. Both are directly managed child processes. */
    gchar *asset_argv[] = { RING_PLAYER, RING_WAV, NULL };
    gchar *fallback_argv[] = { RING_WORKER, "--ring-worker", NULL };
    gchar **env = g_get_environ();
    env = g_environ_setenv(env, "XDG_RUNTIME_DIR", "/run/nuxel-wayland", TRUE);
    env = g_environ_setenv(env, "PIPEWIRE_RUNTIME_DIR", "/run/nuxel-wayland", TRUE);
    GError *error = NULL;
    if (W.ring_use_asset &&
        !g_spawn_async(NULL, asset_argv, env, G_SPAWN_DO_NOT_REAP_CHILD,
                       NULL, NULL, &W.ring_pid, &error)) {
        g_clear_error(&error);
        W.ring_use_asset = FALSE;
        fprintf(stderr, "ring asset player unavailable; using cadence fallback\n");
    }
    if (!W.ring_use_asset &&
        !g_spawn_async(NULL, fallback_argv, env, G_SPAWN_DO_NOT_REAP_CHILD,
                       NULL, NULL, &W.ring_pid, &error)) {
        g_clear_error(&error);
        W.ring_pid = 0;
        W.ringing = FALSE;
        fprintf(stderr, "ring worker unavailable\n");
    }
    g_strfreev(env);
    if (W.ring_pid) g_child_watch_add(W.ring_pid, ring_child_exit, NULL);
}

static void ring_start(void)
{
    if (W.ringing) return;
    W.ringing = TRUE;
    W.ring_use_asset = g_file_test(RING_WAV, G_FILE_TEST_IS_REGULAR) &&
                       g_file_test(RING_PLAYER, G_FILE_TEST_IS_EXECUTABLE);
    if (!W.ring_use_asset)
        fprintf(stderr, "ring WAV or player missing; using cadence fallback\n");
    ring_spawn();
    fprintf(stderr, "ring_start\n");
}

static void ring_stop(void);

static gboolean ring_stop_selftest(gpointer u)
{
    (void)u;
    ring_stop();
    fprintf(stderr, "{\"svc\":\"incoming-call-watch\",\"event\":\"selftest_done\"}\n");
    return G_SOURCE_REMOVE;
}

static void ring_stop(void)
{
    if (!W.ringing) return;
    W.ringing = FALSE;
    if (W.ring_restart_id) { g_source_remove(W.ring_restart_id); W.ring_restart_id = 0; }
    if (W.ring_pid) { kill(W.ring_pid, SIGTERM); W.ring_pid = 0; }
    if (W.tick_id) { g_source_remove(W.tick_id); W.tick_id = 0; }
    if (W.pa) { pa_simple_free(W.pa); W.pa = NULL; }
    fprintf(stderr, "{\"svc\":\"incoming-call-watch\",\"event\":\"ring_stop\"}\n");
}

/* ---- notification ---- */
static void close_note(GDBusConnection *bus, guint serial)
{
    if (!serial || !bus || g_dbus_connection_is_closed(bus)) return;
    g_dbus_connection_call(bus, "org.freedesktop.Notifications",
        "/org/freedesktop/Notifications", "org.freedesktop.Notifications",
        "CloseNotification", g_variant_new("(u)", serial), NULL,
        G_DBUS_CALL_FLAGS_NO_AUTO_START, 2000, NULL, NULL, NULL);
}

static void notify_done(GObject *source, GAsyncResult *result, gpointer user)
{
    GError *error = NULL;
    GVariant *reply = g_dbus_connection_call_finish(G_DBUS_CONNECTION(source), result, &error);
    guint generation = GPOINTER_TO_UINT(user), serial = 0;
    if (reply) { g_variant_get(reply, "(u)", &serial); g_variant_unref(reply); }
    if (generation == W.note_generation) {
        W.note_pending = FALSE;
        W.note_serial = serial;
    } else {
        /* Cancellation may precede a slow Notify reply. Close on the bus
         * that created it, even after the watcher has reconnected. */
        close_note(G_DBUS_CONNECTION(source), serial);
    }
    if (error && !W.logged_note) {
        fprintf(stderr, "notification unavailable\n");
        W.logged_note = TRUE;
    }
    g_clear_error(&error);
}

static void notify_post(void)
{
    if (!W.bus || W.note_serial || W.note_pending) return;
    GVariantBuilder actions;
    GVariantBuilder hints;
    g_variant_builder_init(&actions, G_VARIANT_TYPE("as"));
    g_variant_builder_init(&hints, G_VARIANT_TYPE("a{sv}"));
    g_variant_builder_add(&hints, "{sv}", "urgency", g_variant_new_byte(2));
    g_variant_builder_add(&hints, "{sv}", "category", g_variant_new_string("call"));
    GVariant *params = g_variant_new("(susssasa{sv}i)",
        "nuxel-incoming-call-watch", 0u, "call-incoming", "Incoming call",
        "Answer on the lockscreen, or open Phone when unlocked", &actions, &hints, -1);
    W.note_pending = TRUE;
    g_dbus_connection_call(W.bus, "org.freedesktop.Notifications",
        "/org/freedesktop/Notifications", "org.freedesktop.Notifications", "Notify",
        params, G_VARIANT_TYPE("(u)"), G_DBUS_CALL_FLAGS_NONE, 3000, NULL,
        notify_done, GUINT_TO_POINTER(W.note_generation));
    /* Native presentation is separately lock-gated. Home owns the restricted
     * Answer/End surface while locked. */
}

static void notify_clear(void)
{
    guint serial = W.note_serial;
    W.note_serial = 0;
    W.note_generation++;
    W.note_pending = FALSE;
    close_note(W.bus, serial);
}

/* Pause the existing player through its supported IPC; never auto-resume. */
static void pause_amp(void)
{
    if (!W.bus) return;
    g_dbus_connection_call(W.bus, "org.mpris.MediaPlayer2.NuxelAmp",
        "/org/mpris/MediaPlayer2", "org.mpris.MediaPlayer2.Player", "Pause",
        NULL, NULL, G_DBUS_CALL_FLAGS_NO_AUTO_START, 2000, NULL, NULL, NULL);
}
static void media_changed(GDBusConnection *c, const char *s, const char *p,
    const char *i, const char *n, GVariant *v, gpointer u)
{
    (void)c; (void)s; (void)p; (void)i; (void)n; (void)u;
    if (!W.call_active) return;
    GVariant *props = g_variant_get_child_value(v, 1);
    const char *status = NULL;
    if (g_variant_lookup(props, "PlaybackStatus", "&s", &status) &&
        !strcmp(status, "Playing")) pause_amp();
    g_variant_unref(props);
}

/* ---- authoritative call snapshots and presentation ---- */
static void reconcile(void);

static void presentation_done(GPid pid, gint status, gpointer user)
{
    (void)user;
    if (W.presentation_pid == pid) {
        W.presentation_pid = 0;
        if (W.presentation_generation == W.radio_generation &&
            W.presentation_id == W.offer_id &&
            g_spawn_check_wait_status(status, NULL))
            W.presented_id = W.presentation_id;
        W.presentation_retry_at = g_get_monotonic_time() + 3000000;
    }
    g_spawn_close_pid(pid);
}

static gboolean confirmed_locked(void)
{
    gchar *text = NULL;
    gsize len = 0;
    if (!g_file_get_contents(LOCK_STATE, &text, &len, NULL)) return FALSE;
    gboolean locked = FALSE;
    const char *p = strstr(text, "\"locked\"");
    if (p) {
        p += 8;
        while (*p == ' ' || *p == '\t') p++;
        if (*p == ':') {
            p++;
            while (*p == ' ' || *p == '\t') p++;
            locked = g_str_has_prefix(p, "true");
        }
    }
    g_free(text);
    return locked;
}

static void present_offer(void)
{
    /* The native Phone is the sole presenter.  When locked, pass the
     * explicit wake-only mode so the helper can wake the locked surface
     * without minting a launcher token or opening the native app; the helper
     * remains fail-closed on unknown lock state. */
    if (!W.offer_id || W.presented_id == W.offer_id || W.presentation_pid ||
        g_get_monotonic_time() < W.presentation_retry_at) return;
    W.locked_presentation = confirmed_locked();
    gchar *id = g_strdup_printf("%u", W.offer_id);
    gchar *argv[] = { PHONE_PRESENTER, id,
        W.locked_presentation ? "--wake-only" : "--allow-launch", NULL };
    GError *error = NULL;
    W.presentation_id = W.offer_id;
    W.presentation_generation = W.radio_generation;
    if (g_spawn_async(NULL, argv, NULL, G_SPAWN_DO_NOT_REAP_CHILD,
                      NULL, NULL, &W.presentation_pid, &error))
        g_child_watch_add(W.presentation_pid, presentation_done, NULL);
    else {
        g_warning("incoming presentation helper: %s", error->message);
        g_clear_error(&error);
        W.presentation_retry_at = g_get_monotonic_time() + 3000000;
    }
    g_free(id);
}

static void snapshot_done(GObject *source, GAsyncResult *result, gpointer user)
{
    GError *error = NULL;
    GVariant *reply = g_dbus_connection_call_finish(G_DBUS_CONNECTION(source), result, &error);
    if (GPOINTER_TO_UINT(user) != W.radio_generation) {
        g_clear_pointer(&reply, g_variant_unref);
        g_clear_error(&error);
        return;
    }
    W.reconcile_inflight = FALSE;
    if (reply) {
        GVariantIter *iter = NULL;
        guint id, offer_id = 0;
        const char *state, *who;
        gboolean incoming, active = FALSE, live_audio = FALSE;
        g_variant_get(reply, "(a(ussb))", &iter);
        while (g_variant_iter_loop(iter, "(u&s&sb)", &id, &state, &who, &incoming)) {
            (void)who;
            gboolean pending = incoming &&
                (!strcmp(state, "incoming") || !strcmp(state, "ringing") ||
                 !strcmp(state, "waiting"));
            if (strcmp(state, "ended") && strcmp(state, "failed") && strcmp(state, "idle"))
                active = TRUE;
            if (pending && (!offer_id || id == W.offer_id)) offer_id = id;
            if (!pending &&
                (!strcmp(state, "active") || !strcmp(state, "held") ||
                 !strcmp(state, "dialing") || !strcmp(state, "proceeding") ||
                 !strcmp(state, "connecting") || !strcmp(state, "ringing")))
                live_audio = TRUE;
        }
        g_variant_iter_free(iter);
        g_variant_unref(reply);
        W.call_active = active;
        if (W.offer_id != offer_id) {
            W.offer_id = offer_id;
            W.presented_id = 0;
            W.presentation_retry_at = 0;
            fprintf(stderr, "incoming offer id=%u\n", offer_id);
        }
        if (active) pause_amp();
        if (offer_id && !live_audio) ring_start(); else ring_stop();
        if (offer_id) {
            present_offer();
            notify_post();
        } else notify_clear();
    }
    g_clear_error(&error);
    if (W.reconcile_again) {
        W.reconcile_again = FALSE;
        reconcile();
    }
}

static void reconcile(void)
{
    if (!W.bus || g_dbus_connection_is_closed(W.bus)) return;
    if (W.reconcile_inflight) { W.reconcile_again = TRUE; return; }
    W.reconcile_inflight = TRUE;
    g_dbus_connection_call(W.bus, UPSTREAM_BUS, OBJ_PATH, IFACE, "GetCalls",
        NULL, G_VARIANT_TYPE("(a(ussb))"), G_DBUS_CALL_FLAGS_NO_AUTO_START,
        2000, NULL, snapshot_done, GUINT_TO_POINTER(W.radio_generation));
}

static gboolean reconcile_tick(gpointer user)
{
    (void)user;
    reconcile();
    return G_SOURCE_CONTINUE;
}

static void on_signal(GDBusConnection *conn, const char *sender,
                      const char *path, const char *iface, const char *name,
                      GVariant *params, gpointer user)
{
    (void)conn; (void)sender; (void)path; (void)iface; (void)params; (void)user;
    if (!strcmp(name, "IncomingCall") || !strcmp(name, "CallStateChanged"))
        reconcile();
}

static void reset_radio_generation(void)
{
    W.radio_generation++;
    W.reconcile_inflight = FALSE;
    W.reconcile_again = FALSE;
    W.offer_id = W.presented_id = 0;
    W.presentation_retry_at = 0;
    W.locked_presentation = FALSE;
    ring_stop();
    notify_clear();
    W.call_active = FALSE;
}

static void radio_owner_changed(GDBusConnection *conn, const char *sender,
    const char *path, const char *iface, const char *name, GVariant *params,
    gpointer user)
{
    (void)sender; (void)path; (void)iface; (void)name; (void)user;
    const gchar *service, *old_owner, *new_owner;
    g_variant_get(params, "(&s&s&s)", &service, &old_owner, &new_owner);
    (void)service; (void)old_owner;
    (void)conn;
    reset_radio_generation();
    if (*new_owner) reconcile();
}

static const char *const XML =
    "<node><interface name='nl.nuxel.IncomingCallWatch'>"
    "  <method name='Ring'/><method name='Stop'/>"
    "</interface></node>";

static void watch_method(GDBusConnection *c, const char *s, const char *p, const char *i,
                         const char *m, GVariant *params, GDBusMethodInvocation *inv, gpointer u)
{
    (void)c; (void)s; (void)p; (void)i; (void)params; (void)u;
    if (!strcmp(m, "Ring")) ring_start();
    else if (!strcmp(m, "Stop")) ring_stop();
    g_dbus_method_invocation_return_value(inv, NULL);
}


static const GDBusInterfaceVTable WV = { watch_method, NULL, NULL, { 0 } };

static gboolean connect_bus(gpointer user);
static void on_bus(GObject *src, GAsyncResult *res, gpointer user);

static void on_system_down(GDBusConnection *conn, gboolean remote_peer_vanished,
                           GError *error, gpointer user)
{
    (void)conn; (void)remote_peer_vanished; (void)error; (void)user;
    /* The system bus restarted (common on this device during a radio
     * re-register): drop the dead connection and re-attach instead of
     * exiting, so the watcher survives without a unit restart. */
    fprintf(stderr, "{\"svc\":\"incoming-call-watch\",\"event\":\"system_bus_closed\",\"action\":\"reconnect\"}\n");
    reset_radio_generation();
    if (W.bus) { g_object_unref(W.bus); W.bus = NULL; }
    W.subscribed = FALSE;
    g_timeout_add(1000, (GSourceFunc)connect_bus, NULL);
}

static gboolean connect_bus(gpointer user)
{
    (void)user;
    g_dbus_connection_new_for_address("unix:path=/run/nuxel-wayland/bus",
        G_DBUS_CONNECTION_FLAGS_AUTHENTICATION_CLIENT |
        G_DBUS_CONNECTION_FLAGS_MESSAGE_BUS_CONNECTION,
        NULL, NULL, on_bus, NULL);
    return G_SOURCE_REMOVE;
}

static void on_bus(GObject *src, GAsyncResult *res, gpointer user)
{
    (void)src; (void)user;
    GError *e = NULL;
    W.bus = g_dbus_connection_new_for_address_finish(res, &e);
    if (!W.bus) {
        fprintf(stderr, "{\"svc\":\"incoming-call-watch\",\"event\":\"system_bus_unavailable\"}\n");
        g_clear_error(&e);
        g_timeout_add(2000, (GSourceFunc)connect_bus, NULL);
        return;
    }
    g_dbus_connection_set_exit_on_close(W.bus, FALSE);
    g_signal_connect(W.bus, "closed", G_CALLBACK(on_system_down), NULL);
    /* Radio1 signals on the authoritative compositor session bus. */
    g_dbus_connection_signal_subscribe(W.bus, UPSTREAM_BUS, IFACE, NULL, OBJ_PATH, NULL,
                                       G_DBUS_SIGNAL_FLAGS_NONE, on_signal, NULL, NULL);
    g_dbus_connection_signal_subscribe(W.bus, "org.freedesktop.DBus",
        "org.freedesktop.DBus", "NameOwnerChanged", "/org/freedesktop/DBus",
        UPSTREAM_BUS, G_DBUS_SIGNAL_FLAGS_NONE, radio_owner_changed, NULL, NULL);
    g_dbus_connection_signal_subscribe(W.bus, "org.mpris.MediaPlayer2.NuxelAmp",
        "org.freedesktop.DBus.Properties", "PropertiesChanged", "/org/mpris/MediaPlayer2",
        "org.mpris.MediaPlayer2.Player", G_DBUS_SIGNAL_FLAGS_NONE, media_changed, NULL, NULL);
    reconcile();
    W.subscribed = TRUE;
    fprintf(stderr, "{\"svc\":\"incoming-call-watch\",\"event\":\"ready\"}\n");

    /* Own the watch name for introspection/debug (best effort; the ring and
     * notification do not depend on it).  The device's GLib/policy pairing
     * refuses the well-known name even for root, so registration happens
     * directly on our system-bus connection. */
    GDBusNodeInfo *node = g_dbus_node_info_new_for_xml(XML, &e);
    if (node) {
        /* The device's system-bus policy does not let this service own a
         * well-known name (even as root), and its activation lookup refuses
         * that name too.  Actions are therefore exposed on our well-known
         * module view only for debugging; the Ring/Stop self-test lives on
         * org.freedesktop.Notifications' action channel and on signals. */
        g_dbus_connection_register_object(W.bus, BUS_PATH, node->interfaces[0],
                                          &WV, NULL, NULL, &e);
        g_clear_error(&e);
        g_dbus_node_info_unref(node);
    } else {
        g_clear_error(&e);
    }
    fprintf(stderr, "{\"svc\":\"incoming-call-watch\",\"event\":\"armed\"}\n");
    if (getenv("NUXEL_WATCH_SELFTEST")) {
        ring_start();
        g_timeout_add(3000, (GSourceFunc)ring_stop_selftest, NULL);
    }
}

static void on_term(int sig)
{
    (void)sig;
    ring_stop();
    g_main_loop_quit(W.loop);
}

int main(int argc, char **argv)
{
    if (argc == 2 && !strcmp(argv[1], "--ring-worker")) {
        W.ringing = TRUE;
        for (;;) { ring_tick(NULL); g_usleep(FRAME_MS * 1000u); }
    }
    signal(SIGTERM, on_term);
    signal(SIGINT, on_term);
    W.loop = g_main_loop_new(NULL, FALSE);
    g_dbus_connection_new_for_address("unix:path=/run/nuxel-wayland/bus",
        G_DBUS_CONNECTION_FLAGS_AUTHENTICATION_CLIENT |
        G_DBUS_CONNECTION_FLAGS_MESSAGE_BUS_CONNECTION,
        NULL, NULL, on_bus, NULL);
    guint reconcile_timer = g_timeout_add_seconds(1, reconcile_tick, NULL);
    g_main_loop_run(W.loop);
    g_source_remove(reconcile_timer);
    ring_stop();
    return 0;
}

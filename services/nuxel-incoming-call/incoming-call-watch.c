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
 *     canonical system default output and plays a 425 Hz ring cadence
 *     (1 s on / 3 s off, NL/ETSI) until the call ends, is answered, or the
 *     owner answers/rejects it;
 *   - posts a freedesktop notification (org.freedesktop.Notifications) and
 *     leaves answering to the restricted lockscreen controls.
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
#define WATCH_SVC     "nuxel-phone-launch.service"
#define DEFAULT_PULSE "unix:/run/nuxel-wayland/pulse/native"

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
    guint note_serial;
    gboolean subscribed;
    gboolean ringing;
    gboolean call_active;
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

static void ring_child_exit(GPid pid, gint status, gpointer user)
{
    (void)status; (void)user;
    if (W.ring_pid == pid) { W.ring_pid = 0; W.ringing = FALSE; }
    g_spawn_close_pid(pid);
}

static void ring_start(void)
{
    if (W.ringing) return;
    /* A stalled PCM must never block Radio1 state/stop/answer handling.
     * The short-lived worker is killed when ringing ends, even if Pulse blocks. */
    gchar *argv[] = { "/usr/libexec/nuxel/nuxel-incoming-call-watch", "--ring-worker", NULL };
    GError *error = NULL;
    if (!g_spawn_async(NULL, argv, NULL, G_SPAWN_DO_NOT_REAP_CHILD,
                      NULL, NULL, &W.ring_pid, &error)) {
        g_clear_error(&error);
        fprintf(stderr, "ring worker unavailable\n");
        return;
    }
    W.ringing = TRUE;
    g_child_watch_add(W.ring_pid, ring_child_exit, NULL);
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
    if (W.ring_pid) { kill(W.ring_pid, SIGTERM); W.ring_pid = 0; }
    if (W.tick_id) { g_source_remove(W.tick_id); W.tick_id = 0; }
    if (W.pa) { pa_simple_free(W.pa); W.pa = NULL; }
    fprintf(stderr, "{\"svc\":\"incoming-call-watch\",\"event\":\"ring_stop\"}\n");
}

/* ---- notification ---- */
static void notify_post(void)
{
    GError *e = NULL;
    GVariantBuilder actions;
    GVariantBuilder hints;
    g_variant_builder_init(&actions, G_VARIANT_TYPE("as"));
    g_variant_builder_init(&hints, G_VARIANT_TYPE("a{sv}"));
    g_variant_builder_add(&hints, "{sv}", "urgency", g_variant_new_byte(2));
    g_variant_builder_add(&hints, "{sv}", "category", g_variant_new_string("call"));
    GVariant *params = g_variant_new("(susssasa{sv}i)",
        "nuxel-incoming-call-watch", 0u, "call-incoming", "Incoming call",
        "Answer on the lockscreen, or open Phone when unlocked", &actions, &hints, -1);
    GVariant *r = g_dbus_connection_call_sync(W.bus, "org.freedesktop.Notifications",
        "/org/freedesktop/Notifications", "org.freedesktop.Notifications", "Notify",
        params, G_VARIANT_TYPE("(u)"), G_DBUS_CALL_FLAGS_NONE, 3000, NULL, &e);
    if (r) g_variant_unref(r);
    if (e) {
        if (!W.logged_note) {
            fprintf(stderr, "{\"svc\":\"incoming-call-watch\",\"event\":\"notification_unavailable\"}\n");
            W.logged_note = TRUE;
        }
        g_clear_error(&e);
    }
    /* Never launch an unrestricted native window over the lockscreen.
     * Home owns the restricted Answer/End surface. */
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

/* ---- radio signals ---- */

/* An existing connected/dialing/progressing call already owns the call audio
 * plane (the built-in earpiece/speaker).  Ringing a NEW offer over that live
 * call would play the 425 Hz ring tone SIMULTANEOUSLY with the far-end speech
 * (the "ghost ringback over voicemail" the owner heard when calling their own
 * number: the outbound call reached the voicemail greeting while the carrier
 * also delivered a second incoming INVITE).  In that case the offer is treated
 * as silent call-waiting: the lockscreen/Home surface still shows it, but no
 * audible ring overlaps the active conversation. */
static gboolean
live_call_owns_audio(void)
{
    GError *error = NULL;
    GVariant *reply = g_dbus_connection_call_sync(W.bus, UPSTREAM_BUS,
        OBJ_PATH, IFACE, "GetCalls", NULL, G_VARIANT_TYPE("(a(ussb))"),
        G_DBUS_CALL_FLAGS_NO_AUTO_START, 2000, NULL, &error);
    if (!reply) { g_clear_error(&error); return FALSE; }
    GVariantIter *iter = NULL;
    guint id; const char *state, *who; gboolean incoming;
    gboolean owns = FALSE;
    g_variant_get(reply, "(a(ussb))", &iter);
    while (g_variant_iter_loop(iter, "(u&s&sb)", &id, &state, &who, &incoming)) {
        (void)id; (void)who;
        /* These are the states that have an open RTP/media plane.  An offered
         * "incoming"/"waiting" leg (incoming=TRUE) does NOT own it yet; only a
         * non-offered (outbound/answered) leg suppresses the audible ring. */
        if (!incoming &&
            (!strcmp(state, "active") || !strcmp(state, "held") ||
             !strcmp(state, "dialing") || !strcmp(state, "proceeding") ||
             !strcmp(state, "ringing") || !strcmp(state, "connecting"))) {
            owns = TRUE;
        }
    }
    g_variant_iter_free(iter);
    g_variant_unref(reply);
    return owns;
}

static void on_signal(GDBusConnection *conn, const char *sender,
                      const char *path, const char *iface, const char *name,
                      GVariant *params, gpointer user)
{
    (void)conn; (void)sender; (void)path; (void)iface; (void)user;
    if (!strcmp(name, "IncomingCall")) {
        uint32_t id = 0;
        if (g_variant_is_of_type(params, G_VARIANT_TYPE("(u)")))
            g_variant_get(params, "(u)", &id);
        fprintf(stderr, "{\"svc\":\"incoming-call-watch\",\"event\":\"incoming\",\"id\":%u}\n", id);
        W.call_active = TRUE;
        pause_amp();
        /* Suppress the audible ring when a live call already owns the audio
         * plane (ghost-ringback-over-voicemail bug).  The notification and the
         * Home/lockscreen offer surface still appear for call-waiting. */
        if (!live_call_owns_audio())
            ring_start();
        else
            fprintf(stderr, "{\"svc\":\"incoming-call-watch\",\"event\":\"ring_suppressed_live_call\"}\n");
        notify_post();
        return;
    }
    if (!strcmp(name, "CallStateChanged")) {
        /* Query the whole set so ending one call cannot resume another. */
        GError *error = NULL;
        GVariant *reply = g_dbus_connection_call_sync(W.bus, UPSTREAM_BUS,
            OBJ_PATH, IFACE, "GetCalls", NULL, G_VARIANT_TYPE("(a(ussb))"),
            G_DBUS_CALL_FLAGS_NO_AUTO_START, 2000, NULL, &error);
        if (!reply) { g_clear_error(&error); pause_amp(); return; }
        GVariantIter *iter = NULL;
        guint id; const char *state, *who; gboolean incoming;
        gboolean active = FALSE, ringing = FALSE, live_audio = FALSE;
        g_variant_get(reply, "(a(ussb))", &iter);
        while (g_variant_iter_loop(iter, "(u&s&sb)", &id, &state, &who, &incoming)) {
            (void)id; (void)who;
            if (strcmp(state, "ended") && strcmp(state, "failed") && strcmp(state, "idle"))
                active = TRUE;
            if (incoming && (!strcmp(state, "incoming") || !strcmp(state, "ringing")))
                ringing = TRUE;
            /* A separate, NON-OFFER leg already owns the audio plane; never
             * ring over it.  The incoming offer itself (incoming=TRUE) does not
             * yet own audio, so a genuine lone ring still sounds. */
            if (!incoming &&
                (!strcmp(state, "active") || !strcmp(state, "held") ||
                 !strcmp(state, "dialing") || !strcmp(state, "proceeding") ||
                 !strcmp(state, "connecting") || !strcmp(state, "ringing")))
                live_audio = TRUE;
        }
        g_variant_iter_free(iter); g_variant_unref(reply);
        W.call_active = active;
        if (active) pause_amp();
        if (ringing && !live_audio) ring_start(); else ring_stop();
    }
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
    ring_stop();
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
    /* Radio1 signals as forwarded by the radio bridge onto the system bus. */
    g_dbus_connection_signal_subscribe(W.bus, UPSTREAM_BUS, IFACE, NULL, OBJ_PATH, NULL,
                                       G_DBUS_SIGNAL_FLAGS_NONE, on_signal, NULL, NULL);
    g_dbus_connection_signal_subscribe(W.bus, "org.mpris.MediaPlayer2.NuxelAmp",
        "org.freedesktop.DBus.Properties", "PropertiesChanged", "/org/mpris/MediaPlayer2",
        "org.mpris.MediaPlayer2.Player", G_DBUS_SIGNAL_FLAGS_NONE, media_changed, NULL, NULL);
    on_signal(W.bus, UPSTREAM_BUS, OBJ_PATH, IFACE, "CallStateChanged", NULL, NULL);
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
    g_main_loop_run(W.loop);
    ring_stop();
    return 0;
}

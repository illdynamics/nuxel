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
#include "ear-gui.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <pwd.h>

#define UPSTREAM_BUS "nl.nuxel.Radio1"      /* radiod on the root session bus */
#define BUS_NAME     "nl.nuxel.Radio1Bridge" /* read/SMS vtable this owns */
#define CONTROL_NAME "nl.nuxel.Radio1Control" /* control verbs (calls/audio) */
#define OBJ_PATH     "/nl/nuxel/Radio1"
#define CONTROL_PATH "/nl/nuxel/Radio1Control"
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
    "    <method name='GetSignalInfo'><arg name='rsrp' type='i' direction='out'/>"
    "      <arg name='rsrq' type='i' direction='out'/><arg name='sinr' type='i' direction='out'/>"
    "      <arg name='valid' type='b' direction='out'/></method>"
    "    <method name='GetSimState'><arg name='state' type='s' direction='out'/></method>"
    "    <method name='GetIpInfo'><arg name='info' type='a{ss}' direction='out'/></method>"
    "    <method name='GetVoiceStatus'><arg name='status' type='a{ss}' direction='out'/></method>"
    "    <method name='GetCalls'><arg name='calls' type='a(ussb)' direction='out'/></method>"
    "    <method name='HangupCall'><arg name='ok' type='b' direction='out'/></method>"
    "    <method name='RejectCall'><arg name='id' type='u' direction='in'/>"
    "      <arg name='ok' type='b' direction='out'/></method>"
    "    <method name='GetDiagnostics'><arg name='diag' type='a{st}' direction='out'/></method>"
    "    <method name='GetPacketStats'><arg name='rx_bytes' type='t' direction='out'/>"
    "      <arg name='tx_bytes' type='t' direction='out'/><arg name='valid' type='b' direction='out'/></method>"
    "    <method name='GetPdpProfiles'><arg name='profiles' type='a(yysyy)' direction='out'/></method>"
    "    <method name='RefreshStatus'><arg name='ok' type='b' direction='out'/></method>"
    /* --- control verbs (root-owned relay; session-user apps may call only
     *     these through nl.nuxel.Radio1Control) --- */
    "    <method name='Dial'><arg name='number' type='s' direction='in'/>"
    "      <arg name='ok' type='b' direction='out'/></method>"
    "    <method name='DialWithId'><arg name='number' type='s' direction='in'/>"
    "      <arg name='id' type='u' direction='out'/></method>"
    "    <method name='AnswerCall'><arg name='ok' type='b' direction='out'/></method>"
    "    <method name='AnswerCallById'><arg name='id' type='u' direction='in'/>"
    "      <arg name='ok' type='b' direction='out'/></method>"
    "    <method name='HangupCallById'><arg name='id' type='u' direction='in'/>"
    "      <arg name='ok' type='b' direction='out'/></method>"
    "    <method name='SetMute'><arg name='muted' type='b' direction='in'/>"
    "      <arg name='ok' type='b' direction='out'/></method>"
    "    <method name='SetAudioRoute'><arg name='route' type='s' direction='in'/>"
    "      <arg name='ok' type='b' direction='out'/></method>"
    "    <method name='SetCallVolume'><arg name='level' type='u' direction='in'/>"
    "      <arg name='ok' type='b' direction='out'/></method>"
    "    <method name='HoldCall'><arg name='ok' type='b' direction='out'/></method>"
    "    <method name='ResumeCall'><arg name='ok' type='b' direction='out'/></method>"
    "    <method name='SendDtmf'><arg name='digits' type='s' direction='in'/>"
    "      <arg name='ok' type='b' direction='out'/></method>"
    "    <method name='StartCallRecording'><arg name='ok' type='b' direction='out'/></method>"
    "    <method name='StopCallRecording'><arg name='path' type='s' direction='out'/></method>"
    "    <method name='GetCallRecording'><arg name='recording' type='b' direction='out'/></method>"
    "    <method name='AcceptanceBegin'><arg name='round' type='u' direction='in'/>"
    "      <arg name='call_id' type='u' direction='in'/>"
    "      <arg name='route' type='s' direction='in'/>"
    "      <arg name='candidate' type='s' direction='in'/>"
    "      <arg name='ok' type='b' direction='out'/></method>"
    "    <method name='AcceptanceEnd'><arg name='ok' type='b' direction='out'/></method>"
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
    /* radiod emits CallStateChanged(us): call id then state name. */
    "    <signal name='CallStateChanged'><arg name='id' type='u'/><arg name='state' type='s'/></signal>"
    "    <signal name='IncomingCall'><arg name='id' type='u'/></signal>"
    "    <signal name='CpReset'/>"
    "  </interface>"
    "</node>";

/* Methods the SMS app and the dialer use.  Anything else (data sessions,
 * network selection, NV writes) stays on the root bus only. */
static const char *const ALLOWED_METHODS[] = {
    "SendSms", "ResolveSms", "ListSms", "GetSms", "GetSmsStatus",
    "GetImsStatus", "GetSignalInfo", "GetSimState", "GetIpInfo",
    "GetVoiceStatus", "GetCalls", "HangupCall", "HangupCallById", "GetDiagnostics", "GetPacketStats",
    "GetPdpProfiles", "RefreshStatus",
    NULL,
};

/* Control verbs: these change the CP call state and the call audio plane, so
 * radiod accepts them only from root.  The phone apps run as the session user
 * (they must write the message/contact store), so this ROOT-OWNED relay is
 * the only way they can place/answer/hang up a call or switch mute/earpiece/
 * speaker.  It is a forwarder like the rest of this process: no radio logic,
 * no cached state. */
static const char *const CONTROL_METHODS[] = {
    "Dial", "DialWithId", "AnswerCall", "AnswerCallById", "HangupCall", "HangupCallById", "RejectCall", "SetMute", "SetAudioRoute", "SetCallVolume",
    "HoldCall", "ResumeCall", "SendDtmf",
    "StartCallRecording", "StopCallRecording", "GetCallRecording",
    "AcceptanceBegin", "AcceptanceEnd",
    NULL,
};

static gboolean
control_method_allowed(const char *method)
{
    for (const char *const *m = CONTROL_METHODS; *m; m++)
        if (strcmp(*m, method) == 0)
            return TRUE;
    return FALSE;
}

static gboolean
read_method_allowed(const char *method)
{
    for (const char *const *m = ALLOWED_METHODS; *m; m++)
        if (strcmp(*m, method) == 0)
            return TRUE;
    /* Control verbs are on the same interface and must be reachable through
     * the NL.nuxel.Radio1 vtable too (the app may call the primary name's
     * interface; the handler allowlist is the single gate). */
    return control_method_allowed(method) && method[0] != 0;
}

typedef struct {
    /* radiod publishes the complete Radio1 vtable on the root compositor
     * session bus.  It also owns nl.nuxel.Radio1 on the system bus, but that
     * bus carries only mobile_vtable (GetSimState/data-session), never calls
     * or audio.  Prefer the full root-session instance and use the system-bus
     * owner only as a last-resort fallback when the root bus is unavailable. */
    GDBusConnection *upstream;   /* root session bus: full Radio1 vtable */
    GDBusConnection *system_upstream; /* system bus: mobile-only fallback */
    GDBusConnection *local;      /* system bus: the bridge is published here */
    GMainLoop *loop;
    gboolean failed;
    /* The root-bus connection is created synchronously at startup; if the
     * compositor session bus is replaced later (session restart) the cached
     * connection is dead and every forwarded call answers "The connection is
     * closed".  Detect that and reconnect before forwarding. */
    char *root_addr;
    char *system_radio_owner;    /* name owner of nl.nuxel.Radio1 on the system bus */
} Bridge;

static int connect_upstream(Bridge *b);

/* The connection that currently owns nl.nuxel.Radio1: the system bus if it
 * owns the name, else the root session bus.  A closed root connection is
 * re-established (the compositor session can be replaced at runtime). */
static GDBusConnection *upstream_connection(Bridge *b)
{
    if (!b->upstream || g_dbus_connection_is_closed(b->upstream)) {
        if (b->upstream) { g_object_unref(b->upstream); b->upstream = NULL; }
        (void)connect_upstream(b);
    }
    return b->upstream;
}

/* TRUE when the name nl.nuxel.Radio1 is owned on the system bus and that
 * connection is healthy.  The bridge subscribes to NameOwnerChanged so this is
 * cheap and never blocks the main loop. */
static gboolean
system_bus_owns_radio(Bridge *b)
{
    return b->system_upstream && b->system_upstream != b->upstream &&
           !g_dbus_connection_is_closed(b->system_upstream) &&
           b->system_radio_owner != NULL;
}

/* Methods that change state or disclose subscriber content.  The bridge
 * forwards them as root, so nuxel-radiod's own EUID check cannot see the real
 * caller.  The bridge therefore re-checks the caller identity itself. */
static gboolean
method_is_sensitive(const char *method)
{
    return !strcmp(method, "SendSms") || !strcmp(method, "ResolveSms") ||
           control_method_allowed(method);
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
    gboolean trusted = uid == 0 || uid == 1000;
    if (!trusted) {
        /* nuxel-bridge runs the capability-checked PWA/HTTP mediator and
         * relays call controls through Radio1Control.  It is a system user,
         * not the interactive session owner, so accept its kernel-verified
         * uid without broadening the system-bus policy to anyone else. */
        struct passwd *pw = getpwnam("nuxel-bridge");
        trusted = pw && (guint32)pw->pw_uid == uid;
    }
    if (trusted)
        return TRUE;
    g_dbus_method_invocation_return_dbus_error(invocation,
        "nl.nuxel.Radio1.Error.AccessDenied",
        "only the Nuxel session owner or trusted bridge may submit SMS or control calls");
    return FALSE;
}

/* One invocation owns one async upstream request. Never retry a submission
 * after a timeout; the peer may already have executed it. */
static void
forward_done(GObject *source, GAsyncResult *result, gpointer user)
{
    GDBusMethodInvocation *invocation = user;
    GError *error = NULL;
    GVariant *reply = g_dbus_connection_call_finish(G_DBUS_CONNECTION(source), result, &error);
    if (reply) {
        g_dbus_method_invocation_return_value(invocation, reply);
        g_variant_unref(reply);
    } else {
        g_warning("forward %s failed: %s",
                  g_dbus_method_invocation_get_method_name(invocation),
                  error ? error->message : "unknown");
        if (error) g_dbus_method_invocation_return_gerror(invocation, error);
        else g_dbus_method_invocation_return_dbus_error(invocation,
            "nl.nuxel.Radio1.Error.UpstreamDown", "No upstream reply");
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
    /* Routine forwarding is not logged: the phone apps poll GetVoiceStatus /
     * GetCalls, and this one line flooded the journal with hundreds of
     * identical records per minute.  NUXEL_RADIO_BRIDGE_DEBUG=1 restores it. */
    if (getenv("NUXEL_RADIO_BRIDGE_DEBUG"))
        fprintf(stderr, "{\"svc\":\"radio-bridge\",\"event\":\"call\",\"method\":\"%s\",\"sender\":\"%s\"}\n",
                method_name, sender ? sender : "-");
    fflush(stderr);
    /* Resolve the bus that actually owns Radio1 right now.  The root session
     * vtable is authoritative for every IMES/SMS/call method.  The system-bus
     * owner is the mobile-only fallback and is never used for call controls. */
    gboolean mobile = !strcmp(method_name, "GetSimState") ||
        !strcmp(method_name, "GetDataSessionState") ||
        !strcmp(method_name, "StartDataSession") ||
        !strcmp(method_name, "StopDataSession");
    GDBusConnection *forward_bus = upstream_connection(b);
    if (!forward_bus && mobile && system_bus_owns_radio(b))
        forward_bus = b->system_upstream;
    if (!forward_bus) {
        g_dbus_method_invocation_return_dbus_error(invocation,
            "nl.nuxel.Radio1.Error.UpstreamDown",
            "No bus currently owns nl.nuxel.Radio1");
        return;
    }
    gboolean property_read = !strcmp(interface_name, "org.freedesktop.DBus.Properties") &&
        (!strcmp(method_name, "Get") || !strcmp(method_name, "GetAll"));
    if (property_read) {
        GVariant *arg = g_variant_get_child_value(parameters, 0);
        gboolean valid = !strcmp(g_variant_get_string(arg, NULL), IFACE);
        g_variant_unref(arg);
        if (!valid) {
            g_dbus_method_invocation_return_dbus_error(invocation,
                "org.freedesktop.DBus.Error.InvalidArgs", "Unknown property interface");
            return;
        }
    }
    /* One handler serves both exported names; the caller's interface is the
     * same, so allow the union and refuse anything else. */
    if (!property_read && !read_method_allowed(method_name) && !control_method_allowed(method_name)) {
        g_dbus_method_invocation_return_dbus_error(invocation,
            "nl.nuxel.Radio1.Error.NotAllowed",
            "This method is not forwarded by the per-user radio bridge");
        return;
    }
    if (method_is_sensitive(method_name) &&
        !caller_privileged(connection, sender, invocation))
        return;
    if (g_getenv("NUXEL_EAR_TEST") &&
        (!strcmp(method_name, "Dial") || !strcmp(method_name, "DialWithId") ||
         !strcmp(method_name, "SendDtmf"))) {
        const gchar *value;
        g_variant_get(parameters, "(&s)", &value);
        gboolean dtmf = !strcmp(method_name, "SendDtmf");
        if ((!dtmf && (strcmp(method_name, "Dial") || strcmp(value, "1200"))) ||
            !ear_gui_origin(invocation, TRUE)) {
            g_dbus_method_invocation_return_dbus_error(invocation,
                "nl.nuxel.Radio1.Error.AccessDenied", "Acoustic test guard");
            return;
        }
    }
    /* A slow radio method must not hold incoming signal broadcasts or
     * unrelated GetCalls replies behind it. GDBus owns the connection for
     * this request; the callback only owns the invocation, not Bridge. */
    g_dbus_connection_call(forward_bus, UPSTREAM_BUS, OBJ_PATH,
        interface_name, method_name, parameters, NULL, G_DBUS_CALL_FLAGS_NO_AUTO_START,
        15000, NULL, forward_done, g_object_ref(invocation));
}

static const GDBusInterfaceVTable VTABLE = {
    handle_method_call, NULL, NULL, { 0 }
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
    /* destination=NULL is a broadcast, not a sender override. The bus
     * sets the sender to our connection's unique name. Directed signals to
     * our own well-known names never reach the Dialer's proxy subscribers. */
    GError *error = NULL;
    if (!g_dbus_connection_emit_signal(b->local, NULL, OBJ_PATH, IFACE,
                                       signal_name, parameters, &error)) {
        g_warning("radio signal %s: %s", signal_name, error->message);
        g_clear_error(&error);
    }
    if (!g_dbus_connection_emit_signal(b->local, NULL, CONTROL_PATH, IFACE,
                                       signal_name, parameters, &error)) {
        g_warning("radio control signal %s: %s", signal_name, error->message);
        g_clear_error(&error);
    }
}

static void
on_name_acquired(GDBusConnection *connection, const char *name, gpointer user)
{
    (void)connection; (void)user;
    g_message("radio bridge owns %s on the system bus", name);
}

/* Track the system-bus owner of nl.nuxel.Radio1 (if any) so forwarding can
 * follow the real owner.  The bridge itself owns nl.nuxel.Radio1Bridge, never
 * nl.nuxel.Radio1, so any owner here is radiod/a mobile-only vtable. */
static void
system_radio_owner_changed(GDBusConnection *connection, const char *sender,
                           const char *object_path, const char *interface_name,
                           const char *signal_name, GVariant *parameters,
                           gpointer user)
{
    Bridge *b = user;
    (void)connection; (void)sender; (void)object_path; (void)interface_name;
    (void)signal_name;
    const char *name = NULL, *old_owner = NULL, *new_owner = NULL;
    if (!parameters ||
        !g_variant_is_of_type(parameters, G_VARIANT_TYPE("(sss)")))
        return;
    g_variant_get(parameters, "(&s&s&s)", &name, &old_owner, &new_owner);
    if (strcmp(name, UPSTREAM_BUS) != 0) return;
    g_free(b->system_radio_owner);
    b->system_radio_owner = (new_owner && *new_owner) ? g_strdup(new_owner) : NULL;
    g_message("nl.nuxel.Radio1 system-bus owner: %s",
              b->system_radio_owner ? b->system_radio_owner : "(none)");
}

static void
local_closed(GDBusConnection *connection, gboolean vanished, GError *error, gpointer user)
{
    (void)connection; (void)vanished; (void)error;
    Bridge *b = user;
    /* Restart=on-failure recreates names, objects and subscriptions after
     * system-bus loss. Never remain alive with an unusable local connection. */
    b->failed = TRUE;
    g_main_loop_quit(b->loop);
}

static void
on_bus_ready(GObject *source, GAsyncResult *result, gpointer user)
{
    (void)source;
    Bridge *b = user;
    b->failed = TRUE;
    GError *error = NULL;
    b->local = g_dbus_connection_new_for_address_finish(result, &error);
    if (!b->local) {
        g_critical("system bus unavailable: %s", error->message);
        g_clear_error(&error);
        g_main_loop_quit(b->loop);
        return;
    }
    g_dbus_connection_set_exit_on_close(b->local, FALSE);
    g_signal_connect(b->local, "closed", G_CALLBACK(local_closed), b);

    GDBusNodeInfo *node = g_dbus_node_info_new_for_xml(IFACE_XML, &error);
    if (!node) {
        g_critical("interface XML invalid: %s", error->message);
        g_clear_error(&error);
        g_main_loop_quit(b->loop);
        return;
    }
    GDBusInterfaceInfo *iface = g_dbus_node_info_lookup_interface(node, IFACE);
    /* ONE interface (the read/SMS vtable) is exported at this path; the
     * control methods are accepted by the handler's method allowlist through
     * the same interface, so a second registration under the same interface
     * name would be rejected and control verbs lost. */
    if (!g_dbus_connection_register_object(b->local, OBJ_PATH, iface, &VTABLE,
                                           b, NULL, &error)) {
        g_critical("cannot register %s: %s", OBJ_PATH, error->message);
        g_clear_error(&error);
        g_dbus_node_info_unref(node);
        g_main_loop_quit(b->loop);
        return;
    }
    /* The session-user Dialer talks to nl.nuxel.Radio1Control and calls the
     * object at /nl/nuxel/Radio1Control.  This bridge owns that name but used
     * to export ONLY /nl/nuxel/Radio1, so every Dial/Hangup/Answer/SetMute/
     * SetAudioRoute from the app failed with "Object does not exist".  Register
     * the same union vtable at the control path too (one handler gates by the
     * method allowlist, so read verbs stay on the bridge name's own rules). */
    if (!g_dbus_connection_register_object(b->local, CONTROL_PATH, iface, &VTABLE,
                                           b, NULL, &error)) {
        g_critical("cannot register %s: %s", CONTROL_PATH, error->message);
        g_clear_error(&error);
        g_dbus_node_info_unref(node);
        g_main_loop_quit(b->loop);
        return;
    }
    g_dbus_node_info_unref(node);
    b->failed = FALSE;

    g_bus_own_name_on_connection(b->local, BUS_NAME,
        G_BUS_NAME_OWNER_FLAGS_NONE, on_name_acquired, NULL, NULL, NULL);
    g_bus_own_name_on_connection(b->local, CONTROL_NAME,
        G_BUS_NAME_OWNER_FLAGS_NONE, on_name_acquired, NULL, NULL, NULL);

    /* Follow the system-bus owner of nl.nuxel.Radio1 as a fallback source.
     * The bridge owns local's connection; this subscription is on the same
     * system bus where the name would appear. */
    b->system_upstream = b->local;
    g_dbus_connection_signal_subscribe(b->local, NULL,
        "org.freedesktop.DBus", "NameOwnerChanged", "/org/freedesktop/DBus",
        NULL, G_DBUS_SIGNAL_FLAGS_NONE, system_radio_owner_changed, b, NULL);
    {
        /* Seed the current owner so a radiod already on the system bus is
         * used immediately, without waiting for a NameOwnerChanged. */
        GError *err = NULL;
        GVariant *r = g_dbus_connection_call_sync(b->local, "org.freedesktop.DBus",
            "/org/freedesktop/DBus", "org.freedesktop.DBus", "GetNameOwner",
            g_variant_new("(s)", UPSTREAM_BUS), G_VARIANT_TYPE("(s)"),
            G_DBUS_CALL_FLAGS_NO_AUTO_START, 2000, NULL, &err);
        if (r) {
            const char *owner = NULL;
            g_variant_get(r, "(&s)", &owner);
            b->system_radio_owner = g_strdup(owner);
            g_variant_unref(r);
        } else {
            b->system_radio_owner = NULL;
            g_clear_error(&err);
        }
    }
}

static int
connect_upstream(Bridge *b)
{
    const char *root_addr = g_getenv("NUXEL_ROOT_BUS");
    if (!root_addr || !*root_addr) root_addr = "unix:path=/run/nuxel-wayland/bus";
    g_free(b->root_addr);
    b->root_addr = g_strdup(root_addr);
    GError *error = NULL;
    b->upstream = g_dbus_connection_new_for_address_sync(root_addr,
        G_DBUS_CONNECTION_FLAGS_AUTHENTICATION_CLIENT |
        G_DBUS_CONNECTION_FLAGS_MESSAGE_BUS_CONNECTION,
        NULL, NULL, &error);
    if (!b->upstream) {
        /* radiod/session may not be up yet; calls report UpstreamDown. */
        g_warning("root session bus %s not reachable: %s", root_addr, error->message);
        g_clear_error(&error);
        return -1;
    }
    g_dbus_connection_set_exit_on_close(b->upstream, FALSE);
    g_dbus_connection_signal_subscribe(b->upstream, UPSTREAM_BUS, IFACE, NULL, OBJ_PATH,
        NULL, G_DBUS_SIGNAL_FLAGS_NONE, upstream_signal, b, NULL);
    return 0;
}

/* Reconnect even when no UI is issuing methods (cold incoming calls). */
static gboolean
reconnect_tick(gpointer user)
{
    Bridge *b = user;
    if (!b->upstream || g_dbus_connection_is_closed(b->upstream))
        (void)upstream_connection(b);
    return G_SOURCE_CONTINUE;
}

static const char *
system_bus_address(void)
{
    const char *addr = g_getenv("NUXEL_SYSTEM_BUS");
    if (!addr || !*addr) addr = g_getenv("DBUS_SYSTEM_BUS_ADDRESS");
    if (!addr || !*addr) addr = "unix:path=/run/dbus/system_bus_socket";
    return addr;
}

int
main(void)
{
    Bridge bridge = { 0 };
    connect_upstream(&bridge);

    bridge.loop = g_main_loop_new(NULL, FALSE);
    const char *system_address = system_bus_address();
    g_dbus_connection_new_for_address(system_address,
        G_DBUS_CONNECTION_FLAGS_AUTHENTICATION_CLIENT |
        G_DBUS_CONNECTION_FLAGS_MESSAGE_BUS_CONNECTION,
        NULL, NULL, on_bus_ready, &bridge);
    guint reconnect_id = g_timeout_add_seconds(2, reconnect_tick, &bridge);
    g_main_loop_run(bridge.loop);
    g_source_remove(reconnect_id);
    g_main_loop_unref(bridge.loop);
    if (bridge.local) g_object_unref(bridge.local);
    if (bridge.upstream) g_object_unref(bridge.upstream);
    g_free(bridge.root_addr);
    g_free(bridge.system_radio_owner);
    return bridge.failed ? EXIT_FAILURE : EXIT_SUCCESS;
}

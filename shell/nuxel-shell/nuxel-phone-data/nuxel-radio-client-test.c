/* Offline acceptance test for the native Radio1 client (no device).
 *
 * Scenario (mirrors a session-user app that cannot reach the root compositor
 * bus): the SESSION bus has no Radio1 owner, while the SYSTEM bus carries
 * nl.nuxel.Radio1Bridge and nl.nuxel.Radio1Control.  The client must discover
 * the system-bus fallback, route call control through the control path, and
 * complete without a redundant per-request CheckPermission round-trip.
 *
 * Two buses are created with GTestDBus:
 *   - the "session" bus (GTestDBus together with DBUS_SESSION_BUS_ADDRESS);
 *   - the "system" bus (DBUS_SYSTEM_BUS_ADDRESS).
 */
#include "nuxel-radio-client.h"
#include <string.h>

static const char xml[] =
"<node><interface name='nl.nuxel.Radio1'>"
"<method name='Dial'><arg type='s' direction='in'/><arg type='b' direction='out'/></method>"
"<method name='SetCallVolume'><arg type='u' direction='in'/><arg type='b' direction='out'/></method>"
"<method name='GetVoiceStatus'><arg type='a{ss}' direction='out'/></method>"
"</interface></node>";

static const char bridge_xml[] =
"<node><interface name='org.nuxel.Bridge'>"
"<method name='CheckPermission'>"
"<arg type='s' direction='in'/><arg type='s' direction='in'/><arg type='s' direction='out'/>"
"</method></interface></node>";

static GMainLoop *loop;
static guint permission_checks, radio_calls, volume_calls, changes;
static const char *permission = "{\"granted\":true}";
static gboolean reply_ok = FALSE;
static gboolean got_error = FALSE;

static void bridge_method(GDBusConnection *c, const char *sender, const char *path,
                          const char *iface, const char *name, GVariant *args,
                          GDBusMethodInvocation *inv, gpointer user)
{
    (void)c; (void)sender; (void)path; (void)iface; (void)args; (void)user;
    if (!strcmp(name, "CheckPermission")) {
        permission_checks++;
        g_dbus_method_invocation_return_value(inv, g_variant_new("(s)", permission));
    } else {
        g_dbus_method_invocation_return_dbus_error(inv, "org.freedesktop.DBus.Error.UnknownMethod",
                                                   "unexpected method on bridge");
    }
}

static void radio_method(GDBusConnection *c, const char *sender, const char *path,
                         const char *iface, const char *name, GVariant *args,
                         GDBusMethodInvocation *inv, gpointer user)
{
    (void)c; (void)sender; (void)path; (void)iface; (void)args; (void)user;
    radio_calls++;
    if (!strcmp(name, "Dial")) {
        g_dbus_method_invocation_return_value(inv, g_variant_new("(b)", TRUE));
    } else if (!strcmp(name, "SetCallVolume")) {
        guint level = 0;
        g_variant_get(args, "(u)", &level);
        volume_calls++;
        g_dbus_method_invocation_return_value(inv, g_variant_new("(b)", level <= 100));
    } else {
        const char *k[] = { "registration", "registered", "volte", "available",
                            "calls", "idle", "audio_route", "earpiece" };
        GVariantBuilder b;
        g_variant_builder_init(&b, G_VARIANT_TYPE("a{ss}"));
        for (unsigned i = 0; i < G_N_ELEMENTS(k); i += 2)
            g_variant_builder_add(&b, "{ss}", k[i], k[i + 1]);
        g_dbus_method_invocation_return_value(inv, g_variant_new("(a{ss})", &b));
    }
}
static void changed(const char *signal, gpointer user)
{
    (void)signal; changes++;
    if (nuxel_radio_available(user)) g_main_loop_quit(loop);
}
static void done(GVariant *reply, const GError *error, gpointer user)
{
    (void)user;
    got_error = error != NULL;
    reply_ok = error == NULL && reply != NULL;
    g_main_loop_quit(loop);
}
static gboolean deadline(gpointer u)
{ (void)u; g_error("native client test timed out"); return G_SOURCE_REMOVE; }

static void request_name(GDBusConnection *bus, const char *name)
{
    GError *error = NULL;
    GVariant *r = g_dbus_connection_call_sync(bus, "org.freedesktop.DBus",
        "/org/freedesktop/DBus", "org.freedesktop.DBus", "RequestName",
        g_variant_new("(su)", name, 0), G_VARIANT_TYPE("(u)"),
        G_DBUS_CALL_FLAGS_NONE, 2000, NULL, &error);
    g_assert_no_error(error); g_assert_nonnull(r); g_variant_unref(r);
}

int main(int argc, char **argv)
{
    g_test_init(&argc, &argv, NULL);
    /* Session bus: no Bridge, no Radio1. */
    GTestDBus *session = g_test_dbus_new(G_TEST_DBUS_NONE);
    g_test_dbus_up(session);
    /* System bus: Bridge + Radio1 bridge. */
    GTestDBus *system = g_test_dbus_new(G_TEST_DBUS_NONE);
    g_test_dbus_up(system);
    g_setenv("DBUS_SYSTEM_BUS_ADDRESS", g_test_dbus_get_bus_address(system), TRUE);

    GError *error = NULL;
    GDBusConnection *sb = g_bus_get_sync(G_BUS_TYPE_SYSTEM, NULL, &error);
    g_assert_no_error(error);
    GDBusNodeInfo *bi = g_dbus_node_info_new_for_xml(bridge_xml, &error);
    g_assert_no_error(error);
    GDBusNodeInfo *ri = g_dbus_node_info_new_for_xml(xml, &error);
    g_assert_no_error(error);
    const GDBusInterfaceVTable bv = { .method_call = bridge_method };
    const GDBusInterfaceVTable rv = { .method_call = radio_method };
    g_assert_cmpuint(g_dbus_connection_register_object(sb, "/org/nuxel/Bridge",
        bi->interfaces[0], &bv, NULL, NULL, &error), >, 0);
    g_assert_no_error(error);
    g_assert_cmpuint(g_dbus_connection_register_object(sb, "/nl/nuxel/Radio1",
        ri->interfaces[0], &rv, NULL, NULL, &error), >, 0);
    g_assert_no_error(error);
    g_assert_cmpuint(g_dbus_connection_register_object(sb, "/nl/nuxel/Radio1Control",
        ri->interfaces[0], &rv, NULL, NULL, &error), >, 0);
    g_assert_no_error(error);
    request_name(sb, "org.nuxel.Bridge");
    request_name(sb, "nl.nuxel.Radio1Bridge");
    request_name(sb, "nl.nuxel.Radio1Control");

    loop = g_main_loop_new(NULL, FALSE);
    g_timeout_add_seconds(20, deadline, NULL);
    NuxelRadioClient client = { 0 };
    nuxel_radio_connect(&client, "org.nuxel.Dialer", changed, &client);
    g_main_loop_run(loop);
    g_assert_true(nuxel_radio_available(&client));

    /* A capability-gated method must be authorized by the SYSTEM-BUS bridge
     * and executed on the SYSTEM-BUS Radio1 bridge even though the session
     * bus has neither service. */
    nuxel_radio_call(&client, "Dial", g_variant_new("(s)", "1200"),
                     "call:initiate", done, &client);
    g_main_loop_run(loop);
    g_assert_false(got_error);
    g_assert_true(reply_ok);
    g_assert_cmpuint(permission_checks, ==, 0);
    g_assert_cmpuint(radio_calls, ==, 1);

    /* SetCallVolume must use the same authorized control relay and bounded
     * 0-100 contract as the other in-call verbs. */
    nuxel_radio_call(&client, "SetCallVolume", g_variant_new("(u)", 72),
                     "call:control", done, &client);
    g_main_loop_run(loop);
    g_assert_false(got_error);
    g_assert_true(reply_ok);
    g_assert_cmpuint(volume_calls, ==, 1);

    g_print("Native client: system-bus fallback and control relay used; "
            "Dial + SetCallVolume executed without redundant permission RPC; PASS\n");
    g_clear_object(&client.proxy);
    g_clear_object(&client.fallback);
    g_clear_object(&client.control);
    g_clear_object(&client.permissions);
    g_clear_object(&client.cancel);
    g_object_unref(sb); g_dbus_node_info_unref(bi); g_dbus_node_info_unref(ri);
    g_main_loop_unref(loop);
    g_test_dbus_down(system); g_object_unref(system);
    g_test_dbus_down(session); g_object_unref(session);
    return 0;
}

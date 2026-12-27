/* Exercise production watcher callbacks without touching the live radio/UI/audio.
 * D-Bus replies are supplied by the test; ring children are harmless sleeps. */
#include <gio/gio.h>
#include <signal.h>
#include <sys/wait.h>
static GVariant *next_reply;
static guint closes, closed_serial, notifications;
static GAsyncReadyCallback notify_callback;
static gpointer notify_data;
static GVariant *finish_reply(GDBusConnection *bus, GAsyncResult *r, GError **e)
{
    (void)bus; (void)r;
    if (!next_reply) { g_set_error_literal(e, G_IO_ERROR, G_IO_ERROR_TIMED_OUT, "test timeout"); return NULL; }
    GVariant *v = next_reply; next_reply = NULL; return v;
}
static void record_call(GDBusConnection *bus, const gchar *name, const gchar *path,
    const gchar *iface, const gchar *method, GVariant *args, const GVariantType *type,
    GDBusCallFlags flags, gint timeout, GCancellable *cancel, GAsyncReadyCallback cb, gpointer data)
{
    (void)bus; (void)name; (void)path; (void)iface; (void)type;
    (void)flags; (void)timeout; (void)cancel;
    if (!strcmp(method, "Notify")) { notifications++; notify_callback=cb; notify_data=data; }
    if (!strcmp(method, "CloseNotification")) { closes++; g_variant_get(args,"(u)",&closed_serial); }
    if (args) { g_variant_ref_sink(args); g_variant_unref(args); }
}
static gboolean harmless_spawn(const gchar *cwd, gchar **argv, gchar **env,
    GSpawnFlags flags, GSpawnChildSetupFunc setup, gpointer data, GPid *pid, GError **error)
{
    (void)argv; (void)env;
    gchar *safe[] = { "/bin/sleep", "60", NULL };
    return g_spawn_async(cwd, safe, NULL, flags, setup, data, pid, error);
}
#define g_dbus_connection_call_finish finish_reply
#define g_dbus_connection_call record_call
#define g_spawn_async harmless_spawn
#define main watcher_main
#include "../../services/nuxel-incoming-call/incoming-call-watch.c"
#undef main
#undef g_spawn_async
#undef g_dbus_connection_call
#undef g_dbus_connection_call_finish

static void snapshot(guint id, const char *state, gboolean incoming)
{
    GVariantBuilder b;
    g_variant_builder_init(&b,G_VARIANT_TYPE("a(ussb)"));
    if (id) g_variant_builder_add(&b,"(ussb)",id,state,"",incoming);
    next_reply=g_variant_ref_sink(g_variant_new("(a(ussb))",&b));
    snapshot_done(G_OBJECT(W.bus),NULL,GUINT_TO_POINTER(W.radio_generation));
}
static void complete_note(guint serial)
{
    next_reply=g_variant_ref_sink(g_variant_new("(u)",serial));
    notify_callback(G_OBJECT(W.bus),NULL,notify_data);
}
int main(void)
{
    GTestDBus *test_bus=g_test_dbus_new(G_TEST_DBUS_NONE);
    g_test_dbus_up(test_bus);
    W.bus=g_bus_get_sync(G_BUS_TYPE_SESSION,NULL,NULL);
    g_assert_nonnull(W.bus);
    /* A slow notification remains single-flight without blocking snapshots. */
    W.offer_id=42; W.presented_id=42;
    snapshot(42,"incoming",TRUE);
    g_assert_cmpuint(notifications,==,1);
    g_assert_true(W.ringing);
    GPid ring=W.ring_pid;
    snapshot(42,"incoming",TRUE);
    g_assert_cmpuint(notifications,==,1);
    g_assert_cmpint(W.ring_pid,==,ring);
    /* A cancelled offer must stop audio before Notify finishes; late
     * notification must be closed, never become a phantom current note. */
    snapshot(0,"",FALSE);
    g_assert_false(W.ringing);
    g_assert_cmpuint(W.offer_id,==,0);
    complete_note(91);
    g_assert_cmpuint(closes,==,1);
    g_assert_cmpuint(closed_serial,==,91);
    g_assert_cmpuint(W.note_serial,==,0);
    waitpid(ring,NULL,0);
    snapshot(43,"ringing",FALSE);
    g_assert_cmpuint(W.offer_id,==,0);
    g_assert_false(W.ringing);
    /* A second offer generation must not be overwritten by the old reply. */
    W.offer_id=44; W.presented_id=44;
    snapshot(44,"waiting",TRUE);
    ring=W.ring_pid;
    g_assert_cmpuint(W.offer_id,==,44);
    complete_note(92);
    g_assert_cmpuint(W.note_serial,==,92);
    snapshot(44,"active",TRUE);
    g_assert_false(W.ringing);
    g_assert_cmpuint(closed_serial,==,92);
    waitpid(ring,NULL,0);
    guint old=W.radio_generation;
    reset_radio_generation();
    GVariantBuilder b; g_variant_builder_init(&b,G_VARIANT_TYPE("a(ussb)"));
    g_variant_builder_add(&b,"(ussb)",45,"incoming","",TRUE);
    next_reply=g_variant_ref_sink(g_variant_new("(a(ussb))",&b));
    snapshot_done(G_OBJECT(W.bus),NULL,GUINT_TO_POINTER(old));
    g_assert_cmpuint(W.offer_id,==,0);
    /* Transport failure is not an authoritative empty call list. */
    W.call_active=TRUE;
    snapshot_done(G_OBJECT(W.bus),NULL,GUINT_TO_POINTER(W.radio_generation));
    g_assert_true(W.call_active);
    g_clear_object(&W.bus);
    g_test_dbus_down(test_bus); g_object_unref(test_bus);
    puts("PASS watcher: slow/late notification, cancellation, deduplication, direction, waiting, answer, stale generation, transport error");
    return 0;
}

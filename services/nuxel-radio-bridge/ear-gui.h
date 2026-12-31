/* SPDX-License-Identifier: GPL-2.0-only
 * Used only during owner-supervised acoustic tests. Refuse anonymous proxies
 * when the actual GUI cannot be identified. Keep hangup unrestricted. */
#ifndef NUXEL_EAR_GUI_H
#define NUXEL_EAR_GUI_H
#include <gio/gio.h>
#include <string.h>

static gboolean ear_gui_origin(GDBusMethodInvocation *inv, gboolean phone)
{
    GVariant *r = g_dbus_connection_call_sync(
        g_dbus_method_invocation_get_connection(inv), "org.freedesktop.DBus",
        "/org/freedesktop/DBus", "org.freedesktop.DBus",
        "GetConnectionUnixProcessID",
        g_variant_new("(s)", g_dbus_method_invocation_get_sender(inv)),
        G_VARIANT_TYPE("(u)"), G_DBUS_CALL_FLAGS_NONE, 1500, NULL, NULL);
    if (!r) return FALSE;
    guint32 pid;
    g_variant_get(r, "(u)", &pid);
    g_variant_unref(r);
    g_autofree gchar *path = g_strdup_printf("/proc/%u/exe", pid);
    g_autofree gchar *exe = g_file_read_link(path, NULL);
    if (!exe) return FALSE;
    if (phone) return !strcmp(exe, "/usr/bin/nuxel-dialer");
    if (!strcmp(exe, "/usr/bin/gnome-calls")) return TRUE;
    g_autofree gchar *info = g_strdup_printf("/proc/%u/root/.flatpak-info", pid);
    g_autoptr(GKeyFile) key = g_key_file_new();
    if (!g_key_file_load_from_file(key, info, G_KEY_FILE_NONE, NULL)) return FALSE;
    g_autofree gchar *app = g_key_file_get_string(key, "Application", "name", NULL);
    return !g_strcmp0(app, "org.gnome.Calls");
}
#endif

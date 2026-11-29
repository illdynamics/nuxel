/* Native Radio1 client. Application capability checks precede private calls;
 * Radio1 independently checks the actual bus sender's EUID. */
#pragma once
#include <gio/gio.h>

typedef void (*NuxelRadioReply)(GVariant *reply, const GError *error, gpointer user);
/* Called for radio property/signal changes and with each inbound SmsReceived
 * hint (the signal argument, or NULL when unknown). */
typedef void (*NuxelRadioChanged)(const char *signal, gpointer user);
typedef struct {
    GDBusProxy *proxy;            /* primary: the per-user session bus */
    GDBusProxy *fallback;         /* nl.nuxel.Radio1Bridge on the system bus */
    GDBusConnection *permissions; /* SYSTEM bus: authoritative org.nuxel.Bridge */
    GDBusConnection *perm_session;/* SESSION bus fallback (may be absent) */
    GCancellable *cancel;
    guint reconnect_source;       /* bounded proxy re-arm when a bus was busy */
    unsigned reconnect_attempts;
    const char *app_id;
    NuxelRadioChanged changed;
    gpointer user;
    char *last_system_owner;      /* last owner unique name seen for the bridge */
} NuxelRadioClient;
void nuxel_radio_connect(NuxelRadioClient *client, const char *app_id,
                         NuxelRadioChanged changed, gpointer user);
void nuxel_radio_call(NuxelRadioClient *client, const char *method,
                     GVariant *args, const char *capability,
                     NuxelRadioReply callback, gpointer user);
gboolean nuxel_radio_available(NuxelRadioClient *client);

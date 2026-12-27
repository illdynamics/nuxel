#include "nuxel-radio-client.h"
#include <stdio.h>
#include <stdarg.h>
#include <stdlib.h>
static void rdbg(const char *fmt, ...) { const char *p=getenv("NUXEL_RADIO_DBG"); if(!p) return; FILE *f=fopen(p,"a"); if(!f) return; va_list ap; va_start(ap,fmt); vfprintf(f,fmt,ap); va_end(ap); fputc(10,f); fclose(f); }

#include <stdio.h>
#include <stdlib.h>
#include <json-glib/json-glib.h>

typedef struct {
    NuxelRadioClient *client;
    char *method;
    GVariant *args;
    NuxelRadioReply callback;
    gpointer user;
    gboolean via_fallback;
} Request;

static void complete(Request *r, GVariant *reply, GError *error)
{
    /* Fire-and-forget verbs (SendDtmf, etc.) pass a NULL callback.  Calling
     * through a NULL function pointer made the Dialer SIGSEGV whenever a
     * DTMF reply (star or hash) arrived: complete() ran callback() = 0x0.  A NULL
     * callback simply means "the result is ignored". */
    if (r->callback)
        r->callback(reply, error, r->user);
    g_clear_pointer(&reply,g_variant_unref);
    g_clear_error(&error);
    g_clear_pointer(&r->args,g_variant_unref);
    g_free(r->method);g_free(r);
}
/* True when the call provably never reached a peer (no name owner, no
 * service, no connection).  Only then is it safe to re-issue the same request
 * on the fallback bus; a timeout is ambiguous and is never retried. */
static gboolean is_unreachable(const GError *error)
{
    if (!error) return FALSE;
    /* NO_REPLY, CLOSED and DISCONNECTED are ambiguous: the remote may
     * already have executed Dial/Answer/SMS. Do not retry those errors. */
    if (g_error_matches(error, G_DBUS_ERROR, G_DBUS_ERROR_SERVICE_UNKNOWN) ||
        g_error_matches(error, G_DBUS_ERROR, G_DBUS_ERROR_NAME_HAS_NO_OWNER) ||
        g_error_matches(error, G_DBUS_ERROR, G_DBUS_ERROR_UNKNOWN_METHOD))
        return TRUE;
    gchar *name = g_dbus_error_get_remote_error(error);
    gboolean safe = g_strcmp0(name, "org.freedesktop.DBus.Error.ServiceUnknown") == 0 ||
                    g_strcmp0(name, "org.freedesktop.DBus.Error.NameHasNoOwner") == 0 ||
                    g_strcmp0(name, "org.freedesktop.DBus.Error.UnknownMethod") == 0;
    g_free(name);
    return safe;
}
static void send_request(Request *r, GDBusProxy *proxy, gboolean via_fallback);
static gboolean proxy_owned(GDBusProxy *p);
static void result_ready(GObject *object,GAsyncResult *result,gpointer user)
{
    Request *r=user;
    GError *error=NULL;
    GVariant *reply=g_dbus_proxy_call_finish(G_DBUS_PROXY(object),result,&error);
    /* Bounded debug: every call used to log (and every failed session-bus
     * attempt logged again) — a steady journal stream from the Phone app. */
    if(g_getenv("NUXEL_RADIO_TRACE"))
        rdbg("done %s type=%s reply=%p err=%s", r->method, reply?g_variant_get_type_string(reply):"nil", (void*)reply, error?error->message:"-");
    /* The session-bus Radio1 may be unreachable for a uid-1000 app (it lives
     * on the root compositor bus).  Re-issue the SAME request on the
     * system-bus bridge only when the call provably never left: the session
     * name has no owner, or the error is an unreachable-bus error.  A timeout
     * after a submission is ambiguous and is never retried. */
    if(!reply && g_getenv("NUXEL_RADIO_TRACE") && error)
        g_message("radio call %s failed domain=%s code=%d msg=%s", r->method,
                  g_quark_to_string(error->domain), error->code, error->message);
    /* A session-bus proxy for a name with no owner fails WITHOUT sending:
     * that is an unreachable primary, not a radio failure.  (proxy_owned()
     * could also be true for a fallback owner, which masked this case.) */
    /* A cached owner disappearing AFTER a request is not proof that the
     * request never ran. Only an explicit unsent error permits retry. */
    if(!reply && !r->via_fallback && r->client->fallback &&
       is_unreachable(error)) {
        g_clear_error(&error);
        if(g_getenv("NUXEL_RADIO_TRACE"))
            g_message("radio call %s retrying via system-bus Radio1Bridge",r->method);
        send_request(r,r->client->fallback,TRUE);
        return;
    }
    complete(r,reply,error);
}
static void send_request(Request *r, GDBusProxy *proxy, gboolean via_fallback)
{
    r->via_fallback=via_fallback;
    rdbg("send %s fallback=%d proxy=%p control=%p args=%p", r->method, via_fallback, (void*)proxy, (void*)r->client->control, (void*)r->args);
    /* Opt-in trace (NUXEL_RADIO_TRACE=1): which bus actually answered.
     * Never logs message bodies. */
    if(g_getenv("NUXEL_RADIO_TRACE"))
        g_message("radio call %s via %s timeout=10s/4s",r->method,
                  via_fallback ? "system-bus Radio1Bridge" : "session-bus Radio1");
    /* Control verbs (Dial/Hangup/Answer/Mute/Route) are relayed by the
     * root-owned control bridge when the phone app runs as the session user;
     * read/SMS/store verbs stay on the Radio1 vtable. */
    if (via_fallback && r->client->control &&
        (!strcmp(r->method, "Dial") || !strcmp(r->method, "DialWithId") ||
         !strcmp(r->method, "AnswerCall") || !strcmp(r->method, "AnswerCallById") ||
         !strcmp(r->method, "HangupCall") || !strcmp(r->method, "HangupCallById") || !strcmp(r->method, "RejectCall") ||
         !strcmp(r->method, "SetMute") || !strcmp(r->method, "SetCallVolume") ||
         !strcmp(r->method, "SetAudioRoute") || !strcmp(r->method, "HoldCall") ||
         !strcmp(r->method, "ResumeCall") || !strcmp(r->method, "SendDtmf") ||
         !strcmp(r->method, "StartCallRecording") || !strcmp(r->method, "StopCallRecording") ||
         !strcmp(r->method, "GetCallRecording"))) {
        /* Submission verbs (Dial/Answer/Hangup/audio) keep the SAME generous
         * budget on the relay as on the radio: the relay forwards to radiod,
         * so a 3 s cap here expired while radiod was still committing the
         * call (dial + media bind), the app treated the call as failed and
         * its next Dial was stuck behind the router's own serialisation. */
        gboolean control_submit =
            !strcmp(r->method, "Dial") || !strcmp(r->method, "DialWithId") ||
            !strcmp(r->method, "AnswerCall") || !strcmp(r->method, "AnswerCallById") ||
            !strcmp(r->method, "HangupCall") || !strcmp(r->method, "HangupCallById") || !strcmp(r->method, "RejectCall") ||
            !strcmp(r->method, "HoldCall") || !strcmp(r->method, "ResumeCall") ||
            !strcmp(r->method, "SetMute") || !strcmp(r->method, "SetAudioRoute") ||
            !strcmp(r->method, "SetCallVolume") ||
            !strcmp(r->method, "SendDtmf") ||
            !strcmp(r->method, "StartCallRecording") || !strcmp(r->method, "StopCallRecording");
        g_dbus_proxy_call(r->client->control, r->method, r->args,
                          G_DBUS_CALL_FLAGS_NO_AUTO_START, control_submit ? 10000 : 4000,
                          r->client->cancel, result_ready, r);
        return;
    }
    /* Never retry a submission after an ambiguous timeout.  Read/status
     * calls are cheap (a{ss}/call list): 4 s is generous and keeps the phone
     * UI responsive; submission verbs (and every in-call control verb) keep
     * the longer budget so a busy radio never turns a live command into a
     * timeout / queued retry. */
    gboolean submit = !strcmp(r->method,"SendSms") || !strcmp(r->method,"Dial") ||
                      !strcmp(r->method,"DialWithId") ||
                      !strcmp(r->method,"HangupCall") || !strcmp(r->method,"HangupCallById") ||
                      !strcmp(r->method,"AnswerCall") || !strcmp(r->method,"AnswerCallById") ||
                      !strcmp(r->method,"RejectCall") || !strcmp(r->method,"ResolveSms") ||
                      !strcmp(r->method,"SetMute") || !strcmp(r->method,"SetAudioRoute") ||
                      !strcmp(r->method,"SetCallVolume") ||
                      !strcmp(r->method,"HoldCall") || !strcmp(r->method,"ResumeCall") ||
                      !strcmp(r->method,"SendDtmf");
    g_dbus_proxy_call(proxy,r->method,r->args,
                     G_DBUS_CALL_FLAGS_NO_AUTO_START, submit ? 10000 : 4000,
                     r->client->cancel, result_ready,r);
}
static void invoke(Request *r)
{
    if (getenv("NUXEL_RADIO_TRACE"))
        fprintf(stderr, "radio invoke %s proxy=%p fallback=%p control=%p perm=%p\n",
                r->method, (void*)r->client->proxy, (void*)r->client->fallback,
                (void*)r->client->control, (void*)r->client->permissions);
    /* Never require the convenience boolean (nuxel_radio_available): the
     * asynchronous proxies may still carry no cached owner while the
     * system-bus bridge is already answering.  Try the proxies in order; only
     * if none exists is the radio genuinely unavailable. */
    if(r->client->proxy && (proxy_owned(r->client->proxy) || !r->client->fallback))
        send_request(r,r->client->proxy,FALSE);
    else if(r->client->fallback)
        send_request(r,r->client->fallback,TRUE);
    else {
        complete(r,NULL,g_error_new_literal(G_IO_ERROR,G_IO_ERROR_NOT_CONNECTED,
                                            "Native radio unavailable"));
    }
}
void nuxel_radio_call(NuxelRadioClient *c,const char *method,GVariant *args,
                     const char *capability,NuxelRadioReply callback,gpointer user)
{
    (void)capability;
    /* The radio path is authorized by the BUS POLICY ITSELF: on the system bus,
     * nuxel-radio-bridge republishes Radio1 as nl.nuxel.Radio1Bridge /
     * nl.nuxel.Radio1Control and the D-Bus configuration grants only root,
     * nuxel and nuxel-bridge; the bridge re-checks the sender's kernel EUID for
     * sensitive verbs and radiod checks the CP session.  A second in-process
     * CheckPermission round-trip before EVERY read/dial serialized the phone
     * UI (status polls queued in front of a user's Dial -> the dialer looked
     * "not answering" and incoming calls never re-armed the ring).  Do not add
     * a client-side gate back here: it is redundant and it was the defect. */
    Request *r=g_new0(Request,1);r->client=c;r->method=g_strdup(method);
    r->args=args ? g_variant_ref_sink(args) : NULL;r->callback=callback;r->user=user;
    invoke(r);
}
static gboolean proxy_owned(GDBusProxy *p)
{
    char *owner = p ? g_dbus_proxy_get_name_owner(p) : NULL;
    gboolean ready = owner != NULL;
    g_free(owner);
    return ready;
}
gboolean nuxel_radio_available(NuxelRadioClient *c)
{
    return proxy_owned(c->proxy) || proxy_owned(c->fallback);
}
static void changed(GObject *object,GParamSpec *property,gpointer user)
{ (void)object;(void)property;NuxelRadioClient *c=user;c->changed(NULL,c->user); }
/* SmsReceived carries a hint string (the native id as text).  Relay it so the
 * app can fetch the row at once; other signals are generic "changed" events. */
static void signal_received(GDBusProxy *proxy,const char *sender,const char *signal,
                            GVariant *parameters,gpointer user)
{
    (void)proxy;(void)sender;
    NuxelRadioClient *c=user;
    if(!g_strcmp0(signal,"SmsReceived")) {
        /* radiod's signature is "(u)"; a bridge may relay it as text.  Only
         * the arrival matters here: the app fetches the row (and its text)
         * through GetSms, never from the signal. */
        const char *hint=NULL;
        if(parameters && g_variant_is_of_type(parameters,G_VARIANT_TYPE("(s)")))
            g_variant_get(parameters,"(&s)",&hint);
        c->changed(hint ? hint : "sms",c->user);
        return;
    }
    if(!g_strcmp0(signal,"SmsStateChanged")) {
        /* Incoming SMS transitions to "received"; re-read the store so a new
         * message appears even if SmsReceived was coalesced away. */
        c->changed("sms-state",c->user);
        return;
    }
    c->changed(NULL,c->user);
}
static void on_fallback_proxy(GObject *object,GAsyncResult *result,gpointer user)
{
    (void)object;NuxelRadioClient *c=user;GError *error=NULL;
    c->fallback=g_dbus_proxy_new_finish(result,&error);
    if(c->fallback && g_getenv("NUXEL_RADIO_TRACE"))
            g_message("radio fallback proxy owner=%s",
                  g_dbus_proxy_get_name_owner(c->fallback) ? "yes" : "none-yet");
    if(c->fallback) {
        g_signal_connect(c->fallback,"notify::g-name-owner",G_CALLBACK(changed),c);
        g_signal_connect(c->fallback,"g-signal",G_CALLBACK(signal_received),c);
        if(g_getenv("NUXEL_RADIO_TRACE"))
            g_message("radio fallback proxy ready (nl.nuxel.Radio1Bridge)");
    } else {
        g_warning("Radio1 system-bus bridge unavailable: %s",error ? error->message : "?");
    }
    g_clear_error(&error);
    c->changed(NULL,c->user);
}
static void on_control_proxy(GObject *object,GAsyncResult *result,gpointer user)
{
    (void)object;NuxelRadioClient *c=user;GError *error=NULL;
    c->control=g_dbus_proxy_new_for_bus_finish(result,&error);
    if(c->control && g_getenv("NUXEL_RADIO_TRACE"))
            g_message("radio control relay ready (nl.nuxel.Radio1Control)");
    g_clear_error(&error);
}
static void proxy_ready(GObject *object,GAsyncResult *result,gpointer user)
{
    (void)object;NuxelRadioClient *c=user;
    c->proxy=g_dbus_proxy_new_for_bus_finish(result,NULL);
    if(c->proxy) {
        g_signal_connect(c->proxy,"notify::g-name-owner",G_CALLBACK(changed),c);
        g_signal_connect(c->proxy,"g-signal",G_CALLBACK(signal_received),c);
    }
    /* Second source: the full vtable on the system bus.  A session-user app
     * cannot join the root compositor bus; nuxel-radio-bridge republishes
     * Radio1 there as nl.nuxel.Radio1Bridge (read/SMS) and
     * nl.nuxel.Radio1Control (calls/audio).  A plain system-bus proxy to
     * nl.nuxel.Radio1 WITHOUT the bridge's name bus would be answered by
     * nobody, so the explicit bridge name is the one to create. */
    g_dbus_proxy_new_for_bus(G_BUS_TYPE_SYSTEM,G_DBUS_PROXY_FLAGS_NONE,
        NULL,"nl.nuxel.Radio1Bridge","/nl/nuxel/Radio1","nl.nuxel.Radio1",
        c->cancel,on_fallback_proxy,c);
    if(g_getenv("NUXEL_RADIO_TRACE"))
        g_message("radio fallback proxy requested (nl.nuxel.Radio1Bridge)");
    /* Third source: the ROOT-OWNED control relay.  Dial/Hangup/Answer/Mute/
     * Route change the CP and the audio plane, which radiod only accepts from
     * root; a session-user app's calls were refused there (calls could not be
     * placed or hung up and mute/speaker never applied). */
    g_dbus_proxy_new_for_bus(G_BUS_TYPE_SYSTEM,G_DBUS_PROXY_FLAGS_NONE,
        NULL,"nl.nuxel.Radio1Control","/nl/nuxel/Radio1Control","nl.nuxel.Radio1",
        NULL,on_control_proxy,c);
}
static void permissions_ready(GObject *object,GAsyncResult *result,gpointer user)
{
    (void)object;NuxelRadioClient *c=user;c->permissions=g_bus_get_finish(result,NULL);
    /* g_bus_get_finish() returns NULL if the bus connection could not be
     * obtained; without a connection every permission check reported
     * "Permission service unavailable".  Also ask the session bus (the
     * mediator is served there on the root compositor session). */
    if(!c->permissions) c->permissions=g_bus_get_sync(G_BUS_TYPE_SYSTEM,NULL,NULL);
    if(!c->permissions) c->permissions=g_bus_get_sync(G_BUS_TYPE_SESSION,NULL,NULL);
    g_dbus_proxy_new_for_bus(G_BUS_TYPE_SESSION,G_DBUS_PROXY_FLAGS_DO_NOT_AUTO_START,NULL,
        "nl.nuxel.Radio1","/nl/nuxel/Radio1","nl.nuxel.Radio1",c->cancel,proxy_ready,c);
}
void nuxel_radio_connect(NuxelRadioClient *c,const char *app_id,
                         NuxelRadioChanged callback,gpointer user)
{
    c->app_id=app_id;c->changed=callback;c->user=user;c->cancel=g_cancellable_new();
    g_bus_get(G_BUS_TYPE_SYSTEM,c->cancel,permissions_ready,c);
}

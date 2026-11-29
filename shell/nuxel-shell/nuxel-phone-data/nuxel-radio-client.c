#include "nuxel-radio-client.h"
#include <json-glib/json-glib.h>

/* Native call timeout.  Radio1 answers a state-changing method only once the
 * modem/protocol has actually completed it (Dial -> FMT call setup, Hangup ->
 * release).  The old 10 s request timeout aborted a legitimate IMS INVITE
 * mid-setup, so the app never saw the call.  40 s is bounded on purpose. */
#define NUXEL_RADIO_CALL_TIMEOUT_MS 40000
/* Permission check is local D-Bus: it must answer fast or be treated as a
 * transient failure (never as "the phone service is gone"). */
#define NUXEL_PERMISSION_TIMEOUT_MS 3000
/* Bounded retry when the permission authority is transiently unreachable
 * (e.g. its bus socket is being recreated).  Nothing is submitted while
 * unverified: retries only re-check the permission. */
#define NUXEL_PERMISSION_RETRY_MAX 3
#define NUXEL_PERMISSION_RETRY_MS 250

typedef struct {
    NuxelRadioClient *client;
    char *method;
    GVariant *args;
    NuxelRadioReply callback;
    gpointer user;
    gboolean via_fallback;
    int perm_attempt;
    char *perm_bus;               /* address that answered/failed the check */
    char *capability;             /* capability re-checked on every retry */
} Request;

static gboolean proxy_owned(GDBusProxy *p)
{
    char *owner = p ? g_dbus_proxy_get_name_owner(p) : NULL;
    gboolean ready = owner != NULL;
    g_free(owner);
    return ready;
}

static void complete(Request *r, GVariant *reply, GError *error)
{
    r->callback(reply,error,r->user);
    g_clear_pointer(&reply,g_variant_unref);
    g_clear_error(&error);
    g_clear_pointer(&r->args,g_variant_unref);
    g_free(r->method);g_free(r->perm_bus);g_free(r->capability);g_free(r);
}
/* True when the call provably never reached a peer (no name owner, no
 * service, no connection).  Only then is it safe to re-issue the same request
 * on the fallback bus; a timeout is ambiguous and is never retried. */
static gboolean is_unreachable(const GError *error)
{
    if (!error) return FALSE;
    if (error->domain == G_IO_ERROR)
        return error->code == G_IO_ERROR_NOT_CONNECTED ||
               error->code == G_IO_ERROR_CLOSED ||
               error->code == G_IO_ERROR_NOT_FOUND;
    /* GDBusProxy wraps "well-known name has no owner" as
     * org.freedesktop.DBus.Error.Unnamed (G_IO_ERROR domain in some glib
     * versions, the D-Bus name in others); both mean "never sent". */
    if (g_dbus_error_is_remote_error(error) &&
        (g_dbus_error_get_remote_error(error) &&
         (!strcmp(g_dbus_error_get_remote_error(error),
                  "org.freedesktop.DBus.Error.Unnamed") ||
          !strcmp(g_dbus_error_get_remote_error(error),
                  "org.freedesktop.DBus.Error.ServiceUnknown") ||
          !strcmp(g_dbus_error_get_remote_error(error),
                  "org.freedesktop.DBus.Error.NameHasNoOwner"))))
        return TRUE;
    if (error->domain == G_DBUS_ERROR)
        return g_error_matches(error, G_DBUS_ERROR, G_DBUS_ERROR_NO_REPLY) ||
               g_error_matches(error, G_DBUS_ERROR, G_DBUS_ERROR_UNKNOWN_METHOD) ||
               g_error_matches(error, G_DBUS_ERROR, G_DBUS_ERROR_SERVICE_UNKNOWN) ||
               g_error_matches(error, G_DBUS_ERROR, G_DBUS_ERROR_NAME_HAS_NO_OWNER) ||
               g_error_matches(error, G_DBUS_ERROR, G_DBUS_ERROR_DISCONNECTED);
    return FALSE;
}
static void send_request(Request *r, GDBusProxy *proxy, gboolean via_fallback);
static gboolean proxy_owned(GDBusProxy *p);
static void result_ready(GObject *object,GAsyncResult *result,gpointer user)
{
    Request *r=user;
    GError *error=NULL;
    GVariant *reply=g_dbus_proxy_call_finish(G_DBUS_PROXY(object),result,&error);
    /* The session-bus Radio1 may be unreachable for a uid-1000 app (it lives
     * on the root compositor bus).  Re-issue the SAME request on the
     * system-bus bridge only when the call provably never left: the session
     * name has no owner, or the error is an unreachable-bus error.  A timeout
     * after a submission is ambiguous and is never retried. */
    if(g_getenv("NUXEL_RADIO_TRACE")) g_message("TRACE result %s reply=%s err=%s", r->method, reply?"yes":"no", error?error->message:"-");
    if(!reply && g_getenv("NUXEL_RADIO_TRACE") && error)
        g_message("radio call %s failed domain=%s code=%d msg=%s", r->method,
                  g_quark_to_string(error->domain), error->code, error->message);
    gboolean never_sent = !r->via_fallback && !proxy_owned(r->client->proxy);
    if(!reply && !r->via_fallback && r->client->fallback &&
       (never_sent || is_unreachable(error))) {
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
    /* Opt-in trace (NUXEL_RADIO_TRACE=1): which bus actually answered.
     * Never logs message bodies. */
    if(g_getenv("NUXEL_RADIO_TRACE"))
        g_message("radio call %s via %s",r->method,
                  via_fallback ? "system-bus Radio1Bridge" : "session-bus Radio1");
    /* Never retry a submission after an ambiguous timeout. */
    g_dbus_proxy_call(proxy,r->method,r->args,
                     G_DBUS_CALL_FLAGS_NO_AUTO_START,
                     NUXEL_RADIO_CALL_TIMEOUT_MS,r->client->cancel,
                     result_ready,r);
}
static void invoke(Request *r)
{
    if(nuxel_radio_available(r->client))
        send_request(r,r->client->proxy,FALSE);
    else if(r->client->fallback)
        send_request(r,r->client->fallback,TRUE);
    else {
        complete(r,NULL,g_error_new_literal(G_IO_ERROR,G_IO_ERROR_NOT_CONNECTED,
                                            "Native radio unavailable"));
    }
}
/* True when the error means "the permission authority itself could not be
 * reached" - a transient bus condition, NOT a denial.  A denial (or any real
 * reply that says granted=false) is authoritative and is never retried. */
static gboolean permission_transient(const GError *error)
{
    if (!error) return FALSE;
    if (error->domain == G_IO_ERROR)
        return error->code == G_IO_ERROR_NOT_CONNECTED ||
               error->code == G_IO_ERROR_CLOSED ||
               error->code == G_IO_ERROR_TIMED_OUT ||
               error->code == G_IO_ERROR_NOT_FOUND;
    if (error->domain == G_DBUS_ERROR)
        return g_error_matches(error, G_DBUS_ERROR, G_DBUS_ERROR_NO_REPLY) ||
               g_error_matches(error, G_DBUS_ERROR, G_DBUS_ERROR_SERVICE_UNKNOWN) ||
               g_error_matches(error, G_DBUS_ERROR, G_DBUS_ERROR_NAME_HAS_NO_OWNER) ||
               g_error_matches(error, G_DBUS_ERROR, G_DBUS_ERROR_DISCONNECTED) ||
               g_error_matches(error, G_DBUS_ERROR, G_DBUS_ERROR_TIMEOUT) ||
               g_error_matches(error, G_DBUS_ERROR, G_DBUS_ERROR_TIMED_OUT);
    return FALSE;
}
static void permission_check(Request *r);
static gboolean permission_retry(gpointer user)
{
    Request *r=user;
    if(r->client->cancel && g_cancellable_is_cancelled(r->client->cancel)) {
        complete(r,NULL,g_error_new_literal(G_IO_ERROR,G_IO_ERROR_CANCELLED,"cancelled"));
        return G_SOURCE_REMOVE;
    }
    permission_check(r);
    return G_SOURCE_REMOVE;
}
static void permission_ready(GObject *object,GAsyncResult *result,gpointer user)
{
    Request *r=user;GError *error=NULL;
    GVariant *reply=g_dbus_connection_call_finish(G_DBUS_CONNECTION(object),result,&error);
    gboolean granted=FALSE;
    if(reply) {
        const char *json=NULL;g_variant_get(reply,"(&s)",&json);
        JsonParser *parser=json_parser_new();
        if(json_parser_load_from_data(parser,json,-1,NULL)) {
            JsonNode *root=json_parser_get_root(parser);
            if(JSON_NODE_HOLDS_OBJECT(root)) {
                JsonNode *value=json_object_get_member(json_node_get_object(root),"granted");
                granted=value && JSON_NODE_HOLDS_VALUE(value) &&
                        json_node_get_value_type(value)==G_TYPE_BOOLEAN &&
                        json_node_get_boolean(value);
            }
        }
        g_object_unref(parser);g_variant_unref(reply);
    }
    if(!reply && permission_transient(error) &&
       r->perm_attempt < NUXEL_PERMISSION_RETRY_MAX) {
        /* The permission authority was unreachable for this attempt.  Try the
         * next configured bus, then re-check with bounded backoff.  No radio
         * method is ever invoked before a verified grant. */
        if(g_getenv("NUXEL_RADIO_TRACE"))
            g_message("permission check %s transient failure on %s: %s (attempt %d)",
                      r->method, r->perm_bus ? r->perm_bus : "?",
                      error->message, r->perm_attempt + 1);
        g_clear_error(&error);
        r->perm_attempt++;
        g_timeout_add(NUXEL_PERMISSION_RETRY_MS, permission_retry, r);
        return;
    }
    g_clear_error(&error);
    if(!granted) {
        complete(r,NULL,g_error_new_literal(G_IO_ERROR,G_IO_ERROR_PERMISSION_DENIED,
                     "Phone permission not granted; review application permissions"));return;
    }
    invoke(r);
}
static gboolean permission_on_bus(Request *r, GDBusConnection *conn, const char *address)
{
    if(g_getenv("NUXEL_RADIO_TRACE")) g_message("TRACE permission %s on %s", r->method, address);
    g_clear_pointer(&r->perm_bus, g_free);
    r->perm_bus = g_strdup(address);
    g_dbus_connection_call(conn,"org.nuxel.Bridge","/org/nuxel/Bridge",
        "org.nuxel.Bridge","CheckPermission",g_variant_new("(ss)",r->client->app_id,
        r->capability ? r->capability : ""),
        G_VARIANT_TYPE("(s)"),G_DBUS_CALL_FLAGS_NO_AUTO_START,
        NUXEL_PERMISSION_TIMEOUT_MS,r->client->cancel,permission_ready,r);
    return TRUE;
}
static void permission_check(Request *r)
{
    /* The bridge (root) publishes org.nuxel.Bridge on the SYSTEM bus until the
     * session publishes its own service; the system-bus bridge is the
     * authoritative, always-present permission authority on this device.  Ask
     * it first, then fall back to a session-bus service (if one is published)
     * with a SHORT timeout so a stale/unknown session service can never make
     * the Phone app look offline. */
    if(r->client->permissions) {
        permission_on_bus(r, r->client->permissions, "system-bus bridge");
        return;
    }
    if(r->client->perm_session) {
        permission_on_bus(r, r->client->perm_session, "session-bus bridge");
        return;
    }
    complete(r,NULL,g_error_new_literal(G_IO_ERROR,G_IO_ERROR_NOT_CONNECTED,
                                        "Permission service unavailable"));
}
void nuxel_radio_call(NuxelRadioClient *c,const char *method,GVariant *args,
                     const char *capability,NuxelRadioReply callback,gpointer user)
{
    Request *r=g_new0(Request,1);r->client=c;r->method=g_strdup(method);
    r->args=args ? g_variant_ref_sink(args) : NULL;r->callback=callback;r->user=user;
    /* The capability under test is the capability argument; keep it on the
     * request so each retry re-checks the SAME grant. */
    r->capability = capability ? g_strdup(capability) : NULL;
    if(capability) {
        if(!c->permissions && !c->perm_session) {
            complete(r,NULL,g_error_new_literal(G_IO_ERROR,G_IO_ERROR_PERMISSION_DENIED,
                                                "Permission service unavailable"));return;
        }
        permission_check(r);
    } else invoke(r);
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
static gboolean radio_reconnect_tick(gpointer user);
/* Bounded re-arm: a cold session start can find the system bus socket still
 * owned by a previous boot (or being recreated); the one-shot async proxy
 * construction then fails FOR THE LIFE OF THE APP, which is exactly the
 * Phone's permanent "Checking native VoLTE availability" / "Native call
 * service unavailable".  Rebuild the missing proxies with bounded backoff;
 * the app shows the last confirmed state in the meantime. */
#define NUXEL_RADIO_RECONNECT_MAX 40   /* ~2 min at 3 s, then stay idle */
static void schedule_reconnect(NuxelRadioClient *c)
{
    if (c->reconnect_source || c->reconnect_attempts >= NUXEL_RADIO_RECONNECT_MAX)
        return;
    c->reconnect_source = g_timeout_add_seconds(3, radio_reconnect_tick, c);
}
static void on_fallback_proxy(GObject *object,GAsyncResult *result,gpointer user);
static void proxy_ready(GObject *object,GAsyncResult *result,gpointer user);
static gboolean radio_reconnect_tick(gpointer user)
{
    NuxelRadioClient *c=user;
    c->reconnect_source=0;
    if(c->cancel && g_cancellable_is_cancelled(c->cancel)) return G_SOURCE_REMOVE;
    c->reconnect_attempts++;
    if(g_getenv("NUXEL_RADIO_TRACE"))
        g_message("radio reconnect attempt %u (session=%p system=%p)",
                  c->reconnect_attempts, (void *)c->proxy, (void *)c->fallback);
    if(!(c->proxy && proxy_owned(c->proxy)) || !(c->fallback && proxy_owned(c->fallback))) {
        if(!c->fallback)
            g_dbus_proxy_new_for_bus(G_BUS_TYPE_SYSTEM,G_DBUS_PROXY_FLAGS_DO_NOT_AUTO_START,
                NULL,"nl.nuxel.Radio1Bridge","/nl/nuxel/Radio1","nl.nuxel.Radio1",
                c->cancel,on_fallback_proxy,c);
        if(!c->proxy)
            g_dbus_proxy_new_for_bus(G_BUS_TYPE_SESSION,G_DBUS_PROXY_FLAGS_DO_NOT_AUTO_START,
                NULL,"nl.nuxel.Radio1","/nl/nuxel/Radio1","nl.nuxel.Radio1",
                c->cancel,proxy_ready,c);
    }
    if(c->proxy || c->fallback) c->changed(NULL,c->user);
    return G_SOURCE_REMOVE;
}
static void on_fallback_proxy(GObject *object,GAsyncResult *result,gpointer user)
{
    (void)object;NuxelRadioClient *c=user;GError *error=NULL;
    c->fallback=g_dbus_proxy_new_finish(result,&error);
    if(c->fallback) {
        c->reconnect_attempts=0;
        g_signal_connect(c->fallback,"notify::g-name-owner",G_CALLBACK(changed),c);
        g_signal_connect(c->fallback,"g-signal",G_CALLBACK(signal_received),c);
        if(g_getenv("NUXEL_RADIO_TRACE"))
            g_message("radio fallback proxy ready (nl.nuxel.Radio1Bridge)");
    } else {
        g_warning("Radio1 system-bus bridge unavailable: %s (rebuilding)",error ? error->message : "?");
        schedule_reconnect(c);
    }
    g_clear_error(&error);
    c->changed(NULL,c->user);
}
static gboolean radio_watchdog(gpointer user)
{
    NuxelRadioClient *c=user;
    if(c->cancel && g_cancellable_is_cancelled(c->cancel)) return G_SOURCE_REMOVE;
    /* Probe BOTH published names, not just the local proxy objects.  The
     * bridge and the radio daemon are separate services: after a deliberate
     * radiod restart (deploy, crash-loop recovery) the system-bus name gets a
     * NEW owner while the old proxy's cached name_owner still matches, so a
     * call answered UpstreamDown and the status text stayed on "Checking…".
     * Rebinding on every owner change is cheap (async, DO_NOT_AUTO_START)
     * and observable-only: it never submits a call or touches the modem. */
    gboolean session_ok = c->proxy && proxy_owned(c->proxy);
    gboolean system_ok  = c->fallback && proxy_owned(c->fallback);
    if(!session_ok || !system_ok) {
        if(!c->proxy) schedule_reconnect(c);
        else if(!c->fallback) schedule_reconnect(c);
        return G_SOURCE_CONTINUE;
    }
    const char *now_owner = g_dbus_proxy_get_name_owner(c->fallback);
    char *owner = now_owner ? g_strdup(now_owner) : NULL;
    if (owner && c->last_system_owner && strcmp(owner, c->last_system_owner) != 0) {
        /* The bridge kept the name but radiod behind it changed.  Re-arm. */
        schedule_reconnect(c);
    }
    g_free(c->last_system_owner);
    c->last_system_owner = owner;
    return G_SOURCE_CONTINUE;
}
static void proxy_ready(GObject *object,GAsyncResult *result,gpointer user)
{
    (void)object;NuxelRadioClient *c=user;GError *perr=NULL;
    c->proxy=g_dbus_proxy_new_for_bus_finish(result,&perr);
    if(c->proxy) {
        g_signal_connect(c->proxy,"notify::g-name-owner",G_CALLBACK(changed),c);
        g_signal_connect(c->proxy,"g-signal",G_CALLBACK(signal_received),c);
    } else {
        g_warning("session-bus Radio1 proxy unavailable: %s (rebuilding)",
                  perr ? perr->message : "?");
        schedule_reconnect(c);
    }
    g_clear_error(&perr);
    /* Second source: the Radio1 bridge on the system bus.  The app runs as
     * uid nuxel, which cannot join the root session bus; the bridge publishes
     * the full vtable as nl.nuxel.Radio1Bridge (radiod owns the short
     * nl.nuxel.Radio1 system-bus vtable). */
    g_dbus_proxy_new_for_bus(G_BUS_TYPE_SYSTEM,G_DBUS_PROXY_FLAGS_DO_NOT_AUTO_START,
        NULL,"nl.nuxel.Radio1Bridge","/nl/nuxel/Radio1","nl.nuxel.Radio1",
        c->cancel,on_fallback_proxy,c);
}
static void permissions_ready(GObject *object,GAsyncResult *result,gpointer user)
{
    (void)object;NuxelRadioClient *c=user;c->permissions=g_bus_get_finish(result,NULL);
    if(!c->permissions)
        g_warning("system bus unavailable; permission checks and bridge proxy will retry");
    g_dbus_proxy_new_for_bus(G_BUS_TYPE_SESSION,G_DBUS_PROXY_FLAGS_DO_NOT_AUTO_START,NULL,
        "nl.nuxel.Radio1","/nl/nuxel/Radio1","nl.nuxel.Radio1",c->cancel,proxy_ready,c);
}
static void session_permissions_ready(GObject *object,GAsyncResult *result,gpointer user)
{
    (void)object;NuxelRadioClient *c=user;
    c->perm_session=g_bus_get_finish(result,NULL);
}
void nuxel_radio_connect(NuxelRadioClient *c,const char *app_id,
                         NuxelRadioChanged callback,gpointer user)
{
    c->app_id=app_id;c->changed=callback;c->user=user;c->cancel=g_cancellable_new();
    /* Optional second permission source.  The system-bus bridge is the
     * authoritative one and is used first; this connection is only built so
     * the client can survive a deployment where the bridge moved to the
     * session bus.  A missing session bus is harmless. */
    g_bus_get(G_BUS_TYPE_SESSION,c->cancel,session_permissions_ready,c);
    g_bus_get(G_BUS_TYPE_SYSTEM,c->cancel,permissions_ready,c);
    /* Independent of GDBusProxy signal delivery: a cheap 5 s sanity check that
     * re-arms a proxy that was built while the bus was unavailable. */
    g_timeout_add_seconds(5, radio_watchdog, c);
}

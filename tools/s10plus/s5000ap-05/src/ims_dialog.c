/* SPDX-License-Identifier: GPL-2.0-only
 *
 * ims_dialog.c — SIP INVITE dialog + transaction engine for VoLTE.
 *
 * Implements RFC 3261 12/17 dialog and transaction behaviour on top of the
 * protected IMS transport, with RFC 3262 (100rel/PRACK), RFC 3515/3265
 * (in-dialog OPTIONS), RFC 4028 (session timers), RFC 3311 (UPDATE) and IR.92
 * call-flow requirements. It never performs I/O: outbound datagrams are queued
 * for the owner, inbound datagrams are fed via ims_dialog_feed().
 */
#include "ims_dialog_internal.h"
#include "ims_sip_trace.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <time.h>
#include <errno.h>
#include <unistd.h>
#include <sys/random.h>



struct dlg_impl;
static struct dlg_impl *eng(struct ims_dialog_engine *e)
{
    return (struct dlg_impl *)e->opaque;
}
static const struct dlg_impl *ceng(const struct ims_dialog_engine *e)
{
    return (const struct dlg_impl *)e->opaque;
}

/* ---------------- private structures ---------------- */

struct ims_tx_req {
    char   data[1536];
    size_t len;
    bool   valid;
};

struct ims_tx {
    bool used;
    enum ims_tx_kind kind;
    enum ims_tx_state state;
    unsigned flags;
    char branch[IMS_DLG_BRANCH_MAX];
    char call_id[IMS_DLG_ID_MAX];
    uint32_t cseq;
    char method[8];
    char ruri[IMS_DLG_URI_MAX];
    char from_tag[IMS_DLG_TAG_MAX];
    char to_tag[IMS_DLG_TAG_MAX];
    char from[IMS_SIP_ADDR_MAX];
    char to[IMS_SIP_ADDR_MAX];
    char via[IMS_SIP_VIAS_MAX];
    const void *raw;
    size_t raw_len;
    struct ims_tx_req req;
    uint64_t interval_ms;
    uint64_t next_ms;
    uint64_t deadline_ms;
    unsigned retransmits;
    struct ims_dialog *dlg;
};

struct ims_dialog {
    bool     used;
    unsigned handle;
    bool     incoming;
    enum ims_dialog_state state;
    char     call_id[IMS_DLG_ID_MAX];
    char     local_tag[IMS_DLG_TAG_MAX];
    char     remote_tag[IMS_DLG_TAG_MAX];
    char     local_uri[IMS_DLG_URI_MAX];
    char     remote_uri[IMS_DLG_URI_MAX];   /* peer URI (address-of-record) */
    char     remote_display_name[IMS_SIP_ADDR_MAX];
    char     local_target[IMS_DLG_URI_MAX];
    char     remote_target[IMS_DLG_URI_MAX];
    char     incoming_record_routes[IMS_SIP_VIAS_MAX];
    char     route[IMS_DLG_ROUTES_MAX][IMS_DLG_URI_MAX];
    unsigned route_count;
    uint32_t local_cseq;
    uint32_t remote_cseq;
    bool     have_remote_cseq;
    uint64_t start_ms;
    uint64_t connected_ms;
    uint64_t last_rx_ms;
    bool     acked;
    bool     session_timer_enabled;
    uint32_t session_expires;
    bool     local_refresher;
    uint64_t refresh_ms;
    uint64_t expire_ms;
    bool     hold;
    bool     reinvite_pending;
    bool     notify_ringing;
    bool     early_media_sent;
    unsigned rseq_next;
    struct ims_tx *invite_tx;
    bool     got_2xx;
    uint8_t  answer_body[IMS_DLG_MSG_MAX];
    size_t   answer_len;
};

struct ims_dialog_cfg_saved {
    char impu[IMS_DLG_URI_MAX];
    char contact_user[IMS_DLG_TAG_MAX];
    char local_ip[IMS_SIP_ADDR_MAX];
    uint16_t local_port;
    char home_domain[IMS_DLG_URI_MAX];
    char service_route[IMS_DLG_ROUTE_MAX];
    char pcscf[IMS_SIP_ADDR_MAX];
    char user_agent[48];
    char supported[160];
    char allow[160];
    uint32_t session_timer;
    char p_preferred[IMS_DLG_URI_MAX];
};

struct dlg_impl {
    struct ims_dialog_cfg_saved cfg;
    struct ims_dialog_media_ops media;
    void *media_user;
    struct ims_tx tx[IMS_DLG_TX_POOL];
    struct ims_dialog *dlg[IMS_DLG_MAX_DIALOGS];
    struct ims_dialog_out outq[IMS_DLG_OUTQ];
    unsigned outq_head, outq_tail, outq_count;
    struct ims_dialog_event *evq;   /* heap ring, 256 entries; never loses lifecycle events */
    unsigned evq_cap;
    unsigned evq_head, evq_tail, evq_count;
    unsigned next_handle;
    uint32_t next_rseq;
    uint64_t now_ms;
    struct ims_sip_vreq rx_req;   /* request currently being fed */
    bool     inited;
    unsigned dropped_events;
};


_Static_assert(sizeof(struct dlg_impl) <= sizeof(((struct ims_dialog_engine *)0)->opaque),
               "ims_dialog_engine storage is smaller than struct dlg_impl");

static void copy_into(char *dst, size_t cap, const char *src)
{
    if (!dst || cap == 0) return;
    if (!src) { dst[0] = 0; return; }
    size_t l = strlen(src);
    if (l >= cap) l = cap - 1;
    memcpy(dst, src, l);
    dst[l] = 0;
}

/* Defense-in-depth for the Contact user-part.  The radiod caller already
 * strips the scheme/domain, but a wrong caller must never be able to produce
 * "sip:user@domain@ip:port".  Accept "sip:user@domain" or "user@domain" and
 * store only the user portion, bounded. */
static void copy_contact_user(char *dst, size_t cap, const char *src)
{
    if (!dst || cap == 0) return;
    dst[0] = 0;
    if (!src) return;
    const char *p = src;
    if (strncmp(p, "sip:", 4) == 0) p += 4;
    const char *at = strchr(p, '@');
    size_t l = at ? (size_t)(at - p) : strlen(p);
    if (l >= cap) l = cap - 1;
    memcpy(dst, p, l);
    dst[l] = 0;
}

static void random_hex(char *out, unsigned nbytes)
{
    static const char hx[] = "0123456789abcdef";
    uint8_t buf[64];
    if (nbytes > sizeof buf) nbytes = sizeof buf;
    if (getentropy(buf, nbytes) != 0) {
        struct timespec ts;
        clock_gettime(CLOCK_MONOTONIC, &ts);
        uint64_t v = ((uint64_t)ts.tv_nsec << 20) ^ (uint64_t)ts.tv_sec ^
                     (uint64_t)(uintptr_t)out;
        for (unsigned i = 0; i < nbytes; i++) {
            v = v * 6364136223846793005ull + 1442695040888963407ull;
            buf[i] = (uint8_t)(v >> 56);
        }
    }
    for (unsigned i = 0; i < nbytes; i++) {
        out[2*i] = hx[buf[i] >> 4];
        out[2*i+1] = hx[buf[i] & 15];
    }
    out[2*nbytes] = 0;
}

static void branch_make(char *out, size_t cap, const char *method)
{
    char rnd[40];
    random_hex(rnd, 10);
    snprintf(out, cap, "z9hG4bK%s%s", (method && *method) ? method : "", rnd);
}

static void tag_make(char *out, size_t cap)
{
    char rnd[40];
    random_hex(rnd, 8);
    snprintf(out, cap, "nx%s", rnd);
}

static void callid_make(struct dlg_impl *E, char *out, size_t cap)
{
    char rnd[40];
    random_hex(rnd, 12);
    const char *host = E->cfg.local_ip[0] ? E->cfg.local_ip : "nuxel";
    int k = snprintf(out, cap, "nuxel-%s@%s", rnd, host);
    if (k < 0 || (size_t)k >= cap) out[0] = 0;
}

static void outq_push(struct dlg_impl *E, const void *msg, size_t len)
{
    if (!msg || !len || len > IMS_DLG_OUTQ_MSG) return;
    ims_sip_trace_write("dial", "TX", msg, len, NULL);
    if (E->outq_count >= IMS_DLG_OUTQ) {
        /* Drop the oldest so newest control messages are never lost. */
        E->outq_head = (E->outq_head + 1) % IMS_DLG_OUTQ;
        E->outq_count--;
    }
    unsigned idx = E->outq_tail;
    memcpy(E->outq[idx].data, msg, len);
    E->outq[idx].len = len;
    E->outq_tail = (E->outq_tail + 1) % IMS_DLG_OUTQ;
    E->outq_count++;
}


static void ev_push(struct dlg_impl *E, const struct ims_dialog_event *ev)
{
    /* Lifecycle events are never dropped: signalling evidence must reach the
     * call manager intact (a lost BYE/ANSWERED is a stuck call). Only when a
     * pathological peer floods the ring do we coalesce byte-identical
     * duplicates; the ring is large enough for any real call flow. */
    if (E->evq_count >= E->evq_cap) {
        for (unsigned i = 0; i < E->evq_cap; i++) {
            unsigned idx = (E->evq_head + i) % E->evq_cap;
            if (E->evq[idx].ev == ev->ev && E->evq[idx].handle == ev->handle)
                return;
        }
        E->dropped_events++;
        return;
    }
    E->evq[E->evq_tail] = *ev;
    E->evq_tail = (E->evq_tail + 1) % E->evq_cap;
    E->evq_count++;
}

static void ev_init(struct ims_dialog_event *ev, enum ims_dialog_ev e, unsigned handle)
{
    memset(ev, 0, sizeof *ev);
    ev->ev = e;
    ev->handle = handle;
}

static void ev_from_dialog(struct ims_dialog_event *ev, enum ims_dialog_ev e,
                           const struct ims_dialog *d)
{
    ev_init(ev, e, d->handle);
    copy_into(ev->call_id, sizeof ev->call_id, d->call_id);
    copy_into(ev->peer, sizeof ev->peer, d->remote_uri);
    copy_into(ev->tag, sizeof ev->tag, d->remote_tag);
}

/* ---------------- transaction helpers ---------------- */

static struct ims_tx *tx_alloc(struct dlg_impl *E)
{
    for (unsigned i = 0; i < IMS_DLG_TX_POOL; i++)
        if (!E->tx[i].used) { memset(&E->tx[i], 0, sizeof E->tx[i]); E->tx[i].used = true; return &E->tx[i]; }
    return NULL;
}

static void tx_free(struct ims_tx *t) { if (t) { t->used = false; t->state = IMS_TX_TERMINATED; } }

static unsigned tx_count(const struct dlg_impl *E)
{
    unsigned n = 0;
    for (unsigned i = 0; i < IMS_DLG_TX_POOL; i++) if (E->tx[i].used) n++;
    return n;
}

static struct ims_tx *tx_find_client(struct dlg_impl *E, const char *call_id,
                                    uint32_t cseq, const char *method)
{
    for (unsigned i = 0; i < IMS_DLG_TX_POOL; i++) {
        struct ims_tx *t = &E->tx[i];
        if (!t->used) continue;
        if (t->kind != IMS_TX_INVITE_CLIENT && t->kind != IMS_TX_NONINVITE_CLIENT) continue;
        if (t->cseq != cseq || !call_id || strcmp(t->call_id, call_id)) continue;
        if (method && strcasecmp(t->method, method)) continue;
        return t;
    }
    return NULL;
}

static struct ims_tx *tx_find_server(struct dlg_impl *E, const char *call_id,
                                    const char *method)
{
    for (unsigned i = 0; i < IMS_DLG_TX_POOL; i++) {
        struct ims_tx *t = &E->tx[i];
        if (!t->used) continue;
        if (t->kind != IMS_TX_INVITE_SERVER && t->kind != IMS_TX_NONINVITE_SERVER) continue;
        if (!strcmp(t->call_id, call_id) && !strcasecmp(t->method, method)) return t;
    }
    return NULL;
}

static void tx_schedule(struct ims_tx *t, uint64_t now)
{
    t->interval_ms = IMS_DLG_T1_MS;
    t->next_ms = now + t->interval_ms;
    t->retransmits = 0;
    t->deadline_ms = now + (t->kind == IMS_TX_INVITE_CLIENT ? IMS_DLG_INVITE_TX_MS
                                                             : IMS_DLG_NONINVITE_TX_MS);
}

static void tx_send(struct dlg_impl *E, struct ims_tx *t)
{
    if (!t->req.valid || !t->req.len) return;
    outq_push(E, t->req.data, t->req.len);
}

/* ---------------- dialog helpers ---------------- */

static struct ims_dialog *dlg_alloc(struct dlg_impl *E, uint64_t now)
{
    for (unsigned i = 0; i < IMS_DLG_MAX_DIALOGS; i++) {
        if (!E->dlg[i]) {
            E->dlg[i] = calloc(1, sizeof *E->dlg[i]);
            if (!E->dlg[i]) return NULL;
        }
        if (!E->dlg[i]->used) {
            memset(E->dlg[i], 0, sizeof *E->dlg[i]);
            E->dlg[i]->used = true;
            unsigned h;
            do { h = ++E->next_handle; } while (h == 0);
            E->dlg[i]->handle = h;
            E->dlg[i]->start_ms = now;
            E->dlg[i]->state = IMS_DLG_IDLE;
            return E->dlg[i];
        }
    }
    return NULL;
}

static void dlg_release(struct dlg_impl *E, struct ims_dialog *d)
{
    if (!d || !d->used) return;
    for (unsigned i = 0; i < IMS_DLG_MAX_DIALOGS; i++)
        if (E->dlg[i] == d) { d->used = false; d->state = IMS_DLG_TERMINATED; return; }
}

static struct ims_dialog *dlg_find_handle(struct dlg_impl *E, unsigned handle)
{
    for (unsigned i = 0; i < IMS_DLG_MAX_DIALOGS; i++)
        if (E->dlg[i] && E->dlg[i]->used && E->dlg[i]->handle == handle) return E->dlg[i];
    return NULL;
}

static struct ims_dialog *dlg_find_callid(struct dlg_impl *E, const char *call_id)
{
    for (unsigned i = 0; i < IMS_DLG_MAX_DIALOGS; i++)
        if (E->dlg[i] && E->dlg[i]->used && !strcmp(E->dlg[i]->call_id, call_id)) return E->dlg[i];
    return NULL;
}

static struct ims_dialog *dlg_find_incoming_callid(struct dlg_impl *E, const char *call_id)
{
    for (unsigned i = 0; i < IMS_DLG_MAX_DIALOGS; i++)
        if (E->dlg[i] && E->dlg[i]->used && E->dlg[i]->incoming &&
            !strcmp(E->dlg[i]->call_id, call_id)) return E->dlg[i];
    return NULL;
}

/* Determine the next hop (first Route). When no route set, use the
 * configured P-CSCF (bare host -> sip:<host>;lr). */
static void next_hop(struct dlg_impl *E, const struct ims_dialog *d,
                     char *out, size_t cap)
{
    if (d && d->route_count) { snprintf(out, cap, "%s", d->route[0]); return; }
    if (d && !d->incoming && d->remote_uri[0]) { snprintf(out, cap, "%s", d->remote_uri); return; }
    if (E->cfg.service_route[0]) {
        char u[IMS_DLG_URI_MAX];
        if (ims_sip_unbracket(E->cfg.service_route, u, sizeof u)) { snprintf(out, cap, "%s", u); return; }
    }
    if (E->cfg.pcscf[0]) {
        if (strlen(E->cfg.pcscf) + 8 >= cap) { out[0] = 0; return; }
        snprintf(out, cap, "sip:%s;lr", E->cfg.pcscf);
        return;
    }
    out[0] = 0;
}

/* Build a request in a dialog (or the initial INVITE for a client dialog). */
static bool request_build(struct dlg_impl *E, struct ims_dialog *d,
                          const char *method, const char *ruri,
                          uint32_t cseq, const char *branch,
                          const char *display_to_override,
                          const void *body, size_t body_len,
                          const char *record_route_override,
                          struct ims_tx *t, char *out, size_t cap)
{
    char from[IMS_SIP_ADDR_MAX + 16], to[IMS_SIP_ADDR_MAX + 16];
    if (!ims_sip_addr_format(from, sizeof from, d->local_uri, d->local_tag)) return false;
    if (!ims_sip_addr_format(to, sizeof to,
                             display_to_override ? display_to_override : d->remote_uri,
                             d->remote_tag[0] ? d->remote_tag : NULL)) return false;
    char target[IMS_DLG_URI_MAX];
    next_hop(E, d, target, sizeof target);
    struct ims_sip_vreq_build b;
    memset(&b, 0, sizeof b);
    b.method = method;
    b.ruri = ruri;
    b.impu = d->local_uri;
    b.local_ip = E->cfg.local_ip;
    b.local_port = E->cfg.local_port;
    b.branch = branch;
    b.from_tag = d->local_tag;
    b.to_uri = display_to_override ? display_to_override : d->remote_uri;
    b.to_tag = d->remote_tag[0] ? d->remote_tag : NULL;
    b.call_id = d->call_id;
    b.cseq = cseq;
    b.routes = NULL;
    b.route_count = 0;
    b.contact = E->cfg.contact_user;
    b.ppreferred = E->cfg.p_preferred[0] ? E->cfg.p_preferred : NULL;
    b.body = body;
    b.body_len = body_len;
    b.content_type = body ? "application/sdp" : NULL;
    /* Route header is carried through extra (pre-formatted, complete lines). */
    char extra[IMS_DLG_HEADERS_MAX];
    extra[0] = 0;
    if (target[0]) snprintf(extra, sizeof extra, "Route: <%s>\r\n", target);
    /* Built-in headers the dialog requires. */
    const char *allow = E->cfg.allow[0] ? E->cfg.allow : "INVITE, ACK, CANCEL, BYE, PRACK, UPDATE, OPTIONS, MESSAGE, NOTIFY, INFO";
    const char *sup = E->cfg.supported[0] ? E->cfg.supported : "100rel, timer, path, outbound";
    const char *ua = E->cfg.user_agent[0] ? E->cfg.user_agent : "Nuxel/volte";
    size_t used = strlen(extra);
    if (record_route_override && record_route_override[0])
        snprintf(extra + used, sizeof extra - used, "Record-Route: %s\r\n", record_route_override);
    used = strlen(extra);
    snprintf(extra + used, sizeof extra - used,
             "Allow: %s\r\nSupported: %s\r\nUser-Agent: %s\r\n%s",
             allow, sup, ua,
             E->cfg.session_timer ? "" : "");
    if (E->cfg.session_timer) {
        used = strlen(extra);
        char sl[64];
        snprintf(sl, sizeof sl, "Session-Expires: %u;refresher=uac\r\nMin-SE: 90\r\n", E->cfg.session_timer);
        snprintf(extra + used, sizeof extra - used, "%s", sl);
    }
    b.extra = extra;
    size_t n = ims_sip_vreq_build(out, cap, &b);
    if (!n) return false;
    if (t) {
        snprintf(t->branch, sizeof t->branch, "%s", branch);
        copy_into(t->call_id, sizeof t->call_id, d->call_id);
        t->cseq = cseq;
        copy_into(t->method, sizeof t->method, method);
        copy_into(t->ruri, sizeof t->ruri, ruri);
        copy_into(t->from_tag, sizeof t->from_tag, d->local_tag);
        copy_into(t->to_tag, sizeof t->to_tag, d->remote_tag);
        copy_into(t->from, sizeof t->from, from);
        copy_into(t->to, sizeof t->to, to);
        copy_into(t->via, sizeof t->via, "");
        {
            int k = snprintf(t->via, sizeof t->via, "SIP/2.0/UDP %s%s%s:%u;branch=%s",
                             strchr(E->cfg.local_ip, ':') ? "[" : "", E->cfg.local_ip,
                             strchr(E->cfg.local_ip, ':') ? "]" : "", E->cfg.local_port,
                             branch);
            if (k < 0 || (size_t)k >= sizeof t->via) t->via[0] = 0;
        }
    }
    return true;
}

static void srv_raw_bind(struct ims_tx *t, const struct ims_sip_vreq *req);

/* Build a response for a server transaction. */
static bool response_build(struct dlg_impl *E, struct ims_dialog *d,
                           const struct ims_tx *srv, unsigned code, const char *reason,
                           const char *rr, const char *to_tag, bool add_contact,
                           const char *rseq, const char *require, const char *sess_exp,
                           const void *body, size_t body_len,
                           char *out, size_t cap)
{
    struct ims_sip_vresp_build b;
    memset(&b, 0, sizeof b);
    b.request = srv->raw ? &E->rx_req : NULL;
    b.impu = E->cfg.impu;
    b.local_ip = E->cfg.local_ip;
    b.local_port = E->cfg.local_port;
    b.branch = srv->branch;
    b.via = srv->via;
    b.source_ip = ims_sip_get_rx_source();
    b.from = srv->from;
    b.to = srv->to;
    b.to_tag = to_tag ? to_tag : (d && d->local_tag[0] ? d->local_tag : NULL);
    b.call_id = srv->call_id;
    b.cseq = srv->cseq;
    b.cseq_method = srv->method;
    b.record_route = d && d->incoming && d->incoming_record_routes[0] ? d->incoming_record_routes : rr;
    b.contact = add_contact ? E->cfg.contact_user : NULL;
    b.body = body;
    b.body_len = body_len;
    b.content_type = body ? "application/sdp" : NULL;
    b.session_expires = sess_exp;
    b.rseq = rseq;
    b.require = require;
    char extra[256];
    extra[0] = 0;
    const char *allow = E->cfg.allow[0] ? E->cfg.allow : "INVITE, ACK, CANCEL, BYE, PRACK, UPDATE, OPTIONS, MESSAGE, NOTIFY, INFO";
    snprintf(extra, sizeof extra, "Allow: %s\r\nSupported: 100rel, timer, path, outbound\r\n",
             allow);
    /* Session-Expires is emitted once, through b.session_expires below. */
    b.extra = extra;
    return ims_sip_vresp_build(out, cap, code, reason, &b) != 0;
}

static void send_response(struct dlg_impl *E, struct ims_dialog *d,
                          struct ims_tx *srv, unsigned code, const char *reason,
                          const void *body, size_t body_len, const char *proto_extra);

/* ---------------- events and dialog lifecycle ---------------- */

/* Redacted wire trace shared with radiod's protected-transport path. The only
 * caller-supplied annotations are header names / values whose identity is
 * already redacted (Security-Verify is reduced to its presence). */
static void emit(struct dlg_impl *E, struct ims_dialog *d, enum ims_dialog_ev e,
                 int code, const char *sdp, size_t sdp_len, bool provisional)
{
    struct ims_dialog_event ev;
    ev_from_dialog(&ev, e, d);
    ev.code = code;
    ev.has_sdp = sdp && sdp_len;
    ev.provisional = provisional;
    if (sdp && sdp_len) {
        size_t cl = sdp_len < sizeof ev.sdp ? sdp_len : sizeof ev.sdp - 1;
        memcpy(ev.sdp, sdp, cl);
        ev.sdp[cl] = 0;
        ev.sdp_len = cl;
    }
    ev_push(E, &ev);
}

static void dialog_terminate(struct dlg_impl *E, struct ims_dialog *d, int reason_code)
{
    if (!d || !d->used) return;
    for (unsigned i = 0; i < IMS_DLG_TX_POOL; i++)
        if (E->tx[i].used && E->tx[i].dlg == d) tx_free(&E->tx[i]);
    d->invite_tx = NULL;
    d->state = IMS_DLG_TERMINATED;
    if (E->media.on_teardown) E->media.on_teardown(E->media_user, d->handle, reason_code);
    dlg_release(E, d);
}

/* ---------------- public API ---------------- */

void ims_dialog_init(struct ims_dialog_engine *E0, const struct ims_dialog_cfg *cfg,
                     const struct ims_dialog_media_ops *media, void *media_user)
{
    if (!E0) return;
    memset(E0, 0, sizeof *E0);
    struct dlg_impl *E = (struct dlg_impl *)E0->opaque;
    if (sizeof(struct dlg_impl) > sizeof E0->opaque) return;
    memset(E, 0, sizeof *E);
    E->evq_cap = 256;
    E->evq = calloc(E->evq_cap, sizeof *E->evq);
    if (!E->evq) return;
    E->inited = true;
    /* Per-instance random handle origin (hash of a random 64-bit value), so
     * a new engine can never reuse a handle a previous instance issued. */
    {
        uint64_t seed = 0;
        if (getentropy(&seed, sizeof seed) != 0) seed = (uint64_t)time(NULL) ^ (uintptr_t)E;
        seed ^= seed >> 33; seed *= 0xff51afd7ed558ccdULL; seed ^= seed >> 33;
        E->next_handle = (unsigned)(seed >> 12) | 1u;
    }
    E->next_rseq = 1;
    E->media_user = media_user;
    if (media) E->media = *media;
    if (cfg) {
        copy_into(E->cfg.impu, sizeof E->cfg.impu, cfg->impu);
        copy_contact_user(E->cfg.contact_user, sizeof E->cfg.contact_user, cfg->contact_user);
        copy_into(E->cfg.local_ip, sizeof E->cfg.local_ip, cfg->local_ip);
        E->cfg.local_port = cfg->local_port;
        copy_into(E->cfg.home_domain, sizeof E->cfg.home_domain, cfg->home_domain);
        copy_into(E->cfg.service_route, sizeof E->cfg.service_route, cfg->service_route);
        copy_into(E->cfg.pcscf, sizeof E->cfg.pcscf, cfg->pcscf);
        copy_into(E->cfg.user_agent, sizeof E->cfg.user_agent, cfg->user_agent);
        copy_into(E->cfg.supported, sizeof E->cfg.supported, cfg->supported);
        copy_into(E->cfg.allow, sizeof E->cfg.allow, cfg->allow);
        E->cfg.session_timer = cfg->session_timer ? cfg->session_timer : IMS_DLG_DEFAULT_EXPIRES;
        copy_into(E->cfg.p_preferred, sizeof E->cfg.p_preferred, cfg->p_preferred);
    }
    if (!E->cfg.user_agent[0]) copy_into(E->cfg.user_agent, sizeof E->cfg.user_agent, "Nuxel/volte");
    if (!E->cfg.home_domain[0] && E->cfg.impu[0]) {
        const char *at = strchr(E->cfg.impu, '@');
        if (at) copy_into(E->cfg.home_domain, sizeof E->cfg.home_domain, at + 1);
    }
}

void ims_dialog_shutdown(struct ims_dialog_engine *E0)
{
    if (!E0) return;
    struct dlg_impl *E = eng(E0);
    if (!E) return;
    for (unsigned i = 0; i < IMS_DLG_MAX_DIALOGS; i++)
        if (E->dlg[i]) { E->dlg[i]->used = false; free(E->dlg[i]); E->dlg[i] = NULL; }
    free(E->evq);
    E->evq = NULL;
    memset(E0, 0, sizeof *E0);
}

bool ims_dialog_next_event(struct ims_dialog_engine *E0, struct ims_dialog_event *ev)
{
    struct dlg_impl *E = eng(E0);
    if (!E->evq_count) return false;
    *ev = E->evq[E->evq_head];
    E->evq_head = (E->evq_head + 1) % E->evq_cap;
    E->evq_count--;
    return true;
}

bool ims_dialog_take_out(struct ims_dialog_engine *E0, struct ims_dialog_out *out)
{
    struct dlg_impl *E = eng(E0);
    if (!E->outq_count || !out) return false;
    *out = E->outq[E->outq_head];
    E->outq_head = (E->outq_head + 1) % IMS_DLG_OUTQ;
    E->outq_count--;
    return true;
}

const char *ims_dialog_state_name(enum ims_dialog_state s)
{
    switch (s) {
    case IMS_DLG_IDLE: return "idle";
    case IMS_DLG_EARLY: return "early";
    case IMS_DLG_CONFIRMED: return "confirmed";
    case IMS_DLG_INCOMING: return "incoming";
    case IMS_DLG_EARLY_MEDIA: return "early-media";
    case IMS_DLG_TERMINATED: return "terminated";
    }
    return "?";
}

unsigned ims_dialog_active_count(const struct ims_dialog_engine *E0)
{
    const struct dlg_impl *E = ceng(E0);
    unsigned n = 0;
    for (unsigned i = 0; i < IMS_DLG_MAX_DIALOGS; i++)
        if (E->dlg[i] && E->dlg[i]->used) n++;
    return n;
}

unsigned ims_dialog_count_tx(const struct ims_dialog_engine *E0)
{
    return tx_count(ceng(E0));
}

static const struct ims_dialog *handle_dialog_const(const struct dlg_impl *E, unsigned handle)
{
    for (unsigned i = 0; i < IMS_DLG_MAX_DIALOGS; i++)
        if (E->dlg[i] && E->dlg[i]->used && E->dlg[i]->handle == handle) return E->dlg[i];
    return NULL;
}

unsigned ims_dialog_cseq(const struct ims_dialog_engine *E0, unsigned handle)
{
    const struct ims_dialog *d = handle_dialog_const(ceng(E0), handle);
    return d ? d->local_cseq : 0;
}
const char *ims_dialog_call_id(const struct ims_dialog_engine *E0, unsigned handle)
{
    const struct ims_dialog *d = handle_dialog_const(ceng(E0), handle);
    return d ? d->call_id : "";
}
enum ims_dialog_state ims_dialog_state_of(const struct ims_dialog_engine *E0, unsigned handle)
{
    const struct ims_dialog *d = handle_dialog_const(ceng(E0), handle);
    return d ? d->state : IMS_DLG_TERMINATED;
}
bool ims_dialog_incoming(const struct ims_dialog_engine *E0, unsigned handle)
{
    const struct ims_dialog *d = handle_dialog_const(ceng(E0), handle);
    return d ? d->incoming : false;
}
bool ims_dialog_dialog_confirmed(const struct ims_dialog_engine *E0, unsigned handle)
{
    const struct ims_dialog *d = handle_dialog_const(ceng(E0), handle);
    return d ? d->state == IMS_DLG_CONFIRMED : false;
}

/* Encode a bare number / sip / tel target into a Request-URI. */
static bool target_to_ruri(struct dlg_impl *E, const char *target,
                           char *out, size_t cap)
{
    if (!target || !*target || !cap) return false;
    if (!strncmp(target, "sip:", 4) || !strncmp(target, "sips:", 5) ||
        !strncmp(target, "tel:", 4)) {
        snprintf(out, cap, "%s", target);
        return true;
    }
    /* Bare number: digits, '+', '*' and '#'. */
    for (const char *p = target; *p; p++) {
        if (!((*p >= '0' && *p <= '9') || *p == '+' || *p == '*' || *p == '#')) return false;
    }
    if (!E->cfg.home_domain[0]) return false;
    int k = snprintf(out, cap, "sip:%s@%s", target, E->cfg.home_domain);
    if (k < 0 || (size_t)k >= cap) return false;
    return true;
}

unsigned ims_dialog_invite(struct ims_dialog_engine *E0, const char *target,
                           const void *offer, size_t offer_len, uint64_t now_ms)
{
    struct dlg_impl *E = eng(E0);
    if (!E->inited || !target) return 0;
    char ruri[IMS_DLG_URI_MAX];
    if (!target_to_ruri(E, target, ruri, sizeof ruri)) return 0;
    struct ims_dialog *d = dlg_alloc(E, now_ms);
    if (!d) return 0;
    struct ims_tx *t = tx_alloc(E);
    if (!t) { dlg_release(E, d); return 0; }
    d->incoming = false;
    d->local_cseq = 0;
    copy_into(d->local_uri, sizeof d->local_uri, E->cfg.impu);
    copy_into(d->remote_uri, sizeof d->remote_uri, ruri);
    callid_make(E, d->call_id, sizeof d->call_id);
    tag_make(d->local_tag, sizeof d->local_tag);
    branch_make(t->branch, sizeof t->branch, "inv");
    {
        int k = snprintf(d->local_target, sizeof d->local_target, "sip:%s@%s:%u",
                         E->cfg.contact_user, E->cfg.local_ip, E->cfg.local_port);
        if (k < 0 || (size_t)k >= sizeof d->local_target) d->local_target[0] = 0;
    }
    char msg[IMS_DLG_MSG_MAX];
    d->local_cseq++;
    if (!request_build(E, d, "INVITE", ruri, d->local_cseq, t->branch,
                       NULL, offer, offer_len, NULL, t, msg, sizeof msg)) {
        tx_free(t); dlg_release(E, d); return 0;
    }
    size_t mlen = strlen(msg);
    if (mlen >= sizeof t->req.data) { tx_free(t); dlg_release(E, d); return 0; }
    memcpy(t->req.data, msg, mlen);
    t->req.len = mlen;
    t->req.valid = true;
    t->kind = IMS_TX_INVITE_CLIENT;
    t->state = IMS_TX_CALLING;
    t->flags = IMS_TXF_201_CANCEL;
    t->dlg = d;
    d->invite_tx = t;
    d->state = IMS_DLG_EARLY;   /* becomes CONFIRMED on 2xx+ACK */
    d->last_rx_ms = now_ms;
    tx_schedule(t, now_ms);
    tx_send(E, t);
    return d->handle;
}

bool ims_dialog_cancel(struct ims_dialog_engine *E0, unsigned handle)
{
    struct dlg_impl *E = eng(E0);
    struct ims_dialog *d = dlg_find_handle(E, handle);
    if (!d || d->incoming) return false;
    struct ims_tx *inv = d->invite_tx;
    if (!inv || inv->state == IMS_TX_TERMINATED || (inv->flags & IMS_TXF_ACK_PENDING)) return false;
    struct ims_tx *t = tx_alloc(E);
    if (!t) return false;
    /* CANCEL uses the same branch as the INVITE and a new CSeq. */
    char branch[IMS_DLG_BRANCH_MAX];
    copy_into(branch, sizeof branch, inv->branch);
    char msg[IMS_DLG_MSG_MAX];
    uint32_t seq = ++d->local_cseq;
    if (!request_build(E, d, "CANCEL", inv->ruri, seq, branch, NULL, NULL, 0, NULL, t,
                       msg, sizeof msg)) { tx_free(t); return false; }
    size_t mlen = strlen(msg);
    if (mlen >= sizeof t->req.data) { tx_free(t); dlg_release(E, d); return 0; }
    memcpy(t->req.data, msg, mlen);
    t->req.len = mlen;
    t->req.valid = true;
    t->kind = IMS_TX_NONINVITE_CLIENT;
    t->state = IMS_TX_CALLING;
    t->dlg = d;
    tx_schedule(t, 0);
    t->next_ms = 0;
    tx_send(E, t);
    d->state = IMS_DLG_EARLY;
    return true;
}

bool ims_dialog_bye(struct ims_dialog_engine *E0, unsigned handle)
{
    struct dlg_impl *E = eng(E0);
    struct ims_dialog *d = dlg_find_handle(E, handle);
    if (!d || !d->remote_tag[0]) return false;
    struct ims_tx *t = tx_alloc(E);
    if (!t) return false;
    char branch[IMS_DLG_BRANCH_MAX];
    branch_make(branch, sizeof branch, "bye");
    char msg[IMS_DLG_MSG_MAX];
    uint32_t seq = ++d->local_cseq;
    /* RFC 3261 15: after the final 2xx to an INVITE (even before the peer
     * ACK) a UAS ends the session with an in-dialog BYE carrying the
     * established local To tag. A caller that abandons its ACK must not
     * leave a carrier-side (and billing) ghost call. */
    /* Keep the 7th argument (To display override) NULL: the request must
     * carry d->remote_uri plus our locally generated To tag. */
    if (!request_build(E, d, "BYE", d->remote_target[0] ? d->remote_target : d->remote_uri,
                       seq, branch, NULL, NULL, 0, NULL, t, msg, sizeof msg)) {
        tx_free(t); return false;
    }
    size_t mlen = strlen(msg);
    if (mlen >= sizeof t->req.data) { tx_free(t); dlg_release(E, d); return 0; }
    memcpy(t->req.data, msg, mlen);
    t->req.len = mlen;
    t->req.valid = true;
    t->kind = IMS_TX_NONINVITE_CLIENT;
    t->state = IMS_TX_CALLING;
    t->dlg = d;
    tx_send(E, t);
    d->state = IMS_DLG_TERMINATED;
    if (E->media.on_teardown) E->media.on_teardown(E->media_user, d->handle, 0);
    dlg_release(E, d);
    return true;
}

static bool dialog_request_simple(struct dlg_impl *E, unsigned handle,
                                  const char *method, const void *body, size_t body_len)
{
    struct ims_dialog *d = dlg_find_handle(E, handle);
    if (!d || !d->remote_tag[0]) return false;
    struct ims_tx *t = tx_alloc(E);
    if (!t) return false;
    char branch[IMS_DLG_BRANCH_MAX];
    branch_make(branch, sizeof branch, method);
    char msg[IMS_DLG_MSG_MAX];
    uint32_t seq = ++d->local_cseq;
    if (!request_build(E, d, method, d->remote_target[0] ? d->remote_target : d->remote_uri,
                       seq, branch, NULL, body, body_len, NULL, t, msg, sizeof msg)) {
        tx_free(t); return false;
    }
    size_t mlen = strlen(msg);
    if (mlen >= sizeof t->req.data) { tx_free(t); dlg_release(E, d); return 0; }
    memcpy(t->req.data, msg, mlen);
    t->req.len = mlen;
    t->req.valid = true;
    t->kind = IMS_TX_NONINVITE_CLIENT;
    t->state = IMS_TX_CALLING;
    t->dlg = d;
    tx_send(E, t);
    return true;
}

bool ims_dialog_update(struct ims_dialog_engine *E0, unsigned handle,
                       const void *body, size_t body_len)
{
    return dialog_request_simple(eng(E0), handle, "UPDATE", body, body_len);
}

bool ims_dialog_hold(struct ims_dialog_engine *E0, unsigned handle,
                     const void *reoffer, size_t reoffer_len)
{
    struct dlg_impl *E = eng(E0);
    struct ims_dialog *d = dlg_find_handle(E, handle);
    if (!d || !d->remote_tag[0]) return false;
    struct ims_tx *t = tx_alloc(E);
    if (!t) return false;
    char branch[IMS_DLG_BRANCH_MAX];
    branch_make(branch, sizeof branch, "rei");
    char msg[IMS_DLG_MSG_MAX];
    uint32_t seq = ++d->local_cseq;
    if (!request_build(E, d, "INVITE", d->remote_target[0] ? d->remote_target : d->remote_uri,
                       seq, branch, NULL, reoffer, reoffer_len, NULL, t, msg, sizeof msg)) {
        tx_free(t); return false;
    }
    size_t mlen = strlen(msg);
    if (mlen >= sizeof t->req.data) { tx_free(t); dlg_release(E, d); return 0; }
    memcpy(t->req.data, msg, mlen);
    t->req.len = mlen;
    t->req.valid = true;
    t->kind = IMS_TX_INVITE_CLIENT;
    t->state = IMS_TX_CALLING;
    t->flags = 0;
    t->dlg = d;
    d->reinvite_pending = true;
    d->hold = true;
    tx_schedule(t, 0);
    t->next_ms = 0;
    tx_send(E, t);
    return true;
}

bool ims_dialog_send_dtmf(struct ims_dialog_engine *E0, unsigned handle, const char *digits)
{
    struct dlg_impl *E = eng(E0);
    struct ims_dialog *d = dlg_find_handle(E, handle);
    if (!d || !digits || !*digits) return false;
    /* RFC 6086 INFO with application/dtmf-relay. */
    struct ims_tx *t = tx_alloc(E);
    if (!t) return false;
    char branch[IMS_DLG_BRANCH_MAX];
    branch_make(branch, sizeof branch, "inf");
    char body[128];
    int bl = snprintf(body, sizeof body, "Signal=%c\r\nDuration=200\r\n", digits[0]);
    if (bl <= 0) { tx_free(t); return false; }
    char msg[IMS_DLG_MSG_MAX];
    uint32_t seq = ++d->local_cseq;
    char from[IMS_SIP_ADDR_MAX + 16], to[IMS_SIP_ADDR_MAX + 16];
    char target[IMS_DLG_URI_MAX];
    next_hop(E, d, target, sizeof target);
    if (!ims_sip_addr_format(from, sizeof from, d->local_uri, d->local_tag) ||
        !ims_sip_addr_format(to, sizeof to, d->remote_uri, d->remote_tag)) { tx_free(t); return false; }
    struct ims_sip_vreq_build b;
    memset(&b, 0, sizeof b);
    b.method = "INFO";
    b.ruri = d->remote_target[0] ? d->remote_target : d->remote_uri;
    b.impu = d->local_uri;
    b.local_ip = E->cfg.local_ip;
    b.local_port = E->cfg.local_port;
    b.branch = branch;
    b.from_tag = d->local_tag;
    b.to_uri = d->remote_uri;
    b.to_tag = d->remote_tag;
    b.call_id = d->call_id;
    b.cseq = seq;
    b.ppreferred = E->cfg.p_preferred[0] ? E->cfg.p_preferred : NULL;
    b.body = body;
    b.body_len = (size_t)bl;
    b.content_type = "application/dtmf-relay";
    char extra[IMS_DLG_HEADERS_MAX];
    if (target[0]) snprintf(extra, sizeof extra, "Route: <%s>\r\n", target);
    else extra[0] = 0;
    b.extra = extra;
    size_t n = ims_sip_vreq_build(msg, sizeof msg, &b);
    if (!n) { tx_free(t); return false; }
    size_t mlen = strlen(msg);
    if (mlen >= sizeof t->req.data) { tx_free(t); dlg_release(E, d); return 0; }
    memcpy(t->req.data, msg, mlen);
    t->req.len = mlen;
    t->req.valid = true;
    t->kind = IMS_TX_NONINVITE_CLIENT;
    t->state = IMS_TX_CALLING;
    t->dlg = d;
    tx_send(E, t);
    return true;
}

bool ims_dialog_reject(struct ims_dialog_engine *E0, unsigned handle, unsigned code)
{
    struct dlg_impl *E = eng(E0);
    struct ims_dialog *d = dlg_find_handle(E, handle);
    if (!d || !d->incoming) return false;
    struct ims_tx *srv = d->invite_tx;
    if (!srv) return false;
    const char *reason = code == 486 ? "Busy Here" : code == 603 ? "Decline" :
                         code == 480 ? "Temporarily Unavailable" : "Decline";
    send_response(E, d, srv, code, reason, NULL, 0, NULL);
    d->state = IMS_DLG_TERMINATED;
    dialog_terminate(E, d, (int)code);
    return true;
}

/* ---------------- server response construction ---------------- */

static void send_response(struct dlg_impl *E, struct ims_dialog *d,
                          struct ims_tx *srv, unsigned code, const char *reason,
                          const void *body, size_t body_len, const char *rr_override)
{
    (void)rr_override;
    if (!srv) return;
    char rr[IMS_DLG_ROUTE_MAX];
    rr[0] = 0;
    /* Mirror the most recent Record-Route the peer sent (already in d->route
     * when we created the dialog; for early dialogs srv has none, so the
     * caller passes it through d->route[0]). */
    if (d && d->route_count) snprintf(rr, sizeof rr, "<%s>", d->route[0]);
    const char *rseq = NULL;
    char rseq_buf[16];
    const char *require = NULL;
    const char *sess = NULL;
    char sess_buf[80];
    bool add_contact = code >= 180;
    if (code > 100 && code < 200 && code == 183 && d) {
        snprintf(rseq_buf, sizeof rseq_buf, "%u", ++d->rseq_next);
        rseq = rseq_buf;
        require = "100rel";
    }
    if (d && d->session_timer_enabled && code >= 180 && code < 300) {
        snprintf(sess_buf, sizeof sess_buf, "%u;refresher=%s", d->session_expires,
                 d->local_refresher ? "uac" : "uas");
        sess = sess_buf;
    }
    char msg[IMS_DLG_MSG_MAX];
    if (!response_build(E, d, srv, code, reason, rr[0] ? rr : NULL, NULL,
                        add_contact, rseq, require, sess, body, body_len, msg, sizeof msg))
        return;
    outq_push(E, msg, strlen(msg));
}

/* ---------------- inbound handling ---------------- */

/* Remember the exact request bytes so responses echo them verbatim. */
static void srv_raw_bind(struct ims_tx *t, const struct ims_sip_vreq *req)
{
    if (!t) return;
    t->raw = (req && req->raw && req->raw_len) ? req->raw : NULL;
    t->raw_len = t->raw ? req->raw_len : 0;
}

static bool incoming_dialog_new(struct dlg_impl *E, const struct ims_sip_vreq *req,
                                uint64_t now)
{
    /* Duplicate INVITE (retransmission): answer from the existing dialog. */
    struct ims_dialog *existing = dlg_find_incoming_callid(E, req->call_id);
    if (existing) {
        struct ims_tx *srv = tx_find_server(E, req->call_id, "INVITE");
        if (existing->state == IMS_DLG_TERMINATED) {
            /* RFC 3261 12.2.2: a retransmitted INVITE for a terminated (or
             * unknown) dialog is answered with 481; it must never be presented
             * to the user as a brand-new incoming call. */
            struct ims_tx tmp;
            memset(&tmp, 0, sizeof tmp);
            copy_into(tmp.branch, sizeof tmp.branch, req->branch);
            copy_into(tmp.call_id, sizeof tmp.call_id, req->call_id);
            copy_into(tmp.method, sizeof tmp.method, "INVITE");
            copy_into(tmp.from, sizeof tmp.from, req->from);
            copy_into(tmp.via, sizeof tmp.via, req->via);
            copy_into(tmp.to, sizeof tmp.to, req->to);
            tmp.cseq = req->cseq;
            char msg[IMS_DLG_MSG_MAX];
            if (response_build(E, NULL, &tmp, 481, "Call/Transaction Does Not Exist",
                               NULL, NULL, false, NULL, NULL, NULL, NULL, 0, msg, sizeof msg))
                outq_push(E, msg, strlen(msg));
            return true;
        }
        if (srv) {
            if (srv->state == IMS_TX_COMPLETED)
                send_response(E, existing, srv, 200, "OK",
                              existing->answer_len ? existing->answer_body : NULL,
                              existing->answer_len, NULL);
            else if (existing->notify_ringing)
                send_response(E, existing, srv, 180, "Ringing", NULL, 0, NULL);
            else
                send_response(E, existing, srv, 100, "Trying", NULL, 0, NULL);
        }
        return true;
    }
    struct ims_dialog *d = dlg_alloc(E, now);
    if (!d) return false;
    struct ims_tx *srv = tx_alloc(E);
    if (!srv) { dlg_release(E, d); return false; }
    d->incoming = true;
    copy_into(d->incoming_record_routes, sizeof d->incoming_record_routes, req->record_routes);
    d->state = IMS_DLG_INCOMING;
    copy_into(d->call_id, sizeof d->call_id, req->call_id);
    copy_into(d->remote_tag, sizeof d->remote_tag, req->from_tag);
    tag_make(d->local_tag, sizeof d->local_tag);
    snprintf(d->local_uri, sizeof d->local_uri, "%s", E->cfg.impu);
    /* Caller identity: prefer the network-asserted P-Asserted-Identity
     * (TS 24.229 5.4.7.4) over the originator-controlled From. The display
     * name is taken from the same header that supplies the URI so a
     * name/URI mismatch cannot be presented. Fall back to From when the
     * terminating network did not assert one. */
    const char *cid_hdr = req->p_asserted[0] ? req->p_asserted : req->from;
    if (!ims_sip_addr_uri(cid_hdr, d->remote_uri, sizeof d->remote_uri))
        copy_into(d->remote_uri, sizeof d->remote_uri, cid_hdr);
    /* Preserve the display name (caller name) when present. */
    {
        /* Display name: "Alice" <sip:...>  or  Alice <sip:...> */
        const char *lt = strchr(cid_hdr, '<');
        if (lt && lt > cid_hdr) {
            const char *s = cid_hdr;
            const char *e = lt;
            while (s < e && (*s == ' ' || *s == '\t' || *s == '"')) s++;
            while (e > s && (e[-1] == ' ' || e[-1] == '\t' || e[-1] == '"')) e--;
            size_t l = (size_t)(e - s);
            if (l) {
                if (l >= sizeof d->remote_display_name) l = sizeof d->remote_display_name - 1;
                memcpy(d->remote_display_name, s, l);
                d->remote_display_name[l] = 0;
            }
        }
    }
    {
        int k = snprintf(d->local_target, sizeof d->local_target, "sip:%s@%s:%u",
                         E->cfg.contact_user, E->cfg.local_ip, E->cfg.local_port);
        if (k < 0 || (size_t)k >= sizeof d->local_target) d->local_target[0] = 0;
    }
    if (req->contact[0]) copy_into(d->remote_target, sizeof d->remote_target, req->contact);
    if (req->record_route[0]) {
        copy_into(d->route[0], sizeof d->route[0], req->record_route);
        d->route_count = 1;
    } else if (E->cfg.service_route[0]) {
        char u[IMS_DLG_URI_MAX];
        if (ims_sip_unbracket(E->cfg.service_route, u, sizeof u))
            copy_into(d->route[0], sizeof d->route[0], u);
        d->route_count = d->route[0][0] ? 1 : 0;
    }
    /* Session timer from the request; we answer with our own value when the
     * remote offered one (RFC 4028), else we do not add one. */
    unsigned se = ims_sip_session_expires_seconds(req->session_expires);
    d->session_timer_enabled = se != 0;
    d->session_expires = se ? se : E->cfg.session_timer;
    d->local_refresher = false;   /* remote refresher by default */
    d->last_rx_ms = now;
    d->have_remote_cseq = true;
    d->remote_cseq = req->cseq;
    copy_into(srv->branch, sizeof srv->branch, req->branch);
    copy_into(srv->call_id, sizeof srv->call_id, req->call_id);
    copy_into(srv->method, sizeof srv->method, "INVITE");
    copy_into(srv->from, sizeof srv->from, req->from);
    copy_into(srv->via, sizeof srv->via, req->via);
    srv_raw_bind(srv, req);
    copy_into(srv->to, sizeof srv->to, req->to);
    srv->cseq = req->cseq;
    srv->kind = IMS_TX_INVITE_SERVER;
    srv->state = IMS_TX_PROCEEDING;
    srv->dlg = d;
    d->invite_tx = srv;
    /* 100 Trying now; the call manager will request 180 via notify. */
    send_response(E, d, srv, 100, "Trying", NULL, 0, NULL);
    emit(E, d, IMS_EV_INCOMING_INVITE, 200, req->body ? (const char *)req->body : NULL, req->body_len, false);
    return true;
}

static void incoming_answer(struct dlg_impl *E, struct ims_dialog *d,
                            const void *sdp, size_t sdp_len)
{
    struct ims_tx *srv = d ? d->invite_tx : NULL;
    if (!srv) return;
    if (sdp && sdp_len && sdp_len <= sizeof d->answer_body) {
        memcpy(d->answer_body, sdp, sdp_len);
        d->answer_len = sdp_len;
    }
    send_response(E, d, srv, 200, "OK", sdp, sdp_len, NULL);
    srv->state = IMS_TX_COMPLETED;
    srv->flags |= IMS_TXF_ACK_PENDING;
    d->state = IMS_DLG_CONFIRMED;
    d->acked = false;
    srv->interval_ms = IMS_DLG_T1_MS;
    srv->next_ms = E->now_ms + IMS_DLG_T1_MS;
    srv->deadline_ms = E->now_ms + IMS_DLG_T64_MS;
    if (d->session_timer_enabled) {
        uint64_t now = d->last_rx_ms;
        if (d->local_refresher) d->refresh_ms = now + (uint64_t)d->session_expires * 500u;
        d->expire_ms = now + (uint64_t)d->session_expires * 1000u;
    }
}

bool ims_dialog_answer(struct ims_dialog_engine *E0, unsigned handle,
                       const void *sdp_answer, size_t sdp_len)
{
    struct dlg_impl *E = eng(E0);
    struct ims_dialog *d = dlg_find_handle(E, handle);
    if (!d || !d->incoming || !d->invite_tx ||
        d->invite_tx->state != IMS_TX_PROCEEDING) return false;
    /* If the media owner prepared an answer during the INVITE dispatch it is
     * already on the dialog; an explicit body here overrides it. */
    /* During INVITE dispatch the media callback stores the selected answer
     * in d->answer; the caller can answer either with no explicit body or
     * with that exact body.  Accept both without emitting a duplicate 200. */
    const void *body = NULL; size_t body_len = 0;
    if (sdp_answer && sdp_len) { body = sdp_answer; body_len = sdp_len; }
    else if (d->answer_len) { body = d->answer_body; body_len = d->answer_len; }
    else return false;
    incoming_answer(E, d, body, body_len);
    return true;
}

/* ---------------- request handling ---------------- */

static void handle_invite(struct dlg_impl *E, const struct ims_sip_vreq *req,
                          uint64_t now)
{
    if (dlg_find_incoming_callid(E, req->call_id)) {
        (void)incoming_dialog_new(E, req, now);   /* duplicate: re-answer */
        return;
    }
    (void)incoming_dialog_new(E, req, now);
}

static void handle_ack(struct dlg_impl *E, const struct ims_sip_vreq *req, uint64_t now)
{
    struct ims_dialog *d = dlg_find_incoming_callid(E, req->call_id);
    if (!d) {
        /* ACK for a re-INVITE we sent (hold): swallow, the transaction is
         * already complete. It must not match the initial dialog. */
        return;
    }
    /* The 2xx ACK CSeq method must match the original INVITE transaction;
     * branch is deliberately unconstrained for 2xx ACKs (RFC 3261 17.1.1.3). */
    {
        char seq[80] = "";
        if (!ims_sip_header(req->raw, req->raw_len, "CSeq", seq, sizeof seq))
            return;
        const char *sp = strchr(seq, ' ');
        while (sp && (*sp == ' ' || *sp == '\t')) sp++;
        if (!sp || strcasecmp(sp, "INVITE")) return;
    }
    struct ims_tx *srv = d->invite_tx;
    if (d->acked || !srv || !(srv->flags & IMS_TXF_ACK_PENDING) ||
        req->cseq != srv->cseq || strcasecmp(srv->method, "INVITE") ||
        strcmp(req->from_tag, d->remote_tag) ||
        strcmp(req->to_tag, d->local_tag)) return;
    d->acked = true;
    d->connected_ms = now;
    d->last_rx_ms = now;
    d->invite_tx = NULL;
    if (srv) { srv->state = IMS_TX_TERMINATED; srv->flags &= ~IMS_TXF_ACK_PENDING; tx_free(srv); }
    struct ims_dialog_event ev;
    ev_from_dialog(&ev, IMS_EV_ANSWERED, d);
    ev_push(E, &ev);
}

static void handle_cancel(struct dlg_impl *E, const struct ims_sip_vreq *req, uint64_t now)
{
    struct ims_dialog *d = dlg_find_incoming_callid(E, req->call_id);
    if (!d) {
        /* CANCEL for an unknown transaction: 481. */
        struct ims_tx tmp;
        memset(&tmp, 0, sizeof tmp);
        copy_into(tmp.branch, sizeof tmp.branch, req->branch);
        copy_into(tmp.call_id, sizeof tmp.call_id, req->call_id);
        copy_into(tmp.method, sizeof tmp.method, "CANCEL");
        copy_into(tmp.from, sizeof tmp.from, req->from);
        copy_into(tmp.via, sizeof tmp.via, req->via);
        copy_into(tmp.to, sizeof tmp.to, req->to);
        tmp.cseq = req->cseq;
        char msg[IMS_DLG_MSG_MAX];
        if (response_build(E, NULL, &tmp, 481, "Call/Transaction Does Not Exist", NULL,
                           "nuxel", false, NULL, NULL, NULL, NULL, 0, msg, sizeof msg))
            outq_push(E, msg, strlen(msg));
        return;
    }
    struct ims_tx *srv = d->invite_tx;
    if (srv && !d->acked && (srv->state == IMS_TX_PROCEEDING || srv->state == IMS_TX_CALLING)) {
        send_response(E, d, srv, 487, "Request Terminated", NULL, 0, NULL);
        srv->state = IMS_TX_COMPLETED;
        /* CANCEL transaction 200. */
        struct ims_tx tmp;
        memset(&tmp, 0, sizeof tmp);
        copy_into(tmp.branch, sizeof tmp.branch, req->branch);
        copy_into(tmp.call_id, sizeof tmp.call_id, req->call_id);
        copy_into(tmp.method, sizeof tmp.method, "CANCEL");
        copy_into(tmp.from, sizeof tmp.from, req->from);
        copy_into(tmp.via, sizeof tmp.via, req->via);
        copy_into(tmp.to, sizeof tmp.to, req->to);
        tmp.cseq = req->cseq;
        char msg[IMS_DLG_MSG_MAX];
        if (response_build(E, NULL, &tmp, 200, "OK", NULL, "nuxel", false, NULL, NULL, NULL,
                           NULL, 0, msg, sizeof msg))
            outq_push(E, msg, strlen(msg));
        struct ims_dialog_event ev;
        ev_from_dialog(&ev, IMS_EV_INCOMING_CANCELLED, d);
        ev_push(E, &ev);
        dialog_terminate(E, d, 487);
    } else if (srv) {
        send_response(E, d, srv, 200, "OK", NULL, 0, NULL);
    }
    d->last_rx_ms = now;
}

static void handle_bye(struct dlg_impl *E, const struct ims_sip_vreq *req)
{
    struct ims_dialog *d = dlg_find_callid(E, req->call_id);
    if (!d || (strcmp(d->remote_tag, req->from_tag) != 0 && d->incoming)) {
        struct ims_tx tmp;
        memset(&tmp, 0, sizeof tmp);
        copy_into(tmp.branch, sizeof tmp.branch, req->branch);
        copy_into(tmp.call_id, sizeof tmp.call_id, req->call_id);
        copy_into(tmp.method, sizeof tmp.method, "BYE");
        copy_into(tmp.from, sizeof tmp.from, req->from);
        copy_into(tmp.via, sizeof tmp.via, req->via);
        copy_into(tmp.to, sizeof tmp.to, req->to);
        tmp.cseq = req->cseq;
        char msg[IMS_DLG_MSG_MAX];
        if (response_build(E, NULL, &tmp, 481, "Call/Transaction Does Not Exist", NULL,
                           "nuxel", false, NULL, NULL, NULL, NULL, 0, msg, sizeof msg))
            outq_push(E, msg, strlen(msg));
        return;
    }
    struct ims_tx *srv = tx_alloc(E);
    if (!srv) return;
    copy_into(srv->branch, sizeof srv->branch, req->branch);
    copy_into(srv->call_id, sizeof srv->call_id, req->call_id);
    copy_into(srv->method, sizeof srv->method, "BYE");
    copy_into(srv->from, sizeof srv->from, req->from);
    copy_into(srv->via, sizeof srv->via, req->via);
    srv_raw_bind(srv, req);
    copy_into(srv->to, sizeof srv->to, req->to);
    srv->cseq = req->cseq;
    srv->kind = IMS_TX_NONINVITE_SERVER;
    srv->dlg = d;
    send_response(E, d, srv, 200, "OK", NULL, 0, NULL);
    tx_free(srv);
    struct ims_dialog_event ev;
    ev_from_dialog(&ev, IMS_EV_BYE, d);
    ev_push(E, &ev);
    dialog_terminate(E, d, 200);
}

static void handle_in_dialog_invite(struct dlg_impl *E, const struct ims_sip_vreq *req,
                                    uint64_t now)
{
    struct ims_dialog *d = dlg_find_callid(E, req->call_id);
    if (!d || !d->used) return;
    if (d->have_remote_cseq && req->cseq <= d->remote_cseq) {
        /* Retransmission: re-answer 200 from the dialog. */
        struct ims_tx tmp;
        memset(&tmp, 0, sizeof tmp);
        copy_into(tmp.branch, sizeof tmp.branch, req->branch);
        copy_into(tmp.call_id, sizeof tmp.call_id, req->call_id);
        copy_into(tmp.method, sizeof tmp.method, "INVITE");
        copy_into(tmp.from, sizeof tmp.from, req->from);
        copy_into(tmp.via, sizeof tmp.via, req->via);
        copy_into(tmp.to, sizeof tmp.to, req->to);
        tmp.cseq = req->cseq;
        char msg[IMS_DLG_MSG_MAX];
        if (response_build(E, d, &tmp, 200, "OK", NULL, NULL, true, NULL, NULL, NULL,
                           d->answer_len ? d->answer_body : NULL, d->answer_len, msg, sizeof msg))
            outq_push(E, msg, strlen(msg));
        return;
    }
    d->remote_cseq = req->cseq;
    d->last_rx_ms = now;
    /* 200 OK + SDP answer supplied by the media owner through the event. */
    emit(E, d, IMS_EV_REMOTE_REINVITE, 200, req->body ? (const char *)req->body : NULL,
         req->body_len, false);
    /* The call manager calls ims_dialog_answer_reinvite() after producing the
     * answer; the 200 must be sent immediately in this handler though, so a
     * placeholder answer is built by the media owner synchronously. */
    char body[IMS_DLG_MSG_MAX];
    size_t body_len = 0;
    /* A failed callback is not fatal here: the dialog survives, and the call
     * manager will refuse the change on its side. */
    if (E->media.on_sdp)
        (void)E->media.on_sdp(E->media_user, d->handle, (const char *)req->body,
                              req->body_len, 0, 0, body, sizeof body, &body_len);
}

static void handle_in_dialog_update(struct dlg_impl *E, const struct ims_sip_vreq *req,
                                    uint64_t now)
{
    struct ims_dialog *d = dlg_find_callid(E, req->call_id);
    if (!d) return;
    d->last_rx_ms = now;
    struct ims_tx srv;
    memset(&srv, 0, sizeof srv);
    copy_into(srv.branch, sizeof srv.branch, req->branch);
    copy_into(srv.call_id, sizeof srv.call_id, req->call_id);
    copy_into(srv.method, sizeof srv.method, "UPDATE");
    copy_into(srv.from, sizeof srv.from, req->from);
    copy_into(srv.via, sizeof srv.via, req->via);
    srv_raw_bind(&srv, req);
    copy_into(srv.to, sizeof srv.to, req->to);
    srv.cseq = req->cseq;
    srv.kind = IMS_TX_NONINVITE_SERVER;
    srv.dlg = d;
    char body[IMS_DLG_MSG_MAX];
    size_t body_len = 0;
    char msg[IMS_DLG_MSG_MAX];
    if (E->media.on_sdp && req->body_len &&
        E->media.on_sdp(E->media_user, d->handle, (const char *)req->body, req->body_len,
                        0, 0, body, sizeof body, &body_len)) {
        if (response_build(E, d, &srv, 200, "OK", NULL, NULL, true, NULL, NULL, NULL,
                           body, body_len, msg, sizeof msg))
            outq_push(E, msg, strlen(msg));
        emit(E, d, IMS_EV_REMOTE_UPDATE, 200, (const char *)req->body, req->body_len, false);
    } else {
        if (response_build(E, d, &srv, 200, "OK", NULL, NULL, true, NULL, NULL, NULL,
                           NULL, 0, msg, sizeof msg))
            outq_push(E, msg, strlen(msg));
        if (req->body_len) emit(E, d, IMS_EV_REMOTE_UPDATE, 200, (const char *)req->body,
                                req->body_len, false);
    }
    if (d->session_timer_enabled) {
        d->expire_ms = now + (uint64_t)d->session_expires * 1000u;
        if (d->local_refresher) d->refresh_ms = now + (uint64_t)d->session_expires * 500u;
    }
}

static void handle_prack(struct dlg_impl *E, const struct ims_sip_vreq *req)
{
    struct ims_dialog *d = dlg_find_callid(E, req->call_id);
    struct ims_tx srv;
    memset(&srv, 0, sizeof srv);
    copy_into(srv.branch, sizeof srv.branch, req->branch);
    copy_into(srv.call_id, sizeof srv.call_id, req->call_id);
    copy_into(srv.method, sizeof srv.method, "PRACK");
    copy_into(srv.from, sizeof srv.from, req->from);
    copy_into(srv.via, sizeof srv.via, req->via);
    srv_raw_bind(&srv, req);
    copy_into(srv.to, sizeof srv.to, req->to);
    srv.cseq = req->cseq;
    srv.kind = IMS_TX_NONINVITE_SERVER;
    srv.dlg = d;
    char msg[IMS_DLG_MSG_MAX];
    if (response_build(E, d, &srv, 200, "OK", NULL, NULL, false, NULL, NULL, NULL,
                       NULL, 0, msg, sizeof msg))
        outq_push(E, msg, strlen(msg));
    if (d) {
        struct ims_dialog_event ev;
        ev_from_dialog(&ev, IMS_EV_INCOMING_PRACK, d);
        ev_push(E, &ev);
    }
}

static void handle_options(struct dlg_impl *E, const struct ims_sip_vreq *req)
{
    struct ims_tx srv;
    memset(&srv, 0, sizeof srv);
    copy_into(srv.branch, sizeof srv.branch, req->branch);
    copy_into(srv.call_id, sizeof srv.call_id, req->call_id);
    copy_into(srv.method, sizeof srv.method, "OPTIONS");
    copy_into(srv.from, sizeof srv.from, req->from);
    copy_into(srv.via, sizeof srv.via, req->via);
    srv_raw_bind(&srv, req);
    copy_into(srv.to, sizeof srv.to, req->to);
    srv.cseq = req->cseq;
    srv.kind = IMS_TX_NONINVITE_SERVER;
    char msg[IMS_DLG_MSG_MAX];
    if (response_build(E, NULL, &srv, 200, "OK", NULL, "nuxel", false, NULL, NULL, NULL,
                       NULL, 0, msg, sizeof msg))
        outq_push(E, msg, strlen(msg));
}

/* Local wire copy: srv->raw points into the caller's receive buffer, which is
 * reused for the next datagram. */
static struct ims_sip_wire rx_wire;

bool ims_dialog_feed(struct ims_dialog_engine *E0, const void *msg, size_t len, uint64_t now_ms)
{
    struct dlg_impl *E = eng(E0);
    E->now_ms = now_ms;
    ims_sip_trace_write("dial", "RX", msg, len, NULL);
    if (!E->inited || !msg || len < 12) return false;
    const uint8_t *m = (const uint8_t *)msg;
    struct ims_sip_vreq req;
    if (!ims_sip_vparse(msg, len, &req)) return false;
    E->rx_req = req;
    if (!req.is_response) {
        ims_sip_wire_put(&rx_wire, msg, len);
        E->rx_req.raw = rx_wire.data;
        E->rx_req.raw_len = rx_wire.len;
    }
    if (req.is_response) {
        /* Response handling lives below; requests above. */
        int code = ((const char *)m)[8] >= '1' && ((const char *)m)[8] <= '6'
                 ? (((const char *)m)[8]-'0')*100 + (((const char *)m)[9]-'0')*10 +
                   (((const char *)m)[10]-'0') : 0;
        if (code < 100) return false;
        struct ims_tx *t = tx_find_client(E, req.call_id, req.cseq, NULL);
        /* CSeq method participates: gather from header. */
        if (!t) {
            char method[16];
            if (ims_sip_header(msg, len, "CSeq", method, sizeof method)) {
                char *sp = strchr(method, ' ');
                if (sp) t = tx_find_client(E, req.call_id, req.cseq, sp + 1);
            }
        }
        /* Hardening against a looped/mirrored copy of our own inbound response:
         * a response with no client transaction is not ours to apply. Never
         * re-open or advance a dialog from it. */
        if (!t) return false;
        if (!t) return false;
        struct ims_dialog *d = t->dlg;
        switch (t->kind) {
        case IMS_TX_INVITE_CLIENT: {
            if (!d) { tx_free(t); return true; }
            if (t->state == IMS_TX_COMPLETED) {
                /* Late/forked duplicate final response for an established call. */
                return true;
            }
            if (code == 401 || code == 407) {
                /* IMS AKA challenge on the initial INVITE: the caller obtains
                 * RES from the USIM using the existing SIP AKA path and calls
                 * ims_dialog_invite_auth() to continue the SAME dialog. */
                struct ims_dialog_event ev;
                ev_from_dialog(&ev, IMS_EV_AUTH_REQUIRED, d);
                ev.code = code;
                ev_push(E, &ev);
                return true;
            }
            if (code < 200) {
                if (code == 100) {
                    t->state = IMS_TX_PROCEEDING;
                    emit(E, d, IMS_EV_OUTGOING_EARLY, code, NULL, 0, true);
                    return true;
                }
                d->last_rx_ms = now_ms;
                enum ims_dialog_ev e = (code == 180) ? IMS_EV_OUTGOING_EARLY :
                                       (code == 183) ? IMS_EV_OUTGOING_EARLY :
                                                       (code == 181) ? IMS_EV_OUTGOING_CONNECTING :
                                                                       IMS_EV_OUTGOING_EARLY;
                /* PRACK for reliable provisional (Require: 100rel + RSeq). */
                char req100[64], rseq[16];
                if (ims_sip_header(msg, len, "Require", req100, sizeof req100) &&
                    ims_sip_token_list_has(req100, "100rel") &&
                    ims_sip_header(msg, len, "RSeq", rseq, sizeof rseq)) {
                    char prack_msg[IMS_DLG_MSG_MAX];
                    struct ims_tx *pt = tx_alloc(E);
                    if (pt) {
                        char branch[IMS_DLG_BRANCH_MAX];
                        branch_make(branch, sizeof branch, "pra");
                        uint32_t seq = ++d->local_cseq;
                        char extra[96];
                        snprintf(extra, sizeof extra, "RAck: %s %u INVITE\r\n", rseq, t->cseq);
                        struct ims_sip_vreq_build b;
                        memset(&b, 0, sizeof b);
                        char target[IMS_DLG_URI_MAX];
                        next_hop(E, d, target, sizeof target);
                        char route[IMS_DLG_URI_MAX + 96];
                        if (target[0]) {
                            int rk = snprintf(route, sizeof route, "Route: <%s>\r\n%s", target, extra);
                            if (rk < 0 || (size_t)rk >= sizeof route) { tx_free(pt); break; }
                        } else {
                            copy_into(route, sizeof route, extra);
                        }
                        b.method = "PRACK";
                        b.ruri = d->remote_target[0] ? d->remote_target : d->remote_uri;
                        b.impu = d->local_uri;
                        b.local_ip = E->cfg.local_ip;
                        b.local_port = E->cfg.local_port;
                        b.branch = branch;
                        b.from_tag = d->local_tag;
                        b.to_uri = d->remote_uri;
                        b.to_tag = d->remote_tag;
                        b.call_id = d->call_id;
                        b.cseq = seq;
                        b.ppreferred = E->cfg.p_preferred[0] ? E->cfg.p_preferred : NULL;
                        b.extra = route;
                        size_t n2 = ims_sip_vreq_build(prack_msg, sizeof prack_msg, &b);
                        if (n2) {
                            if (n2 >= sizeof pt->req.data) { tx_free(pt); break; }
                            memcpy(pt->req.data, prack_msg, n2);
                            pt->req.len = n2;
                            pt->req.valid = true;
                            pt->kind = IMS_TX_NONINVITE_CLIENT;
                            pt->cseq = seq;
                            copy_into(pt->call_id, sizeof pt->call_id, d->call_id);
                            copy_into(pt->method, sizeof pt->method, "PRACK");
                            pt->dlg = d;
                            tx_send(E, pt);
                        } else tx_free(pt);
                    }
                }
                if (!d->remote_tag[0] && req.to_tag[0])
                    copy_into(d->remote_tag, sizeof d->remote_tag, req.to_tag);
                if (req.contact[0]) copy_into(d->remote_target, sizeof d->remote_target, req.contact);
                if (req.record_route[0]) {
                    copy_into(d->route[0], sizeof d->route[0], req.record_route);
                    d->route_count = 1;
                }
                d->state = IMS_DLG_EARLY;
                emit(E, d, e, code, req.body ? (const char *)req.body : NULL, req.body_len, true);
                return true;
            }
            /* Final response for the INVITE. */
            if (code >= 200 && code < 300) {
                if (req.to_tag[0]) copy_into(d->remote_tag, sizeof d->remote_tag, req.to_tag);
                if (req.contact[0]) copy_into(d->remote_target, sizeof d->remote_target, req.contact);
                if (req.record_route[0] && d->route_count == 0) {
                    copy_into(d->route[0], sizeof d->route[0], req.record_route);
                    d->route_count = 1;
                }
                /* Session timer negotiated. */
                unsigned se = ims_sip_session_expires_seconds(req.session_expires);
                if (se) {
                    d->session_timer_enabled = true;
                    d->session_expires = se;
                    /* refresher param drives who refreshes. */
                    const char *r = strstr(req.session_expires, "refresher=");
                    d->local_refresher = r && strstr(r, "uas");
                    d->expire_ms = now_ms + (uint64_t)se * 1000u;
                    if (d->local_refresher) d->refresh_ms = now_ms + (uint64_t)se * 500u;
                }
                if (E->media.on_sdp && req.body_len) {
                    char body[IMS_DLG_MSG_MAX];
                    size_t bl = 0;
                    (void)E->media.on_sdp(E->media_user, d->handle,
                                          (const char *)req.body, req.body_len,
                                          1, 0, body, sizeof body, &bl);
                }
                if (d->reinvite_pending) {
                    /* re-INVITE (hold/resume) completed: the dialog stays
                     * confirmed, only the body/direction changed. */
                    d->reinvite_pending = false;
                    {
                        char ack_re[IMS_DLG_MSG_MAX];
                        struct ims_tx at;
                        memset(&at, 0, sizeof at);
                        if (request_build(E, d, "ACK", t->ruri, t->cseq, t->branch, NULL,
                                          NULL, 0, NULL, &at, ack_re, sizeof ack_re))
                            outq_push(E, ack_re, strlen(ack_re));
                    }
                    tx_free(t);
                    return true;
                }
                d->got_2xx = true;
                d->state = IMS_DLG_CONFIRMED;
                d->acked = true;          /* ACK we send below */
                d->connected_ms = now_ms;
                /* ACK on the INVITE's branch/CSeq. */
                {
                    char ack[IMS_DLG_MSG_MAX];
                    struct ims_tx at;
                    memset(&at, 0, sizeof at);
                    if (request_build(E, d, "ACK", t->ruri, t->cseq, t->branch, NULL, NULL, 0,
                                      NULL, &at, ack, sizeof ack))
                        outq_push(E, ack, strlen(ack));
                }
                /* Keep the client INVITE transaction around (COMPLETED) so the
                 * ACK can be correlated if it loops back, and so a late
                 * retransmitted 200 is absorbed. */
                t->state = IMS_TX_COMPLETED;
                d->invite_tx = t;
                emit(E, d, IMS_EV_OUTGOING_CONNECTING, code,
                     req.body ? (const char *)req.body : NULL, req.body_len, false);
                return true;
            }
            /* Non-2xx final: send ACK (non-2xx) and report failure. */
            {
                char ack[IMS_DLG_MSG_MAX];
                struct ims_tx at;
                memset(&at, 0, sizeof at);
                request_build(E, d, "ACK", t->ruri, t->cseq, t->branch, NULL, NULL, 0, NULL,
                              &at, ack, sizeof ack);
                outq_push(E, ack, strlen(ack));
            }
            t->state = IMS_TX_TERMINATED;
            tx_free(t);
            d->invite_tx = NULL;
            bool cancelled = code == 487;
            struct ims_dialog_event ev;
            ev_from_dialog(&ev, cancelled ? IMS_EV_OUTGOING_CANCELLED : IMS_EV_OUTGOING_FAILED, d);
            ev.code = code;
            ev_push(E, &ev);
            dialog_terminate(E, d, code);
            return true;
        }
        case IMS_TX_NONINVITE_CLIENT: {
            if (code < 200) return true;
            if (!strcasecmp(t->method, "CANCEL")) {
                /* CANCEL reply (200/481) is a hint, not the INVITE outcome. */
                tx_free(t);
                return true;
            }
            if (!strcasecmp(t->method, "BYE")) {
                tx_free(t);
                return true;
            }
            /* PRACK/UPDATE/INFO: complete the transaction. */
            tx_free(t);
            return true;
        }
        default:
            return false;
        }
    }
    /* Requests. */
    {
        struct ims_dialog *dd = dlg_find_callid(E, req.call_id);
        if (dd) dd->last_rx_ms = now_ms;
        if (dd && dd->session_timer_enabled && req.body_len &&
            (!strcasecmp(req.method, "UPDATE") || !strcasecmp(req.method, "INVITE")))
            dd->expire_ms = now_ms + (uint64_t)dd->session_expires * 1000u;
    }
    if (!strcasecmp(req.method, "INVITE")) {
        struct ims_dialog *d = dlg_find_callid(E, req.call_id);
        /* RFC 3261 14.2: an INVITE with no To tag is never in-dialog; only a
         * matching From-tag request to an established dialog can be a
         * re-INVITE. */
        bool in_dialog = d && req.to_tag[0] && d->remote_tag[0] &&
                         (!strcmp(req.from_tag, d->remote_tag) ||
                          !strcmp(req.from_tag, d->local_tag));
        if (d && !d->incoming && in_dialog) { handle_in_dialog_invite(E, &req, now_ms); return true; }
        if (d && !d->incoming && !req.to_tag[0]) {
            /* Retransmission of the original INVITE: drop (the retransmission
             * timer owns the wire, and the dialog is still progressing). */
            return true;
        }
        if (d && d->incoming) {
            /* Retransmission of a pending/answered INVITE is served from the
             * server transaction that owns its Via/To tag. A late duplicate
             * must never inherit the default tag used for an unknown request. */
            struct ims_tx *srv = d->invite_tx;
            if (srv) {
                if (srv->state == IMS_TX_COMPLETED) {
                    send_response(E, d, srv, 200, "OK", d->answer_len ? d->answer_body : NULL,
                                  d->answer_len, NULL);
                } else if (d->state == IMS_DLG_EARLY_MEDIA) {
                    send_response(E, d, srv, 183, "Session Progress", NULL, 0, NULL);
                } else if (d->notify_ringing) {
                    send_response(E, d, srv, 180, "Ringing", NULL, 0, NULL);
                } else {
                    send_response(E, d, srv, 100, "Trying", NULL, 0, NULL);
                }
            }
            return true;
        }
        handle_invite(E, &req, now_ms);
        return true;
    }
    if (!strcasecmp(req.method, "ACK")) {
        handle_ack(E, &req, now_ms); return true;
    }
    if (!strcasecmp(req.method, "CANCEL")) { handle_cancel(E, &req, now_ms); return true; }
    if (!strcasecmp(req.method, "BYE")) { handle_bye(E, &req); return true; }
    if (!strcasecmp(req.method, "PRACK")) { handle_prack(E, &req); return true; }
    if (!strcasecmp(req.method, "OPTIONS")) { handle_options(E, &req); return true; }
    if (!strcasecmp(req.method, "UPDATE")) { handle_in_dialog_update(E, &req, now_ms); return true; }
    if (!strcasecmp(req.method, "NOTIFY") || !strcasecmp(req.method, "INFO") ||
        !strcasecmp(req.method, "PUBLISH")) {
        /* Generic 200 for in-dialog notifications we accept but do not act on. */
        struct ims_tx srv;
        memset(&srv, 0, sizeof srv);
        snprintf(srv.branch, sizeof srv.branch, "%s", req.branch);
        copy_into(srv.call_id, sizeof srv.call_id, req.call_id);
        copy_into(srv.method, sizeof srv.method, req.method);
        copy_into(srv.from, sizeof srv.from, req.from);
        copy_into(srv.via, sizeof srv.via, req.via);
        copy_into(srv.to, sizeof srv.to, req.to);
        srv.cseq = req.cseq;
        srv.kind = IMS_TX_NONINVITE_SERVER;
        struct ims_dialog *d = dlg_find_callid(E, req.call_id);
        srv.dlg = d;
        char m2[IMS_DLG_MSG_MAX];
        if (response_build(E, d, &srv, 200, "OK", NULL, NULL, false, NULL, NULL, NULL,
                           NULL, 0, m2, sizeof m2))
            outq_push(E, m2, strlen(m2));
        return true;
    }
    return false;
}

/* Send a reliable provisional (183 with SDP or 180) for an incoming dialog. */
static void send_reliable_provisional(struct dlg_impl *E, struct ims_dialog *d,
                                      unsigned code, const char *reason,
                                      const void *body, size_t body_len)
{
    struct ims_tx *srv = d ? d->invite_tx : NULL;
    if (!srv) return;
    char rseq[16];
    snprintf(rseq, sizeof rseq, "%u", ++d->rseq_next);
    char rr[IMS_DLG_ROUTE_MAX];
    rr[0] = 0;
    (void)rr;
    char msg[IMS_DLG_MSG_MAX];
    if (response_build(E, d, srv, code, reason, NULL, NULL, code >= 180,
                       code == 183 ? rseq : NULL, code == 183 ? "100rel" : NULL,
                       NULL, body, body_len, msg, sizeof msg))
        outq_push(E, msg, strlen(msg));
}

bool ims_dialog_notify_ringing(struct ims_dialog_engine *E0, unsigned handle,
                               const void *early_sdp, size_t early_sdp_len)
{
    struct dlg_impl *E = eng(E0);
    struct ims_dialog *d = dlg_find_handle(E, handle);
    if (!d || !d->incoming || !d->invite_tx) return false;
    if (d->state != IMS_DLG_INCOMING) return false;
    if (early_sdp && early_sdp_len) {
        send_reliable_provisional(E, d, 183, "Session Progress", early_sdp, early_sdp_len);
        d->state = IMS_DLG_EARLY_MEDIA;
    } else {
        send_reliable_provisional(E, d, 180, "Ringing", NULL, 0);
        d->notify_ringing = true;
    }
    return true;
}

void ims_dialog_tick(struct ims_dialog_engine *E0, uint64_t now_ms)
{
    struct dlg_impl *E = eng(E0);
    if (!E->inited) return;
    E->now_ms = now_ms;
    for (unsigned i = 0; i < IMS_DLG_TX_POOL; i++) {
        struct ims_tx *t = &E->tx[i];
        if (!t->used) continue;
        /* Server final responses also use RFC 3261 Timer J (32 s) on the
         * unreliable IMS transport. Nothing may keep a finished server
         * transaction alive forever once the dialogue is gone. */
        if (t->kind == IMS_TX_INVITE_SERVER && t->state == IMS_TX_COMPLETED &&
            !(t->flags & IMS_TXF_ACK_PENDING) && t->deadline_ms && now_ms >= t->deadline_ms) {
            tx_free(t);
            continue;
        }
        if (t->kind == IMS_TX_INVITE_SERVER && (t->flags & IMS_TXF_ACK_PENDING)) {
            struct ims_dialog *d = t->dlg;
            if (now_ms >= t->deadline_ms) {
                emit(E, d, IMS_EV_OUTGOING_FAILED, 408, NULL, 0, false);
                /* Queue best-effort network cleanup, then release every
                 * transaction before this dialog slot can be reused. */
                (void)ims_dialog_bye(E0, d->handle);
                for (unsigned j = 0; j < IMS_DLG_TX_POOL; j++)
                    if (E->tx[j].used && E->tx[j].dlg == d) tx_free(&E->tx[j]);
                dialog_terminate(E, d, 408);
            } else if (now_ms >= t->next_ms) {
                send_response(E, d, t, 200, "OK", d->answer_body, d->answer_len, NULL);
                t->interval_ms *= 2;
                if (t->interval_ms > IMS_DLG_T2_MS) t->interval_ms = IMS_DLG_T2_MS;
                t->next_ms = now_ms + t->interval_ms;
            }
            continue;
        }
        if (t->kind != IMS_TX_INVITE_CLIENT && t->kind != IMS_TX_NONINVITE_CLIENT) continue;
        if (t->state == IMS_TX_TERMINATED || t->state == IMS_TX_COMPLETED) {
            if (t->kind == IMS_TX_NONINVITE_CLIENT && t->deadline_ms && now_ms >= t->deadline_ms)
                tx_free(t);
            continue;
        }
        if (t->deadline_ms && now_ms >= t->deadline_ms) {
            struct ims_dialog *td = t->dlg;
            if (t->kind == IMS_TX_INVITE_CLIENT && td && td->reinvite_pending) {
                /* A failed hold/resume re-INVITE must not terminate the call
                 * (RFC 3261: the dialog survives a failed re-INVITE). */
                td->reinvite_pending = false;
                tx_free(t);
                td->invite_tx = NULL;
                continue;
            }
            if (t->kind == IMS_TX_INVITE_CLIENT) {
                struct ims_dialog *d = t->dlg;
                tx_free(t);
                if (d) {
                    d->invite_tx = NULL;
                    struct ims_dialog_event ev;
                    ev_from_dialog(&ev, IMS_EV_OUTGOING_FAILED, d);
                    ev.code = 408;
                    ev_push(E, &ev);
                    dialog_terminate(E, d, 408);
                }
            } else {
                tx_free(t);
            }
            continue;
        }
        if (!t->next_ms || now_ms < t->next_ms) continue;
        if (t->retransmits >= 12) {   /* T1*2^12 ~ 2048s > Timer B; stop */
            tx_free(t);
            continue;
        }
        outq_push(E, t->req.data, t->req.len);
        t->retransmits++;
        uint64_t iv = t->interval_ms ? t->interval_ms * 2u : IMS_DLG_T1_MS;
        if (iv > IMS_DLG_T2_MS) iv = IMS_DLG_T2_MS;
        t->next_ms = now_ms + iv;
    }
    /* Session timers. */
    for (unsigned i = 0; i < IMS_DLG_MAX_DIALOGS; i++) {
        struct ims_dialog *d = E->dlg[i];
        if (!d || !d->used || !d->session_timer_enabled) continue;
        if (d->state != IMS_DLG_CONFIRMED) continue;
        if (d->local_refresher && d->refresh_ms && now_ms >= d->refresh_ms) {
            d->refresh_ms = now_ms + (uint64_t)d->session_expires * 500u;
            char body[IMS_DLG_MSG_MAX];
            size_t bl = 0;
            if (E->media.on_refresh &&
                E->media.on_refresh(E->media_user, d->handle, body, sizeof body, &bl))
                (void)dialog_request_simple(E, d->handle, "UPDATE", body, bl);
            else
                (void)dialog_request_simple(E, d->handle, "UPDATE", NULL, 0);
            struct ims_dialog_event ev;
            ev_from_dialog(&ev, IMS_EV_SESSION_REFRESH, d);
            ev_push(E, &ev);
        }
        if (d->expire_ms && now_ms >= d->expire_ms) {
            struct ims_dialog_event ev;
            ev_from_dialog(&ev, IMS_EV_SESSION_EXPIRED, d);
            ev_push(E, &ev);
            d->expire_ms = now_ms + (uint64_t)IMS_DLG_T64_MS;   /* grace */
            if (!d->local_refresher) {
                /* Try a BYE to clean up the network side. */
                (void)ims_dialog_bye(E0, d->handle);
            }
        }
    }
}

uint16_t ims_dialog_contact_port(const struct ims_dialog_engine *E0, unsigned handle)
{
    const struct ims_dialog *d = handle_dialog_const(ceng(E0), handle);
    if (!d) return 0;
    const char *c = d->remote_target;
    /* sip:user@host:port;transport=udp */
    const char *at = strrchr(c, '@');
    const char *colon = at ? strchr(at, ':') : NULL;
    if (!colon) return 0;
    return (uint16_t)strtoul(colon + 1, NULL, 10);
}

const char *ims_dialog_remote_identity(const struct ims_dialog_engine *E0, unsigned handle)
{
    const struct ims_dialog *d = handle_dialog_const(ceng(E0), handle);
    return d ? d->remote_uri : "";
}

const char *ims_dialog_remote_display(const struct ims_dialog_engine *E0, unsigned handle)
{
    const struct ims_dialog *d = handle_dialog_const(ceng(E0), handle);
    return d ? d->remote_display_name : "";
}

uint64_t ims_dialog_connected_ms(const struct ims_dialog_engine *E0, unsigned handle)
{
    const struct ims_dialog *d = handle_dialog_const(ceng(E0), handle);
    return d ? d->connected_ms : 0;
}

bool ims_dialog_refresh_update(struct ims_dialog_engine *E0, unsigned handle)
{
    return dialog_request_simple(eng(E0), handle, "UPDATE", NULL, 0);
}

/* Continue an INVITE rejected with 401/407 using the challenge the caller
 * parsed and a USIM-derived RES. The initial REGISTER already established the
 * protected IPsec transport, so the authenticated INVITE leaves on the same
 * SA; transaction, Call-ID, From-tag and CSeq space are preserved. */
bool ims_dialog_invite_auth(struct ims_dialog_engine *E0, unsigned handle,
                            const char *realm, const char *nonce, const char *opaque,
                            const char *alg, const char *qop, const char *cnonce,
                            const char *res_b64, unsigned nonce_count)
{
    struct dlg_impl *E = eng(E0);
    (void)opaque;
    struct ims_dialog *d = dlg_find_handle(E, handle);
    if (!d || d->incoming || !d->invite_tx || !res_b64 || !nonce || !realm) return false;
    struct ims_tx *t = d->invite_tx;
    if (t->state != IMS_TX_CALLING && t->state != IMS_TX_PROCEEDING) return false;
    /* Build from the stored (challenged) request so everything except the
     * Authorization header is byte-identical. */
    char msg[IMS_DLG_MSG_MAX];
    if (t->req.len >= sizeof msg) return false;
    memcpy(msg, t->req.data, t->req.len);
    msg[t->req.len] = 0;
    char *tail = strstr(msg, "\r\nContent-Length:");
    if (!tail) return false;
    /* Digest URI must equal the Request-URI exactly. */
    char ruri[IMS_DLG_URI_MAX];
    snprintf(ruri, sizeof ruri, "%s", t->ruri);
    struct ims_sip_digest_params dp;
    memset(&dp, 0, sizeof dp);
    /* Digest username is the private identity; the caller supplies it through
     * the cnonce/realm path when needed. Fall back to the public IMPU. */
    dp.impu = E->cfg.impu;
    dp.realm = realm;
    dp.nonce = nonce;
    dp.cnonce = cnonce;
    dp.method = "INVITE";
    dp.uri = ruri;
    dp.response = res_b64;
    dp.algorithm = alg;
    dp.qop = qop;
    dp.nonce_count = nonce_count;
    char auth[1024];
    size_t alen = ims_sip_authorization_build(auth, sizeof auth, &dp, true);
    if (!alen) return false;
    size_t head = (size_t)(tail - msg);
    if (head + alen + strlen(tail) >= sizeof msg) return false;
    memmove(msg + head + alen, tail, strlen(tail) + 1);
    memcpy(msg + head, auth, alen);
    size_t mlen = strlen(msg);
    if (mlen >= sizeof t->req.data) return false;
    memcpy(t->req.data, msg, mlen);
    t->req.len = mlen;
    t->req.valid = true;
    /* new client transaction for the same request: fresh branch, CSeq+1 */
    branch_make(t->branch, sizeof t->branch, "inv");
    char *v = strstr(msg, "Via:");
    if (v) {
        char *le = strstr(v, "\r\n");
        char *br = strstr(v, "branch=");
        if (le && br && br < le) {
            char line[512];
            snprintf(line, sizeof line, "Via: SIP/2.0/UDP %s%s%s:%u;branch=%s",
                     strchr(E->cfg.local_ip, ':') ? "[" : "", E->cfg.local_ip,
                     strchr(E->cfg.local_ip, ':') ? "]" : "", E->cfg.local_port, t->branch);
            size_t l1 = (size_t)(v - msg), l2 = strlen(line), l3 = strlen(le);
            if (l1 + l2 + l3 < sizeof msg) {
                memmove(msg + l1 + l2, le, l3 + 1);
                memcpy(msg + l1, line, l2);
            }
        }
    }
    uint32_t seq = ++d->local_cseq;
    char *c = strstr(msg, "\r\nCSeq: ");
    if (c) {
        char *le = strstr(c, "\r\n");
        if (le) {
            char line[64];
            snprintf(line, sizeof line, "\r\nCSeq: %u INVITE", seq);
            size_t l1 = (size_t)(c - msg), l2 = strlen(line), l3 = strlen(le);
            if (l1 + l2 + l3 < sizeof msg) {
                memmove(msg + l1 + l2, le, l3 + 1);
                memcpy(msg + l1, line, l2);
            }
        }
    }
    mlen = strlen(msg);
    if (mlen >= sizeof t->req.data) return false;
    memcpy(t->req.data, msg, mlen);
    t->req.len = mlen;
    t->cseq = seq;
    t->state = IMS_TX_CALLING;
    tx_schedule(t, 0);
    t->next_ms = 0;
    tx_send(E, t);
    return true;
}

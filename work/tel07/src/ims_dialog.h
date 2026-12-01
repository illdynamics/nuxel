/* SPDX-License-Identifier: GPL-2.0-only
 *
 * ims_dialog.h — native SIP INVITE dialog + transaction engine for VoLTE.
 *
 * Sits directly on the established protected IMS transport (the same UDP
 * socket / IPsec SAs that carry REGISTER and MESSAGE). It owns:
 *
 *   - a bounded content-keyed transaction table (RFC 3261 17): client and
 *     server INVITE/non-INVITE transactions, retransmissions with exponential
 *     backoff, timeouts, and To-tag / branch / CSeq correlation;
 *   - a bounded dialog registry (RFC 3261 12): Call-ID, local/remote tags,
 *     route set from Record-Route, remote target from Contact, per-dialog
 *     CSeq, session timer (RFC 4028) and hold/re-INVITE state;
 *   - 100rel/PRACK (RFC 3262), UPDATE, CANCEL, BYE, in-dialog re-INVITE,
 *     forking (multiple early dialogs) and the preconditions-compatible
 *     session-expires refresh;
 *   - challenge retry for INVITE: a 401/407 on the INVITE is surfaced to the
 *     caller (which obtains RES from the USIM via its existing AKA path) and
 *     the INVITE is re-sent with Authorization on the same Call-ID/tag.
 *
 * It is transport-agnostic and time-injectable (now_ms), so the full call
 * lifecycle is host-testable against an isolated SIP peer with no carrier.
 *
 * The engine never performs network I/O itself: the owner calls
 * ims_dialog_take_out() and sends the returned datagrams (to the next hop,
 * normally the P-CSCF / service route) in order.
 *
 * Safety: no allocation. Everything is bounded by IMS_DLG_MAX_DIALOGS,
 * IMS_DLG_MAX_TX and IMS_DLG_MEDIA_ID_MAX. Bodies are never logged; this
 * module has no logging at all.
 */
#ifndef NUXEL_IMS_DIALOG_H
#define NUXEL_IMS_DIALOG_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "ims_sip.h"

#define IMS_DLG_MAX_DIALOGS   4u     /* active + held (call waiting) */
#define IMS_DLG_MAX_EARLY     4u     /* forked early dialogs per call */
#define IMS_DLG_MAX_TX       64u
#define IMS_DLG_MSG_MAX    8192u
#define IMS_DLG_OUTQ        16u
#define IMS_DLG_OUTQ_MSG   8192u
#define IMS_DLG_ID_MAX      160u
#define IMS_DLG_URI_MAX     256u
#define IMS_DLG_TAG_MAX     96u
#define IMS_DLG_BRANCH_MAX  72u
#define IMS_DLG_ROUTE_MAX   512u
#define IMS_DLG_ROUTES_MAX  8u
#define IMS_DLG_HEADERS_MAX 1024u

#define IMS_DLG_T1_MS       500u
#define IMS_DLG_T2_MS       4000u
#define IMS_DLG_T4_MS       5000u
#define IMS_DLG_T64_MS      32000u
#define IMS_DLG_INVITE_TX_MS 32000u /* Timer B: 64*T1 */
#define IMS_DLG_NONINVITE_TX_MS 32000u /* Timer F */
#define IMS_DLG_AUTH_TIMEOUT_MS 12000u
#define IMS_DLG_DEFAULT_EXPIRES 1800u

enum ims_tx_kind {
    IMS_TX_NONE = 0,
    IMS_TX_INVITE_CLIENT,
    IMS_TX_INVITE_SERVER,
    IMS_TX_NONINVITE_CLIENT,
    IMS_TX_NONINVITE_SERVER,
};

enum ims_tx_state {
    IMS_TX_CALLING = 0, IMS_TX_PROCEEDING, IMS_TX_COMPLETED, IMS_TX_TERMINATED
};

enum ims_tx_flag {
    IMS_TXF_ACK_PENDING = 1u << 0,  /* 2xx to INVITE: ACK must be sent */
    IMS_TXF_201_CANCEL  = 1u << 1,  /* request may still be CANCELed */
};

enum ims_dialog_state {
    IMS_DLG_IDLE = 0,
    IMS_DLG_EARLY,          /* INVITE client: 1xx (remote ringing/early media) */
    IMS_DLG_CONFIRMED,      /* 2xx + ACK exchanged (or in-dialog) */
    IMS_DLG_TERMINATED,
    IMS_DLG_INCOMING,       /* INVITE server: 1xx sent, not answered */
    IMS_DLG_EARLY_MEDIA,    /* INVITE server: 183 sent with SDP */
};

enum ims_dialog_ev {
    IMS_EV_NONE = 0,
    IMS_EV_OUTGOING_EARLY,        /* 1xx: ringback/early media (code, has_sdp) */
    IMS_EV_OUTGOING_CONNECTING,   /* 200 OK to INVITE, ACK sent automatically */
    IMS_EV_OUTGOING_FAILED,       /* final non-2xx / timeout / CANCEL result */
    IMS_EV_OUTGOING_CANCELLED,    /* CANCEL got 487 or completed */
    IMS_EV_INCOMING_INVITE,       /* new INVITE dispatch (handle = dialog) */
    IMS_EV_INCOMING_CANCELLED,    /* remote CANCELed */
    IMS_EV_INCOMING_PRACK,        /* PRACK received (100rel) */
    IMS_EV_ANSWERED,              /* our 200 to INVITE was ACKed? (confirmed) */
    IMS_EV_BYE,                   /* remote BYE on a dialog */
    IMS_EV_REMOTE_REINVITE,       /* remote re-INVITE (handle = dialog) */
    IMS_EV_SESSION_REFRESH,       /* our session timer fired */
    IMS_EV_SESSION_EXPIRED,       /* remote did not refresh in time */
    IMS_EV_AUTH_REQUIRED,        /* INVITE 401/407 needs AKA (handle, resp) */
    IMS_EV_ERROR,                 /* table exhaustion / protocol error */
    IMS_EV_REMOTE_UPDATE,
};

struct ims_dialog_out {
    uint8_t  data[IMS_DLG_OUTQ_MSG];
    size_t   len;
};

struct ims_dialog;

/* Media callback contract: the call manager supplies these so the engine can
 * react to SDP-bearing messages (provisional/200/re-INVITE). It may send media
 * start/stop commands back through the call manager. Called synchronously
 * during ims_dialog_feed(). */
struct ims_dialog_media_ops {
    /* An SDP body arrived on the INVITE transaction of `handle`.
     * `is_answer` is true for a 2xx answer to our offer (OUTGOING), false for a
     * remote offer we must answer (INCOMING). `provisional` is true for 183.
     * The media owner returns a body to attach in the next outgoing message
     * (the answer for INCOMING) via `out_body`/`out_body_len`, or NULL. */
    bool (*on_sdp)(void *user, unsigned handle, const char *sdp, size_t sdp_len,
                   int is_answer, int provisional,
                   char *out_body, size_t out_cap, size_t *out_body_len);
    /* The dialog was fully torn down (BYE or terminal failure): stop media. */
    void (*on_teardown)(void *user, unsigned handle, int reason_code);
    /* Session timer expiring: re-issue the UPDATE/re-INVITE after refreshing
     * the local SDP if needed. Return true if a body was supplied. */
    bool (*on_refresh)(void *user, unsigned handle, char *out_body, size_t out_cap,
                       size_t *out_body_len);
};

/* Handle is a stable small integer identifying a dialog/call. Handles are
 * never reused while a dialog occupies the slot; the caller keeps its own
 * mapping. */
struct ims_dialog_cfg {
    const char *impu;             /* local public identity URI */
    const char *contact_user;     /* contact user part (IMSI) */
    const char *local_ip;
    uint16_t    local_port;       /* SIP signalling port */
    const char *home_domain;      /* fallback @host for bare numbers */
    const char *service_route;    /* registration Service-Route, or NULL */
    const char *pcscf;            /* next hop when no route set */
    const char *user_agent;
    const char *supported;        /* Supported value override */
    const char *allow;            /* Allow value override */
    uint32_t    session_timer;    /* Session-Expires seconds (1800 typical) */
    const char *p_preferred;      /* P-Preferred-Identity value (or NULL) */
};

struct ims_dialog_event {
    enum ims_dialog_ev ev;
    unsigned handle;
    int      code;
    int      failed;
    bool     has_sdp;
    bool     provisional;
    char     reason[64];
    char     peer[IMS_DLG_URI_MAX];
    char     call_id[IMS_DLG_ID_MAX];
    char     tag[IMS_DLG_TAG_MAX];
    char     sdp[IMS_DLG_MSG_MAX];
    size_t   sdp_len;
};

/* Opaque engine: storage for IMS_DLG_MAX_DIALOGS dialogs and IMS_DLG_MAX_TX
 * transactions. Callers allocate one struct ims_dialog_engine and call
 * ims_dialog_init() before any other entry point. */
struct ims_dialog_engine {
    unsigned char opaque[524288] __attribute__((aligned(8)));
};

/* Outgoing INVITE: returns a handle (>0) or 0 on failure. `target` accepts a
 * bare number (encoded as sip:<digits>@home_domain), tel:, sip: or sips URL.
 * `offer` is the SDP offer body (may be NULL for late offer). */
unsigned ims_dialog_invite(struct ims_dialog_engine *e, const char *target,
                           const void *offer, size_t offer_len,
                           uint64_t now_ms);
bool ims_dialog_answer(struct ims_dialog_engine *e, unsigned handle,
                       const void *sdp_answer, size_t sdp_len);
bool ims_dialog_reject(struct ims_dialog_engine *e, unsigned handle, unsigned code);
/* Incoming call: send 180 Ringing (or 183 with early SDP when supplied). */
bool ims_dialog_notify_ringing(struct ims_dialog_engine *e, unsigned handle,
                               const void *early_sdp, size_t early_sdp_len);
bool ims_dialog_cancel(struct ims_dialog_engine *e, unsigned handle);
bool ims_dialog_bye(struct ims_dialog_engine *e, unsigned handle);
bool ims_dialog_hold(struct ims_dialog_engine *e, unsigned handle,
                     const void *reoffer, size_t reoffer_len);
bool ims_dialog_update(struct ims_dialog_engine *e, unsigned handle,
                       const void *body, size_t body_len);
bool ims_dialog_send_dtmf(struct ims_dialog_engine *e, unsigned handle,
                          const char *digits);
bool ims_dialog_feed(struct ims_dialog_engine *e, const void *msg, size_t len,
                     uint64_t now_ms);
void ims_dialog_tick(struct ims_dialog_engine *e, uint64_t now_ms);
bool ims_dialog_take_out(struct ims_dialog_engine *e, struct ims_dialog_out *out);
bool ims_dialog_next_event(struct ims_dialog_engine *e, struct ims_dialog_event *ev);

void ims_dialog_init(struct ims_dialog_engine *e, const struct ims_dialog_cfg *cfg,
                     const struct ims_dialog_media_ops *media, void *media_user);
void ims_dialog_shutdown(struct ims_dialog_engine *e);
const char *ims_dialog_state_name(enum ims_dialog_state s);
unsigned ims_dialog_active_count(const struct ims_dialog_engine *e);
unsigned ims_dialog_count_tx(const struct ims_dialog_engine *e);
unsigned ims_dialog_cseq(const struct ims_dialog_engine *e, unsigned handle);
const char *ims_dialog_call_id(const struct ims_dialog_engine *e, unsigned handle);
enum ims_dialog_state ims_dialog_state_of(const struct ims_dialog_engine *e, unsigned handle);
bool ims_dialog_incoming(const struct ims_dialog_engine *e, unsigned handle);
/* Remote contact port (RTP target is in SDP; this is the SIP Contact). */
uint16_t ims_dialog_contact_port(const struct ims_dialog_engine *e, unsigned handle);
/* Remote identity as received (URI), plus display name when supplied. */
const char *ims_dialog_remote_identity(const struct ims_dialog_engine *e, unsigned handle);
const char *ims_dialog_remote_display(const struct ims_dialog_engine *e, unsigned handle);
uint64_t ims_dialog_connected_ms(const struct ims_dialog_engine *e, unsigned handle);
/* TX UPDATE a hold/resume m-line via in-dialog UPDATE (no re-INVITE) */
bool ims_dialog_refresh_update(struct ims_dialog_engine *e, unsigned handle);
bool ims_dialog_dialog_confirmed(const struct ims_dialog_engine *e, unsigned handle);
/* Continue an INVITE that received 401/407 using USIM AKA-derived RES (base64)
 * on the SAME Call-ID/From tag. Returns false when not awaiting a challenge. */
bool ims_dialog_invite_auth(struct ims_dialog_engine *e, unsigned handle,
                            const char *realm, const char *nonce, const char *opaque,
                            const char *alg, const char *qop, const char *cnonce,
                            const char *res_b64, unsigned nonce_count);

#endif

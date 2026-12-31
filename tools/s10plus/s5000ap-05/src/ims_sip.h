/* SPDX-License-Identifier: GPL-2.0-only
 *
 * ims_sip.h — bounded SIP/IMS wire codec for TS 24.229 REGISTER and
 * TS 24.341 SMS-over-IP (SIP MESSAGE). Pure C, no PJSIP runtime dependency:
 * the build/parse primitives are independently testable and are the exact
 * message surface the native registration backend emits/consumes.
 *
 * These functions never perform a network I/O or claim registration success.
 * They only serialize/parse well-formed requests and challenges. RAND/AUTN
 * and RES/CK/IK are session secret material and are never logged.
 */
#ifndef NUXEL_IMS_SIP_H
#define NUXEL_IMS_SIP_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* RFC 2617 MD5 digest hex output (SIP digest doesn't truncate). */
struct ims_sip_digest_params {
    uint32_t nonce_count;
    const char *impu;      /* public identity (sip:...) */
    const char *realm;
    const char *nonce;     /* base64(RAND||AUTN) for AKA, server nonce otherwise */
    const char *cnonce;
    const char *method;    /* "REGISTER" / "MESSAGE" */
    const char *uri;       /* request-URI */
    const char *response;  /* base64(RES) from the SIM AUTHENTICATE result */
    const char *algorithm; /* challenged algorithm verbatim (AKAv1/MD5...) */
    const char *qop;       /* challenge qop: a value, or "none"/NULL = omit */
};

/* Serialize a privacy-safe REGISTER request. `pcscf` is the P-CSCF address;
 * `impu` the public identity; `impi` the derived private identity (username).
 * `port` is the local SIP port; `sec` is the ipsec-3gpp Security-Client
 * offer string (e.g. "ipsec-3gpp;alg=...;port-c=...;port-s=...") or NULL.
 * Returns bytes written, 0 on bounds error. Never includes RAND/AUTN or RES. */
size_t ims_sip_register_build(char *out, size_t cap,
                              const char *impu, const char *impi,
                              const char *pcscf, const char *local_ip,
                              uint16_t port, const char *sec_offer);
/* Same as ims_sip_register_build but advertises a real device +sip.instance
 * (RFC 5626) from a 15-digit IMEI when supplied/NUL-valid; otherwise a
 * syntactically valid all-zero URN is used. The IMEI is a device identifier,
 * never a secret; it is not logged. */
size_t ims_sip_register_build_ex(char *out, size_t cap,
                                 const char *impu, const char *impi,
                                 const char *pcscf, const char *local_ip,
                                 uint16_t port, const char *sec_offer,
                                 const char *imei);
/* Full variant: `cell_id` is a REAL E-UTRAN cell identity (hex string) for the
 * utran-cell-id-3gpp parameter, or NULL/"" when genuinely unavailable. When
 * NULL the parameter is OMITTED entirely (TS 24.229 7.2A.4 / RFC 3455 4.1):
 * a fabricated all-zero cell id must never be transmitted. */
size_t ims_sip_register_build_ex2(char *out, size_t cap,
                                  const char *impu, const char *impi,
                                  const char *pcscf, const char *local_ip,
                                  uint16_t port, const char *sec_offer,
                                  const char *imei, const char *cell_id);
/* Fullest variant: adds the serving PLMN (5 ASCII digits, e.g. "20408") so
 * utran-cell-id-3gpp can be emitted as (MCC||MNC)||ECI per TS 24.229 7.2A.2.
 * The parameter is emitted ONLY when BOTH home_plmn (5 digits) and a valid hex
 * cell_id are present; otherwise it is omitted (never fabricated/partial). */
size_t ims_sip_register_build_ex3(char *out, size_t cap,
                                  const char *impu, const char *impi,
                                  const char *pcscf, const char *local_ip,
                                  uint16_t port, const char *sec_offer,
                                  const char *imei, const char *cell_id,
                                  const char *home_plmn);
/* Adds a genuine serving TAC (utran-tac, TS 24.229 7.2A.2). Emitted only
 * with a valid 5-digit PLMN and 0<=utran_tac<=0xFFFF; pass -1 to omit. */
size_t ims_sip_register_build_ex4(char *out, size_t cap,
                                  const char *impu, const char *impi,
                                  const char *pcscf, const char *local_ip,
                                  uint16_t port, const char *sec_offer,
                                  const char *imei, const char *cell_id,
                                  const char *home_plmn, int utran_tac);
size_t ims_sip_register_build_ex6(char *out, size_t cap,
                                  const char *impu, const char *impi,
                                  const char *pcscf, const char *local_ip,
                                  uint16_t port, const char *sec_offer,
                                  const char *imei, const char *cell_id,
                                  const char *home_plmn, int utran_tac,
                                  const char *pub_impu, unsigned contact_expires);
/* Voice variant: same as ex6 but the Contact advertises the MMTel audio
 * service (`+g.3gpp.icsi-ref="urn%3Aurn-7%3A3gpp-service.ims.icsi.mmtel"`)
 * optionally alongside SMS-IP, and `Accept-Contact` states the ICSI for the
 * registration. Used ONLY when the native voice stack is live. */
size_t ims_sip_register_build_voice(char *out, size_t cap,
                                    const char *impu, const char *impi,
                                    const char *pcscf, const char *local_ip,
                                    uint16_t port, const char *sec_offer,
                                    const char *imei, const char *cell_id,
                                    const char *home_plmn, int utran_tac,
                                    const char *pub_impu, unsigned contact_expires,
                                    bool with_smsip, bool require_sec_agree);
/* Security-first initial REGISTER: adds `Require: sec-agree` +
 * `Proxy-Require: sec-agree` to a REGISTER that already carries a complete
 * ipsec-3gpp Security-Client offer. Used for P-CSCFs that reject a plaintext
 * initial REGISTER (480) before the AKA challenge (TS 33.203 7.1). */
size_t ims_sip_register_build_secure(char *out, size_t cap, const char *impu,
                                     const char *impi, const char *pcscf,
                                     const char *local_ip, uint16_t port,
                                     const char *sec_offer, const char *imei,
                                     const char *cell_id);
size_t ims_sip_register_build_secure_ex3(char *out, size_t cap,
                                         const char *impu, const char *impi,
                                         const char *pcscf, const char *local_ip,
                                         uint16_t port, const char *sec_offer,
                                         const char *imei, const char *cell_id,
                                         const char *home_plmn);
size_t ims_sip_register_build_secure_ex4(char *out, size_t cap,
                                         const char *impu, const char *impi,
                                         const char *pcscf, const char *local_ip,
                                         uint16_t port, const char *sec_offer,
                                         const char *imei, const char *cell_id,
                                         const char *home_plmn, int utran_tac);
/* Parse a 401/407 WWW-Authenticate challenge. Only AKAv1-MD5/AKAv2-MD5 and
 * qop=auth without integrity are accepted for IMS; MD5-only challenges are
 * rejected (IMS requires AKA). `nonce`/`realm`/`cnonce` are zero-terminated
 * outputs sized per caller. `nonce_raw` returns the decoded RAND||AUTN (32
 * bytes) when base64 is valid. */
bool ims_sip_challenge_parse(const char *hdr, size_t hdr_len,
                             char realm[64], char nonce[128], char qop[16],
                             char alg[24], char cnonce[16]);
/* Build the Authorization header after the SIM returns RES. Returns bytes
 * written (including trailing CRLF) or 0 on bounds error. Takes ownership of
 * none of the buffers. */
/* Optional Security-Server advertisement on a 401/407 (RFC 3329). When present
 * in the challenge and `sec_server` is non-NULL, the first ipsec-3gpp offer
 * is copied (bounded) so the UE can mirror it in a Security-Verify header and
 * install the matching IPsec SAs. Returns false if absent. */
bool ims_sip_security_server(const char *hdr, size_t hdr_len,
                             char *out, size_t outcap);

size_t ims_sip_authorization_build(char *out, size_t cap,
                                   const struct ims_sip_digest_params *p,
                                   bool is_aka);
/* Build a SIP MESSAGE carrying TS 24.011 RP-DATA as the binary body
 * application/vnd.3gpp.sms. `body`/`body_len` are the RP PDU from ims_sms. */
size_t ims_sip_message_build(char *out, size_t cap,
                             const char *impu, const char *to,
                             const char *from, const char *route_uri,
                             uint16_t tag, const void *body, size_t body_len);
/* Standards-compliant SIP MESSAGE builder (RFC 3261 / TS 24.341):
 *   - request-URI: `to` as given when it is a "sip:"/"tel:" URI; otherwise a
 *     raw E.164/MSISDN is encoded as "sip:<digits>@<home_domain>".
 *   - Via: real "SIP/2.0/UDP [<local_ip>]:<local_port>".
 *   - From with a tag + P-Preferred-Identity (UE-originated, NOT P-Asserted).
 *   - To without a tag; Route only when `route_uri` is a proper sip:/tel: URI
 *     with the ;lr flag (a bare host is wrapped as "sip:<host>;lr").
 * `home_domain` is the IMPU's host (used only to form a bare-number R-URI).
 * Returns bytes written, 0 on bounds error. Never logs the body. */
size_t ims_sip_message_build_ex(char *out, size_t cap,
                                const char *impu, const char *home_domain,
                                const char *to, const char *local_ip,
                                uint16_t local_port, const char *route_uri,
                                uint16_t tag, const void *body, size_t body_len);
/* Bounded parse of a SIPS response. Extracts the status class (1..6; 0 if the
 * datagram is not a SIPS response), the numeric status code (0 if absent), the
 * CSeq method token (up to 15 bytes; empty if absent) and the body length
 * (from Content-Length when present, else the bytes after the header
 * terminator). Only the request-correlating fields (code + CSeq method) are
 * surfaced; no identities, tags or bodies are retained. */
struct ims_sip_response {
    int      code;              /* 100..699, or 0 when not a SIPS response */
    char     cseq_method[16];   /* "MESSAGE"/"REGISTER"/..; empty if absent */
    uint32_t cseq;              /* CSeq number, for transaction matching */
    unsigned body_len;
    bool     have_content_length;
};
bool ims_sip_response_parse(const void *msg, size_t len, struct ims_sip_response *out);
/* Companion base64 helpers used by challenge/nonce framing. */
size_t ims_base64_encode(const uint8_t *in, size_t in_len, char *out, size_t cap);
bool   ims_base64_decode(const char *in, size_t in_len, uint8_t *out, size_t cap, size_t *out_len);
struct ims_sip_sms_request {
    char via[512],from[512],to[512],call_id[256];
    uint32_t cseq;
    const uint8_t *body;
    size_t body_len;
};
bool ims_sip_header(const void *msg,size_t n,const char *name,char *out,size_t cap);
/* RFC 3310 nonce grammar: base64(RAND||AUTN||server-data...), >=32 octets. */
bool ims_sip_nonce_valid(const char *nonce, size_t cap);
bool ims_sip_same_transaction(const void *request,size_t rn,const void *reply,size_t n);
bool ims_sip_sms_parse(const void *msg,size_t n,struct ims_sip_sms_request *r);
size_t ims_sip_sms_response(char *out,size_t cap,const struct ims_sip_sms_request *r,unsigned code);
/* ---------------------------------------------------------------------------
 * Voice / dialog message surface (VoLTE).
 *
 * The REGISTER/MESSAGE primitives above stay the SMS plane. These functions
 * add the INVITE-dialog request/response wire codec used by ims_dialog.c:
 * INVITE, ACK, CANCEL, BYE, PRACK, UPDATE, NOTIFY, OPTIONS, arbitrary response
 * status lines and bounded request/response parsing (Request-URI, method,
 * Call-ID, From/To tags, CSeq, Via branch, route set, Contact, Record-Route,
 * Allow/Supported/Require, Session-Expires, Content-Type and body).
 *
 * All parsers are bounded and allocation-free; bodies are never logged.
 * ------------------------------------------------------------------------- */
#define IMS_SIP_URI_MAX     256
#define IMS_SIP_TAG_MAX     96
#define IMS_SIP_BRANCH_MAX  96
#define IMS_SIP_CALLID_MAX  160
#define IMS_SIP_ADDR_MAX    256
#define IMS_SIP_VIAS_MAX    2048

struct ims_sip_vreq {
    char    method[16];             /* INVITE/ACK/...; empty if not a request */
    char    ruri[IMS_SIP_URI_MAX];  /* Request-URI as sent */
    char    call_id[IMS_SIP_CALLID_MAX];
    char    from[IMS_SIP_ADDR_MAX]; /* full From header value */
    char    to[IMS_SIP_ADDR_MAX];   /* full To header value */
    char    from_tag[IMS_SIP_TAG_MAX];
    char    to_tag[IMS_SIP_TAG_MAX];
    char    via[IMS_SIP_VIAS_MAX];  /* all Via values, in wire order */
    char    branch[IMS_SIP_BRANCH_MAX];
    uint32_t cseq;
    char    contact[IMS_SIP_ADDR_MAX];
    char    p_asserted[IMS_SIP_ADDR_MAX]; /* first P-Asserted-Identity value, if any
                                          * (trusted caller identity on IMS) */
    char    record_routes[IMS_SIP_VIAS_MAX]; /* complete response route chain */
    char    record_route[IMS_SIP_URI_MAX]; /* first entry, angle brackets stripped */
    /* Raw bytes exactly as received, when the caller captured them. RFC 3261
     * 8.2.6.2: a UAS copies the request header fields verbatim into its
     * response, so differential carriers may compare the bytes. */
    const void *raw;
    size_t  raw_len;
    char    session_expires[64];    /* verbatim Delta-Seconds value */
    char    content_type[96];
    const uint8_t *body;
    size_t  body_len;
    bool    is_response;
};

struct ims_sip_vreq_build {
    const char *method;             /* INVITE/ACK/CANCEL/BYE/PRACK/UPDATE/... */
    const char *ruri;               /* full sip:/tel: target */
    const char *impu;               /* local public identity (From) */
    const char *local_ip;           /* bind/contact address */
    uint16_t    local_port;
    uint16_t    advertised_port;    /* Contact/Via sent-by (0 = local_port) */
    const char *branch;             /* full "z9hG4bK..." token (no prefix) */
    const char *from_tag;           /* local tag (required) */
    const char *to_uri;             /* remote URI for To */
    const char *to_tag;             /* remote tag, NULL for initial requests */
    const char *call_id;
    uint32_t    cseq;
    /* Route set is given as up to `route_count` complete "sip:...;lr" entries
     * (no angle brackets). The first is the next hop. */
    const char *const *routes;
    unsigned    route_count;
    const char *contact;            /* Contact URI value, or NULL */
    const char *ppreferred;         /* P-Preferred-Identity URI, or NULL */
    const char *passerted;          /* P-Asserted-Identity URI, or NULL */
    const char *extra;              /* extra complete CRLF-terminated headers */
    const void *body;
    size_t      body_len;
    const char *content_type;
    const char *session_expires;    /* Delta-Seconds (requests) or NULL */
};

struct ims_sip_vresp_build {
    const struct ims_sip_vreq *request; /* when set, echo request headers verbatim */
    const char *via;                /* request Via chain, echoed verbatim */
    const char *source_ip;          /* packet source for Via received/rport */
    const char *impu;               /* local identity (To when no remote tag) */
    const char *local_ip;
    uint16_t    local_port;
    uint16_t    advertised_port;
    const char *branch;
    const char *from;               /* echoed From value */
    const char *to;                 /* remote To URI */
    const char *to_tag;             /* local tag to add/keep */
    const char *call_id;
    uint32_t    cseq;
    const char *cseq_method;
    const char *record_route;       /* verbatim Record-Route value, or NULL */
    const char *contact;            /* Contact URI value, or NULL */
    const char *extra;
    const void *body;
    size_t      body_len;
    const char *content_type;
    const char *session_expires;
    const char *rseq;               /* 100rel RSeq, or NULL */
    const char *require;            /* Require header value, or NULL */
    bool        supported_100rel;
};

/* RFC 3261 18.2.1 / RFC 3581: the transport peer address observed for the
 * request, used to add Via received/rport. Set from the protected socket
 * receive path before feeding the dialog engine. */
void ims_sip_set_rx_source(const char *ip);
const char *ims_sip_get_rx_source(void);

/* Format "<uri>;tag=<tag>" into `out` (typically From/To). Bounded. */
size_t ims_sip_addr_format(char *out, size_t cap, const char *uri, const char *tag);
/* Extract the tag parameter from a From/To header value ("<sip:x>;tag=abc"). */
bool   ims_sip_addr_tag(const char *addr, char *out, size_t cap);
/* Extract the URI inside angle brackets ("<sip:x>" -> "sip:x") or the whole
 * value up to the first ';' when unbracketed. */
bool   ims_sip_addr_uri(const char *addr, char *out, size_t cap);
/* Strip one pair of angle brackets from a URI/name-addr value. */
bool   ims_sip_unbracket(const char *in, char *out, size_t cap);
/* Session-Expires value (e.g. "1800;refresher=uac") -> Delta-Seconds, or 0. */
unsigned ims_sip_session_expires_seconds(const char *value);
/* True when `value` (colon-separated list, case-insensitive) contains token. */
bool   ims_sip_token_list_has(const char *value, const char *token);

size_t ims_sip_vreq_build(char *out, size_t cap, const struct ims_sip_vreq_build *b);
size_t ims_sip_vresp_build(char *out, size_t cap, unsigned code,
                           const char *reason, const struct ims_sip_vresp_build *b);
/* Bounded parse of a request (returns true) or response (is_response=true,
 * method empty). Only corrulating fields and the body pointer are surfaced. */
bool ims_sip_vparse(const void *msg, size_t len, struct ims_sip_vreq *out);
#endif

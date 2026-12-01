/* SPDX-License-Identifier: GPL-2.0-only
 * ims_sip_tr.c — native SIP/IMS transport + registration state machine.
 * See ims_sip_tr.h. Pure C, bounded, secret-safe.
 */
#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#include "ims_sip_tr.h"

#include "ims_sip.h"
#include "ims_sms.h"
#include "ims_security.h"

#include <string.h>
#include <strings.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/random.h>

#define SREG_TIMEOUT_MS   12000u
#define SREG_REFRESH_MS   3600000u   /* > 600s Registration expiry: refresh well inside */
#define SREG_ATTEMPT_LIMIT 4u
#define SREG_RETRY_MS      8000u

/* ---- helper: explicit wipe of secret material ---- */
static void wipe(void *p, size_t n)
{
    if (!p) return;
    volatile unsigned char *v = (volatile unsigned char *)p;
    while (n--) *v++ = 0;
}


bool ims_sip_tr_open(struct ims_sip_tr *t, const struct ims_sip_tr_cfg *cfg,
                     const struct ims_sip_tr_io *io, void *user,
                     const struct ims_sip_tr *prev)
{
    if (!t || !cfg || !cfg->impu || !cfg->impi || !cfg->pcscf || !cfg->local_ip)
        return false;
    if (cfg->port == 0 || cfg->pcscf_port == 0) return false;
    if (strlen(cfg->impu) >= IMS_SIP_TR_ID_MAX ||
        strlen(cfg->impi) >= IMS_SIP_TR_ID_MAX ||
        strlen(cfg->pcscf) >= IMS_SIP_TR_HOST_MAX ||
        strlen(cfg->local_ip) >= IMS_SIP_TR_HOST_MAX) return false;
    if (cfg->instance && strlen(cfg->instance)>=sizeof t->_instance) return false;
    if (cfg->sec_offer && strlen(cfg->sec_offer) >= sizeof t->_sec_offer) return false;
    /* The full REGISTER (offer list + headers + Authorization) must fit the
     * outbound buffer, or this transport can never send a request at all. */
    if (cfg->sec_offer && strlen(cfg->sec_offer) >
            IMS_SIP_TR_MAX_MSG - 1600u) return false;
    if (cfg->home_plmn && strlen(cfg->home_plmn) >= sizeof t->_home_plmn) return false;
    if (cfg->cell_id && strlen(cfg->cell_id) >= sizeof t->_cell_id) return false;
    /* Production reopens with prev == t. Save the hold before clearing t. */
    uint64_t hold=prev ? prev->next_action_ms : 0;
    unsigned waits=prev ? prev->retry_waits : 0;
    uint32_t retry=prev ? prev->retry_after_s : 0;
    bool sself = (prev && prev == t);   /* computed BEFORE the memset below */
    /* A self re-open (prev==t) means the same object is about to be zeroed:
     * save the in-flight challenge + transaction so the authenticated
     * REGISTER can still be dispatched by the caller's tick(). */
    bool auth_ready_carry = sself && prev->auth_ready;
    bool auth_ready_refresh_carry = sself && prev->auth_ready_refresh;
    /* A self re-open is the SAME logical transport epoch: it must NOT mint a
     * new Call-ID or reset CSeq, or a 401 challenge (recorded by the S-CSCF/
     * P-CSCF under the challenged Call-ID) could no longer be continued. Per
     * TS 24.229 5.1.1.5.1 step 4 the protected REGISTER MUST carry the SAME
     * Call-ID as the 401 reply. Carry the live transaction identity across a
     * prev==t re-open (RFC 3261 8.1.3.5). */
    char call_id_carry[64];
    uint32_t cseq_carry = sself ? prev->cseq : 0;
    if (sself) memcpy(call_id_carry, prev->call_id, sizeof call_id_carry);
    char realm_carry[sizeof t->realm], nonce_carry[sizeof t->nonce],
         qop_carry[sizeof t->qop], alg_carry[sizeof t->alg],
         cnonce_carry[sizeof t->cnonce], res_carry[sizeof t->res_b64],
         sec_server_carry[sizeof t->sec_server], assoc_carry[sizeof t->_assoc_impu];
    bool sec_server_valid_carry = sself && prev->sec_server_valid;
    uint32_t nonce_count_carry = sself ? prev->nonce_count : 0;
    unsigned expires_carry = sself ? prev->expires_s : 0;
    if (sself) {
        memcpy(realm_carry,prev->realm,sizeof realm_carry);
        memcpy(nonce_carry,prev->nonce,sizeof nonce_carry);
        memcpy(qop_carry,prev->qop,sizeof qop_carry);
        memcpy(alg_carry,prev->alg,sizeof alg_carry);
        memcpy(cnonce_carry,prev->cnonce,sizeof cnonce_carry);
        memcpy(res_carry,prev->res_b64,sizeof res_carry);
        memcpy(sec_server_carry,prev->sec_server,sizeof sec_server_carry);
        memcpy(assoc_carry,prev->_assoc_impu,sizeof assoc_carry);
    }
    memset(t, 0, sizeof *t);
    snprintf(t->_impu, sizeof t->_impu, "%s", cfg->impu);
    snprintf(t->_impi, sizeof t->_impi, "%s", cfg->impi);
    snprintf(t->_pcscf, sizeof t->_pcscf, "%s", cfg->pcscf);
    snprintf(t->_local_ip, sizeof t->_local_ip, "%s", cfg->local_ip);
    if (cfg->sec_offer) snprintf(t->_sec_offer, sizeof t->_sec_offer, "%s", cfg->sec_offer);
    if (cfg->cell_id && *cfg->cell_id) snprintf(t->_cell_id, sizeof t->_cell_id, "%s", cfg->cell_id);
    if (cfg->home_plmn && *cfg->home_plmn) snprintf(t->_home_plmn, sizeof t->_home_plmn, "%s", cfg->home_plmn);
    if(cfg->instance) snprintf(t->_instance,sizeof t->_instance,"%s",cfg->instance);
    t->cfg = *cfg;
    t->cfg.instance=t->_instance;
    t->cfg.impu = t->_impu;
    t->cfg.impi = t->_impi;
    t->cfg.pcscf = t->_pcscf;
    t->cfg.local_ip = t->_local_ip;
    t->cfg.sec_offer = cfg->sec_offer ? t->_sec_offer : NULL;
    t->cfg.cell_id = (cfg->cell_id && *cfg->cell_id) ? t->_cell_id : NULL;
    t->cfg.home_plmn = (cfg->home_plmn && *cfg->home_plmn) ? t->_home_plmn : NULL;
    t->cfg.utran_tac = cfg->utran_tac;
    /* D-REG-2: struct default is +g.3gpp.smsip = TRUE. A downstream
     * designated initializer (radiod) zero-inits every unset bool, so a
     * caller that only flips .mmtel_voice would silently DROP the SMS-over-IP
     * feature from the MMTel REGISTER, un-advertising the working SMS plane.
     * Normalize here so the documented default holds for every caller. */
    t->cfg.smsip = true;
    if (io) t->io = *io;
    t->user = user;
    t->phase = IMS_SIP_TR_IDLE;
    /* Preserve the challenged transaction's Call-ID and CSeq on a self
     * re-open ONLY when a real prior transaction exists. radiod passes
     * prev==&t even for the FIRST open (a zeroed g.sip_tr), so carrying an
     * empty carry verbatim would emit a REGISTER with an EMPTY Call-ID
     * (observed on the wire as "Call-ID: " / "branch=z9hG4bK-1"). In that
     * case mint a fresh random Call-ID exactly as a fresh open does. */
    if (sself && call_id_carry[0]) {
        memcpy(t->call_id, call_id_carry, sizeof t->call_id);
        t->cseq = cseq_carry;
    } else {
        uint8_t random[16];
        if(getentropy(random,sizeof random)) return false;
        for(unsigned i=0;i<sizeof random;i++) snprintf(t->call_id+2*i,3,"%02x",random[i]);
    }
    t->expires_s=3600; /* KPN Min-Expires is 3600s (1h): start at the registrar minimum to avoid a spurious 423 "Interval Too Brief" on the initial REGISTER (RFC 3261 10.2.1.1 default is also 3600). */
    /* Carry over a network-imposed hold so re-opening the bearer/socket does
     * NOT bypass a registrar Retry-After (the hold is absolute monotonic ms,
     * so it remains valid across the re-open). RES/digest material is never
     * carried: a new challenge is re-issued by the network. */
    if (prev) {
        t->next_action_ms = hold;
        t->retry_waits = waits;
        t->retry_after_s = retry;
        if (t->next_action_ms) t->phase = IMS_SIP_TR_RETRY_WAIT;
    }
    if (sself) {
        bool ready = auth_ready_carry;
        if (ready) {
            memcpy(t->realm,realm_carry,sizeof t->realm);
            memcpy(t->nonce,nonce_carry,sizeof t->nonce);
            memcpy(t->qop,qop_carry,sizeof t->qop);
            memcpy(t->alg,alg_carry,sizeof t->alg);
            memcpy(t->cnonce,cnonce_carry,sizeof t->cnonce);
            memcpy(t->res_b64,res_carry,sizeof t->res_b64);
            memcpy(t->sec_server,sec_server_carry,sizeof t->sec_server);
            t->sec_server_valid=sec_server_valid_carry;
            t->nonce_count=nonce_count_carry;
            t->expires_s=expires_carry;
            memcpy(t->_assoc_impu,assoc_carry,sizeof t->_assoc_impu);
            t->auth_ready=true;
            t->auth_ready_refresh=auth_ready_refresh_carry;
            t->auth_ready_reopened=true;
            t->phase=IMS_SIP_TR_CHALLENGED;
        }
    }
    return true;
}

void ims_sip_tr_close(struct ims_sip_tr *t)
{
    if (!t) return;
    wipe(t->nonce, sizeof t->nonce);
    wipe(t->res_b64, sizeof t->res_b64);
    wipe(t->qop, sizeof t->qop);
    wipe(t->cnonce, sizeof t->cnonce);
    wipe(t->sec_server, sizeof t->sec_server);
    t->sec_server_valid = false;
    wipe(t->scratch, sizeof t->scratch);
    wipe(t->_impu, sizeof t->_impu);
    wipe(t->_impi, sizeof t->_impi);
    wipe(t->_pcscf, sizeof t->_pcscf);
    wipe(t->_local_ip, sizeof t->_local_ip);
    wipe(t->_sec_offer, sizeof t->_sec_offer);
    wipe(t->_cell_id, sizeof t->_cell_id);
    wipe(t->_home_plmn, sizeof t->_home_plmn);
    t->scratch_len = 0;
    t->phase = IMS_SIP_TR_IDLE;
}

const char *ims_sip_tr_phase_name(enum ims_sip_tr_phase ph)
{
    static const char *const n[] = {
        "idle","register-sent","secure-register-sent","challenged","auth-sent",
        "registered","dereg-sent","refresh-sent","failed","retry-wait"
    };
    return (ph <= IMS_SIP_TR_RETRY_WAIT) ? n[ph] : "unknown";
}

bool ims_sip_tr_registered(const struct ims_sip_tr *t)
{
    return t && (t->phase == IMS_SIP_TR_REGISTERED ||
                 t->phase == IMS_SIP_TR_REFRESH_SENT);
}

enum ims_sip_tr_phase ims_sip_tr_phase(const struct ims_sip_tr *t)
{
    return t ? t->phase : IMS_SIP_TR_IDLE;
}

/* Diagnostic-only override of the P-CSCF signalling port used for the
 * PROTECTED REGISTER (post-401). 0 = use the configured P-CSCF port. It lets
 * one controlled experiment determine whether the network expects the
 * protected request on the RFC 3329 default port or on the discovered one,
 * without touching the offer/negotiation logic. Read once. */
static uint16_t protected_pcscf_port(const struct ims_sip_tr *t)
{
    static int cached = -1;
    if (cached < 0) {
        const char *v = getenv("NUXEL_IMS_PROTECTED_PCSCF_PORT");
        long k = (v && *v) ? strtol(v, NULL, 10) : 0;
        cached = (k > 0 && k <= 65535) ? (int)k : 0;
    }
    return cached ? (uint16_t)cached : t->cfg.pcscf_port;
}

static bool send_scratch(struct ims_sip_tr *t)
{
    if (!t->io.send || !t->scratch_len) return false;
    return t->io.send(t->scratch, t->scratch_len, t->user);
}

/* Send the already-built scratch datagram to an explicit P-CSCF port for
 * this datagram only; cfg is restored immediately afterwards. */
static bool send_scratch_port(struct ims_sip_tr *t, uint16_t port)
{
    if (!t->io.send || !t->scratch_len) return false;
    uint16_t saved = t->cfg.pcscf_port;
    t->cfg.pcscf_port = port;
    bool ok = t->io.send(t->scratch, t->scratch_len, t->user);
    t->cfg.pcscf_port = saved;
    return ok;
}

/* Replace bounded complete header lines in a codec-produced request. */
static bool replace_header(char *msg,size_t cap,const char *name,const char *value)
{
    char key[64];snprintf(key,sizeof key,"\r\n%s: ",name);
    char *a=strstr(msg,key),*b=a?strstr(a+2,"\r\n"):NULL;
    if(!a || !b) return false;
    a+=2;char line[512];int n=snprintf(line,sizeof line,"%s: %s",name,value);
    size_t tail=strlen(b);
    if(n<0 || (size_t)n>=sizeof line || (size_t)(a-msg)+n+tail>=cap) return false;
    memmove(a+n,b,tail+1);memcpy(a,line,(size_t)n);return true;
}

/* Ensure the Security-Client in the authenticated (protected) REGISTER is the
 * EXACT one carried by the challenged REGISTER.
 *
 * TS 24.229 5.1.1.5.1 step 4 (normative, UE procedures): "The UE shall also
 * insert the Security-Client header field that is identical to the
 * Security-Client header field that was included in the previous REGISTER
 * request (i.e. the REGISTER request that was challenged with the received
 * 401 (Unauthorized) response)."
 *
 * RFC 3329 2.3.1/2.3.2 has Security-Client carry the UAC's OWN security
 * parameters (the UE's SSAS SPIs/ports); Security-Server carries the P-CSCF's
 * OWN parameters, mirrored verbatim into Security-Verify. The earlier code
 * (a) put the *server's* SPIs/ports into Security-Client (a defect corrected
 * in Round 31), and then (b) narrowed the Security-Client to only the agreed
 * alg/ealg -- which changes the value the P-CSCF already matched against the
 * challenged request and is NOT "identical". The list of offered profiles is
 * the UE's capability statement; the ONE selected profile is conveyed by the
 * P-CSCF's Security-Server (Security-Verify). So we replay the captured,
 * byte-identical Security-Client value and do NOT re-serialise or narrow it.
 *
 * If no Security-Client was captured yet (e.g. an offline caller driving
 * auth without a prior send), fall back to the configured UE offer unchanged
 * (still the UE's own SPIs/ports, never the server's). */
static void apply_selected_security(struct ims_sip_tr *t, char *out, size_t cap)
{
    const char *scval = NULL;
    if (t->sec_client_sent_valid && t->sec_client_sent[0])
        scval = t->sec_client_sent;                 /* identical to challenged */
    else if (t->cfg.sec_offer && t->cfg.sec_offer[0])
        scval = t->cfg.sec_offer;                   /* UE's own offer, unchanged */
    if (!scval) return;
    size_t w = strlen(scval);
    if (w == 0 || w >= IMS_SIP_TR_SEC_OFFER_MAX) return;
    char *sc = strstr(out, "Security-Client: ");
    if (!sc) return;
    char *v = sc + strlen("Security-Client: ");
    char *le = strstr(v, "\r\n");
    if (!le) return;
    size_t tailn = strlen(le);
    if ((size_t)(v - out) + w + tailn < cap) {
        memmove(v + w, le, tailn + 1);
        memcpy(v, scval, w);
    }
}

/* Capture the exact "Security-Client: <value>" header value from a fully
 * built request so a later protected REGISTER can replay it verbatim
 * (TS 24.229 5.1.1.5.1 step 4). Returns true if captured. */
static bool capture_sec_client(struct ims_sip_tr *t, const char *msg, size_t len)
{
    char val[IMS_SIP_TR_SEC_OFFER_MAX];
    if (!ims_sip_header(msg, len, "Security-Client", val, sizeof val)) {
        t->sec_client_sent_valid = false;
        t->sec_client_sent[0] = 0;
        return false;
    }
    snprintf(t->sec_client_sent, sizeof t->sec_client_sent, "%s", val);
    t->sec_client_sent_valid = true;
    return true;
}

/* Build and send an (un)authenticated REGISTER. When `auth` is true, add the
 * Authorization header using the base64(RES) already stored. */
static bool send_register_mode(struct ims_sip_tr *t, bool auth, bool repeat);

static bool send_register(struct ims_sip_tr *t, bool auth)
{
    return send_register_mode(t, auth, false);
}

/* Build and send a REGISTER. `repeat` retransmits the CURRENT reg_request
 * byte-for-byte (same branch/CSeq) — required for retransmission on the
 * protected transaction; it never rebuilds with fresh fields. */
static bool send_register_mode(struct ims_sip_tr *t, bool auth, bool repeat)
{
    if (repeat) {
        if (!t->reg_request_len) return false;
        if (t->scratch_len != t->reg_request_len ||
            memcmp(t->scratch,t->reg_request,t->reg_request_len)) {
            if (t->reg_request_len > sizeof t->scratch) return false;
            memcpy(t->scratch,t->reg_request,t->reg_request_len);
            t->scratch_len=t->reg_request_len;
        }
        uint16_t pp = auth ? protected_pcscf_port(t) : t->cfg.pcscf_port;
        if (pp != t->cfg.pcscf_port) return send_scratch_port(t, pp);
        return send_scratch(t);
    }
    char out[IMS_SIP_TR_MAX_MSG];
    /* Route the REGISTER at the P-CSCF but use the IMPU domain as the SIP URI
     * target. The codec builds "REGISTER sip:<impu>"; we then compute the
     * Authorization from the same fields. */
    /* First (unauthenticated) REGISTER: when the caller has enabled
     * security-first, assert sec-agree + Security-Client so a P-CSCF that
     * requires IPsec from the first packet issues the 401 challenge. The
     * retransmit of the SAME registration (SECURE_REGISTER_SENT) keeps the
     * identical security surface. */
    bool secure_first = t->cfg.security_first &&
                        t->cfg.sec_offer && *t->cfg.sec_offer;
    /* Contact expiry follows the registration interval (capped at 24h), so
     * a renewal keeps the registered binding alive for the full period. */
    unsigned cexp = t->expires_s ? t->expires_s : 600u;
    if (cexp > 86400u) cexp = 86400u;
    /* TS 24.229 5.1.1.2.2 b)/c): when the REGISTER is protected by a
     * security association, the Contact hostport and Via sent-by MUST carry
     * the UE's PROTECTED SERVER PORT (port_us), not the client port. The
     * datagram still egresses from the bound client port (port_uc); only the
     * advertised address-of-record changes. The initial (unprotected)
     * REGISTER keeps the local signalling port. */
    uint16_t lport;
    if (auth && t->cfg.have_estab && t->cfg.estab_pport)
        lport = t->cfg.estab_pport;                 /* port_us for protected */
    else if (t->cfg.have_estab && t->cfg.estab_local_port)
        lport = t->cfg.estab_local_port;
    else
        lport = t->cfg.local_port ? t->cfg.local_port : t->cfg.port;
    if (!lport) return false;   /* never emit a :0 Contact/Via */
    const char *pub = t->_assoc_impu[0] ? t->_assoc_impu : NULL;
    size_t n;
    if (t->cfg.mmtel_voice) {
        n = ims_sip_register_build_voice(out, sizeof out,
              t->cfg.impu, t->cfg.impi, t->cfg.pcscf, t->cfg.local_ip,
              lport, t->cfg.sec_offer, t->cfg.instance, t->cfg.cell_id,
              t->cfg.home_plmn, t->cfg.utran_tac, pub, cexp,
              t->cfg.smsip, secure_first);
    } else {
        n = (secure_first
            ? ims_sip_register_build_secure_ex4(out, sizeof out,
                  t->cfg.impu, t->cfg.impi, t->cfg.pcscf, t->cfg.local_ip,
                  lport, t->cfg.sec_offer, t->cfg.instance, t->cfg.cell_id,
                  t->cfg.home_plmn, t->cfg.utran_tac)
            : ims_sip_register_build_ex6(out, sizeof out,
                  t->cfg.impu, t->cfg.impi, t->cfg.pcscf, t->cfg.local_ip,
                  lport, t->cfg.sec_offer, t->cfg.instance, t->cfg.cell_id,
                  t->cfg.home_plmn, t->cfg.utran_tac, pub, cexp));
    }
    (void)pub;
    if (n == 0) return false;
    out[n]=0;
    char value[512];uint32_t seq=++t->cseq;
    /* RFC 3261 8.1.3.5: the authenticated REGISTER continues the SAME
     * registration transaction as the challenged request -> SAME Call-ID and
     * CSeq+1. Always derive from THIS FSM's own call_id/cseq; cfg.estab_* is
     * radiod's single-refresh-slot and must never override it (that made the
     * refresh/reauth REGISTER reuse a stale Call-ID while Via kept the live
     * one, so the registrar replies were uncorrelatable). */
    if (auth && t->reg_request_len) {
        char last[64]; uint32_t base = 0;
        if (ims_sip_header(t->reg_request,t->reg_request_len,"CSeq",last,sizeof last))
            base = (uint32_t)strtoul(last,NULL,10);
        if (base && seq <= base) seq = t->cseq = base + 1;
    }
    snprintf(value,sizeof value,"%s",t->call_id);
    if(!replace_header(out,sizeof out,"Call-ID",value)) return false;
    snprintf(value,sizeof value,"%u REGISTER",seq);
    if(!replace_header(out,sizeof out,"CSeq",value)) return false;
    snprintf(value,sizeof value,"SIP/2.0/UDP %s%s%s:%u;branch=z9hG4bK%s-%u",
        strchr(t->cfg.local_ip,':')?"[":"",t->cfg.local_ip,
        strchr(t->cfg.local_ip,':')?"]":"",(unsigned)lport,t->call_id,seq);
    if(!replace_header(out,sizeof out,"Via",value)) return false;
    if (auth) apply_selected_security(t, out, sizeof out);
    /* Rewrite the Contact expiry. The feature list may or may not include
     * +g.3gpp.smsip (MMTel-only contacts exist), so locate ";expires=" in the
     * Contact header rather than assuming the SMS tag precedes it. */
    char *contact=strstr(out,"\r\nContact: ");
    char *expiry=contact?strstr(contact,";expires="):NULL;
    if(!expiry) return false;
    expiry += strlen(";expires=");
    { size_t dlen=strcspn(expiry,"\r\n");
      char seconds[16];int en=snprintf(seconds,sizeof seconds,"%u",t->expires_s);
      size_t remaining=strlen(expiry+dlen);
      if(en<0 || (size_t)(expiry-out)+(size_t)en+remaining>=sizeof out) return false;
      memmove(expiry+en,expiry+dlen,remaining+1);memcpy(expiry,seconds,(size_t)en); }
    n=strlen(out);
    /* Insert complete header lines before Content-Length, never concatenate
     * them onto the previous value. Digest URI must equal the Request-URI. */
    char *uri_start=out+strlen("REGISTER ");
    char *uri_end=strchr(uri_start,' ');
    char *tail=strstr(out,"Content-Length:");
    if (!uri_end || !tail || uri_end-uri_start>=256) return false;
    char uri[256]; size_t un=(size_t)(uri_end-uri_start);
    memcpy(uri,uri_start,un);uri[un]=0;
    char authhdr[IMS_SIP_TR_MAX_MSG]; size_t alen;
    if (auth) {
        struct ims_sip_digest_params d = {
            .impu=t->cfg.impi, .realm=t->realm, .nonce=t->nonce,
            .cnonce=t->cnonce, .method="REGISTER", .uri=uri,
            .response=t->res_b64, .nonce_count=++t->nonce_count,
            .algorithm=t->alg, .qop=t->qop
        };
        alen=ims_sip_authorization_build(authhdr,sizeof authhdr,&d,true);
        if (!alen) return false;
        if (t->sec_server_valid && t->sec_server[0]) {
            int w=snprintf(authhdr+alen,sizeof authhdr-alen,
                           "Security-Verify: %s\r\n",t->sec_server);
            if (w<=0 || (size_t)w>=sizeof authhdr-alen) return false;
            alen+=(size_t)w;
        }
    } else {
        /* TS24.229 5.1.1.2.2(a), empty initial AKA credentials. */
        int w=snprintf(authhdr,sizeof authhdr,
            "Authorization: Digest username=\"%s\", realm=\"%s\", uri=\"%s\", nonce=\"\", response=\"\"\r\n",
            t->cfg.impi,uri+4,uri);
        if (w<=0 || (size_t)w>=sizeof authhdr) return false;
        alen=(size_t)w;
    }
    size_t head=(size_t)(tail-out);

    memcpy(t->scratch,out,head);
    memcpy(t->scratch+head,authhdr,alen);
    memcpy(t->scratch+head+alen,tail,n-head);
    t->scratch_len=(unsigned)(n+alen);
    memcpy(t->reg_request,t->scratch,t->scratch_len);
    t->reg_request_len=t->scratch_len;
    /* Capture the challenged (unauthenticated initial / secure-first) request's
     * Security-Client verbatim so the protected REGISTER that answers a 401
     * replays the IDENTICAL value (TS 24.229 5.1.1.5.1 step 4). Only the
     * non-auth build updates it; the auth build must NOT overwrite the value
     * the P-CSCF already matched against the challenged request. */
    if (!auth) capture_sec_client(t, (const char *)t->reg_request, t->reg_request_len);
    wipe(authhdr,sizeof authhdr);
    wipe(out, sizeof out);
    if (auth) {
        /* Diagnostic: NUXEL_IMS_PROTECTED_PCSCF_PORT retargets ONLY the
         * protected REGISTER; the default equals cfg.pcscf_port. */
        uint16_t pp = protected_pcscf_port(t);
        if (pp != t->cfg.pcscf_port) return send_scratch_port(t, pp);
    }
    return send_scratch(t);
}

/* Abandon the current authentication and send a NEW initial REGISTER with a
 * NEW Call-ID (TS 24.229 5.1.1.5.1 step 3: when the Security-Server parameters
 * needed to set up the SAs are not usable). Bounded by the caller's normal
 * retry accounting; never installs an SA. */
static bool sip_tr_restart_fresh(struct ims_sip_tr *t)
{
    uint8_t random[16];
    if (getentropy(random, sizeof random)) return false;
    for (unsigned i = 0; i < sizeof random; i++)
        snprintf(t->call_id + 2*i, 3, "%02x", random[i]);
    t->cseq = 0;
    t->nonce_count = 0;
    t->sec_server_valid = false;
    t->sec_server[0] = 0;
    t->sec_challenge_unusable = false;
    t->auth_ready = false;
    wipe(t->res_b64, sizeof t->res_b64);
    /* A fresh initial REGISTER re-challenges; the SA installer is never
     * invoked because the FSM only reaches CHALLENGED with a usable offer. */
    if (!send_register(t, false)) return false;
    t->phase = (t->cfg.security_first && t->cfg.sec_offer && *t->cfg.sec_offer)
                   ? IMS_SIP_TR_SECURE_REGISTER_SENT : IMS_SIP_TR_REGISTER_SENT;
    t->attempt = 0;
    return true;
}

bool ims_sip_tr_start(struct ims_sip_tr *t)
{
    if (!t || t->phase != IMS_SIP_TR_IDLE) return false;
    /* A carried-over hold must still be respected: never send early. */
    if (t->next_action_ms) return false;
    if (!send_register(t, false)) return false;
    t->phase = (t->cfg.security_first && t->cfg.sec_offer && *t->cfg.sec_offer)
                   ? IMS_SIP_TR_SECURE_REGISTER_SENT : IMS_SIP_TR_REGISTER_SENT;
    t->attempt = 0;
    t->deadline_ms = 0; /* set by the caller's tick on transition; fill here too */
    return true;
}

/* Bounded backstop: force one immediate retry from RETRY_WAIT. See header. */
enum ims_sip_tr_phase ims_sip_tr_retry_now(struct ims_sip_tr *t)
{
    if (!t || t->phase != IMS_SIP_TR_RETRY_WAIT) return t ? t->phase : IMS_SIP_TR_IDLE;
    if (t->retry_waits >= 8u) { t->phase = IMS_SIP_TR_FAILED; return t->phase; }
    t->retry_waits++;
    t->attempt = 0;
    t->deadline_ms = 0;
    t->next_action_ms = 0;
    if (!send_register(t, false)) { t->phase = IMS_SIP_TR_FAILED; return t->phase; }
    t->phase = (t->cfg.security_first && t->cfg.sec_offer && *t->cfg.sec_offer)
                   ? IMS_SIP_TR_SECURE_REGISTER_SENT : IMS_SIP_TR_REGISTER_SENT;
    return t->phase;
}

/* ---- response line + header parsing (bounded) ---- */
static int sip_status(const uint8_t *msg, size_t len)
{
    /* "SIP/2.0 <code> <reason>\r\n" */
    if (!msg || len < 12) return 0;
    if (memcmp(msg, "SIP/2.0 ", 8) != 0) return 0;
    const uint8_t *p = msg + 8;
    if (p[0] < '1' || p[0] > '6' ||
        p[1] < '0' || p[1] > '9' || p[2] < '0' || p[2] > '9') return 0;
    int code = (p[0]-'0')*100 + (p[1]-'0')*10 + (p[2]-'0');
    return code;
}

/* Find a header by name (case-sensitive per codec convention), return a
 * pointer to the value (after ": ") and set *vlen. Bounded, returns NULL if
 * absent. */
static const uint8_t *header(const uint8_t *msg, size_t len, const char *name,
                             size_t *vlen)
{
    size_t nlen = strlen(name);
    if (len < nlen + 2) return NULL;
    const uint8_t *p = msg;
    const uint8_t *end = msg + len;
    /* Skip the response line (first CRLF). */
    const uint8_t *line_end = memchr(p, '\n', (size_t)(end-p));
    if (!line_end) return NULL;
    p = line_end + 1;
    while (p + nlen + 1 < end) {
        const uint8_t *le = memchr(p, '\n', (size_t)(end-p));
        if (!le) break;
        /* line = p .. le (exclusive of CR). */
        size_t llen = (size_t)(le - p);
        if (llen >= nlen + 1 && p[nlen] == ':' &&
            strncasecmp((const char *)p, name, nlen) == 0) {
            const uint8_t *v = p + nlen + 1;
            while (v < le && (*v == ' ' || *v == '\t')) v++;
            size_t vl = (size_t)(le - v);
            /* strip trailing CR */
            if (vl && v[vl-1] == '\r') vl--;
            if (vl && v[vl-1] == ' ') vl--;
            if (vlen) *vlen = vl;
            return v;
        }
        p = le + 1;
    }
    return NULL;
}

static bool nonce_and_realm(struct ims_sip_tr *t, const uint8_t *msg, size_t len)
{
    /* RFC 3261 7.3.1: a header value may be FOLDED across multiple physical
     * lines whose continuations begin with SP/HTAB. The live KPN P-CSCF
     * sends exactly that ("Digest realm=...,\r\n   nonce=...,..."), so the
     * value must be UNFOLDED (CRLF+WS -> single SP) before parameter parsing,
     * otherwise only "realm" would survive. */
    size_t vlen = 0;
    const uint8_t *v = header(msg, len, "WWW-Authenticate", &vlen);
    if (!v) v = header(msg, len, "Proxy-Authenticate", &vlen);
    if (!v) return false;
    /* Unfold the complete (possibly multi-line) header value in place into a
     * bounded buffer, including following continuation lines. */
    char hdr[768]; size_t hn = 0;
    const uint8_t *p = v;
    const uint8_t *end = msg + len;
    bool first_line = true;
    while (p < end) {
        const uint8_t *le = memchr(p, '\n', (size_t)(end - p));
        if (!le) break;
        const uint8_t *ls = p;
        size_t ll = (size_t)(le - ls);
        if (ll && ls[ll-1] == '\r') ll--;
        if (!first_line) {
            /* Continuation iff the physical line starts with SP/HTAB. */
            if (ll == 0 || (ls[0] != ' ' && ls[0] != '\t')) break;
        }
        if (hn + ll + 2 >= sizeof hdr) { wipe(hdr,sizeof hdr); return false; }
        if (hn) hdr[hn++] = ' ';
        size_t k = 0;
        while (k < ll && (ls[k] == ' ' || ls[k] == '\t')) k++;   /* leading WS */
        size_t ke = ll;
        while (ke > k && (ls[ke-1] == ' ' || ls[ke-1] == '\t')) ke--; /* trailing WS */
        if (!first_line && ke == k) break;               /* empty continuation */
        memcpy(hdr + hn, ls + k, ke - k); hn += ke - k;
        first_line = false;
        p = le + 1;
    }
    hdr[hn] = 0;
    vlen = hn;

    char realm[IMS_SIP_TR_REALM_MAX], nonce[IMS_SIP_TR_NONCE_MAX];
    char qop[16], alg[24], cnonce[24];
    if (!ims_sip_challenge_parse(hdr, vlen, realm, nonce, qop, alg, cnonce))
        return false;
    /* The codec accepts exactly AKAv1-MD5 / AKAv2-MD5 (IMS AKA); keep the
     * FSM agreeing with it and store the challenged algorithm verbatim so the
     * Authorization echoes it rather than assuming AKAv1. */
    if (strcmp(alg, "AKAv1-MD5") != 0 && strcmp(alg, "AKAv2-MD5") != 0)
        return false;
    /* RFC 3310 nonce grammar: base64(RAND||AUTN||server-data...). The USIM
     * bridge needs at least 32 decoded octets; reject anything else before a
     * pending AKA is armed (a malformed challenge must not loop). */
    if (!ims_sip_nonce_valid(nonce, IMS_SIP_TR_NONCE_MAX)) return false;
    t->nonce_count=0;
    wipe(t->res_b64,sizeof t->res_b64);
    memcpy(t->realm, realm, sizeof t->realm);
    memcpy(t->nonce, nonce, sizeof t->nonce);
    /* qop is OPTIONAL; "none" tells the builder to omit nc/cnonce/qop. */
    if (qop[0]) memcpy(t->qop, qop, sizeof t->qop);
    else snprintf(t->qop,sizeof t->qop,"none");
    memcpy(t->alg, alg, sizeof t->alg);
    memcpy(t->cnonce, cnonce, sizeof t->cnonce);
    t->auth_deadline_ms = 0;
    /* RFC 3329: capture the P-CSCF's Security-Server ipsec-3gpp offer so the
     * authenticated REGISTER can mirror it (Security-Verify) and the caller
     * can install the matching SAs. Absent Security-Server is not fatal: the
     * network may secure the access leg differently (e.g. TLS). */
    size_t svlen = 0;
    const uint8_t *sv = header(msg, len, "Security-Server", &svlen);
    t->sec_server_valid = false;
    t->sec_server[0] = 0;
    if (sv && svlen) {
        /* RFC 3329 2.3.2: the UE's Security-Verify MUST mirror the server's
         * Security-Server mechanism EXACTLY, including q= (e.g. "q=0.1") and
         * its internal spacing -- it is a replay of the negotiated offer, not
         * a re-serialisation. Keep the verbatim ipsec-3gpp token the P-CSCF
         * advertised as the canonical value; the parsed SPIs/ports below are
         * only the independent view used by the SA installer. Only leading
         * OWS (RFC 7230) around the token is trimmed. */
        char svh[480];
        if (svlen < sizeof svh) {
            memcpy(svh, sv, svlen);
            svh[svlen] = 0;
            char *b = svh;
            while (*b == ' ' || *b == '\t' || *b == ',') b++;
            char *e = b + strlen(b);
            while (e > b && (e[-1] == ' ' || e[-1] == '\t')) *--e = 0;
            if (!strncmp(b, "ipsec-3gpp", 10) && strlen(b) < sizeof t->sec_server) {
                /* Detect a degenerate (unusable) ipsec-3gpp offer: an
                 * advertised SPI of 0 is reserved (RFC 4303 3.1) and can
                 * never be a working peer inbound SA. The live KPN P-CSCF
                 * intermittently returns "spi-c=1; spi-s=0"; installing an SA
                 * with spi-s=0 yields a protected REGISTER the peer cannot
                 * decode. TS 24.229 5.1.1.5.1 step 3 says abandon this auth
                 * and send a new REGISTER with a NEW Call-ID. We keep the
                 * verbatim value only when it is usable. */
                struct ims_security_offer parsed;
                if (ims_security_parse(b, &parsed) &&
                    parsed.spi_c != 0 && parsed.spi_s != 0) {
                    snprintf(t->sec_server, sizeof t->sec_server, "%s", b);
                    t->sec_server_valid = true;
                    t->sec_challenge_unusable = false;
                } else if (ims_security_parse(b, &parsed)) {
                    /* Parsed but degenerate SPI(s): unusable challenge. */
                    t->sec_challenge_unusable = true;
                    /* Keep the verbatim token so the retry (a new initial
                     * REGISTER) starts clean; sec_server_valid stays false so
                     * no SA is installed / Security-Verify not emitted. */
                }
            }
        }
    }
    /* The nonce for AKA is base64(RAND||AUTN). Decode to hand RAND/AUTN to the
     * legitimate USIM AKA path (iil_auth.c). We do NOT store the raw here. */
    return true;
}

/* Parse Retry-After (delta-seconds, RFC 3261 20.38). Bounded 0..86400;
 * returns 0 if absent/unparseable so the caller falls back to its default. */
static uint32_t retry_after_seconds(const uint8_t *msg, size_t len)
{
    size_t vlen = 0;
    const uint8_t *v = header(msg, len, "Retry-After", &vlen);
    if (!v || vlen == 0) return 0;
    uint32_t secs = 0;
    for (size_t i = 0; i < vlen && i < 10; i++) {
        if (v[i] < '0' || v[i] > '9') break;
        secs = secs * 10u + (uint32_t)(v[i] - '0');
    }
    if (secs > 86400u) secs = 86400u;
    return secs;
}

void ims_sip_tr_auth_timeout(struct ims_sip_tr *t, uint64_t now_ms)
{
    if (!t || t->phase != IMS_SIP_TR_CHALLENGED) return;
    if (!t->auth_deadline_ms) {
        t->auth_deadline_ms = now_ms + SREG_TIMEOUT_MS;
        return;
    }
    if (now_ms < t->auth_deadline_ms) return;
    /* USIM result never arrived: retire the challenge so the caller can
     * re-issue a fresh, correlated REGISTER instead of looping. */
    wipe(t->res_b64, sizeof t->res_b64);
    t->auth_deadline_ms = 0;
    t->phase = IMS_SIP_TR_FAILED;
}

/* D-REG-4: is this 401 a challenge for the registration-acquisition Call-ID
 * whose 200 we have already processed? The initial 401 is answered by the
 * authenticated REGISTER (same Call-ID, CSeq+1); the 200 completes that
 * registration. ANY 401 carrying that Call-ID (replayed, duplicate, stale
 * branch, or an over-eager re-challenge) must not re-open the registration.
 * A genuine refresh uses the SAME Call-ID but is only accepted while the FSM
 * is REFRESH_SENT (a transaction WE started and are awaiting). At REGISTERED
 * an unsolicited 401 is by definition not a response to anything in flight. */
static bool stale_registration_challenge(const struct ims_sip_tr *t,
                                         const uint8_t *msg, size_t len)
{
    if (!t->last_401_call_id[0]) return false;
    char cid[64] = {0};
    if (!ims_sip_header(msg, len, "Call-ID", cid, sizeof cid)) return false;
    return strcmp(cid, t->last_401_call_id) == 0;
}

void ims_sip_tr_feed(struct ims_sip_tr *t, const uint8_t *msg, size_t len)
{
    if (!t || !msg || len == 0) return;
    int code = sip_status(msg, len);
    if (code == 0) return;
    /* D-REG-4: a byte-identical duplicate of the FINAL 401 that answered a
     * registration we already hold (REGISTERED) is an old retransmission from
     * before the 200 completed the transaction. Dropping it is mandatory: in
     * production this 401 sits queued behind the 200, the next tick sends a
     * new REGISTER (overwriting reg_request), and the drain would otherwise
     * reprocess it as a fresh challenge (new branch, refresh_ms=0) -> the
     * confirmed registration was orphaned and silently lapsed at grant
     * expiry. A byte-identical REGISTER re-auth challenge cannot occur: every
     * genuine challenge answers a NEW transaction (different branch). */
    if (getenv("NUXEL_TR_DBG") && code == 401) {
        char c1[128]={0},c2[128]={0};
        ims_sip_header(t->last_401,t->last_401_len,"CSeq",c1,sizeof c1);
        ims_sip_header(msg,len,"CSeq",c2,sizeof c2);
        fprintf(stderr,"ENTER ph=%d l401=%u same_last=%d L=[%s] M=[%s]\n",(int)t->phase,(unsigned)t->last_401_len,
            t->last_401_len?(int)ims_sip_same_transaction(t->last_401,t->last_401_len,msg,len):-1,c1,c2);
    }
    if ((code == 401 || code == 407) && t->phase == IMS_SIP_TR_REGISTERED &&
        stale_registration_challenge(t, msg, len)) {
        /* Same Call-ID/CSeq/Via-branch as the challenge that was answered by
         * the 200 we hold: an old retransmission, not a new challenge. The
         * 200 had already completed it, so it MUST NOT be reprocessed. */
        t->stale_401_dropped++;
        return;
    }
    /* Retain the challenge header block verbatim (bounded to end-of-headers)
     * so its duplicate can be recognised later. Done before the size guard:
     * a challenge carrying a long unprotected Authentication-Info or padding
     * tail can exceed MAX_REPLY while its header block still fits. */
    if ((code == 401 || code == 407) &&
        (t->phase == IMS_SIP_TR_REGISTER_SENT ||
         t->phase == IMS_SIP_TR_SECURE_REGISTER_SENT ||
         t->phase == IMS_SIP_TR_AUTH_SENT ||
         t->phase == IMS_SIP_TR_REFRESH_SENT)) {
        size_t keep = len;
        for (size_t i = 0; i + 4 <= len; i++) {
            if (msg[i] == '\r' && msg[i+1] == '\n' &&
                msg[i+2] == '\r' && msg[i+3] == '\n') {
                keep = i + 4;
                break;
            }
        }
        if (keep <= sizeof t->last_401) {
            memcpy(t->last_401, msg, keep);
            t->last_401_len = (uint16_t)keep;
            (void)ims_sip_header(t->reg_request, t->reg_request_len, "Call-ID",
                                 t->last_401_call_id, sizeof t->last_401_call_id);
            (void)ims_sip_header(t->reg_request, t->reg_request_len, "CSeq",
                                 t->last_401_cseq, sizeof t->last_401_cseq);
        } else {
            t->last_401_len = 0;
        }
    }
    if (len > IMS_SIP_TR_MAX_REPLY) return;
    bool same = ims_sip_same_transaction(t->reg_request,t->reg_request_len,msg,len);
    if (!same) {
        /* D-REG-4 (live drain-order defect): replies are read a tick later.
         * When sip_tr_recv() drains after the tick has already sent the next
         * period's REGISTER, a 401 that answered the COMPLETED (200-processed)
         * challenge carries a stale branch/CSeq and no longer matches
         * reg_request. Reprocessing it set REFRESH_SENT + refresh_ms=0 and
         * orphaned the confirmed registration (next refresh from IDLE was
         * never restarted -> silent lapse at grant expiry). It matches the
         * retained challenge transaction, so it is the same 401 replay the
         * REGISTERED-only guard above handles. */
        if ((code == 401 || code == 407) &&
            t->phase == IMS_SIP_TR_REGISTERED &&
            stale_registration_challenge(t, msg, len)) {
            t->stale_401_dropped++;
            return;
        }
        /* D-REG-5: an unmatched 401 is a challenge to a transaction this FSM
         * does not own (already answered, or an SMS MESSAGE). Ignoring it is
         * correct and safe. */
        return;
    }
    /* D-REG-4 matched-path guard: a replayed 401 for the challenge this
     * transaction already completed (200 processed) must never re-open the
     * registration; REGISTERED (and a granted refresh) is final for it. */
    if (t->phase == IMS_SIP_TR_REGISTERED &&
        (code == 401 || code == 407) && stale_registration_challenge(t, msg, len)) {
        t->stale_401_dropped++;
        return;
    }
    switch (t->phase) {
    case IMS_SIP_TR_REGISTER_SENT:
    case IMS_SIP_TR_SECURE_REGISTER_SENT:
    case IMS_SIP_TR_AUTH_SENT:
    case IMS_SIP_TR_REFRESH_SENT:
        if (code == 401 || code == 407) {
            if (nonce_and_realm(t, msg, len)) {
                if (t->sec_challenge_unusable) {
                    /* The challenge's ipsec-3gpp SPIs are unusable (e.g. a
                     * spi of 0). Do NOT enter CHALLENGED (which would install
                     * a broken SA and run AKA for nothing); abandon this
                     * authentication and send a fresh initial REGISTER with a
                     * NEW Call-ID so the P-CSCF issues a usable challenge.
                     * Bounded: after a few consecutive unusable challenges,
                     * give up so a persistently-degenerate P-CSCF cannot loop. */
                    t->sec_challenge_unusable = false;
                    if (++t->unusable_retries > 5u) {
                        t->phase = IMS_SIP_TR_FAILED;
                    } else if (!sip_tr_restart_fresh(t)) {
                        t->phase = IMS_SIP_TR_FAILED;
                    }
                    break;
                }
                t->unusable_retries = 0;   /* usable challenge: reset the bound */
                /* Coming from REFRESH_SENT the prior registration is still
                 * within its granted lifetime: remember that so the reauth
                 * REGISTER restores REGISTERED, and so a failed reauth does
                 * not falsely report deregistration. */
                t->refreshing = (t->refreshing || t->phase == IMS_SIP_TR_REFRESH_SENT);
                t->phase = IMS_SIP_TR_CHALLENGED;
                t->deadline_ms = 0;
                /* Arm the bounded USIM-result window; tick() will fail the
                 * challenge if it elapses without RES. (Cancelled by auth().) */
                t->auth_deadline_ms = t->now_ms ? t->now_ms + SREG_TIMEOUT_MS : 0;
                /* The caller must now obtain RES via the legitimate USIM AKA
                 * (this module never performs SIM access). */
            } else {
                t->phase = IMS_SIP_TR_FAILED;
            }
        } else if (code >= 200 && code < 300) {
            char associated[512];
            t->_public_impu[0]=0;t->_service_route[0]=0;
            if(ims_sip_header(msg,len,"P-Associated-URI",associated,sizeof associated)) {
                char *a=strchr(associated,'<'),*b=a?strchr(a+1,'>'):NULL;
                if(a && b && b>a+1 && (size_t)(b-a-1)<sizeof t->_public_impu) {
                    memcpy(t->_public_impu,a+1,(size_t)(b-a-1));t->_public_impu[b-a-1]=0;
                }
            }
            (void)ims_sip_header(msg,len,"Service-Route",t->_service_route,sizeof t->_service_route);
            char expiry[1024];unsigned seconds=0;
            if(ims_sip_header(msg,len,"Contact",expiry,sizeof expiry)) {
                char *e=strstr(expiry,"expires=");if(e) seconds=(unsigned)strtoul(e+8,NULL,10);
            }
            if(!seconds && ims_sip_header(msg,len,"Expires",expiry,sizeof expiry))
                seconds=(unsigned)strtoul(expiry,NULL,10);
            if(!seconds || seconds>86400) {t->phase=IMS_SIP_TR_FAILED;break;}
            /* NETWORK-GRANTED lifetime is authoritative: refresh at 80% of
             * it, and let the caller size security SAs from the same value. */
            t->refresh_ms=t->now_ms+(uint64_t)seconds*800u;
            t->deadline_ms=0;
            t->auth_deadline_ms=0;
            t->phase = IMS_SIP_TR_REGISTERED;
            t->refreshing = false;
            t->retry_waits = 0;
            t->next_action_ms = 0;
            if (t->_public_impu[0])
                snprintf(t->_assoc_impu,sizeof t->_assoc_impu,"%s",t->_public_impu);
        } else if (code == 480 || code == 503) {
            bool was_refresh = t->refreshing;
            t->refreshing = false;
            /* "Temporarily Unavailable" from the registrar (typically with
             * Retry-After). This is a service-unavailability response, NOT a
             * definitive subscription/permanent failure: honor the interval
             * and try a fresh REGISTER afterwards (bounded). */
            t->retry_after_s = retry_after_seconds(msg, len);
            if (t->retry_after_s == 0) t->retry_after_s = 180u;
            t->deadline_ms = 0;   /* tick schedules from now */
            t->next_action_ms = 0; /* tick fills the ABSOLUTE hold */
            /* A rejected REFRESH does not invalidate the still-valid prior
             * registration. Keep REGISTERED; schedule a new refresh attempt
             * before the granted lifetime runs out (see tick()). */
            t->phase = was_refresh ? IMS_SIP_TR_REGISTERED
                                   : IMS_SIP_TR_RETRY_WAIT;
            if (was_refresh) {
                uint64_t ra = (uint64_t)t->retry_after_s * 1000u;
                uint64_t now = t->now_ms;
                uint64_t remain = t->refresh_ms > now ? t->refresh_ms - now : 0;
                uint64_t step = ra < remain ? ra : remain;
                t->refresh_ms = now + step;
                if (t->refresh_ms < now + 1000u) t->refresh_ms = now + 1000u;
            }
        } else if(code==423) {
            char min[16];uint32_t secs=0;bool valid=ims_sip_header(msg,len,"Min-Expires",min,sizeof min);
            bool was_refresh = t->refreshing;
            if(valid) for(const char *c=min;*c;c++) {
                if(*c<'0'||*c>'9'||secs>8640) {valid=false;break;}
                secs=secs*10+(unsigned)(*c-'0');
            }
            if(!valid || secs<=t->expires_s || secs>86400 || ++t->attempt>2) {
                if (was_refresh) {
                    /* A refresh rejected for interval reasons cannot have
                     * invalidated the prior registration; fail the refresh
                     * attempt only, retry before expiry. */
                    t->refreshing=false;
                    t->phase=IMS_SIP_TR_REGISTERED;
                    t->refresh_ms=t->now_ms+60000u;
                } else t->phase=IMS_SIP_TR_FAILED;
                break;
            }
            t->expires_s=secs;
            if(!send_register(t,t->res_b64[0]!=0)) t->phase=IMS_SIP_TR_FAILED;
            else t->deadline_ms=t->now_ms+SREG_TIMEOUT_MS;
        } else if(code>=300) {
            t->phase=IMS_SIP_TR_FAILED;
        }
        break;
    case IMS_SIP_TR_DEREG_SENT:
        if (code >= 200 && code < 300) t->phase = IMS_SIP_TR_IDLE;
        break;
    default:
        break;
    }
}

bool ims_sip_tr_auth(struct ims_sip_tr *t, const uint8_t *res, size_t res_len)
{
    if (!t || t->phase != IMS_SIP_TR_CHALLENGED) return false;
    if (!res || res_len < 4 || res_len > 16) return false;
    t->auth_deadline_ms = 0;   /* RES arrived: clear the bounded wait */
    size_t blen = ims_base64_encode(res, res_len, t->res_b64, sizeof t->res_b64);
    if (blen == 0) return false;
    t->res_b64[blen] = 0;
    /* Mark the challenge as satisfied by a legitimate AKA. This is what the
     * prev==t re-open path preserves (auth_ready_carry); without it a self
     * re-open performed after auth() silently dropped the challenge and the
     * USIM result, decaying to IDLE with no authenticated REGISTER ever sent.
     * auth_ready_refresh keeps a reauth of an in-grant registration from
     * being reported as a fresh registration. */
    t->auth_ready = true;
    t->auth_ready_refresh = t->refreshing;
    /* The authenticated REGISTER is sent on the next tick (so the caller can
     * also install IPsec from CK/IK first). */
    return true;
}

bool ims_sip_tr_security_params(const struct ims_sip_tr *t,
                                char *out_offer, size_t offer_cap,
                                char *local_ip, size_t lip_cap,
                                char *remote_ip, size_t rip_cap, int *family)
{
    if (!t || !t->sec_server_valid || !t->sec_server[0]) return false;
    if (out_offer && offer_cap) {
        size_t n = strlen(t->sec_server);
        if (n >= offer_cap) n = offer_cap - 1;
        memcpy(out_offer, t->sec_server, n);
        out_offer[n] = 0;
    }
    if (local_ip && lip_cap) {
        size_t n = strlen(t->cfg.local_ip);
        if (n >= lip_cap) n = lip_cap - 1;
        memcpy(local_ip, t->cfg.local_ip, n); local_ip[n] = 0;
    }
    if (remote_ip && rip_cap) {
        size_t n = strlen(t->cfg.pcscf);
        if (n >= rip_cap) n = rip_cap - 1;
        memcpy(remote_ip, t->cfg.pcscf, n); remote_ip[n] = 0;
    }
    if (family) *family = strchr(t->cfg.pcscf, ':') ? 10 /*AF_INET6*/ : 2 /*AF_INET*/;
    return true;
}

bool ims_sip_tr_deregister(struct ims_sip_tr *t)
{
    if (!t || t->phase != IMS_SIP_TR_REGISTERED) return false;
    t->expires_s=0;
    if (!send_register(t,t->res_b64[0]!=0)) return false;
    t->phase = IMS_SIP_TR_DEREG_SENT;
    return true;
}

bool ims_sip_tr_submit_sms(struct ims_sip_tr *t, const char *to,
                           const uint8_t *tpdu, size_t tpdu_len,
                           uint8_t rp_ref,const uint8_t *smsc,size_t smsc_len)
{
    if (!t || !to || !tpdu || tpdu_len == 0 || !ims_sip_tr_registered(t) ||
        !t->_public_impu[0]) return false;
    /* The real SC address is required by TS24.341 5.3.1.2. */
    char sc_uri[32];
    if (!ims_smsc_uri(smsc,smsc_len,sc_uri,sizeof sc_uri) || strcmp(to,sc_uri)) return false;
    uint8_t rp[300];
    size_t rn = ims_rp_submit(rp, sizeof rp, rp_ref, smsc, smsc_len,
                              tpdu, tpdu_len);
    if (rn == 0) return false;
    /* Home domain = the IMPU host (registration registrar/domain). */
    const char *at = strchr(t->cfg.impu, '@');
    char home[IMS_SIP_TR_HOST_MAX + 64] = {0};
    if (at) snprintf(home, sizeof home, "%s", at + 1);
    char out[IMS_SIP_TR_MAX_MSG];
    size_t n = ims_sip_message_build_ex(out, sizeof out,
        t->_public_impu, home, to, t->cfg.local_ip, t->cfg.port,
        /* The P-CSCF is always the outbound proxy for IMS SMS; without a
         * proper scheme it becomes "sip:<pcscf>;lr" (correct for an IP). */
        t->_service_route[0]?t->_service_route:t->cfg.pcscf,
        (uint16_t)(++t->cseq & 0xffff), rp, rn);
    wipe(rp, sizeof rp);
    if (n == 0) return false;
    if (n > sizeof t->scratch) return false;
    memcpy(t->scratch, out, n);
    t->scratch_len = (unsigned)n;
    memcpy(t->sms_request,out,n);t->sms_request_len=(unsigned)n;
    wipe(out, sizeof out);
    return send_scratch(t);
}

enum ims_sip_tr_phase ims_sip_tr_tick(struct ims_sip_tr *t, uint64_t now_ms, bool ready)
{
    if (!t) return IMS_SIP_TR_IDLE;
    t->now_ms=now_ms;
    if (!ready) {
        /* Network/bearer loss: fall back to idle and re-arm on next ready. */
        t->phase = IMS_SIP_TR_IDLE;
        t->deadline_ms = 0;
        return t->phase;
    }
    /* A carried-over network hold gates any outbound REGISTER while we are in
     * a pre-send state (e.g. after a re-open). RETRY_WAIT is handled by its own
     * deadline below, which also carries the retry counter. */
    if (t->next_action_ms && t->phase != IMS_SIP_TR_RETRY_WAIT) {
        if (now_ms < t->next_action_ms) return t->phase;
        t->next_action_ms = 0;   /* hold elapsed: a fresh REGISTER is permitted */
    }
    switch (t->phase) {
    case IMS_SIP_TR_IDLE:
        /* Start registration when the caller has a ready transport. A
         * carried-over registrar hold was already enforced above. */
        if (t->next_action_ms) break;
        if (!send_register(t, false)) break;
        t->phase = (t->cfg.security_first && t->cfg.sec_offer && *t->cfg.sec_offer)
                       ? IMS_SIP_TR_SECURE_REGISTER_SENT : IMS_SIP_TR_REGISTER_SENT;
        t->attempt = 0;
        t->deadline_ms = now_ms + SREG_TIMEOUT_MS;
        break;
    case IMS_SIP_TR_CHALLENGED:
        /* Auth must never stay pending indefinitely: if the USIM result did
         * not arrive within the window, retire the challenge (FAILED) so a
         * fresh REGISTER can start a new, correlated AKA. */
        if (t->auth_deadline_ms && now_ms >= t->auth_deadline_ms) {
            wipe(t->res_b64,sizeof t->res_b64);
            t->auth_deadline_ms = 0;
            t->phase = IMS_SIP_TR_FAILED;
            break;
        }
        /* Once RES has been stored and the caller installed IPsec, send the
         * authenticated REGISTER. We gate on a non-empty res_b64. */
        if (t->res_b64[0]) {
            if (send_register(t, true)) {
                t->phase = IMS_SIP_TR_AUTH_SENT;
                t->deadline_ms = now_ms + SREG_TIMEOUT_MS;
            }
        }
        break;
    case IMS_SIP_TR_REGISTER_SENT:
    case IMS_SIP_TR_SECURE_REGISTER_SENT:
    case IMS_SIP_TR_AUTH_SENT:
    case IMS_SIP_TR_REFRESH_SENT:
        if (!t->deadline_ms) t->deadline_ms = now_ms + SREG_TIMEOUT_MS;
        if (t->deadline_ms && now_ms >= t->deadline_ms) {
            /* No response within the window: retry (bounded) or fail. */
            bool was_refresh = t->refreshing;
            if (++t->attempt >= SREG_ATTEMPT_LIMIT) {
                if (was_refresh) {
                    /* A silent refresh timeout must not falsely deregister;
                     * retry again shortly while the grant is still valid. */
                    t->refreshing=false;
                    t->phase=IMS_SIP_TR_REGISTERED;
                    t->attempt=0;
                    t->refresh_ms=now_ms+30000u;
                    t->deadline_ms=0;
                } else t->phase = IMS_SIP_TR_FAILED;
            } else {
                t->deadline_ms = now_ms + SREG_RETRY_MS;
                /* Retransmit the EXACT request (same branch/CSeq); a rebuild
                 * would produce a new transaction the reply could not match. */
                if (!send_register_mode(t, t->phase==IMS_SIP_TR_AUTH_SENT ||
                                           t->phase==IMS_SIP_TR_REFRESH_SENT, true))
                    t->phase=IMS_SIP_TR_FAILED;
            }
        }
        break;
    case IMS_SIP_TR_RETRY_WAIT:
        if (!t->deadline_ms) {
            /* A re-open carries the absolute hold in place of the relative
             * deadline; adopt it so the remaining wait is not extended. */
            uint64_t base = t->next_action_ms ? t->next_action_ms
                                              : now_ms + (uint64_t)t->retry_after_s * 1000u;
            t->deadline_ms = base;
            t->next_action_ms = base;
        }
        if (now_ms >= t->deadline_ms) {
            if (t->retry_waits >= 8u) { t->phase = IMS_SIP_TR_FAILED; break; }
            t->retry_waits++;
            t->attempt = 0;
            t->deadline_ms = 0;
            /* Hold already cleared by the top-of-tick hold check; send. */
            t->next_action_ms = 0;
            if (!send_register(t, false)) { t->phase = IMS_SIP_TR_FAILED; break; }
            t->phase = (t->cfg.security_first && t->cfg.sec_offer && *t->cfg.sec_offer)
                           ? IMS_SIP_TR_SECURE_REGISTER_SENT : IMS_SIP_TR_REGISTER_SENT;
        }
        break;
    case IMS_SIP_TR_REGISTERED:
        /* Long-lived: renew BEFORE the network-granted lifetime elapses
         * (refresh_ms is 80% of it). A renewal is a REGISTER for the same
         * binding; it is NOT a deregistration and MUST NOT clear REGISTERED
         * while the prior grant is still valid. An IMMEDIATE refresh (the
         * monotonic clock at/after refresh_ms) is also used to send the
         * authenticated REGISTER right after a challenge. */
        if (t->refresh_ms && now_ms >= t->refresh_ms) {
            t->refresh_ms = 0;   /* one refresh per period; re-armed on 200 */
            if (!send_register(t,true)) { t->phase=IMS_SIP_TR_FAILED; break; }
            t->phase=IMS_SIP_TR_REFRESH_SENT;
            t->refreshing=true;
            t->deadline_ms=now_ms+SREG_TIMEOUT_MS;
            t->attempt=0;
        }
        break;
    default:
        break;
    }
    return t->phase;
}

enum ims_sip_tr_msg_ev ims_sip_tr_classify(const uint8_t *msg, size_t len, int *code)
{
    struct ims_sip_response r;
    if (!ims_sip_response_parse(msg, len, &r)) return IMS_SIP_TR_MSG_NONE;
    if (code) *code = r.code;
    /* Only a response whose CSeq method is MESSAGE belongs to a submission
     * transaction. REGISTER replies are handled by the registration FSM and
     * must never be mistaken for an SMS result. */
    if (strcmp(r.cseq_method, "MESSAGE") != 0) return IMS_SIP_TR_MSG_NONE;
    if (r.code >= 100 && r.code < 200) return IMS_SIP_TR_MSG_PROVISIONAL;
    if (r.code >= 200 && r.code < 300) return IMS_SIP_TR_MSG_ACCEPTED;
    if (r.code >= 300) return IMS_SIP_TR_MSG_REJECTED;
    return IMS_SIP_TR_MSG_NONE;
}

uint16_t ims_sip_tr_local_port(const struct ims_sip_tr *t)
{
    if (!t) return 0;
    /* Explicitly established signalling port wins; else the configured
     * preferred port. cfg.port is NOT a fallback: it is only the requested
     * port, and the real binding may be an ephemeral one. */
    if (t->cfg.local_port) return t->cfg.local_port;
    if (t->cfg.have_estab && t->cfg.estab_local_port)
        return t->cfg.estab_local_port;
    return 0;
}

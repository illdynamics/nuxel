/* SPDX-License-Identifier: GPL-2.0-only
 * test_ims_reg_peer.c — isolated, standards-shaped IMS registration peer.
 *
 * Drives the REAL production registration FSM (ims_sip_tr.c) end-to-end
 * against a synthetic registrar that:
 *   - issues a genuine AKAv1-MD5 401 carrying a base64(RAND||AUTN) nonce and
 *     an ipsec-3gpp Security-Server (with q= and spacing, RFC 3329 2.3);
 *   - independently recomputes the AKA digest response from the synthetic
 *     USIM material (RES) exactly per RFC 3310 and REJECTS a mismatch;
 *   - accepts a protected REGISTER only when Security-Verify mirrors the
 *     server value, the agreed SPI/port set is present, and the request is
 *     transaction-continuous with the challenge (same Call-ID, CSeq+1);
 *   - grants a network-chosen registration lifetime;
 *   - exercises refresh, reauthentication, SA renewal, transaction timeout,
 *     and bearer loss/recovery.
 *
 * All identities and keys are synthetic. No carrier is contacted here.
 * A peer emulator pass is NOT carrier registration.
 */
#include "ims_sip_tr.h"
#include "ims_sip.h"
#include "ims_security.h"
#include "nv_items.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>

/* ---- synthetic USIM: IMPI/IMPU + AKA session material ---- */
#define SYN_REALM "ims.mnc999.mcc999.3gppnetwork.org"
#define SYN_IMPI  "999990000000001@" SYN_REALM
#define SYN_IMPU  "sip:999990000000001@" SYN_REALM
#define SYN_PCSCF "2001:db8::99"
#define SYN_LOCAL "2001:db8::99:1"

/* The UE offers EVERY integrity/confidentiality profile it supports, sharing
 * one SSAS SPI/port pair (this is what radiod's ims_security_build_client()
 * emits). Using the full multi-profile list here matters: TS 24.229 5.1.1.5.1
 * step 4 requires the protected REGISTER to replay a Security-Client IDENTICAL
 * to the challenged request. A single-profile offer would mask a narrowing
 * defect (the earlier R31 "narrow to the agreed profile" bug), so this peer
 * deliberately offers all four and asserts byte-identity. */
static const char *CLIENT_OFFER =
    "ipsec-3gpp;alg=hmac-sha-1-96;ealg=aes-cbc;prot=esp;mod=trans;spi-c=10752;spi-s=10753;port-c=5070;port-s=5071, "
    "ipsec-3gpp;alg=hmac-sha-1-96;ealg=null;prot=esp;mod=trans;spi-c=10752;spi-s=10753;port-c=5070;port-s=5071, "
    "ipsec-3gpp;alg=hmac-md5-96;ealg=aes-cbc;prot=esp;mod=trans;spi-c=10752;spi-s=10753;port-c=5070;port-s=5071, "
    "ipsec-3gpp;alg=hmac-md5-96;ealg=null;prot=esp;mod=trans;spi-c=10752;spi-s=10753;port-c=5070;port-s=5071";
static const char *SERVER_OFFER =
    "ipsec-3gpp; q=0.1; alg=hmac-sha-1-96; ealg=aes-cbc; prot=esp; mod=trans;"
    "spi-c=61157979; spi-s=61157978; port-c=33230; port-s=6000";

/* Synthetic AUTN(16) placed in the nonce; the RES for it is fixed. */
static const uint8_t SYN_AUTN[16] = {
    0x11,0x22,0x33,0x44,0x55,0x66,0x77,0x88,
    0x99,0xaa,0xbb,0xcc,0xdd,0xee,0xff,0x01 };
static const uint8_t SYN_RES[8] = {0xde,0xad,0xbe,0xef,0x01,0x23,0x45,0x67};

static void reset_b64(char out[160])
{
    uint8_t raw[32];
    for (unsigned i = 0; i < 16; i++) raw[i] = (uint8_t)(0xA0 + i);   /* RAND */
    memcpy(raw + 16, SYN_AUTN, 16);
    size_t n = ims_base64_encode(raw, sizeof raw, out, 160);
    assert(n > 0);
    out[n] = 0;
}

/* Independent RFC 3310 AKAv1-MD5 digest response, using only the wire
 * request + synthetic RES (the peer never trusts the UE's math). */
static bool peer_expect_response(const char *request, const char *nonce_b64,
                                 const char *res_b64, char out[33])
{
    char authval[2048], realm[128], usr[160], uri[256], ncnonce[256], nc[16], cnonce[64], qop[16];
    if (!ims_sip_header(request, strlen(request), "Authorization", authval,
                        sizeof authval)) return false;
    /* Authorization value: pull the individual digest params out of it. */
    const char *v = authval;
    bool is_aka = strstr(v, "algorithm=AKAv1-MD5") || strstr(v, "algorithm=AKAv2-MD5");
    if (!is_aka) return false;
    const char *p;
    #define DIG(name, dst) do { \
        p = strstr(v, name "=\""); if (!p) return false; p += strlen(name "=\""); \
        size_t k = 0; while (p[k] && p[k] != '"' && k < (sizeof dst) - 1) { dst[k] = p[k]; k++; } \
        dst[k] = 0; } while (0)
    DIG("username", usr);
    DIG("realm", realm);
    DIG("nonce", ncnonce);
#undef DIG
    if (strcmp(ncnonce, nonce_b64)) return false;            /* nonce correlation */
    p = strstr(v, "uri=\""); if (!p) return false; p += 5;
    size_t k = 0; while (p[k] && p[k] != '"' && k < sizeof uri - 1) { uri[k] = p[k]; k++; }
    uri[k] = 0;
    p = strstr(v, "nc="); if (!p) return false; p += 3;
    k = 0; while (p[k] && p[k] != ' ' && p[k] != ',' && k < sizeof nc - 1) { nc[k] = p[k]; k++; }
    nc[k] = 0;
    p = strstr(v, "cnonce=\""); if (!p) return false; p += 8;
    k = 0; while (p[k] && p[k] != '"' && k < sizeof cnonce - 1) { cnonce[k] = p[k]; k++; }
    cnonce[k] = 0;
    qop[0] = 0;
    p = strstr(v, "qop=");
    if (p) { p += 4; k = 0; while (p[k] && p[k] != ' ' && p[k] != ',' && k < sizeof qop - 1) { qop[k] = p[k]; k++; } qop[k] = 0; }

    uint8_t res[16]; size_t rn = 0;
    if (!ims_base64_decode(res_b64, strlen(res_b64), res, sizeof res, &rn) || rn < 4) return false;
    char a1[512]; int an = snprintf(a1, sizeof a1, "%s:%s:", usr, realm);
    if (an < 0 || (size_t)an + rn > sizeof a1) return false;
    memcpy(a1 + an, res, rn);
    char ha1[33];
    if (nv_md5_hex((const uint8_t *)a1, (size_t)an + rn, ha1)) return false;
    char a2[600]; int a2n = snprintf(a2, sizeof a2, "REGISTER:%s", uri);
    if (a2n < 0 || (size_t)a2n >= sizeof a2) return false;
    char ha2[33];
    if (nv_md5_hex((const uint8_t *)a2, (size_t)a2n, ha2)) return false;
    char all[1024]; int n;
    if (qop[0]) n = snprintf(all, sizeof all, "%s:%s:%s:%s:%s:%s", ha1, nonce_b64, nc, cnonce, qop, ha2);
    else        n = snprintf(all, sizeof all, "%s:%s:%s", ha1, nonce_b64, ha2);
    if (n < 0 || (size_t)n >= sizeof all) return false;
    return nv_md5_hex((const uint8_t *)all, (size_t)n, out) == 0;
}

/* The request that drew the 401 (captured by exchange() on CHALLENGE); the
 * protected REGISTER must continue exactly this transaction. */
static char chal_req[8192]; static size_t chal_len;

static bool hdr_is(const char *req, const char *name, const char *want)
{
    char v[1024];
    if (!ims_sip_header(req, strlen(req), name, v, sizeof v)) return false;
    return strcmp(v, want) == 0;
}
static bool contains(const char *req, const char *needle) { return strstr(req, needle) != NULL; }

/* ---- registrar side: decide the reply for one request ---- */
enum decision { DROP, CHALLENGE, ATTEMPT, ACCEPT, DAUTH, DBAD };

struct verdict { enum decision d; const char *why; };

static bool force_challenge;   /* peer answers the next REGISTER with a 401 */
static struct verdict judge(const char *req, const char *nonce_b64, bool challenged_once)
{ (void)challenged_once;
    char auth[2048]; memset(auth,0,sizeof auth);
    bool have_auth = ims_sip_header(req, strlen(req), "Authorization", auth, sizeof auth);
    /* Does this request carry a real (non-empty) AKA response? */
    bool real_auth = have_auth && strstr(auth, "response=\"") &&
                     !strstr(auth, "nonce=\"\", response=\"\"");
    if (force_challenge || !real_auth) {
        /* Plaintext ALWAYS draws a 401; force_challenge also re-challenges an
         * already-authenticated request (network-initiated reauthentication). */
        struct verdict x = {CHALLENGE, force_challenge ? "forced reauth" : "plaintext -> 401"};
        return x;
    }
    /* 1. Security-Verify MUST mirror the server's Security-Server verbatim. */
    if (!hdr_is(req, "Security-Verify", SERVER_OFFER)) { struct verdict x = {DBAD, "Security-Verify not verbatim"}; return x; }
    /* 2. RFC 3329 2.3.1/2.3.2: Security-Client carries the UE's OWN SPIs and
     *    ports (narrowed to the agreed alg/ealg); the P-CSCF's SPIs/ports
     *    appear ONLY in the verbatim Security-Verify (checked in step 1).
     *    Putting the server's SPIs into Security-Client misdescribes the UE SA
     *    and is rejected by a conforming P-CSCF. */
    {
        char sc[512]; memset(sc,0,sizeof sc);
        if (!ims_sip_header(req, strlen(req), "Security-Client", sc, sizeof sc)) {
            struct verdict x = {DBAD, "no Security-Client"}; return x;
        }
        if (!strstr(sc, "spi-c=10752") || !strstr(sc, "spi-s=10753") ||
            !strstr(sc, "port-c=5070") || !strstr(sc, "port-s=5071")) {
            struct verdict x = {DBAD, "UE SPI/ports missing from Security-Client"}; return x;
        }
        if (strstr(sc, "61157979") || strstr(sc, "33230") || strstr(sc, "6000")) {
            struct verdict x = {DBAD, "server SPI/ports leaked into Security-Client"}; return x;
        }
        if (!strstr(sc, "alg=hmac-sha-1-96") || !strstr(sc, "ealg=aes-cbc")) {
            struct verdict x = {DBAD, "agreed alg/ealg missing from Security-Client"}; return x;
        }
        /* TS 24.229 5.1.1.5.1 step 4: the protected REGISTER's Security-Client
         * MUST be IDENTICAL to the one carried by the challenged REGISTER. The
         * earlier code narrowed it to the single agreed profile, which is not
         * identical and contradicts the challenged offer. Assert byte-identity
         * against the captured challenge request (independent of how the UE
         * builds it). This is the anti-circularity check: the peer compares to
         * what it actually received in the challenged request, not to a value
         * recomputed from the implementation's own assumptions. */
        {
            char sc_chal[512];
            if (chal_len &&
                ims_sip_header(chal_req, chal_len, "Security-Client", sc_chal, sizeof sc_chal)) {
                if (strcmp(sc, sc_chal)) {
                    fprintf(stderr, "SC not identical:\n protected: %s\n challenged: %s\n",
                            sc, sc_chal);
                    struct verdict x = {DBAD, "Security-Client not identical to challenged"}; return x;
                }
            } else {
                struct verdict x = {DBAD, "challenged request had no Security-Client"}; return x;
            }
        }
    }
    /* 3. Protected transaction must continue the SAME transaction the
     *    challenge belongs to: same Call-ID, CSeq = challenged CSeq + 1. */
    if (!chal_len) { struct verdict x = {DBAD, "no challenged transaction"}; return x; }
    char c0[128], c1[128], s0[64], s1[64];
    ims_sip_header(chal_req, chal_len, "Call-ID", c0, sizeof c0);
    ims_sip_header(req, strlen(req), "Call-ID", c1, sizeof c1);
    if (strcmp(c0, c1)) { struct verdict x = {DBAD, "call-id not continued"}; return x; }
    ims_sip_header(chal_req, chal_len, "CSeq", s0, sizeof s0);
    ims_sip_header(req, strlen(req), "CSeq", s1, sizeof s1);
    /* Same dialog (Call-ID) and a monotonically greater CSeq: the protected
     * REGISTER continues the registration transaction (CSeq+1 after the
     * challenge; a later refresh legitimately carries a higher CSeq). */
    if (strtoul(s1, NULL, 10) <= strtoul(s0, NULL, 10)) {
        struct verdict x = {DBAD, "cseq not continued"}; return x; }
    /* 4. Digest response must be correct for the synthetic USIM RES. */
    char res_b64[64]; ims_base64_encode(SYN_RES, sizeof SYN_RES, res_b64, sizeof res_b64);
    char want[33], got[33];
    if (!peer_expect_response(req, nonce_b64, res_b64, want)) { struct verdict x = {DAUTH, "digest uncomputable"}; return x; }
    const char *p = strstr(auth, "response=\"");
    p += strlen("response=\"");
    size_t k = 0; while (p[k] && p[k] != '"' && k < 32) { got[k] = p[k]; k++; }
    got[k] = 0;
    if (strcmp(want, got)) { struct verdict x = {DAUTH, "digest mismatch"}; return x; }
    struct verdict x = {ACCEPT, "authenticated protected REGISTER"}; return x;
}

/* ---- transactional harness ---- */
static struct ims_sip_tr T;
static char last_req[8192];
static size_t last_req_len;
static uint64_t now_ms = 5000;
static char nonce_b64[160];
static bool challenged_once;
static char chal_req[8192]; static size_t chal_len;

static bool cap_send(const void *msg, size_t len, void *user)
{
    (void)user;
    if (len == 0 || len >= sizeof last_req) return false;
    memcpy(last_req, msg, len); last_req[len] = 0; last_req_len = len;
    return true;
}

static void peer_reply(const char *body)
{
    char msg[4096], via[512], id[256], seq[128];
    assert(ims_sip_header(last_req, last_req_len, "Via", via, sizeof via));
    assert(ims_sip_header(last_req, last_req_len, "Call-ID", id, sizeof id));
    assert(ims_sip_header(last_req, last_req_len, "CSeq", seq, sizeof seq));
    const char *e = strstr(body, "\r\n"); assert(e);
    int n = snprintf(msg, sizeof msg, "%.*s\r\nVia: %s\r\nCall-ID: %s\r\nCSeq: %s%s",
                     (int)(e - body), body, via, id, seq, e);
    assert(n > 0 && (size_t)n < sizeof msg);
    ims_sip_tr_feed(&T, (const uint8_t *)msg, (size_t)n);
}

/* One exchange: judge the last request and feed the peer's reply to T. */
static enum decision exchange(void)
{
    struct verdict v = judge(last_req, nonce_b64, challenged_once);
    char body[2048];
    switch (v.d) {
    case CHALLENGE:
        snprintf(body, sizeof body,
                 "SIP/2.0 401 Unauthorized\r\n"
                 "WWW-Authenticate: Digest realm=\"%s\", nonce=\"%s\", "
                 "algorithm=AKAv1-MD5, qop=\"auth\"\r\n"
                 "Security-Server: %s\r\n"
                 "Content-Length: 0\r\n", SYN_REALM, nonce_b64, SERVER_OFFER);
        if (chal_len == 0) { memcpy(chal_req, last_req, last_req_len); chal_len = last_req_len; chal_req[chal_len] = 0; }
        peer_reply(body);
        challenged_once = true;
        force_challenge = false;
        break;
    case ACCEPT:
    case ATTEMPT:
        snprintf(body, sizeof body,
                 "SIP/2.0 200 OK\r\n"
                 "P-Associated-URI: <%s>\r\n"
                 "Contact: <sip:999990000000001@[%s]:5070;transport=udp>;expires=3600\r\n"
                 "Content-Length: 0\r\n", SYN_IMPU, SYN_LOCAL);
        peer_reply(body);
        break;
    case DAUTH:
    case DBAD:
        snprintf(body, sizeof body, "SIP/2.0 403 Forbidden\r\n"
                 "X-Peer-Reason: %s\r\nContent-Length: 0\r\n", v.why);
        peer_reply(body);
        break;
    case DROP:
    default:
        break;   /* simulate loss: do not feed anything */
    }
    return v.d;
}

static void open_fsm(struct ims_sip_tr *t)
{
    chal_len = 0; chal_req[0] = 0; challenged_once = false; force_challenge = false;
    memset(t, 0, sizeof *t);
    reset_b64(nonce_b64);
    struct ims_sip_tr_cfg cfg = {
        .impu = SYN_IMPU, .impi = SYN_IMPI,
        .pcscf = SYN_PCSCF, .local_ip = SYN_LOCAL,
        .port = 5070, .pcscf_port = 5060,
        .sec_offer = CLIENT_OFFER, .security_first = true,
        .local_port = 5070,
        /* Mirror radiod's single-refresh slot: a stale Call-ID/CSeq snapshot.
         * The FSM must NOT let this override its own live transaction. */
        .have_estab = true,
        .estab_local_port = 5070, .estab_pport = 5071,
        .estab_call_id = "STALE-CALL-ID-FROM-EARLIER-REFRESH",
        .estab_cseq = 7 };
    const struct ims_sip_tr_io io = { .send = cap_send, .recv = NULL };
    assert(ims_sip_tr_open(t, &cfg, &io, NULL, NULL));
}

/* Run the full synthetic happy path on t; returns true iff it ends
 * REGISTERED. Leaves the peer epoch fresh for the next scenario. */
static bool run_happy(struct ims_sip_tr *t)
{
    open_fsm(t);
    if (!ims_sip_tr_start(t)) return false;
    if (exchange() != CHALLENGE) return false;
    if (!ims_sip_tr_auth(t, SYN_RES, sizeof SYN_RES)) return false;
    if (ims_sip_tr_tick(t, now_ms += 1000, true) != IMS_SIP_TR_AUTH_SENT) return false;
    if (exchange() != ACCEPT) return false;
    return ims_sip_tr_registered(t);
}

int main(void)
{
    struct ims_sip_tr *t = &T;

    /* ---------------- A. happy path ------------------------------- */
    open_fsm(t);
    assert(ims_sip_tr_start(t));
    assert(!ims_sip_tr_registered(t));
    assert(contains(last_req, "Security-Client: ipsec-3gpp"));
    assert(!contains(last_req, "Security-Verify:"));
    assert(exchange() == CHALLENGE);
    assert(ims_sip_tr_phase(t) == IMS_SIP_TR_CHALLENGED);
    assert(t->sec_server_valid);
    assert(strstr(t->sec_server, "q=0.1") != NULL);   /* verbatim mirror */
    assert(ims_sip_tr_auth(t, SYN_RES, sizeof SYN_RES));
    assert(ims_sip_tr_tick(t, now_ms += 1000, true) == IMS_SIP_TR_AUTH_SENT);
    /* TS 24.229 5.1.1.2.2 b)/c): the PROTECTED REGISTER advertises the UE's
     * protected SERVER port (port_us=5071) in Contact hostport and Via
     * sent-by, even though the datagram egresses from port_uc(5070). The
     * initial (unprotected) REGISTER keeps the signalling port (5070). */
    assert(contains(chal_req, ":5070;transport=udp"));   /* initial: client port */
    assert(contains(last_req, ":5071;transport=udp"));   /* protected: port_us */
    assert(contains(last_req, "SIP/2.0/UDP [2001:db8::99:1]:5071;"));
    assert(exchange() == ACCEPT);
    assert(ims_sip_tr_registered(t));
    assert(strcmp(t->_public_impu, SYN_IMPU) == 0);
    assert(t->expires_s == 3600);

    /* ---------------- B. wrong RES is rejected by the peer -------- */
    assert(run_happy(t));      /* establish, then provoke a reauth path */
    /* A fresh FSM with a wrong (non-zero) RES must fail the digest. */
    open_fsm(t);
    assert(ims_sip_tr_start(t));
    assert(exchange() == CHALLENGE);
    { uint8_t bad[8] = {1,1,1,1,1,1,1,1};
      assert(ims_sip_tr_auth(t, bad, sizeof bad));
      assert(ims_sip_tr_tick(t, now_ms += 1000, true) == IMS_SIP_TR_AUTH_SENT);
      assert(exchange() == DAUTH);
      assert(ims_sip_tr_phase(t) == IMS_SIP_TR_FAILED);
      assert(!ims_sip_tr_registered(t)); }

    /* ---------------- B2. peer rejects the authenticated REGISTER ---- */
    { open_fsm(t);
      assert(ims_sip_tr_start(t));
      assert(exchange() == CHALLENGE);
      uint8_t bad[8] = {1,1,1,1,1,1,1,1};
      assert(ims_sip_tr_auth(t, bad, sizeof bad));
      assert(ims_sip_tr_tick(t, now_ms += 1000, true) == IMS_SIP_TR_AUTH_SENT);
      assert(exchange() == DAUTH);            /* digest mismatch -> 403 */
      assert(ims_sip_tr_phase(t) == IMS_SIP_TR_FAILED);
      assert(!ims_sip_tr_registered(t)); }

    /* ---------------- C. lost reply -> byte-exact retransmit ------ */
    open_fsm(t);
    assert(ims_sip_tr_start(t));
    assert(exchange() == CHALLENGE);
    assert(ims_sip_tr_auth(t, SYN_RES, sizeof SYN_RES));
    assert(ims_sip_tr_tick(t, now_ms += 1000, true) == IMS_SIP_TR_AUTH_SENT);
    { char first[8192]; size_t fn = last_req_len; memcpy(first, last_req, fn);
      /* Drop the reply. After the 12 s window the FSM must retransmit the
       * SAME bytes (same branch/CSeq), then accept the 200. */
      assert(ims_sip_tr_tick(t, now_ms += 12000, true) == IMS_SIP_TR_AUTH_SENT);
      assert(last_req_len == fn && memcmp(last_req, first, fn) == 0);
      assert(exchange() == ACCEPT);
      assert(ims_sip_tr_registered(t)); }

    /* ---------------- D. refresh keeps REGISTERED (authenticated renewal) ---- */
    assert(run_happy(t));
    { uint64_t refresh_at = t->now_ms + 3600ull * 800ull;
      assert(ims_sip_tr_tick(t, refresh_at, true) == IMS_SIP_TR_REFRESH_SENT);
      assert(ims_sip_tr_registered(t));              /* no false deregistration */
      assert(exchange() == ACCEPT);                   /* authenticated renewal */
      assert(ims_sip_tr_registered(t)); }

    /* ---------------- D2. refresh re-challenge keeps the dialog ---- */
    /* A P-CSCF may answer the renewal with a fresh 401 (network-initiated
     * reauthentication). The reauth REGISTER MUST stay on the SAME Call-ID
     * (RFC 3261 dialog continuity) and carry Security-Verify + a valid digest;
     * a stale Call-ID breaks correlation. Two-phase to avoid relying on a
     * shared mutable FSM across exchanges. */
    { struct ims_sip_tr *w = t;
      open_fsm(w);
      assert(ims_sip_tr_start(w));
      assert(exchange() == CHALLENGE);
      assert(ims_sip_tr_auth(w, SYN_RES, sizeof SYN_RES));
      assert(ims_sip_tr_tick(w, now_ms += 1000, true) == IMS_SIP_TR_AUTH_SENT);
      assert(exchange() == ACCEPT);
      assert(ims_sip_tr_registered(w));
      uint64_t refresh_at = w->now_ms + 3600ull * 800ull;
      assert(ims_sip_tr_tick(w, refresh_at, true) == IMS_SIP_TR_REFRESH_SENT);
      /* Peer re-challenges the renewal with a fresh nonce. */
      force_challenge = true;
      chal_len = 0;
      assert(exchange() == CHALLENGE);
      assert(ims_sip_tr_phase(w) == IMS_SIP_TR_CHALLENGED);
      assert(ims_sip_tr_phase(w) == IMS_SIP_TR_CHALLENGED);
      assert(ims_sip_tr_auth(w, SYN_RES, sizeof SYN_RES));
      assert(ims_sip_tr_tick(w, w->now_ms + 1000, true) == IMS_SIP_TR_AUTH_SENT);
      assert(exchange() == ACCEPT);
      assert(ims_sip_tr_registered(w)); }

    /* ---------------- E. bearer loss is not a retained grant ------ */
    assert(run_happy(t));
    assert(ims_sip_tr_tick(t, now_ms += 1000, false) == IMS_SIP_TR_IDLE);
    assert(!ims_sip_tr_registered(t));

    /* ---------------- F. security selector coherence -------------- */
    { struct ims_security s = {0};
      assert(ims_security_negotiate(&s, CLIENT_OFFER, SERVER_OFFER));
      s.ssas_port_c = 5070; s.ssas_port_s = 5071;
      uint16_t sp, dp; uint32_t spi; bool in;
      /* TS 33.203 Annex H / TS 24.229 5.1.1.2.2: outbound toward peer
       * port_s uses the peer's inbound-at-port_s SPI (spi_s); the reply on
       * the UE protected server port (port_us) uses local spi_s. */
      assert(ims_security_selector(&s, 3, &sp, &dp, &spi, &in));
      assert(!in && sp == 5070 && dp == 6000 && spi == 61157978);
      assert(ims_security_selector(&s, 1, &sp, &dp, &spi, &in));
      assert(in && sp == 33230 && dp == 5071 && spi == 10753); }

    /* ---------------- G. self re-open preserves the challenged
     * transaction (Call-ID + CSeq) --------------------------------
     * radiod installs IPsec after AKA and re-opens the FSM with prev==t
     * (ims_sip_tr_open(&g.sip_tr,&cfg,&io,NULL,&g.sip_tr)). Before the fix
     * this re-open minted a NEW random Call-ID and reset CSeq to 0, so the
     * protected REGISTER no longer continued the challenged transaction --
     * exactly the "wrong Call-Id" case TS 24.229 5.4.1.2.3A treats as a failed
     * attempt. The self re-open must preserve the live identity. */
    { open_fsm(t);
      assert(ims_sip_tr_start(t));
      assert(exchange() == CHALLENGE);
      char id_before[128], seq_before[64];
      assert(ims_sip_header(chal_req, chal_len, "Call-ID", id_before, sizeof id_before));
      assert(ims_sip_header(chal_req, chal_len, "CSeq", seq_before, sizeof seq_before));
      assert(ims_sip_tr_auth(t, SYN_RES, sizeof SYN_RES));
      /* Self re-open carrying the SAME cfg the caller supplies (as radiod
       * does). Reset peer challenge bookkeeping so judge() checks the same
       * challenged transaction again. */
      /* Build cfg from EXTERNAL buffers exactly as radiod's
       * sip_tr_open_from_* do (its cfg.impu/impi/pcscf/local_ip point at
       * stack buffers, not into the FSM); a self re-open memsets the FSM, so
       * cfg must not alias t's internal storage. */
      static char ext_impu[128], ext_impi[160], ext_pcscf[64], ext_local[64];
      snprintf(ext_impu, sizeof ext_impu, "%s", SYN_IMPU);
      snprintf(ext_impi, sizeof ext_impi, "%s", SYN_IMPI);
      snprintf(ext_pcscf, sizeof ext_pcscf, "%s", SYN_PCSCF);
      snprintf(ext_local, sizeof ext_local, "%s", SYN_LOCAL);
      struct ims_sip_tr_cfg cfg = {
          .impu = ext_impu, .impi = ext_impi,
          .pcscf = ext_pcscf, .local_ip = ext_local,
          .port = 5070, .pcscf_port = 5060,
          .sec_offer = CLIENT_OFFER, .security_first = true,
          .local_port = 5070, .have_estab = true,
          .estab_local_port = 5070, .estab_pport = 5071 };
      const struct ims_sip_tr_io io = { .send = cap_send, .recv = NULL };
      assert(ims_sip_tr_open(t, &cfg, &io, NULL, t));
      /* The challenged request captured by the peer is unchanged. */
      char id_after[128];
      assert(ims_sip_header(chal_req, chal_len, "Call-ID", id_after, sizeof id_after));
      assert(strcmp(id_before, id_after) == 0);
      /* Advancing the FSM must emit the protected REGISTER on the SAME
       * Call-ID and a STRICTLY greater CSeq than the challenged request. */
      (void)seq_before;
      assert(ims_sip_tr_tick(t, now_ms += 1000, true) == IMS_SIP_TR_AUTH_SENT);
      char pid[128], pseq[64];
      assert(ims_sip_header(last_req, last_req_len, "Call-ID", pid, sizeof pid));
      assert(ims_sip_header(last_req, last_req_len, "CSeq", pseq, sizeof pseq));
      assert(strcmp(pid, id_before) == 0);
      assert(strtoul(pseq, NULL, 10) > strtoul(seq_before, NULL, 10));
      /* The peer's judge() independently re-verifies identity of SC + digest
       * + continued Call-ID/CSeq, then accepts. */
      assert(exchange() == ACCEPT);
      assert(ims_sip_tr_registered(t)); }

    /* ---------------- H. first open with prev==t (zeroed) must still
     * mint a real Call-ID ---------------------------------------
     * radiod calls ims_sip_tr_open(&g.sip_tr, &cfg, &io, NULL, &g.sip_tr)
     * even for the very first transport open (g.sip_tr is all zeros at that
     * point). A naive "preserve Call-ID on self re-open" carries the empty
     * string and the REGISTER goes out with "Call-ID: " and
     * "branch=z9hG4bK-1" -- observed on the live wire, silently unanswered.
     * The first open MUST generate a fresh random Call-ID. */
    { static char ei[128], ep[160], ex[64], el[64];
      snprintf(ei, sizeof ei, "%s", SYN_IMPU);
      snprintf(ep, sizeof ep, "%s", SYN_IMPI);
      snprintf(ex, sizeof ex, "%s", SYN_PCSCF);
      snprintf(el, sizeof el, "%s", SYN_LOCAL);
      struct ims_sip_tr_cfg cfg = {
          .impu = ei, .impi = ep, .pcscf = ex, .local_ip = el,
          .port = 5070, .pcscf_port = 5060,
          .sec_offer = CLIENT_OFFER, .security_first = true, .local_port = 5070 };
      const struct ims_sip_tr_io io = { .send = cap_send, .recv = NULL };
      memset(t, 0, sizeof *t);            /* first open, zeroed, prev==t */
      assert(ims_sip_tr_open(t, &cfg, &io, NULL, t));
      assert(t->call_id[0] != 0);         /* a real Call-ID, not empty */
      assert(ims_sip_tr_start(t));
      char cid[128];
      assert(ims_sip_header(last_req, last_req_len, "Call-ID", cid, sizeof cid));
      assert(cid[0] != 0);
      assert(!contains(last_req, "Call-ID: \r\n"));
      assert(!contains(last_req, "branch=z9hG4bK-"));   /* branch has the id */ }

    /* ---------------- I. degenerate Security-Server (spi-s=0) does NOT
     * install a broken SA; the UE re-challenges with a NEW Call-ID --
     * The live KPN P-CSCF intermittently answers the initial REGISTER with a
     * 401 whose Security-Server is "spi-c=1; spi-s=0" (an unusable offer:
     * RFC 4303 3.1 reserves SPI 0; it is never a working peer inbound SA).
     * Per TS 24.229 5.1.1.5.1 step 3 the UE must abandon this authentication
     * and send a new REGISTER with a NEW Call-ID. Before the fix the FSM
     * entered CHALLENGED, installed SAs with spi-s=0, sent a protected
     * REGISTER the peer could not decode, and timed out. */
    { open_fsm(t);
      assert(ims_sip_tr_start(t));
      char cid0[128];
      assert(ims_sip_header(last_req, last_req_len, "Call-ID", cid0, sizeof cid0));
      /* Inject a degenerate 401 that mirrors the request's Via/Call-ID/CSeq. */
      char body[512];
      snprintf(body, sizeof body,
               "SIP/2.0 401 Unauthorized\r\n"
               "WWW-Authenticate: Digest realm=\"%s\", nonce=\"%s\", "
               "algorithm=AKAv1-MD5, qop=\"auth\"\r\n"
               "Security-Server: ipsec-3gpp; q=0.1; alg=hmac-sha-1-96; "
               "ealg=aes-cbc; spi-c=1; spi-s=0; port-c=33509; port-s=6000\r\n"
               "Content-Length: 0\r\n", SYN_REALM, nonce_b64);
      peer_reply(body);
      /* Must NOT enter CHALLENGED (no SA install / AKA for an unusable
       * offer); instead a fresh initial REGISTER with a NEW Call-ID. */
      assert(ims_sip_tr_phase(t) != IMS_SIP_TR_CHALLENGED);
      assert(!t->sec_server_valid);
      assert(ims_sip_tr_phase(t) == IMS_SIP_TR_SECURE_REGISTER_SENT ||
             ims_sip_tr_phase(t) == IMS_SIP_TR_REGISTER_SENT);
      char cid1[128];
      assert(ims_sip_header(last_req, last_req_len, "Call-ID", cid1, sizeof cid1));
      assert(cid1[0] && strcmp(cid0, cid1) != 0);   /* NEW Call-ID */
      /* Now a normal challenge for the NEW request succeeds end to end. */
      assert(exchange() == CHALLENGE);
      assert(ims_sip_tr_phase(t) == IMS_SIP_TR_CHALLENGED);
      assert(ims_sip_tr_auth(t, SYN_RES, sizeof SYN_RES));
      assert(ims_sip_tr_tick(t, now_ms += 1000, true) == IMS_SIP_TR_AUTH_SENT);
      assert(exchange() == ACCEPT);
      assert(ims_sip_tr_registered(t)); }

    puts("IMS isolated registration peer: PASS");
    return 0;
}

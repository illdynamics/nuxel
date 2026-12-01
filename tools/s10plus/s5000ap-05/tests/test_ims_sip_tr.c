/* SPDX-License-Identifier: GPL-2.0-only */
#include "ims_sip_tr.h"
#include "ims_sip.h"
#include "ims_security.h"
#include <string.h>
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* Synthetic loopback peer: captures the last datagram sent and feeds a canned
 * reply. */
static unsigned char captured[IMS_SIP_TR_MAX_MSG];
static size_t captured_len;
/* Every tick() must observe non-decreasing monotonic time. */
static uint64_t clock_ms = 1000;
static bool send_called;

static bool fake_send(const void *msg, size_t len, void *user)
{
    (void)user;
    if (len > sizeof captured) return false;
    memcpy(captured, msg, len);
    captured_len = len;
    send_called = true;
    return true;
}

static void reset_capture(void) { captured_len = 0; send_called = false; memset(captured, 0, sizeof captured); }

/* Exact datagram last handed to the FSM (a real SIP retransmission is a
 * byte-identical replay of this). */
static unsigned char fed_last[4096];
static size_t fed_last_len;
static void reply_raw(struct ims_sip_tr *t, const uint8_t *d, size_t n)
{
    assert(n < sizeof fed_last);
    memcpy(fed_last, d, n);
    fed_last_len = n;
    ims_sip_tr_feed(t, d, n);
}

static void reply(struct ims_sip_tr *t,const uint8_t *body,size_t n)
{
    static char msg[4096],via[512],id[128],seq[64];
    assert(ims_sip_header(t->reg_request,t->reg_request_len,"Via",via,sizeof via));
    assert(ims_sip_header(t->reg_request,t->reg_request_len,"Call-ID",id,sizeof id));
    assert(ims_sip_header(t->reg_request,t->reg_request_len,"CSeq",seq,sizeof seq));
    const char *e=memmem(body,n,"\r\n",2);assert(e);
    size_t first=(size_t)(e-(const char *)body);
    int len=snprintf(msg,sizeof msg,"%.*s\r\nVia: %s\r\nCall-ID: %s\r\nCSeq: %s%.*s",
        (int)first,body,via,id,seq,(int)(n-first),e);
    assert(len>0 && (size_t)len<sizeof msg);
    /* The whole datagram must reach the FSM: a truncated feed silently loses
     * the WWW-Authenticate tail and can mask late/duplicate-reply defects. */
    assert(len > 0 && (size_t)len > first + 4);
    reply_raw(t,(const uint8_t *)msg,(size_t)len);
}

/* Production re-encode shape: the same Call-ID re-sent with a NEW CSeq and,
 * with it, a new Via branch (exactly what send_register() does). */
static int replace_cseq(unsigned char *req, size_t cap)
{
    static char s[8192], out[16384];
    memcpy(s, req, cap); s[cap] = 0;
    char *p = strstr(s, "\r\nCSeq: ");
    if (!p) return -1;
    unsigned v = (unsigned)strtoul(p + 8, NULL, 10);
    unsigned nv = v + 1;
    /* The CSeq header value ends at the first CR of its line. */
    char *nl = strchr(p + 8, '\r');
    if (!nl || strncmp(nl, "\r\n", 2)) return -1;
    char *via = strstr(s, "\r\nVia: ");
    char *vb = via ? strstr(via, "branch=z9hG4bK") : NULL;
    char *vd = vb ? strchr(vb, '-') : NULL;
    char *vnl = vd ? strstr(vd, "\r\n") : NULL;
    if (!vb || !vd || !vnl || vnl > nl) return -1;
    int m = snprintf(out, sizeof out, "%.*s%u REGISTER%s", (int)(p + 8 - s), s, nv, nl);
    if (m <= 0 || (size_t)m >= cap) return -1;
    char *vb2 = strstr(out, "branch=z9hG4bK");
    char *vd2 = vb2 ? strchr(vb2, '-') : NULL;
    char *vnl2 = vd2 ? strstr(vd2, "\r\n") : NULL;
    if (!vd2 || !vnl2) return -1;
    static char tmp[16384];
    int m2 = snprintf(tmp, sizeof tmp, "%.*s-%u%s", (int)(vd2 - out), out, nv, vnl2);
    if (m2 <= 0 || (size_t)m2 >= cap) return -1;
    memcpy(req, tmp, (size_t)m2);
    return m2;
}

/* D-REG-4 regression: a late/duplicate 401 that arrives for an ALREADY
 * COMPLETED (200-acknowledged) REGISTER transaction must be dropped, not
 * processed. Live failure it models: the 200 and the duplicated 401 both sat
 * in the socket; the next tick's send_register() overwrote reg_request, then
 * sip_tr_recv() drained the stale 401, minting a new branch and refresh_ms=0
 * -> the next refresh started from IDLE without restarting the FSM and the
 * registration silently lapsed at grant expiry. */
static void regression_late_401(const struct ims_sip_tr_cfg *cfg,
                                const struct ims_sip_tr_io *io)
{
    static const char ch401[] =
        "SIP/2.0 401 Unauthorized\r\n"
        "WWW-Authenticate: Digest realm=\"ims.mnc008.mcc204.3gppnetwork.org\", "
        "nonce=\"AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=\", "
        "algorithm=AKAv1-MD5, qop=\"auth\"\r\n"
        "Content-Length: 0\r\n\r\n";
    static const char ch401b[] =
        "SIP/2.0 401 Unauthorized\r\n"
        "WWW-Authenticate: Digest realm=\"ims.mnc008.mcc204.3gppnetwork.org\", "
        "nonce=\"BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB=\", "
        "algorithm=AKAv1-MD5, qop=\"auth\"\r\n"
        "Content-Length: 0\r\n\r\n";
    static const char ok200[] =
        "SIP/2.0 200 OK\r\n"
        "P-Associated-URI: <sip:public@example.test>\r\n"
        "Contact: <sip:user@[2001:db8::2]:5062>;expires=600\r\n"
        "Content-Length: 0\r\n\r\n";
    struct ims_sip_tr t;
    assert(ims_sip_tr_open(&t, cfg, io, NULL, NULL));
    clock_ms = 1000;
    reset_capture();
    assert(ims_sip_tr_start(&t));
    reply(&t, (const uint8_t *)ch401, sizeof ch401 - 1);
    assert(t.phase == IMS_SIP_TR_CHALLENGED);
    unsigned char res[4] = {9,8,7,6};
    assert(ims_sip_tr_auth(&t, res, sizeof res));
    reset_capture();
    clock_ms = 2000;
    assert(ims_sip_tr_tick(&t, clock_ms, true) == IMS_SIP_TR_AUTH_SENT);
    reply(&t, (const uint8_t *)ok200, sizeof ok200 - 1);
    assert(t.phase == IMS_SIP_TR_REGISTERED);
    uint64_t refresh = t.refresh_ms;
    assert(refresh == clock_ms + 600u * 800u);

    /* The duplicated 401 is a TRUE retransmission: byte-identical to the
     * challenge datagram that answered this transaction (same Via branch,
     * CSeq and Call-ID). Model it with the same reply-building steps. */
    {
        unsigned char dup[4096];
        size_t dn = fed_last_len;
        assert(dn > 0 && dn < sizeof dup);
        memcpy(dup, fed_last, dn);
        /* Model production draining order: the body-identical duplicate is
         * still queued when the next tick runs (a send that re-encodes Via/
         * CSeq and appends the security stamp to the request object). It must
         * still be recognised as the completed transaction. */
        assert(ims_sip_tr_tick(&t, clock_ms, true) == IMS_SIP_TR_REGISTERED);
        reset_capture();
        /* Production drain order: the late 401 is read BEFORE the next
         * REGISTER is sent, so it still matches the completed transaction in
         * reg_request (CSeq 1) and the retained challenge. It is an old
         * retransmission whose final answer was the 200, and must be dropped
         * rather than re-opening the registration. */
        printf("DBG stale1=%u phase=%d\n",t.stale_401_dropped,(int)t.phase);
        ims_sip_tr_feed(&t, dup, dn);
        assert(!send_called);
        printf("DBG stale2=%u phase=%d\n",t.stale_401_dropped,(int)t.phase);
        /* And the same replay after the next REGISTER re-encoded reg_request
         * (new CSeq/branch) must STILL be recognised via the retained
         * completed request image. */
        replace_cseq(t.reg_request, sizeof t.reg_request);
        ims_sip_tr_feed(&t, dup, dn);
        assert(!send_called);
    }
    assert(t.phase == IMS_SIP_TR_REGISTERED);
    assert(ims_sip_tr_registered(&t));
    assert(t.refresh_ms == refresh);
    assert(t.stale_401_dropped >= 1);
    /* After this, a genuine refresh still starts from REGISTERED. */
    /* The registration survives its 80% refresh boundary and still renews
     * from REGISTERED (not a silent IDLE). */
    reset_capture();
    clock_ms = refresh + 1;
    assert(ims_sip_tr_tick(&t, clock_ms, true) == IMS_SIP_TR_REFRESH_SENT);
    assert(send_called && memmem(captured, captured_len, "REGISTER ", 9) == captured);
    /* A fresh 401 answering that genuinely outstanding refresh (different
     * branch/CSeq, i.e. NOT the retained stale datagram) is still honoured. */
    reply(&t, (const uint8_t *)ch401b, sizeof ch401b - 1);
    assert(t.phase == IMS_SIP_TR_CHALLENGED);
    assert(strlen(t.nonce) > 0 && strstr(t.nonce, "BBBB"));
    ims_sip_tr_close(&t);
}

int main(void)
{
    struct ims_sip_tr_cfg cfg = {
        .impu = "sip:user@ims.mnc008.mcc204.3gppnetwork.org",
        .impi = "user@ims.mnc008.mcc204.3gppnetwork.org",
        .pcscf = "2001:db8::1",
        .local_ip = "2001:db8::2",
        .port = 5062,
        .pcscf_port = 5060,
        .sec_offer = "ipsec-3gpp;alg=hmac-sha-1-96;ealg=aes-cbc;prot=esp;mod=trans;spi-c=4096;spi-s=4097;port-c=5062;port-s=5064",
    };
    struct ims_sip_tr_io io = { .send = fake_send, .recv = NULL };
    struct ims_sip_tr t;
    assert(ims_sip_tr_open(&t, &cfg, &io, NULL, NULL));
    assert(t.phase == IMS_SIP_TR_IDLE);
    assert(!ims_sip_tr_registered(&t));

    /* 1. start -> initial REGISTER (empty AKA Authorization). */
    reset_capture();
    assert(ims_sip_tr_start(&t));
    assert(t.phase == IMS_SIP_TR_REGISTER_SENT);
    assert(send_called && captured_len > 0);
    assert(memmem(captured, captured_len, "REGISTER ", 9) == captured);
    assert(memmem(captured, captured_len, "Authorization:", 14) != NULL);

    assert(memmem(captured,captured_len,"nonce=\"\", response=\"\"",strlen("nonce=\"\", response=\"\"")));
    /* REGISTER expiry must start at the KPN registrar minimum (3600s) so the
     * initial REGISTER is not answered 423 "Interval Too Brief". */
    assert(strstr((char *)captured,"expires=3600"));
    /* Registrar minimum is a concrete correction, not an unchanged retry. */
    const char *short_interval="SIP/2.0 423 Interval Too Brief\r\nmin-expires: 7200\r\nContent-Length: 0\r\n\r\n";
    reply(&t,(const uint8_t *)short_interval,strlen(short_interval));
    assert(t.phase==IMS_SIP_TR_REGISTER_SENT && t.expires_s==7200);
    assert(strstr((char *)captured,"expires=7200"));
    /* 2. feed 401 AKAv1-MD5 -> CHALLENGED, realm/nonce recorded. */
    static const char ch401[] =
        "SIP/2.0 401 Unauthorized\r\n"
        "WWW-Authenticate: Digest realm=\"ims.mnc008.mcc204.3gppnetwork.org\", "
        "nonce=\"AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=\", "
        "algorithm=AKAv1-MD5, qop=\"auth\"\r\n"
        "Content-Length: 0\r\n\r\n";
    reply(&t, (const uint8_t *)ch401, sizeof ch401 - 1);
    assert(t.phase == IMS_SIP_TR_CHALLENGED);
    assert(strlen(t.realm) > 0 && strlen(t.nonce) > 0);

    /* 3. supply RES -> base64 stored; on tick -> authenticated REGISTER. */
    unsigned char res[4] = {1,2,3,4};
    assert(ims_sip_tr_auth(&t, res, sizeof res));
    assert(t.res_b64[0] != 0);
    reset_capture();
    assert(ims_sip_tr_tick(&t, 1000, true) == IMS_SIP_TR_AUTH_SENT);
    assert(send_called);
    assert(memmem(captured, captured_len, "Authorization: Digest ", 22) != NULL);
    assert(memmem(captured, captured_len, "algorithm=AKAv1-MD5", 18) != NULL);

    assert(memmem(captured,captured_len,"\r\nAuthorization:",strlen("\r\nAuthorization:")));
    assert(!memmem(captured,captured_len,"0Authorization:",15));
    assert(memmem(captured,captured_len,"uri=\"sip:ims.mnc008.mcc204.3gppnetwork.org\"",strlen("uri=\"sip:ims.mnc008.mcc204.3gppnetwork.org\"")));

    /* 4. feed 200 OK -> REGISTERED. */
    static const char ok200[] =
        "SIP/2.0 200 OK\r\n"
        "P-Associated-URI: <sip:public@example.test>\r\n"
        "Contact: <sip:user@[2001:db8::2]:5062>;expires=600\r\n"
        "Content-Length: 0\r\n\r\n";
    reply(&t, (const uint8_t *)ok200, sizeof ok200 - 1);
    assert(t.phase == IMS_SIP_TR_REGISTERED);
    assert(ims_sip_tr_registered(&t));

    reset_capture();
    clock_ms = 13000;
    assert(ims_sip_tr_tick(&t,clock_ms,true)==IMS_SIP_TR_REGISTERED && !send_called);
    /* P9: a refresh is an outstanding REGISTER while the prior grant is
     * still valid; REGISTERED must remain true (no false deregistration). */
    clock_ms = 481001;
    assert(ims_sip_tr_tick(&t,clock_ms,true)==IMS_SIP_TR_REFRESH_SENT && send_called);
    assert(ims_sip_tr_registered(&t));
    assert(strstr((char *)captured,"nc=00000002"));
    unsigned char retry[sizeof captured];size_t retry_n=captured_len;memcpy(retry,captured,retry_n);
    /* A refresh still in flight (inside its response window) must NOT be
     * retransmitted by an early tick or re-sent with a different CSeq. */
    reset_capture();clock_ms += 1000;
    ims_sip_tr_tick(&t,clock_ms,true);
    assert(!send_called);
    reply(&t,(const uint8_t *)ok200,sizeof ok200-1);
    /* An uncorrelated 200 cannot register a new transport. */
    { struct ims_sip_tr other;assert(ims_sip_tr_open(&other,&cfg,&io,NULL,NULL));
      assert(ims_sip_tr_start(&other));ims_sip_tr_feed(&other,(const uint8_t *)ok200,sizeof ok200-1);
      assert(!ims_sip_tr_registered(&other));ims_sip_tr_close(&other); }
    /* 5. submit an SMS-over-IP MESSAGE (RP-DATA body). */
    unsigned char tpdu[] = {0x01, 0x09, 0x00}; /* SMS-SUBMIT-ish minimal TPDU */
    reset_capture();
    const uint8_t sc[]={3,0x91,0x21,0xf3};
    assert(ims_sip_tr_submit_sms(&t,"tel:+123",tpdu,sizeof tpdu,77,sc,sizeof sc));
    assert(send_called);
    assert(memmem(captured, captured_len, "MESSAGE tel:", 12) != NULL);
    assert(memmem(captured, captured_len, "Content-Type: application/vnd.3gpp.sms", 38) != NULL);

    /* 6. deregister. */
    reset_capture();
    assert(ims_sip_tr_deregister(&t));
    assert(t.phase == IMS_SIP_TR_DEREG_SENT);
    assert(strstr((char *)captured,"expires=0"));

    /* 7. 480 + Retry-After enters Retry-Wait, then a fresh REGISTER is sent
     * only after the network interval elapses (not an instant fail/retry). */
    {
        struct ims_sip_tr t2;
        struct ims_sip_tr_cfg cfg = {
            .impu="sip:u@ims.mnc008.mcc204.3gppnetwork.org",
            .impi="u@ims.mnc008.mcc204.3gppnetwork.org",
            .pcscf="2001:db8::1", .local_ip="2001:db8::2",
            .port=5062, .pcscf_port=5060, .sec_offer=NULL };
        const struct ims_sip_tr_io io = { .send=fake_send, .recv=NULL };
        assert(ims_sip_tr_open(&t2, &cfg, &io, NULL, NULL));
        assert(ims_sip_tr_start(&t2));
        static const char e480[] =
            "SIP/2.0 480 Temporarily Unavailable\r\n"
            "Via: SIP/2.0/UDP [2001:db8::2]:5062;branch=z9hG4bKx\r\n"
            "Retry-After: 5\r\nContent-Length: 0\r\n\r\n";
        reply(&t2, (const uint8_t *)e480, sizeof e480 - 1);
        assert(t2.phase == IMS_SIP_TR_RETRY_WAIT);
        assert(t2.retry_after_s == 5);
        reset_capture();
        /* Before the interval: no send, still waiting. */
        assert(ims_sip_tr_tick(&t2, 1000, true) == IMS_SIP_TR_RETRY_WAIT);
        assert(!send_called);
        /* After the interval: a fresh unauthenticated REGISTER is sent. */
        assert(ims_sip_tr_tick(&t2, 1000 + 5001, true) == IMS_SIP_TR_REGISTER_SENT);
        assert(send_called);
        { char cb[sizeof captured + 1]; memcpy(cb, captured, captured_len); cb[captured_len] = 0;
          assert(strstr(cb, "REGISTER sip:") != NULL); }
        ims_sip_tr_close(&t2);
    }

    /* 7b. Bounded retry backstop: ims_sip_tr_retry_now() re-sends immediately
     * from RETRY_WAIT (the device-side guard against a stuck hold), and stops
     * after the bounded retry count instead of looping forever. */
    {
        struct ims_sip_tr t3;
        struct ims_sip_tr_cfg cfg = {
            .impu="sip:u@ims.mnc008.mcc204.3gppnetwork.org",
            .impi="u@ims.mnc008.mcc204.3gppnetwork.org",
            .pcscf="2001:db8::1", .local_ip="2001:db8::2",
            .port=5062, .pcscf_port=5060, .sec_offer=NULL };
        const struct ims_sip_tr_io io = { .send=fake_send, .recv=NULL };
        assert(ims_sip_tr_open(&t3, &cfg, &io, NULL, NULL));
        assert(ims_sip_tr_start(&t3));
        static const char e480[] =
            "SIP/2.0 480 Temporarily Unavailable\r\n"
            "Via: SIP/2.0/UDP [2001:db8::2]:5062;branch=z9hG4bKx\r\n"
            "Retry-After: 180\r\nContent-Length: 0\r\n\r\n";
        reply(&t3, (const uint8_t *)e480, sizeof e480 - 1);
        assert(t3.phase == IMS_SIP_TR_RETRY_WAIT);
        reset_capture();
        /* Backstop forces an immediate retry, ignoring the 180s hold. */
        assert(ims_sip_tr_retry_now(&t3) == IMS_SIP_TR_REGISTER_SENT);
        assert(send_called);
        /* It is bounded: after the retry budget it fails closed, never loops. */
        t3.phase = IMS_SIP_TR_RETRY_WAIT; t3.retry_waits = 8;
        assert(ims_sip_tr_retry_now(&t3) == IMS_SIP_TR_FAILED);
        ims_sip_tr_close(&t3);
    }


    /* 8. Re-opening the transport (socket/bearer change) must NOT bypass a
     * registrar Retry-After: the absolute hold is carried into the new FSM. */
    {
        struct ims_sip_tr a, b;
        struct ims_sip_tr_cfg cfg = {
            .impu="sip:u@ims.mnc008.mcc204.3gppnetwork.org",
            .impi="u@ims.mnc008.mcc204.3gppnetwork.org",
            .pcscf="2001:db8::1", .local_ip="2001:db8::2",
            .port=5062, .pcscf_port=5060, .sec_offer=NULL };
        const struct ims_sip_tr_io io = { .send=fake_send, .recv=NULL };
        assert(ims_sip_tr_open(&a, &cfg, &io, NULL, NULL));
        assert(ims_sip_tr_start(&a));
        static const char e480[] =
            "SIP/2.0 480 Temporarily Unavailable\r\n"
            "Via: SIP/2.0/UDP [2001:db8::2]:5062;branch=z9hG4bKx\r\n"
            "Retry-After: 30\r\nContent-Length: 0\r\n\r\n";
        reply(&a, (const uint8_t *)e480, sizeof e480 - 1);
        assert(a.phase == IMS_SIP_TR_RETRY_WAIT);
        assert(ims_sip_tr_tick(&a, 1000, true) == IMS_SIP_TR_RETRY_WAIT);
        assert(a.next_action_ms == 1000 + 30000);
        /* Re-open into a fresh FSM, carrying the hold. */
        assert(ims_sip_tr_open(&b, &cfg, &io, NULL, &a));
        assert(b.next_action_ms == 1000 + 30000);
        assert(ims_sip_tr_open(&b, &cfg, &io, NULL, &b));
        assert(b.next_action_ms == 31000 && b.phase == IMS_SIP_TR_RETRY_WAIT);
        assert(b.phase == IMS_SIP_TR_RETRY_WAIT);
        /* Before the hold elapses: start refuses; tick sends nothing. */
        reset_capture();
        assert(!ims_sip_tr_start(&b));
        assert(ims_sip_tr_tick(&b, 1000 + 29000, true) == IMS_SIP_TR_RETRY_WAIT);
        assert(!send_called);
        /* After it elapses: a fresh REGISTER is permitted again. */
        assert(ims_sip_tr_tick(&b, 1000 + 30001, true) == IMS_SIP_TR_REGISTER_SENT);
        assert(send_called);
        ims_sip_tr_close(&b);
        ims_sip_tr_close(&a);
    }

    /* 9. RFC 3329: a 401 carrying Security-Server must be captured and the
     * authenticated REGISTER must echo it in Security-Verify so the P-CSCF
     * can confirm the negotiated IPsec SAs. */
    {
        struct ims_sip_tr a;
        struct ims_sip_tr_cfg cfg = {
            .impu="sip:u@ims.mnc008.mcc204.3gppnetwork.org",
            .impi="u@ims.mnc008.mcc204.3gppnetwork.org",
            .pcscf="2001:db8::1", .local_ip="2001:db8::2",
            .port=5062, .pcscf_port=5060,
            .sec_offer="ipsec-3gpp;alg=hmac-sha-1-96;ealg=aes-cbc;prot=esp;mod=trans;spi-c=4096;spi-s=4097;port-c=5062;port-s=5064" };
        const struct ims_sip_tr_io io = { .send=fake_send, .recv=NULL };
        assert(ims_sip_tr_open(&a, &cfg, &io, NULL, NULL));
        assert(ims_sip_tr_start(&a));
        static const char c401[] =
            "SIP/2.0 401 Unauthorized\r\n"
            "WWW-Authenticate: Digest realm=\"ims.mnc008.mcc204.3gppnetwork.org\", "
            "nonce=\"AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=\", "
            "algorithm=AKAv1-MD5, qop=\"auth\"\r\n"
            "Security-Server: ipsec-3gpp;alg=hmac-sha-1-96;ealg=aes-cbc;prot=esp;"
            "mod=trans;spi-c=5000;spi-s=5001;port-c=5064;port-s=5062\r\n"
            "Content-Length: 0\r\n\r\n";
        reply(&a, (const uint8_t *)c401, sizeof c401 - 1);
        assert(a.phase == IMS_SIP_TR_CHALLENGED);
        char off[320], lip[64], rip[64]; int fam=0;
        assert(ims_sip_tr_security_params(&a, off, sizeof off, lip, sizeof lip,
                                          rip, sizeof rip, &fam));
        assert(strstr(off, "spi-c=5000") && strstr(off, "ipsec-3gpp"));
        assert(fam == 10 /*AF_INET6*/);
        unsigned char res[8] = {9,8,7,6,5,4,3,2};
        assert(ims_sip_tr_auth(&a, res, sizeof res));
        reset_capture();
        assert(ims_sip_tr_tick(&a, 1000, true) == IMS_SIP_TR_AUTH_SENT);
        assert(send_called);
        assert(memmem(captured, captured_len, "Security-Verify: ipsec-3gpp",
                      strlen("Security-Verify: ipsec-3gpp")) != NULL);
        assert(memmem(captured, captured_len, "spi-c=5000", 10) != NULL);
        ims_sip_tr_close(&a);
    }

    /* Diagnostic helper: only reports a signalling port the FSM actually
     * advertises; cfg.port alone is never evidence of a real bind. */
    {
        struct ims_sip_tr a;
        struct ims_sip_tr_cfg cfg = {
            .impu="sip:u@ims.mnc008.mcc204.3gppnetwork.org",
            .impi="u@ims.mnc008.mcc204.3gppnetwork.org",
            .pcscf="2001:db8::1", .local_ip="2001:db8::2",
            .port=5062, .pcscf_port=5060 };
        const struct ims_sip_tr_io io = { .send=fake_send, .recv=NULL };
        assert(ims_sip_tr_open(&a, &cfg, &io, NULL, NULL));
        assert(ims_sip_tr_local_port(&a) == 0);
        a.cfg.local_port = 5062;
        assert(ims_sip_tr_local_port(&a) == 5062);
        a.cfg.local_port = 0; a.cfg.have_estab = true; a.cfg.estab_local_port = 5099;
        assert(ims_sip_tr_local_port(&a) == 5099);
        ims_sip_tr_close(&a);
    }

    /* Diagnostic retarget: NUXEL_IMS_PROTECTED_PCSCF_PORT moves ONLY the
     * protected (post-401) REGISTER, including its byte-for-byte retransmit,
     * and leaves the initial REGISTER on the configured P-CSCF port. */
    {
        setenv("NUXEL_IMS_PROTECTED_PCSCF_PORT", "5064", 1);
        struct ims_sip_tr a;
        struct ims_sip_tr_cfg cfg = {
            .impu="sip:u@ims.mnc008.mcc204.3gppnetwork.org",
            .impi="u@ims.mnc008.mcc204.3gppnetwork.org",
            .pcscf="2001:db8::1", .local_ip="2001:db8::2",
            .port=5062, .pcscf_port=5060,
            .sec_offer="ipsec-3gpp;alg=hmac-sha-1-96;ealg=aes-cbc;prot=esp;"
                       "mod=trans;spi-c=4096;spi-s=4097;port-c=5062;port-s=5064",
            .security_first=true };
        const struct ims_sip_tr_io io = { .send=fake_send, .recv=NULL };
        assert(ims_sip_tr_open(&a, &cfg, &io, NULL, NULL));
        assert(ims_sip_tr_start(&a));
        assert(a.cfg.pcscf_port == 5060);   /* initial path unchanged */
        static const char c401[] =
            "SIP/2.0 401 Unauthorized\r\n"
            "WWW-Authenticate: Digest realm=\"r\", "
            "nonce=\"AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=\", "
            "algorithm=AKAv1-MD5\r\n"
            "Security-Server: ipsec-3gpp;alg=hmac-sha-1-96;ealg=aes-cbc;"
            "spi-c=6115;spi-s=6116;port-c=33230;port-s=6000\r\n"
            "Content-Length: 0\r\n\r\n";
        reply(&a, (const uint8_t *)c401, sizeof c401 - 1);
        unsigned char res[4] = {1,2,3,4};
        assert(ims_sip_tr_auth(&a, res, sizeof res));
        assert(ims_sip_tr_tick(&a, 1000, true) == IMS_SIP_TR_AUTH_SENT);
        assert(a.cfg.pcscf_port == 5060);   /* restored after the send */
        /* The retransmit path must also keep the configured port afterwards. */
        assert(ims_sip_tr_tick(&a, 1000 + 12000, true) == IMS_SIP_TR_AUTH_SENT);
        assert(a.cfg.pcscf_port == 5060);
        ims_sip_tr_close(&a);
        unsetenv("NUXEL_IMS_PROTECTED_PCSCF_PORT");
    }

    /* 9b-boundary. FAST-401 CONVERGENCE. The live KPN P-CSCF sometimes
     * answers the secure-first initial REGISTER ~1 s after it is sent (not
     * instantly). The 401 must still produce exactly ONE protected REGISTER
     * followed by the 200, with the final state REGISTERED and NO retry
     * storm — the byte-for-byte retransmit must not turn a converged
     * transaction into a new initial REGISTER. Also proves the unusable-SPI
     * challenge is abandoned with a NEW Call-ID and never enters CHALLENGED. */
    {
        struct ims_sip_tr a;
        struct ims_sip_tr_cfg cfg = {
            .impu="sip:u@ims.mnc008.mcc204.3gppnetwork.org",
            .impi="u@ims.mnc008.mcc204.3gppnetwork.org",
            .pcscf="2001:db8::1", .local_ip="2001:db8::2",
            .port=5062, .pcscf_port=5060,
            .sec_offer="ipsec-3gpp;alg=hmac-sha-1-96;ealg=aes-cbc;prot=esp;"
                       "mod=trans;spi-c=4096;spi-s=4097;port-c=5062;port-s=5064",
            .security_first=true };
        const struct ims_sip_tr_io io = { .send=fake_send, .recv=NULL };
        assert(ims_sip_tr_open(&a, &cfg, &io, NULL, NULL));
        reset_capture();
        assert(ims_sip_tr_start(&a));
        assert(a.phase == IMS_SIP_TR_SECURE_REGISTER_SENT);
        assert(memmem(captured, captured_len, "Require: sec-agree", 18));
        assert(memmem(captured, captured_len, "Proxy-Require: sec-agree", 24));
        /* ~1 s later the P-CSCF challenges. */
        static const char p401[] =
            "SIP/2.0 401 Unauthorized\r\n"
            "WWW-Authenticate: Digest realm=\"ims.mnc008.mcc204.3gppnetwork.org\", "
            "nonce=\"AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=\", "
            "algorithm=AKAv1-MD5\r\n"
            "Security-Server: ipsec-3gpp; q=0.1; alg=hmac-sha-1-96; "
            "ealg=aes-cbc; spi-c=92564247; spi-s=92564246; "
            "port-c=33471; port-s=6000\r\n"
            "Content-Length: 0\r\n\r\n";
        reply(&a, (const uint8_t *)p401, sizeof p401 - 1);
        assert(a.phase == IMS_SIP_TR_CHALLENGED);
        assert(a.sec_server_valid);
        unsigned char res[8] = {9,8,7,6,5,4,3,2};
        assert(ims_sip_tr_auth(&a, res, sizeof res));
        reset_capture();
        assert(ims_sip_tr_tick(&a, 1000, true) == IMS_SIP_TR_AUTH_SENT);
        assert(memmem(captured, captured_len, "Authorization: Digest ", 22));
        assert(memmem(captured, captured_len, "Security-Verify: ipsec-3gpp", 27));
        assert(!memmem(captured, captured_len, "nonce=\"\", response=\"\"", 20));
        static const char ok200[] =
            "SIP/2.0 200 OK\r\n"
            "Contact: <sip:u@[2001:db8::2]:5070>;expires=3600\r\n"
            "Content-Length: 0\r\n\r\n";
        reply(&a, (const uint8_t *)ok200, sizeof ok200 - 1);
        assert(a.phase == IMS_SIP_TR_REGISTERED);
        /* No further REGISTER before the refresh window: tick well inside the
         * granted lifetime must be a no-op (no retry storm). */
        reset_capture();
        assert(ims_sip_tr_tick(&a, 1000 + 60000, true) == IMS_SIP_TR_REGISTERED);
        assert(!send_called);
        ims_sip_tr_close(&a);
    }
    {
        /* Degenerate challenge (spi-s=0, as the live P-CSCF intermittently
         * advertises): abandon it, do NOT enter CHALLENGED, and re-issue a
         * fresh initial REGISTER with a NEW Call-ID. */
        struct ims_sip_tr a;
        struct ims_sip_tr_cfg cfg = {
            .impu="sip:u@ims.mnc008.mcc204.3gppnetwork.org",
            .impi="u@ims.mnc008.mcc204.3gppnetwork.org",
            .pcscf="2001:db8::1", .local_ip="2001:db8::2",
            .port=5062, .pcscf_port=5060,
            .sec_offer="ipsec-3gpp;alg=hmac-sha-1-96;ealg=aes-cbc;prot=esp;"
                       "mod=trans;spi-c=4096;spi-s=4097;port-c=5062;port-s=5064",
            .security_first=true };
        const struct ims_sip_tr_io io = { .send=fake_send, .recv=NULL };
        assert(ims_sip_tr_open(&a, &cfg, &io, NULL, NULL));
        assert(ims_sip_tr_start(&a));
        char callid_a[128];
        assert(ims_sip_header(a.reg_request, a.reg_request_len, "Call-ID", callid_a, sizeof callid_a));
        static const char d401[] =
            "SIP/2.0 401 Unauthorized\r\n"
            "WWW-Authenticate: Digest realm=\"ims.mnc008.mcc204.3gppnetwork.org\", "
            "nonce=\"AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=\", "
            "algorithm=AKAv1-MD5\r\n"
            "Security-Server: ipsec-3gpp; q=0.1; alg=hmac-sha-1-96; "
            "ealg=aes-cbc; spi-c=1; spi-s=0; port-c=33470; port-s=6000\r\n"
            "Content-Length: 0\r\n\r\n";
        reply(&a, (const uint8_t *)d401, sizeof d401 - 1);
        assert(a.phase == IMS_SIP_TR_SECURE_REGISTER_SENT);   /* not CHALLENGED */
        assert(!a.sec_server_valid);
        char callid_b[128];
        assert(ims_sip_header(a.reg_request, a.reg_request_len, "Call-ID", callid_b, sizeof callid_b));
        assert(strcmp(callid_a, callid_b) != 0);              /* NEW Call-ID */
        assert(memmem(captured, captured_len, "Require: sec-agree", 18));
        ims_sip_tr_close(&a);
    }

    /* 9b. POST-AKA SELF RE-OPEN (prev == t). radiod re-opens the transport
     * in place after installing the SAs; that path must carry the satisfied
     * challenge (auth_ready) so the NEXT tick still dispatches the protected
     * REGISTER. Before the fix auth() never set auth_ready, so the self
     * re-open discarded the 401 challenge + RES, decayed to IDLE and only a
     * fresh *initial* REGISTER was ever sent. */
    {
        struct ims_sip_tr a;
        struct ims_sip_tr_cfg cfg = {
            .impu="sip:u@ims.mnc008.mcc204.3gppnetwork.org",
            .impi="u@ims.mnc008.mcc204.3gppnetwork.org",
            .pcscf="2001:db8::1", .local_ip="2001:db8::2",
            .port=5062, .pcscf_port=5060,
            .sec_offer="ipsec-3gpp;alg=hmac-sha-1-96;ealg=aes-cbc;prot=esp;"
                       "mod=trans;spi-c=4096;spi-s=4097;port-c=5062;port-s=5064",
            .security_first=true };
        const struct ims_sip_tr_io io = { .send=fake_send, .recv=NULL };
        assert(ims_sip_tr_open(&a, &cfg, &io, NULL, NULL));
        assert(ims_sip_tr_start(&a));
        static const char s401[] =
            "SIP/2.0 401 Unauthorized\r\n"
            "WWW-Authenticate: Digest realm=\"ims.mnc008.mcc204.3gppnetwork.org\", "
            "nonce=\"AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=\", "
            "algorithm=AKAv1-MD5, qop=\"auth\"\r\n"
            "Security-Server: ipsec-3gpp;alg=hmac-sha-1-96;ealg=aes-cbc;"
            "spi-c=61154599;spi-s=61154598;port-c=33230;port-s=6000\r\n"
            "Content-Length: 0\r\n\r\n";
        reply(&a, (const uint8_t *)s401, sizeof s401 - 1);
        assert(a.phase == IMS_SIP_TR_CHALLENGED && a.sec_server_valid);
        unsigned char res[8] = {1,2,3,4,5,6,7,8};
        assert(ims_sip_tr_auth(&a, res, sizeof res));
        assert(a.auth_ready);
        /* Self re-open with the SAME object, as radiod does after the install. */
        assert(ims_sip_tr_open(&a, &cfg, &io, NULL, &a));
        assert(a.auth_ready && a.auth_ready_reopened);
        assert(a.phase == IMS_SIP_TR_CHALLENGED);
        assert(a.sec_server_valid && strstr(a.sec_server, "spi-c=61154599"));
        assert(a.res_b64[0] != 0);
        reset_capture();
        assert(ims_sip_tr_tick(&a, 1000, true) == IMS_SIP_TR_AUTH_SENT);
        assert(send_called);
        assert(memmem(captured, captured_len, "Authorization: Digest ", 22));
        assert(memmem(captured, captured_len, "Security-Verify: ipsec-3gpp",
                      strlen("Security-Verify: ipsec-3gpp")));
        /* Security-Verify (peer SPIs) present; the SPI list is non-zero. */
        assert(memmem(captured, captured_len, "spi-c=61154599", 14));
        assert(!memmem(captured, captured_len, "spi-c=0;", 7));
        assert(!memmem(captured, captured_len, "spi-s=0;", 7));
        ims_sip_tr_close(&a);
    }

    /* ---- SMS-over-IMS response classification (TS 24.341) ----
     * Only a response whose CSeq method is MESSAGE is an SMS transaction
     * result; a REGISTER reply (incl. REGISTER 480) is NEVER an SMS result. */
    {
        int code=0;
        const char *msg200="SIP/2.0 200 OK\r\nCSeq: 1 MESSAGE\r\nContent-Length: 0\r\n\r\n";
        assert(ims_sip_tr_classify((const uint8_t *)msg200, strlen(msg200), &code)
               == IMS_SIP_TR_MSG_ACCEPTED && code==200);
        const char *msg503="SIP/2.0 503 Service Unavailable\r\nCSeq: 1 MESSAGE\r\n\r\n";
        assert(ims_sip_tr_classify((const uint8_t *)msg503, strlen(msg503), &code)
               == IMS_SIP_TR_MSG_REJECTED && code==503);
        const char *msg100="SIP/2.0 100 Trying\r\nCSeq: 1 MESSAGE\r\n\r\n";
        assert(ims_sip_tr_classify((const uint8_t *)msg100, strlen(msg100), &code)
               == IMS_SIP_TR_MSG_PROVISIONAL && code==100);
        const char *reg480="SIP/2.0 480 Temporarily Unavailable\r\nCSeq: 1 REGISTER\r\n\r\n";
        assert(ims_sip_tr_classify((const uint8_t *)reg480, strlen(reg480), &code)
               == IMS_SIP_TR_MSG_NONE);
        const char *noreq="MESSAGE sip:x@y SIP/2.0\r\nCSeq: 1 MESSAGE\r\n\r\n";
        assert(ims_sip_tr_classify((const uint8_t *)noreq, strlen(noreq), &code)
               == IMS_SIP_TR_MSG_NONE);
    }

    /* Security-first profile: the FIRST REGISTER asserts sec-agree and the FSM
     * uses SECURE_REGISTER_SENT; a 401 with a complete ipsec-3gpp
     * Security-Server still transitions to CHALLENGED (AKA path intact). */
    {
        struct ims_sip_tr_cfg sc = {
            .impu = "sip:user@ims.mnc008.mcc204.3gppnetwork.org",
            .impi = "user@ims.mnc008.mcc204.3gppnetwork.org",
            .pcscf = "2001:db8::1",
            .local_ip = "2001:db8::2",
            .port = 5062, .pcscf_port = 5060,
            .sec_offer = "alg=hmac-sha-1-96;ealg=aes-cbc;prot=esp;mod=trans;"
                         "spi-c=4096;spi-s=4097;port-c=5062;port-s=5064",
            .security_first = true,
        };
        struct ims_sip_tr u;
        assert(ims_sip_tr_open(&u, &sc, &io, NULL, NULL));
        reset_capture();
        assert(ims_sip_tr_start(&u));
        assert(u.phase == IMS_SIP_TR_SECURE_REGISTER_SENT);
        assert(strstr((const char *)captured, "Require: sec-agree") != NULL);
        assert(strstr((const char *)captured, "Proxy-Require: sec-agree") != NULL);
        assert(strstr((const char *)captured, "Security-Client: ipsec-3gpp") != NULL);
        static const char sc401[] =
            "SIP/2.0 401 Unauthorized\r\n"
            "WWW-Authenticate: Digest realm=\"ims.mnc008.mcc204.3gppnetwork.org\", "
            "nonce=\"AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=\", "
            "algorithm=AKAv1-MD5, qop=\"auth\"\r\n"
            "Security-Server: ipsec-3gpp;alg=hmac-sha-1-96;ealg=aes-cbc;prot=esp;"
            "mod=trans;spi-c=4097;spi-s=4096;port-c=5064;port-s=5062\r\n"
            "Content-Length: 0\r\n\r\n";
        reply(&u, (const uint8_t *)sc401, sizeof sc401 - 1);
        assert(u.phase == IMS_SIP_TR_CHALLENGED);
        ims_sip_tr_close(&u);
    }


    /* ---- P6: nonce grammar (RFC 3310 extra server data) and bounded auth ---- */
    {
        struct ims_sip_tr a;
        struct ims_sip_tr_cfg cfg = {
            .impu="sip:u@ims.mnc008.mcc204.3gppnetwork.org",
            .impi="u@ims.mnc008.mcc204.3gppnetwork.org",
            .pcscf="2001:db8::1", .local_ip="2001:db8::2",
            .port=5062, .pcscf_port=5060, .sec_offer=NULL };
        const struct ims_sip_tr_io io = { .send=fake_send, .recv=NULL };
        assert(ims_sip_tr_open(&a, &cfg, &io, NULL, NULL));
        assert(ims_sip_tr_start(&a));
        /* 40-octet nonce (RAND||AUTN||8 server octets) must CHALLENGE. */
        static const char c401x[] =
            "SIP/2.0 401 Unauthorized\r\n"
            "WWW-Authenticate: Digest realm=\"r\", "
            "nonce=\"AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA\", "
            "algorithm=AKAv1-MD5\r\nContent-Length: 0\r\n\r\n";
        reply(&a, (const uint8_t *)c401x, sizeof c401x - 1);
        assert(a.phase == IMS_SIP_TR_CHALLENGED);
        assert(!strcmp(a.qop,"none"));   /* qop absent -> legacy digest */
        /* USIM result never arrives: the challenge MUST time out (FAILED),
         * not remain pending forever. */
        ims_sip_tr_auth_timeout(&a, 1000);
        assert(a.phase == IMS_SIP_TR_CHALLENGED);
        ims_sip_tr_auth_timeout(&a, 1000 + 13000);
        assert(a.phase == IMS_SIP_TR_FAILED);
        ims_sip_tr_close(&a);
    }
    {
        /* A malformed (too short) nonce must NOT arm an AKA: FAILED. */
        struct ims_sip_tr a;
        struct ims_sip_tr_cfg cfg = {
            .impu="sip:u@ims.mnc008.mcc204.3gppnetwork.org",
            .impi="u@ims.mnc008.mcc204.3gppnetwork.org",
            .pcscf="2001:db8::1", .local_ip="2001:db8::2",
            .port=5062, .pcscf_port=5060, .sec_offer=NULL };
        const struct ims_sip_tr_io io = { .send=fake_send, .recv=NULL };
        assert(ims_sip_tr_open(&a, &cfg, &io, NULL, NULL));
        assert(ims_sip_tr_start(&a));
        static const char bad[] =
            "SIP/2.0 401 Unauthorized\r\n"
            "WWW-Authenticate: Digest realm=\"r\", nonce=\"AQID\", algorithm=AKAv1-MD5\r\n"
            "Content-Length: 0\r\n\r\n";
        reply(&a, (const uint8_t *)bad, sizeof bad - 1);
        assert(a.phase == IMS_SIP_TR_FAILED);
        ims_sip_tr_close(&a);
    }

    /* ---- P9: a REFRESH failing for transient reasons keeps REGISTERED ---- */
    {
        struct ims_sip_tr a;
        struct ims_sip_tr_cfg cfg = {
            .impu="sip:u@ims.mnc008.mcc204.3gppnetwork.org",
            .impi="u@ims.mnc008.mcc204.3gppnetwork.org",
            .pcscf="2001:db8::1", .local_ip="2001:db8::2",
            .port=5062, .pcscf_port=5060, .sec_offer=NULL };
        const struct ims_sip_tr_io io = { .send=fake_send, .recv=NULL };
        assert(ims_sip_tr_open(&a, &cfg, &io, NULL, NULL));
        assert(ims_sip_tr_start(&a));
        static const char ch[] =
            "SIP/2.0 401 Unauthorized\r\n"
            "WWW-Authenticate: Digest realm=\"r\", "
            "nonce=\"AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=\", "
            "algorithm=AKAv1-MD5, qop=\"auth\"\r\nContent-Length: 0\r\n\r\n";
        reply(&a,(const uint8_t *)ch,sizeof ch-1);
        unsigned char res[8]={1,2,3,4,5,6,7,8};
        assert(ims_sip_tr_auth(&a,res,sizeof res));
        assert(ims_sip_tr_tick(&a,1000,true)==IMS_SIP_TR_AUTH_SENT);
        static const char ok[] =
            "SIP/2.0 200 OK\r\n"
            "P-Associated-URI: <sip:+31612345678@ims.mnc008.mcc204.3gppnetwork.org>\r\n"
            "Contact: <sip:u@[2001:db8::2]:5062>;expires=3600\r\n"
            "Content-Length: 0\r\n\r\n";
        reply(&a,(const uint8_t *)ok,sizeof ok-1);
        assert(ims_sip_tr_registered(&a));
        /* Refresh interval trigger (80% of 3600s = 2880s). */
        clock_ms = 1000+2880000;
        assert(ims_sip_tr_tick(&a,clock_ms,true)==IMS_SIP_TR_REFRESH_SENT);
        assert(ims_sip_tr_registered(&a));
        /* 480 with Retry-After on the REFRESH: NOT a deregistration. */
        static const char e480[] =
            "SIP/2.0 480 Temporarily Unavailable\r\nRetry-After: 60\r\nContent-Length: 0\r\n\r\n";
        reply(&a,(const uint8_t *)e480,sizeof e480-1);
        assert(a.phase == IMS_SIP_TR_REGISTERED);
        assert(ims_sip_tr_registered(&a));
        /* A refresh answered 423 (Interval Too Brief) with a LARGER
         * Min-Expires is corrected and re-sent, still REGISTERED; if the
         * correction is impossible the prior grant MUST survive. */
        clock_ms += 60000;
        assert(ims_sip_tr_tick(&a,clock_ms,true)==IMS_SIP_TR_REFRESH_SENT);
        static const char e423[] = "SIP/2.0 423 Interval Too Brief\r\nMin-Expires: 7200\r\nContent-Length: 0\r\n\r\n";
        reply(&a,(const uint8_t *)e423,sizeof e423-1);
        assert(a.phase == IMS_SIP_TR_REFRESH_SENT && a.expires_s == 7200);
        assert(ims_sip_tr_registered(&a));
        /* 401 during a refresh -> CHALLENGED (reauth) but the prior grant is
         * still valid until proven otherwise. */
        clock_ms += 60000;
        assert(ims_sip_tr_tick(&a,clock_ms,true)==IMS_SIP_TR_REFRESH_SENT);
        /* A genuine registrar challenge for THAT refresh continues the same
         * transaction (same branch/CSeq), so it is a NEW re-auth, not the
         * already-answered initial challenge (D-REG-4 covers replays of that
         * one: an identical initial challenge re-sent to the SAME transaction
         * is a retransmission whose answer was already processed). Use a
         * nonce the transaction has not seen to represent a live re-challenge
         * without replaying the recorded datagram. */
        static const char ch_refresh[] =
            "SIP/2.0 401 Unauthorized\r\n"
            "WWW-Authenticate: Digest realm=\"r\", "
            "nonce=\"BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB=\", "
            "algorithm=AKAv1-MD5, qop=\"auth\"\r\nContent-Length: 0\r\n\r\n";
        reply(&a,(const uint8_t *)ch_refresh,sizeof ch_refresh-1);
        assert(a.phase == IMS_SIP_TR_CHALLENGED);
        assert(a.refreshing == true);
        /* Successful reauth 200 with a NEW platform-derived lifetime restores
         * REGISTERED and adopts the network value for the next refresh. */
        assert(ims_sip_tr_auth(&a,res,sizeof res));
        clock_ms += 10000;
        assert(ims_sip_tr_tick(&a,clock_ms,true)==IMS_SIP_TR_AUTH_SENT);
        static const char ok2[] =
            "SIP/2.0 200 OK\r\n"
            "Contact: <sip:u@[2001:db8::2]:5062>;expires=7200\r\n"
            "Content-Length: 0\r\n\r\n";
        reply(&a,(const uint8_t *)ok2,sizeof ok2-1);
        assert(a.phase == IMS_SIP_TR_REGISTERED && !a.refreshing);
        assert(a.refresh_ms == a.now_ms + 7200u*800u);
        ims_sip_tr_close(&a);
    }

    /* ---- P9: an initial REGISTER 480 still goes to RETRY_WAIT and does
     *          NOT claim REGISTERED. ---- */
    {
        struct ims_sip_tr a;
        struct ims_sip_tr_cfg cfg = {
            .impu="sip:u@ims.mnc008.mcc204.3gppnetwork.org",
            .impi="u@ims.mnc008.mcc204.3gppnetwork.org",
            .pcscf="2001:db8::1", .local_ip="2001:db8::2",
            .port=5062, .pcscf_port=5060, .sec_offer=NULL };
        const struct ims_sip_tr_io io = { .send=fake_send, .recv=NULL };
        assert(ims_sip_tr_open(&a, &cfg, &io, NULL, NULL));
        assert(ims_sip_tr_start(&a));
        static const char e480[] =
            "SIP/2.0 480 Temporarily Unavailable\r\nRetry-After: 30\r\nContent-Length: 0\r\n\r\n";
        reply(&a,(const uint8_t *)e480,sizeof e480-1);
        assert(a.phase == IMS_SIP_TR_RETRY_WAIT && !ims_sip_tr_registered(&a));
        ims_sip_tr_close(&a);
    }

    /* ---- Autostart: an IDLE tick with a ready transport must send the
     *      initial REGISTER (so radiod can drive the FSM from tick()). ---- */
    {
        struct ims_sip_tr a;
        struct ims_sip_tr_cfg cfg = {
            .impu="sip:u@ims.mnc008.mcc204.3gppnetwork.org",
            .impi="u@ims.mnc008.mcc204.3gppnetwork.org",
            .pcscf="2001:db8::1", .local_ip="2001:db8::2",
            .port=5062, .pcscf_port=5060, .sec_offer=NULL };
        const struct ims_sip_tr_io io = { .send=fake_send, .recv=NULL };
        assert(ims_sip_tr_open(&a, &cfg, &io, NULL, NULL));
        reset_capture();
        assert(ims_sip_tr_tick(&a,1000,true)==IMS_SIP_TR_REGISTER_SENT);
        assert(send_called);
        ims_sip_tr_close(&a);
    }


    /* ---- Production-shape sizing: a full 4-alternative Security-Client
     * offer must still open, build and send the initial REGISTER (this
     * failed on the Linux build while the small-offer host tests passed). */
    {
        struct ims_sip_tr u;
        char offer[IMS_SIP_TR_SEC_OFFER_MAX];
        assert(ims_security_build_client(offer,sizeof offer,4096,4097,5062,5064)>0);
        assert(strlen(offer)>320);
        struct ims_sip_tr_cfg sc = {
            .impu = "sip:204080121840266@ims.mnc008.mcc204.3gppnetwork.org",
            .impi = "204080121840266@ims.mnc008.mcc204.3gppnetwork.org",
            .pcscf = "2a02:a47e:e000:100::116",
            .local_ip = "2a02:a420:2df0:a815:87f0:7336:a3af:7086",
            .port = 5062, .pcscf_port = 5060,
            .sec_offer = offer, .security_first = true,
            .cell_id="076f31f", .home_plmn="20408", .utran_tac=0x846e,
        };
        assert(ims_sip_tr_open(&u, &sc, &io, NULL, NULL));
        reset_capture();
        assert(ims_sip_tr_start(&u));
        assert(u.phase == IMS_SIP_TR_SECURE_REGISTER_SENT);
        assert(captured_len > 0);
        assert(memmem(captured,captured_len,"Security-Client: ipsec-3gpp",strlen("Security-Client: ipsec-3gpp")));
        assert(memmem(captured,captured_len,"ealg=null",9));
        assert(memmem(captured,captured_len,"utran-cell-id-3gpp=20408",strlen("utran-cell-id-3gpp=20408")));
        assert(memmem(captured,captured_len,"+g.3gpp.smsip;expires=3600",strlen("+g.3gpp.smsip;expires=3600")));
        ims_sip_tr_close(&u);
    }


    /* ---- RFC 3261 7.3.1: a FOLDED WWW-Authenticate (the live KPN P-CSCF
     * form) must be unfolded before parsing, or only realm survives and the
     * challenge is lost. Nonce includes 16 octets of server data (48 total). */
    {
        struct ims_sip_tr a;
        struct ims_sip_tr_cfg cfg = {
            .impu="sip:u@ims.mnc008.mcc204.3gppnetwork.org",
            .impi="u@ims.mnc008.mcc204.3gppnetwork.org",
            .pcscf="2001:db8::1", .local_ip="2001:db8::2",
            .port=5062, .pcscf_port=5060, .sec_offer=NULL };
        const struct ims_sip_tr_io io = { .send=fake_send, .recv=NULL };
        assert(ims_sip_tr_open(&a, &cfg, &io, NULL, NULL));
        assert(ims_sip_tr_start(&a));
        static const char folded[] =
            "SIP/2.0 401 Unauthorized\r\n"
            "WWW-Authenticate: Digest realm=\"ims.mnc008.mcc204.3gppnetwork.org\",\r\n"
            "   nonce=\"AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA\",\r\n"
            "   algorithm=AKAv1-MD5,\r\n"
            "   qop=\"auth\"\r\n"
            "Security-Server: ipsec-3gpp; q=0.1; alg=hmac-sha-1-96; ealg=aes-cbc;"
            " spi-c=61153025; spi-s=61153024; port-c=33231; port-s=6000\r\n"
            "Content-Length: 0\r\n\r\n";
        reply(&a, (const uint8_t *)folded, sizeof folded - 1);
        assert(a.phase == IMS_SIP_TR_CHALLENGED);
        assert(!strcmp(a.alg,"AKAv1-MD5") && !strcmp(a.qop,"auth"));
        assert(strstr(a.nonce,"AAAAAAAA") != NULL);
        char off[IMS_SIP_TR_SEC_OFFER_MAX], lip[64], rip[64]; int fam=0;
        assert(ims_sip_tr_security_params(&a,off,sizeof off,lip,sizeof lip,rip,sizeof rip,&fam));
        assert(strstr(off,"spi-c=61153025") && strstr(off,"q=0.1"));
        /* The Security-Server with q= and spaces must negotiate. */
        struct ims_security sc; memset(&sc,0,sizeof sc);
        char client[512];
        assert(ims_security_build_client(client,sizeof client,4096,4097,5062,5064)>0);
        assert(ims_security_negotiate(&sc,client,off));
        assert(sc.remote.spi_c==61153025 && sc.remote.spi_s==61153024);
        assert(sc.local.spi_c==4096 && sc.local.port_c==5062);
        /* Then a successful USIM AKA continues the transaction. */
        unsigned char res[8]={1,2,3,4,5,6,7,8};
        assert(ims_sip_tr_auth(&a,res,sizeof res));
        reset_capture();
        assert(ims_sip_tr_tick(&a,clock_ms,true)==IMS_SIP_TR_AUTH_SENT);
        assert(memmem(captured,captured_len,"Security-Verify: ipsec-3gpp",strlen("Security-Verify: ipsec-3gpp")));
        ims_sip_tr_close(&a);
    }

    /* late/duplicate 401 must not orphan the confirmed registration */
    {
        struct ims_sip_tr_cfg rcfg = {
            .impu = "sip:user@ims.mnc008.mcc204.3gppnetwork.org",
            .impi = "user@ims.mnc008.mcc204.3gppnetwork.org",
            .pcscf = "2001:db8::1",
            .local_ip = "2001:db8::2",
            .port = 5062,
            .pcscf_port = 5060,
        };
        regression_late_401(&rcfg, &io);
    }

    ims_sip_tr_close(&t);
    puts("IMS SIP transport FSM: PASS");
    return 0;
}

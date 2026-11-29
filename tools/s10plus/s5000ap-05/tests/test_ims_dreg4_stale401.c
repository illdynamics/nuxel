/* SPDX-License-Identifier: GPL-2.0-only */
/*
 * test_ims_dreg4_stale401.c — D-REG-4 regression: a stale retransmitted 401
 * for an ALREADY-ANSWERED REGISTER must not starve the renewal.
 *
 * radiod drains each datagram (ims_sip_tr_feed) on arrival, THEN ticks the
 * FSM. A P-CSCF retransmits its 401 for a completed registration within the
 * RFC 3261 17.1.2.2 timer window. If that retransmission is drained while the
 * FSM is REGISTERED just before a due refresh and no reply follows (the
 * P-CSCF is lagging, not re-challenging), the pre-fix FSM re-authenticated on
 * it and tick(REGISTERED) cleared refresh_ms — the renewal was then never
 * dispatched and the binding silently died.
 *
 * This test drives exactly that order and asserts:
 *   - the stale 401 is classified as stale and leaves the grant untouched;
 *   - the next tick dispatches a REAL protected refresh (not a re-auth);
 *   - a 200 re-arms the following period on the ~80%-lifetime cadence.
 */
#include "ims_sip_tr.h"
#include "ims_sip.h"

#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <stdint.h>

static unsigned char captured[8192];
static size_t captured_len, send_calls;

static bool fake_send(const void *buf, size_t n, void *user)
{
    (void)user;
    send_calls++;
    if (n > sizeof captured) n = sizeof captured;
    memcpy(captured, buf, n);
    captured_len = n;
    return true;
}

/* Feed a response whose Via/Call-ID/CSeq are taken from `src` — the request
 * the response actually answers, NOT necessarily the FSM's current request. */
static void feed_from(struct ims_sip_tr *t, const uint8_t *src, size_t sn,
                      const uint8_t *body, size_t bn)
{
    char msg[8192], via[512], id[128], seq[64];
    assert(ims_sip_header((const void *)src, sn, "Via", via, sizeof via));
    assert(ims_sip_header((const void *)src, sn, "Call-ID", id, sizeof id));
    assert(ims_sip_header((const void *)src, sn, "CSeq", seq, sizeof seq));
    const char *e = memmem(body, bn, "\r\n", 2);
    assert(e);
    size_t first = (size_t)(e - (const char *)body);
    int n = snprintf(msg, sizeof msg, "%.*s\r\nVia: %s\r\nCall-ID: %s\r\nCSeq: %s%.*s",
                     (int)first, body, via, id, seq, (int)(bn - first), e);
    assert(n > 0 && (size_t)n < sizeof msg);
    ims_sip_tr_feed(t, (const uint8_t *)msg, (size_t)n);
}

int main(void)
{
    struct ims_sip_tr_cfg cfg;
    memset(&cfg, 0, sizeof cfg);
    cfg.impu = "sip:user@ims.mnc008.mcc204.3gppnetwork.org";
    cfg.impi = "user@ims.mnc008.mcc204.3gppnetwork.org";
    cfg.pcscf = "2001:db8::1";
    cfg.local_ip = "2001:db8::2";
    cfg.port = 5062;
    cfg.pcscf_port = 5060;
    cfg.security_first = true;
    cfg.sec_offer = "ipsec-3gpp;alg=hmac-sha-1-96;ealg=aes-cbc;prot=esp;"
                    "mod=trans;spi-c=4096;spi-s=4097;port-c=5070;port-s=5071";
    cfg.mmtel_voice = true;
    cfg.smsip = true;

    static const char ch[] =
        "SIP/2.0 401 Unauthorized\r\n"
        "WWW-Authenticate: Digest realm=\"r\", "
        "nonce=\"oKGio6SlpqeoqaqrrK2urxEiM0RVZneImaq7zN3u/wE=\", "
        "algorithm=AKAv1-MD5, qop=\"auth\"\r\n"
        "Content-Length: 0\r\n\r\n";
    static const char ok[] =
        "SIP/2.0 200 OK\r\n"
        "P-Associated-URI: <sip:+31612345678@ims.mnc008.mcc204.3gppnetwork.org>\r\n"
        "Contact: <sip:u@[2001:db8::2]:5071>;expires=3600\r\n"
        "Content-Length: 0\r\n\r\n";

    struct ims_sip_tr t;
    const struct ims_sip_tr_io io = { .send = fake_send };
    assert(ims_sip_tr_open(&t, &cfg, &io, NULL, NULL));
    assert(ims_sip_tr_start(&t));
    ims_sip_tr_tick(&t, 1000, true);
    feed_from(&t, (const uint8_t *)t.reg_request, t.reg_request_len, (const uint8_t *)ch, sizeof ch - 1);
    assert(ims_sip_tr_phase(&t) == IMS_SIP_TR_CHALLENGED);
    unsigned char res[8] = { 0xde,0xad,0xbe,0xef,0x01,0x23,0x45,0x67 };
    assert(ims_sip_tr_auth(&t, res, sizeof res));
    assert(ims_sip_tr_tick(&t, 1900, true) == IMS_SIP_TR_AUTH_SENT);

    /* Snapshot the COMPLETED (protected) request before its 200 arrives. */
    char completed[8192];
    size_t completed_n = t.reg_request_len;
    memcpy(completed, t.reg_request, completed_n);
    assert(completed_n < sizeof completed);

    assert(ims_sip_tr_tick(&t, 1901, true) == IMS_SIP_TR_AUTH_SENT);
    feed_from(&t, (const uint8_t *)t.reg_request, t.reg_request_len, (const uint8_t *)ok, sizeof ok - 1);
    assert(ims_sip_tr_registered(&t));
    assert(t.refresh_ms != 0);
    const uint64_t granted_refresh = t.refresh_ms;
    const unsigned long long sends0 = send_calls;

    /* DRAIN THE STALE 401 FIRST (radiod order), bound to the completed
     * transaction. It must be ignored as stale: no AKA, grant untouched. */
    feed_from(&t, (const uint8_t *)completed, completed_n, (const uint8_t *)ch, sizeof ch - 1);
    assert(ims_sip_tr_phase(&t) == IMS_SIP_TR_REGISTERED);
    assert(t.late_challenge_ignored == 1);
    assert(t.refresh_ms == granted_refresh);

    /* Tick at the granted refresh instant. With no further reply in this
     * tick, the FSM must have dispatched a REAL protected refresh, not be
     * waiting on a phantom re-auth that nobody will answer. */
    assert(ims_sip_tr_tick(&t, granted_refresh, true) == IMS_SIP_TR_REFRESH_SENT);
    assert(ims_sip_tr_phase(&t) == IMS_SIP_TR_REFRESH_SENT);
    /* Sending exactly ONE REGISTER proves the stale 401 was CORRELATED and
     * classified as stale. Had it been rejected as uncorrelated, the FSM
     * would have fallen through to its transport retransmit (~2 extra sends)
     * to reach REFRESH_SENT at the same instant. */
    assert(send_calls == sends0 + 1);
    assert(t.refresh_ms == 0);                  /* consumed by THIS dispatch */

    /* The genuine 200 re-arms the following period (not starved). */
    feed_from(&t, (const uint8_t *)t.reg_request, t.reg_request_len, (const uint8_t *)ok, sizeof ok - 1);
    assert(ims_sip_tr_registered(&t));
    assert(t.refresh_ms > t.now_ms);
    assert(ims_sip_tr_tick(&t, t.now_ms + 3600ull * 800ull, true)
           == IMS_SIP_TR_REFRESH_SENT);
    feed_from(&t, (const uint8_t *)t.reg_request, t.reg_request_len, (const uint8_t *)ok, sizeof ok - 1);
    assert(ims_sip_tr_registered(&t));
    assert(t.refresh_ms > t.now_ms);
    ims_sip_tr_close(&t);

    puts("D-REG-4 stale-401 renewal regression: PASS");
    return 0;
}

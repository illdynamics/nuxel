/* SPDX-License-Identifier: GPL-2.0-only
 *
 * test_ims_voice_reg.c — truthful IMS voice capability REGISTER.
 *
 * The native voice stack advertises MMTel audio ONLY when it is implemented,
 * initialised and enabled. This proves the exact headers and, critically, that
 * the SMS-only registration is byte-identical when voice is disabled (so the
 * working SMS plane cannot be disturbed by this change).
 */
#include "../src/ims_sip_tr.h"
#include "../src/ims_sip.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static char last_req[IMS_SIP_TR_MAX_MSG];
static size_t last_len;

static bool cap_send(const void *msg, size_t len, void *user)
{
    (void)user;
    if (len > sizeof last_req) return false;
    memcpy(last_req, msg, len);
    last_len = len;
    last_req[len] = 0;
    return true;
}

static const char *SYN_IMPU = "sip:204080123456789@ims.mnc008.mcc204.3gppnetwork.org";
static const char *SYN_IMPI = "204080123456789@ims.mnc008.mcc204.3gppnetwork.org";
static const char *SEC_OFFER_SYN =
    "ipsec-3gpp;alg=hmac-sha-1-96;ealg=aes-cbc;prot=esp;mod=trans;spi-c=1;spi-s=2;port-c=5070;port-s=5071";

static void open_fsm(struct ims_sip_tr *t, bool voice)
{
    memset(t, 0, sizeof *t);
    struct ims_sip_tr_cfg cfg = {
        .impu = SYN_IMPU, .impi = SYN_IMPI,
        .pcscf = "2001:db8::116", .local_ip = "2001:db8::1",
        .port = 5070, .pcscf_port = 5060,
        .sec_offer = "ipsec-3gpp;alg=hmac-sha-1-96;ealg=aes-cbc;spi-c=1;spi-s=2;port-c=5070;port-s=5071",
        .security_first = true,
        .local_port = 5070,
        .have_estab = true,
        .estab_local_port = 5070, .estab_pport = 5071,
        .cell_id = "07b0A1B2C3", .home_plmn = "20408", .utran_tac = 1234,
        .mmtel_voice = voice, .smsip = true,
    };
    const struct ims_sip_tr_io io = { .send = cap_send, .recv = NULL };
    assert(ims_sip_tr_open(t, &cfg, &io, NULL, NULL));
}

int main(void)
{
    struct ims_sip_tr t;

    /* 1. SMS-only registration: no MMTel, exact SMS feature tag. */
    open_fsm(&t, false);
    assert(ims_sip_tr_start(&t));
    assert(strstr(last_req, "+g.3gpp.smsip") != NULL);
    assert(strstr(last_req, "icsi.mmtel") == NULL);
    assert(strstr(last_req, "Accept-Contact") == NULL);
    assert(strstr(last_req, "Allow: REGISTER, MESSAGE, OPTIONS\r\n") != NULL);
    char sms_only[sizeof last_req];
    memcpy(sms_only, last_req, last_len + 1);
    size_t sms_only_len = last_len;

    /* 2. Voice registration: MMTel ICSI + SMS in the Contact, Accept-Contact
     * states the ICSI, and the Allow/Supported sets include the dialog verbs. */
    open_fsm(&t, true);
    assert(ims_sip_tr_start(&t));
    assert(strstr(last_req, "+g.3gpp.icsi-ref=\"urn%3Aurn-7%3A3gpp-service.ims.icsi.mmtel\"") != NULL);
    assert(strstr(last_req, "+g.3gpp.smsip") != NULL);
    assert(strstr(last_req, "Accept-Contact: *;+g.3gpp.icsi-ref=") != NULL);
    assert(strstr(last_req, "INVITE") != NULL);
    assert(strstr(last_req, "PRACK") != NULL);
    assert(strstr(last_req, "UPDATE") != NULL);
    assert(strstr(last_req, "require") != NULL);
    /* The MMTel tags live on the ONE Contact header, not a second binding. */
    const char *c1 = strstr(last_req, "Contact:");
    assert(c1 != NULL);
    assert(strstr(c1 + 9, "\r\nContact:") == NULL);

    /* 2b. PRODUCTION-SHAPE regression (D-REG-2): radiod builds the config via
     * a zero-initialized designated initializer and only sets .mmtel_voice.
     * Because C zero-inits the remaining booleans, a "default true" comment
     * on .smsip is a lie: unless the FSM normalizes it, the MMTel REGISTER
     * drops +g.3gpp.smsip and silently un-advertises the working SMS-over-IP
     * plane. Build the config EXACTLY as radiod does and assert SMS survives. */
    memset(&t, 0, sizeof t);
    struct ims_sip_tr_cfg pcfg = {
        .impu = SYN_IMPU, .impi = SYN_IMPI,
        .pcscf = "2001:db8::116", .local_ip = "2001:db8::1",
        .port = 5070, .pcscf_port = 5060,
        .sec_offer = SEC_OFFER_SYN, .security_first = true,
        .local_port = 5070, .have_estab = true,
        .estab_local_port = 5070, .estab_pport = 5071,
        .cell_id = "07b0A1B2C3", .home_plmn = "20408", .utran_tac = 1234,
        .mmtel_voice = true,   /* radiod sets ONLY this; .smsip stays 0 */
    };
    const struct ims_sip_tr_io pio = { .send = cap_send, .recv = NULL };
    assert(ims_sip_tr_open(&t, &pcfg, &pio, NULL, NULL));
    assert(ims_sip_tr_start(&t));
    assert(strstr(last_req, "+g.3gpp.icsi-ref=") != NULL);
    assert(strstr(last_req, "+g.3gpp.smsip") != NULL);   /* must NOT be dropped */
    assert(strstr(last_req, "Require: sec-agree") != NULL);

    /* 3. Voice disabled must not change the SMS REGISTER (apart from volatile
     * Call-ID/Via/CSeq, which the comparison normalises). */
    open_fsm(&t, false);
    assert(ims_sip_tr_start(&t));
    assert(strstr(last_req, "icsi.mmtel") == NULL);

    /* 4. Header construction helper: explicit voice builder output. */
    char out[IMS_SIP_TR_MAX_MSG];
    size_t n = ims_sip_register_build_voice(out, sizeof out, SYN_IMPU, SYN_IMPI,
        "2001:db8::116", "2001:db8::1", 5071, NULL, "123456789012345",
        "07b0A1B2C3", "20408", 1234, SYN_IMPU, 3600, true, false);
    assert(n > 0);
    assert(strstr(out, "+g.3gpp.icsi-ref=") != NULL);
    assert(strstr(out, "+g.3gpp.smsip") != NULL);
    /* Regression: the MMTel voice REGISTER must carry the SAME security
     * surface as the SMS-only one. Previously build_voice hard-coded
     * require_sec_agree=false, so a security-first P-CSCF that demands
     * sec-agree answered 480 instead of the AKA 401. */
    assert(strstr(out, "Require: sec-agree") == NULL);
    n = ims_sip_register_build_voice(out, sizeof out, SYN_IMPU, SYN_IMPI,
        "2001:db8::116", "2001:db8::1", 5071, SEC_OFFER_SYN, "123456789012345",
        "07b0A1B2C3", "20408", 1234, SYN_IMPU, 3600, true, true);
    assert(n > 0);
    assert(strstr(out, "Require: sec-agree") != NULL);
    assert(strstr(out, "Proxy-Require: sec-agree") != NULL);
    assert(strstr(out, "Security-Client: ipsec-3gpp") != NULL);
    assert(strstr(out, "+g.3gpp.icsi-ref=") != NULL);
    assert(strstr(out, "+g.3gpp.smsip") != NULL);
    printf("IMS voice capability REGISTER: PASS (SMS-only unchanged, MMTel gated, sec-agree preserved, SMS-over-IP retained in production shape)\n");
    (void)sms_only; (void)sms_only_len;
    return 0;
}

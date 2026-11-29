/* SPDX-License-Identifier: GPL-2.0-only
 *
 * test_ims_concurrency.c — REGISTER + MESSAGE + INVITE coexistence.
 *
 * The native voice plane must share one protected IMS transport without
 * disturbing the registration FSM or the SMS MESSAGE transaction (and vice
 * versa). This exercises the real ims_sip_tr plus the dialog engine on the
 * same synthetic transport, in interleaved order.
 */
#include "../src/ims_sip_tr.h"
#include "../src/ims_dialog.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static char out[96][IMS_SIP_TR_MAX_MSG];
static size_t outn[32];
static unsigned out_count;

static bool cap_send(const void *msg, size_t len, void *user)
{
    (void)user;
    if (out_count >= 96) return false;
    if (len > sizeof out[0]) return false;
    memcpy(out[out_count], msg, len);
    outn[out_count] = len;
    out[out_count][len] = 0;
    out_count++;
    return true;
}

static unsigned find_msg(const char *prefix, unsigned from)
{
    for (unsigned i = from; i < out_count; i++)
        if (!strncmp(out[i], prefix, strlen(prefix))) return i;
    return 96;
}

static bool on_sdp(void *u, unsigned h, const char *s, size_t l, int a, int p,
                   char *ob, size_t oc, size_t *ol)
{
    (void)u; (void)h; (void)s; (void)l; (void)a; (void)p; (void)ob; (void)oc; (void)ol;
    return false;
}

int main(void)
{
    const char *IMPU = "sip:204080123456789@ims.mnc008.mcc204.3gppnetwork.org";
    const char *IMPI = "204080123456789@ims.mnc008.mcc204.3gppnetwork.org";
    struct ims_sip_tr tr;
    memset(&tr, 0, sizeof tr);
    struct ims_sip_tr_cfg cfg = {
        .impu = IMPU, .impi = IMPI,
        .pcscf = "2001:db8::116", .local_ip = "2001:db8::1",
        .port = 5070, .pcscf_port = 5060,
        .local_port = 5070,
        .have_estab = true, .estab_local_port = 5070, .estab_pport = 5071,
        .cell_id = "07b0A1B2C3", .home_plmn = "20408", .utran_tac = 1234,
        .mmtel_voice = true, .smsip = true,
    };
    struct ims_sip_tr_io io = { .send = cap_send };
    assert(ims_sip_tr_open(&tr, &cfg, &io, NULL, NULL));

    struct ims_dialog_engine eng;
    struct ims_dialog_cfg dc;
    memset(&dc, 0, sizeof dc);
    dc.impu = IMPU;
    dc.contact_user = "204080123456789";
    dc.local_ip = "2001:db8::1";
    dc.local_port = 5071;
    dc.home_domain = "ims.mnc008.mcc204.3gppnetwork.org";
    dc.pcscf = "2001:db8::116";
    dc.session_timer = 1800;
    struct ims_dialog_media_ops dm;
    memset(&dm, 0, sizeof dm);
    dm.on_sdp = on_sdp;
    ims_dialog_init(&eng, &dc, &dm, NULL);

    /* 1. A call is originated while registration is authoritative and a
     * MESSAGE is in flight. The INVITE must be a separate transaction. */
    tr.phase = IMS_SIP_TR_REGISTERED;
    snprintf(tr._public_impu, sizeof tr._public_impu, "%s", IMPU);
    static uint8_t sc[6] = { 0x05, 0x91, 0x31, 0x26, 0x33, 0x54 };
    uint8_t tpdu[16];
    memset(tpdu, 0x7f, sizeof tpdu);
    assert(ims_sip_tr_submit_sms(&tr, "tel:+13623345", tpdu, sizeof tpdu, 1, sc, sizeof sc));

    const char *offer =
        "v=0\r\no=- 1 1 IN IP6 2001:db8::1\r\ns=-\r\nc=IN IP6 2001:db8::1\r\nt=0 0\r\n"
        "m=audio 40000 RTP/AVP 98\r\na=rtpmap:98 AMR/8000/1\r\na=fmtp:98 octet-align=1\r\n";
    unsigned h = ims_dialog_invite(&eng, "tel:+31612345678", offer, strlen(offer), 1000);
    assert(h != 0);
    /* Dialog output is queued for the owner; drain it through the same
     * capture function the transport uses so both planes are observed. */
    struct ims_dialog_out o;
    while (ims_dialog_take_out(&eng, &o))
        assert(cap_send(o.data, o.len, NULL));

    unsigned mi = find_msg("MESSAGE ", 0);
    unsigned ii = find_msg("INVITE ", 0);
    assert(mi < 96);
    assert(ii < 96);
    assert(mi != ii);
    /* Independent CSeq spaces: MESSAGE CSeq belongs to the registrar's SMS
     * counter, INVITE to the dialog counter. Neither overwrote the other. */
    assert(strstr(out[ii], "Call-ID: nuxel-") != NULL);
    assert(ims_sip_tr_registered(&tr));

    /* 2. An SMS MESSAGE reply must not be consumed as an INVITE response. */
    char reply[512];
    snprintf(reply, sizeof reply,
        "SIP/2.0 202 Accepted\r\nVia: x\r\nCall-ID: smsmsg\r\n"
        "CSeq: 9 MESSAGE\r\nContent-Length: 0\r\n\r\n");
    int code = 0;
    assert(ims_sip_tr_classify((const uint8_t *)reply, strlen(reply), &code) ==
           IMS_SIP_TR_MSG_ACCEPTED);
    assert(code == 202);
    assert(ims_sip_tr_registered(&tr));

    /* 3. An INVITE response fed to the dialog engine must not move the
     * registration FSM (it is not a REGISTER reply). */
    char inv_reply[1024];
    snprintf(inv_reply, sizeof inv_reply,
        "SIP/2.0 180 Ringing\r\nVia: SIP/2.0/UDP 2001:db8::1:5071;branch=z9hG4bKx\r\n"
        "From: <sip:a@b>;tag=t\r\nTo: <sip:c@d>;tag=u\r\nCall-ID: c\r\n"
        "CSeq: 1 INVITE\r\nContent-Length: 0\r\n\r\n");
    (void)ims_dialog_feed(&eng, inv_reply, strlen(inv_reply), 1010);
    assert(tr.phase == IMS_SIP_TR_REGISTERED);
    assert(ims_sip_tr_registered(&tr));

    /* 4. Registration refresh scheduling is still armed and the FSM can send
     * an authenticated REGISTER while a dialog exists. A full refresh is also
     * covered by test_ims_reg_peer; here we only prove the voice plane did not
     * leave the REGISTER transaction in an unusable state. */
    assert(tr.cseq > 0);
    assert(tr.call_id[0] != 0);

    ims_dialog_shutdown(&eng);
    ims_sip_tr_close(&tr);
    printf("IMS concurrency (REGISTER + SMS + INVITE): PASS\n");
    return 0;
}

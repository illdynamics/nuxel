/* SPDX-License-Identifier: GPL-2.0-only
 *
 * test_ims_voice.c — SIP dialog message codec, SDP offer/answer and AMR
 * framing unit tests. Pure functions, no network.
 */
#include "../src/ims_sip.h"
#include "../src/sdp.h"
#include "../src/amr_codec.h"
#include <stdio.h>
#include <string.h>

static int fails;
#define CHECK(c) do { if (!(c)) { printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #c); fails++; } } while (0)

static void test_vreq_build_parse(void)
{
    char msg[4096];
    const char *routes[] = { "sip:pcscf.ims.test;lr", "sip:scscf.ims.test;lr" };
    struct ims_sip_vreq_build b;
    memset(&b, 0, sizeof b);
    b.method = "INVITE";
    b.ruri = "sip:+31201234567@ims.mnc008.mcc204.3gppnetwork.org";
    b.impu = "sip:204080123456789@ims.mnc008.mcc204.3gppnetwork.org";
    b.local_ip = "2001:db8::1";
    b.local_port = 5070;
    b.branch = "z9hG4bKtest";
    b.from_tag = "fromtag";
    b.to_uri = b.ruri;
    b.call_id = "callid-1";
    b.cseq = 7;
    b.routes = routes;
    b.route_count = 2;
    b.contact = "204080123456789";
    b.ppreferred = "sip:204080123456789@ims.mnc008.mcc204.3gppnetwork.org";
    b.extra = "Supported: 100rel, timer\r\n";
    const char sdp[] = "v=0\r\no=x 1 1 IN IP4 127.0.0.1\r\n";
    b.body = sdp; b.body_len = sizeof sdp - 1;
    size_t n = ims_sip_vreq_build(msg, sizeof msg, &b);
    CHECK(n > 0);
    CHECK(strstr(msg, "INVITE sip:+31201234567@ims") != NULL);
    CHECK(strstr(msg, "Via: SIP/2.0/UDP [2001:db8::1]:5070;branch=z9hG4bKtest") != NULL);
    CHECK(strstr(msg, "Route: <sip:pcscf.ims.test;lr>\r\nRoute: <sip:scscf.ims.test;lr>") != NULL);
    CHECK(strstr(msg, "Contact: <sip:204080123456789@[2001:db8::1]:5070;transport=udp>") != NULL);
    CHECK(strstr(msg, "From: <sip:204080123456789@ims.mnc008.mcc204.3gppnetwork.org>;tag=fromtag") != NULL);
    CHECK(strstr(msg, "To: <sip:+31201234567@ims.mnc008.mcc204.3gppnetwork.org>\r\n") != NULL);
    CHECK(strstr(msg, "Content-Type: application/sdp") != NULL);
    struct ims_sip_vreq v;
    CHECK(ims_sip_vparse(msg, n, &v));
    CHECK(!v.is_response);
    CHECK(!strcmp(v.method, "INVITE"));
    CHECK(!strcmp(v.call_id, "callid-1"));
    CHECK(v.cseq == 7);
    CHECK(!strcmp(v.from_tag, "fromtag"));
    CHECK(!v.to_tag[0]);
    CHECK(!strcmp(v.branch, "z9hG4bKtest"));
    CHECK(v.body_len == sizeof sdp - 1);
    CHECK(v.body_len > 0 && !memcmp(v.body, sdp, v.body_len));
}

static void test_vresp_and_addr(void)
{
    char msg[4096];
    struct ims_sip_vresp_build b;
    memset(&b, 0, sizeof b);
    b.impu = "sip:ue@ims.test";
    b.local_ip = "10.0.0.2";
    b.local_port = 5062;
    b.branch = "z9hG4bKabc";
    b.from = "<sip:+3120123@ims.test>;tag=rt";
    b.to = "sip:ue@ims.test";
    b.to_tag = "loc";
    b.call_id = "c1";
    b.cseq = 3;
    b.cseq_method = "INVITE";
    b.contact = "ue";
    b.record_route = "<sip:pcscf.ims.test;lr>";
    b.require = "100rel";
    b.rseq = "1";
    const char sdp[] = "v=0\r\n";
    b.body = sdp; b.body_len = sizeof sdp - 1;
    b.session_expires = "1800;refresher=uas";
    size_t n = ims_sip_vresp_build(msg, sizeof msg, 183, "Session Progress", &b);
    CHECK(n > 0);
    CHECK(strstr(msg, "SIP/2.0 183 Session Progress") != NULL);
    CHECK(strstr(msg, "To: <sip:ue@ims.test>;tag=loc") != NULL);
    CHECK(strstr(msg, "Require: 100rel") != NULL);
    CHECK(strstr(msg, "RSeq: 1") != NULL);
    CHECK(strstr(msg, "Session-Expires: 1800;refresher=uas") != NULL);
    struct ims_sip_vreq v;
    CHECK(ims_sip_vparse(msg, n, &v));
    CHECK(v.is_response);
    CHECK(v.body_len == sizeof sdp - 1);
    char uri[128], tag[64];
    CHECK(ims_sip_addr_uri("<sip:a@b>;tag=x", uri, sizeof uri) && !strcmp(uri, "sip:a@b"));
    CHECK(ims_sip_addr_tag("<sip:a@b>;tag=x", tag, sizeof tag) && !strcmp(tag, "x"));
    CHECK(ims_sip_session_expires_seconds("1800;refresher=uac") == 1800);
    CHECK(ims_sip_token_list_has("timer, 100rel", "100rel"));
    CHECK(!ims_sip_token_list_has("timers", "timer"));
}

static const char offer_sdp[] =
    "v=0\r\n"
    "o=- 123 1 IN IP4 127.0.0.1\r\n"
    "s=-\r\n"
    "c=IN IP4 127.0.0.1\r\n"
    "t=0 0\r\n"
    "m=audio 49170 RTP/AVP 98 99 8\r\n"
    "a=rtpmap:98 AMR/8000/1\r\n"
    "a=fmtp:98 mode-set=0,2,4,7;octet-align=1;max-red=0\r\n"
    "a=rtpmap:99 AMR-WB/16000/1\r\n"
    "a=fmtp:99 mode-set=0,2;octet-align=1\r\n"
    "a=rtpmap:8 PCMA/8000/1\r\n"
    "a=ptime:20\r\n"
    "a=sendrecv\r\n";

static void test_sdp_parse(void)
{
    struct sdp_session s;
    CHECK(sdp_parse(offer_sdp, sizeof offer_sdp - 1, &s));
    CHECK(s.have_media);
    CHECK(!strcmp(s.media_type, "audio"));
    CHECK(s.media_port == 49170);
    CHECK(!strcmp(s.conn_addr, "127.0.0.1"));
    CHECK(s.dir == SDP_SENDRECV);
    CHECK(s.ncodecs == 2);
    CHECK(s.codecs[0].id == SDP_CODEC_AMR_NB && s.codecs[0].pt == 98);
    CHECK(s.codecs[1].id == SDP_CODEC_AMR_WB && s.codecs[1].pt == 99);
    CHECK(s.ptime == 20);
    /* Incoming negotiation picks NB+WB. */
    struct sdp_offer_cfg caps;
    memset(&caps, 0, sizeof caps);
    caps.addr = "10.0.0.2"; caps.ipv6 = false; caps.amr_nb = true; caps.amr_wb = true;
    struct sdp_answer_cfg acfg;
    struct sdp_neg_result neg;
    CHECK(sdp_negotiate_incoming(&s, &caps, &acfg, &neg));
    CHECK(neg.accepted);
    CHECK(neg.nchosen == 2);
    CHECK(neg.ptime == 20);
    CHECK(acfg.naccept == 2);
    char ans[1024];
    size_t n = sdp_build_answer(&acfg, ans, sizeof ans);
    CHECK(n > 0);
    CHECK(strstr(ans, "m=audio 0 RTP/AVP 98 99") != NULL);
    CHECK(strstr(ans, "a=fmtp:98 mode-set=0,1,2,3,4,5,6,7;octet-align=1") != NULL);
    CHECK(strstr(ans, "a=sendrecv") != NULL);
    struct sdp_session s2;
    CHECK(sdp_parse(ans, n, &s2));
    CHECK(s2.ncodecs == 2);
    CHECK(s2.media_port == 0);   /* caller rewrites to bound port */
}

static void test_sdp_rejects(void)
{
    struct sdp_session s;
    /* Missing connection. */
    const char bad1[] = "v=0\r\no=- 1 1 IN IP4 1.2.3.4\r\ns=-\r\nt=0 0\r\nm=audio 5 RTP/AVP 98\r\na=rtpmap:98 AMR/8000/1\r\n";
    CHECK(!sdp_parse(bad1, sizeof bad1 - 1, &s));
    /* Non-octet-aligned AMR must not be negotiated. */
    const char bad2[] =
        "v=0\r\no=- 1 1 IN IP4 1.2.3.4\r\ns=-\r\nc=IN IP4 1.2.3.4\r\nt=0 0\r\n"
        "m=audio 4000 RTP/AVP 98\r\na=rtpmap:98 AMR/8000/1\r\na=fmtp:98 octet-align=0\r\n";
    CHECK(!sdp_parse(bad2, sizeof bad2 - 1, &s));
    /* Garbage. */
    const char bad3[] = "hello";
    CHECK(!sdp_parse(bad3, sizeof bad3 - 1, &s));
    /* Only unsupported codecs -> no media -> reject. */
    const char bad4[] =
        "v=0\r\no=- 1 1 IN IP4 1.2.3.4\r\ns=-\r\nc=IN IP4 1.2.3.4\r\nt=0 0\r\n"
        "m=audio 4000 RTP/AVP 111\r\na=rtpmap:111 opus/48000/2\r\n";
    CHECK(!sdp_parse(bad4, sizeof bad4 - 1, &s));
}

static void test_amr_frames(void)
{
    /* RFC 4867 storage sizes (octet-aligned speech, EXCLUDING the ToC). */
    CHECK(amr_rfc4867_speech_octets(AMR_KIND_NB, 7) == 31);   /* 12.2 kbit/s */
    CHECK(amr_rfc4867_speech_octets(AMR_KIND_NB, 0) == 12);   /* 4.75 kbit/s */
    CHECK(amr_rfc4867_speech_octets(AMR_KIND_NB, 8) == 5);    /* NB SID */
    CHECK(amr_rfc4867_speech_octets(AMR_KIND_WB, 8) == 60);   /* 23.85 kbit/s */
    CHECK(amr_rfc4867_speech_octets(AMR_KIND_WB, 9) == 5);    /* WB SID */

    /* ToC octet: F(1)|FT(4)|Q(1)|P(2); P MUST be zero, F added by assembler. */
    uint8_t toc = amr_rfc4867_toc(AMR_KIND_NB, 7, true);
    CHECK(toc == 0x3c);   /* FT=7, Q=1, P=0 */
    unsigned mode = 99; bool q = false;
    CHECK(amr_rfc4867_toc_parse(AMR_KIND_NB, toc, &mode, &q, NULL));
    CHECK(mode == 7);
    CHECK(q);
    /* The F bit is tolerated by the raw ToC parser (assembler sets it). */
    CHECK(amr_rfc4867_toc_parse(AMR_KIND_NB, 0x80 | toc, &mode, &q, NULL));
    CHECK(mode == 7);
    /* NO_DATA (FT=15 NB, 14/15 WB) is a legal zero-length frame, not an error. */
    CHECK(amr_rfc4867_toc_parse(AMR_KIND_NB, (uint8_t)(15u << 3), &mode, &q, NULL));
    CHECK(mode == 15);
    /* Reserved NB FT 9..14 are rejected. */
    CHECK(!amr_rfc4867_toc_parse(AMR_KIND_NB, (uint8_t)(12u << 3), &mode, &q, NULL));

    /* Native encoder frame -> RFC 4867 speech payload (drop leading FT octet). */
    uint8_t lib[32];
    for (unsigned i = 0; i < sizeof lib; i++) lib[i] = (uint8_t)(i * 37 + 11);
    uint8_t pay[40]; size_t pl = 0;
    CHECK(amr_frame_to_payload(AMR_KIND_NB, 7, lib, sizeof lib, pay, sizeof pay, &pl));
    CHECK(pl == 31);
    CHECK(!memcmp(pay, lib + 1, 31));
    uint8_t back[32]; size_t bl = 0;
    CHECK(amr_payload_to_frame(AMR_KIND_NB, 7, pay, pl, back, sizeof back, &bl));
    CHECK(bl == 32);   /* 1 FT octet + 31 speech */
    CHECK(!memcmp(back + 1, lib + 1, 31));

    /* RFC 4867 octet-aligned payload: [CMR upper nibble][ToC1..ToCn][speech..].
     * GOLDEN fixture for a two-frame mode-7 packet with CMR=15 (no request). */
    const uint8_t *frames[2] = { lib + 1, lib + 1 };   /* 31 speech octets each */
    uint16_t lens[2] = { 31, 31 };
    uint8_t out[128]; size_t ol = 0;
    CHECK(amr_rtp_payload_build(AMR_KIND_NB, 7, frames, lens, 2, 15, out, sizeof out, &ol));
    CHECK(ol == 1 + 2 + 31 + 31);                      /* 65 = CMR + 2 ToC + speech */
    CHECK(out[0] == 0xf0);                             /* CMR=15 in the UPPER nibble */
    CHECK((out[1] & 0x80) != 0);                       /* first ToC: F=1 */
    CHECK((out[2] & 0x80) == 0);                       /* last ToC:  F=0 */
    CHECK((out[1] & 0x7f) == 0x3c);                    /* FT=7 Q=1 P=0 */
    CHECK((out[2] & 0x7f) == 0x3c);
    CHECK(!memcmp(out + 3, lib + 1, 31));              /* speech1 after all ToC */
    CHECK(!memcmp(out + 3 + 31, lib + 1, 31));         /* speech2 after speech1 */

    struct amr_rtp_payload p;
    CHECK(amr_rtp_payload_parse(AMR_KIND_NB, out, ol, &p));
    CHECK(p.frame_count == 2);
    CHECK(p.cmr == 15);
    CHECK(p.frame_mode[0] == 7 && p.frame_mode[1] == 7);
    CHECK(p.frame_len[0] == 31 && p.frame_len[1] == 31);
    CHECK(p.frame_quality[0] && p.frame_quality[1]);
    CHECK(p.data_len == 62);
    /* Truncated payload must fail. */
    CHECK(!amr_rtp_payload_parse(AMR_KIND_NB, out, ol - 3, &p));
    /* A dangling byte (malformed) must fail, not be silently ignored. */
    CHECK(!amr_rtp_payload_parse(AMR_KIND_NB, out, ol + 1, &p));

    CHECK(!strcmp(amr_kind_name(AMR_KIND_WB), "AMR-WB"));
}

int main(void)
{
    test_vreq_build_parse();
    test_vresp_and_addr();
    test_sdp_parse();
    test_sdp_rejects();
    test_amr_frames();
    if (fails) { printf("test_ims_voice: %d failures\n", fails); return 1; }
    printf("IMS voice codec/SDP/dialog-wire: PASS\n");
    return 0;
}

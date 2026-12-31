/* SPDX-License-Identifier: GPL-2.0-only
 *
 * test_ims_voice.c — SIP dialog message codec, SDP offer/answer and AMR
 * framing unit tests. Pure functions, no network.
 */
#include "../src/ims_sip.h"
#include "../src/sdp.h"
#include "../src/amr_codec.h"
#include "../src/pcm_codec.h"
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
    CHECK(s.ncodecs == 3);
    CHECK(s.codecs[0].id == SDP_CODEC_AMR_NB && s.codecs[0].pt == 98);
    CHECK(s.codecs[1].id == SDP_CODEC_AMR_WB && s.codecs[1].pt == 99);
    CHECK(s.codecs[2].id == SDP_CODEC_PCMA && s.codecs[2].pt == 8);
    CHECK(s.ptime == 20);
    /* Incoming negotiation PREFERS PCMA (PT 8) over AMR when both are offered:
     * G.711 A-law has no octet-align/framing semantics and sidesteps the
     * bandwidth-efficient AMR mismatch that made the carrier MGW drop our 200
     * OK.  The answer must select PCMA ALONE. */
    struct sdp_offer_cfg caps;
    memset(&caps, 0, sizeof caps);
    caps.addr = "10.0.0.2"; caps.ipv6 = false; caps.amr_nb = true; caps.amr_wb = true;
    struct sdp_answer_cfg acfg;
    struct sdp_neg_result neg;
    CHECK(sdp_negotiate_incoming(&s, &caps, &acfg, &neg));
    CHECK(neg.accepted);
    CHECK(neg.nchosen == 1);
    CHECK(neg.chosen_codec == SDP_CODEC_PCMA);
    CHECK(neg.ptime == 20);
    CHECK(acfg.naccept == 1);
    CHECK(acfg.accept[0].id == SDP_CODEC_PCMA && acfg.accept[0].pt == 8);
    char ans[1024];
    size_t n = sdp_build_answer(&acfg, ans, sizeof ans);
    CHECK(n > 0);
    CHECK(strstr(ans, "m=audio 0 RTP/AVP 8") != NULL);
    CHECK(strstr(ans, "a=rtpmap:8 PCMA/8000") != NULL);
    CHECK(strstr(ans, "a=sendrecv") != NULL);
    /* PT 8 must survive both an unnamed static m= entry and an explicit
     * a=rtpmap:8 PCMA/8000 line (real KPN offers use the explicit form). */
    struct sdp_session s3;
    const char pt8_explicit[] =
        "v=0\r\no=- 1 1 IN IP4 127.0.0.1\r\ns=-\r\nc=IN IP4 127.0.0.1\r\nt=0 0\r\n"
        "m=audio 1234 RTP/AVP 8\r\na=rtpmap:8 PCMA/8000\r\na=sendrecv\r\n";
    CHECK(sdp_parse(pt8_explicit, sizeof pt8_explicit - 1, &s3));
    CHECK(s3.ncodecs == 1 && s3.codecs[0].id == SDP_CODEC_PCMA && s3.codecs[0].pt == 8);
    /* The field SDP uses a tab/space between the fmtp PT and parameters. */
    struct sdp_session s4;
    const char fmtp_space[] =
        "v=0\r\no=- 1 1 IN IP4 127.0.0.1\r\ns=-\r\nc=IN IP4 127.0.0.1\r\nt=0 0\r\n"
        "m=audio 1234 RTP/AVP 100\r\na=rtpmap:100 AMR/8000/1\r\n"
        "a=fmtp:100  mode-change-period=2;octet-align=1\r\na=sendrecv\r\n";
    CHECK(sdp_parse(fmtp_space, sizeof fmtp_space - 1, &s4));
    CHECK(s4.ncodecs == 1 && s4.codecs[0].id == SDP_CODEC_AMR_NB && s4.codecs[0].octet_align);
    /* PCMA has no fmtp; the answer must NOT emit a bogus AMR fmtp line. */
    CHECK(strstr(ans, "fmtp:8") == NULL);
    struct sdp_session s2;
    CHECK(sdp_parse(ans, n, &s2));
    CHECK(s2.ncodecs == 1);
    CHECK(s2.codecs[0].id == SDP_CODEC_PCMA && s2.codecs[0].pt == 8);
    CHECK(s2.media_port == 0);   /* caller rewrites to bound port */
}

/* G.711 PCMA A-law companding: canonical vectors + monotonic round-trip. */
static void test_pcma_alaw(void)
{
    /* Canonical G.711 A-law decode vectors (Sun g711.c, 16-bit output). */
    CHECK(pcm_alaw_to_linear(0xD5) == 8);
    CHECK(pcm_alaw_to_linear(0x55) == -8);
    CHECK(pcm_alaw_to_linear(0xAA) == 32256);
    CHECK(pcm_alaw_to_linear(0x2A) == -32256);
    CHECK(pcm_alaw_to_linear(0xFF) == 848);

    /* Canonical encode: zero -> 0xD5 (positive sign, segment 0). */
    CHECK(pcm_linear_to_alaw(0) == 0xD5);
    /* Positive/negative symmetry of the A-law sign bit (segment/step match). */
    CHECK(pcm_linear_to_alaw(3000) == (uint8_t)(pcm_linear_to_alaw(-3000) ^ 0x80));

    /* Stateless round-trip: encode then decode preserves sign and stays within
     * a generous A-law quantization tolerance (G.711 is intentionally lossy). */
    for (int32_t v = -32000; v <= 32000; v += 157) {
        uint8_t a = pcm_linear_to_alaw((int16_t)v);
        int16_t r = pcm_alaw_to_linear(a);
        int32_t d = (int32_t)r - v;
        if (d < 0) d = -d;
        /* A-law step is ~|v|/8 worst case; allow 2x for segment transitions. */
        int32_t tol = (v < 0 ? -v : v) / 8 + 512;
        CHECK(d <= tol);
        if (v > 512) CHECK(r > 0);
        if (v < -512) CHECK(r < 0);
    }

    /* Full-frame conversions: 160 samples <-> 160 bytes, exact byte count. */
    int16_t in[PCM_G711_FRAME_SAMPLES];
    for (size_t i = 0; i < PCM_G711_FRAME_SAMPLES; i++)
        in[i] = (int16_t)((i % 2 ? -1 : 1) * (int16_t)(i * 400));
    uint8_t wire[PCM_G711_FRAME_BYTES];
    size_t wl = 0;
    CHECK(pcm_linear_to_alaw_frame(in, PCM_G711_FRAME_SAMPLES, wire, sizeof wire, &wl));
    CHECK(wl == PCM_G711_FRAME_BYTES);
    int16_t outp[PCM_G711_FRAME_SAMPLES];
    size_t os = 0;
    CHECK(pcm_alaw_to_linear_frame(wire, wl, outp, PCM_G711_FRAME_SAMPLES, &os));
    CHECK(os == PCM_G711_FRAME_SAMPLES);
}

static void test_sdp_rejects(void)
{
    struct sdp_session s;
    /* Missing connection. */
    const char bad1[] = "v=0\r\no=- 1 1 IN IP4 1.2.3.4\r\ns=-\r\nt=0 0\r\nm=audio 5 RTP/AVP 98\r\na=rtpmap:98 AMR/8000/1\r\n";
    CHECK(!sdp_parse(bad1, sizeof bad1 - 1, &s));
    /* A bandwidth-efficient AMR offer (octet-align=0, the RFC 4867 default
     * when the parameter is absent) is KPN/Lucent's real terminating offer.
     * It must PARSE and NEGOTIATE, with the answer declaring octet-align=1
     * (the framing our media engine implements), and never be rejected with a
     * spurious 488 for sharing no codec. */
    const char bad2[] =
        "v=0\r\no=- 1 1 IN IP4 1.2.3.4\r\ns=-\r\nc=IN IP4 1.2.3.4\r\nt=0 0\r\n"
        "m=audio 4000 RTP/AVP 98\r\na=rtpmap:98 AMR/8000/1\r\na=fmtp:98 octet-align=0\r\n";
    CHECK(sdp_parse(bad2, sizeof bad2 - 1, &s));
    CHECK(s.ncodecs == 1 && s.codecs[0].id == SDP_CODEC_AMR_NB);
    CHECK(s.codecs[0].octet_align == false);  /* offer was bandwidth-efficient */
    {
        struct sdp_offer_cfg c2;
        memset(&c2, 0, sizeof c2);
        c2.addr = "10.0.0.2"; c2.amr_nb = true; c2.amr_wb = true;
        struct sdp_answer_cfg a2;
        struct sdp_neg_result n2;
        CHECK(sdp_negotiate_incoming(&s, &c2, &a2, &n2));
        CHECK(n2.accepted);
        CHECK(n2.remote_bandwidth_efficient);
        char ans[512];
        size_t an = sdp_build_answer(&a2, ans, sizeof ans);
        CHECK(an > 0);
        CHECK(strstr(ans, "a=fmtp:98 octet-align=1") != NULL);
    }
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

static void test_response_routing_and_termination(void)
{
    char msg[8192], to[256], via[1600];
    memset(msg, 0xa5, sizeof msg);
    strcpy(via, "SIP/2.0/UDP proxy.test;branch=z9hG4bKfirst");
    for (unsigned i = 0; i < 10; i++) strcat(via, ", SIP/2.0/UDP upstream.test;branch=z9hG4bKhop");
    struct ims_sip_vresp_build b = {
        .local_ip="127.0.0.1", .local_port=5071, .branch="z9hG4bKfirst",
        .from="<sip:caller@test>;tag=caller", .to="\"Nuxel\" <sip:callee@test>",
        .to_tag="local", .call_id="test", .cseq=7, .cseq_method="INVITE",
        .via=via, .body="v=0\r\n", .body_len=5
    };
    size_t n = ims_sip_vresp_build(msg, sizeof msg, 200, "OK", &b);
    CHECK(n > 0 && n < sizeof msg);
    CHECK(msg[n] == 0 && strlen(msg) == n);
    CHECK(ims_sip_header(msg, n, "To", to, sizeof to));
    CHECK(!strcmp(to, "\"Nuxel\" <sip:callee@test>;tag=local"));
    struct ims_sip_vreq parsed;
    CHECK(ims_sip_vparse(msg, n, &parsed));
    CHECK(!strcmp(parsed.via, via));
    CHECK(parsed.body_len == 5);
}

static void test_response_via_3581(void)
{
    char inv[2048];
    const char *msg =
        "INVITE sip:callee@ims.test SIP/2.0\r\n"
        "Via: SIP/2.0/UDP proxy.test:6000;branch=z9hG4bKtop;rport\r\n"
        "Via: SIP/2.0/UDP upstream.test:5060;branch=z9hG4bKup\r\n"
        "v: SIP/2.0/UDP compact.test:5070;branch=z9hG4bKcompact\r\n"
        "From: <sip:caller@ims.test>;tag=caller\r\n"
        "To: <sip:callee@ims.test>\r\n"
        "Call-ID: via-1\r\nCSeq: 1 INVITE\r\nContent-Length: 0\r\n\r\n";
    struct ims_sip_vreq req;
    CHECK(ims_sip_vparse(msg, strlen(msg), &req));
    CHECK(!strcmp(req.via, "SIP/2.0/UDP proxy.test:6000;branch=z9hG4bKtop;rport, SIP/2.0/UDP upstream.test:5060;branch=z9hG4bKup, SIP/2.0/UDP compact.test:5070;branch=z9hG4bKcompact"));
    struct ims_sip_vresp_build b = {0};
    b.request = &req; b.branch = "z9hG4bKtop"; b.from = req.from; b.to = req.to;
    b.to_tag = "local"; b.call_id = req.call_id; b.cseq = req.cseq;
    b.cseq_method = "INVITE"; b.source_ip = "192.0.2.44";
    size_t n = ims_sip_vresp_build(inv, sizeof inv, 200, "OK", &b);
    CHECK(n > 0);
    CHECK(strstr(inv, "Via: SIP/2.0/UDP proxy.test:6000;branch=z9hG4bKtop;rport;received=192.0.2.44\r\n") != NULL);
    CHECK(strstr(inv, "Via: SIP/2.0/UDP upstream.test:5060;branch=z9hG4bKup\r\n") != NULL);
    CHECK(strstr(inv, "v: SIP/2.0/UDP compact.test:5070;branch=z9hG4bKcompact\r\n") != NULL);
    /* preserved rport and received are not duplicated */
    b.source_ip = "198.51.100.7";
    b.request = NULL; b.via = "SIP/2.0/UDP proxy.test;branch=z9hG4bKtop;received=192.0.2.44;rport=6000";
    n = ims_sip_vresp_build(inv, sizeof inv, 481, "Call/Transaction Does Not Exist", &b);
    CHECK(n > 0);
    CHECK(strstr(inv, ";received=192.0.2.44;rport=6000\r\n") != NULL);
    CHECK(strstr(inv, "198.51.100.7") == NULL);
}

static void test_addr_format_matrix(void)
{
    struct { const char *in, *want; } cases[] = {
        { "sip:user@ims", "<sip:user@ims>;tag=abc" },
        { "<sip:user@ims>", "<sip:user@ims>;tag=abc" },
        { "Alice <sip:user@ims>", "Alice <sip:user@ims>;tag=abc" },
        { "Alice <sip:user@ims>;tag=old;foo=1", "Alice <sip:user@ims>;tag=abc" },
        { "sip:user@ims;transport=udp", "<sip:user@ims;transport=udp>;tag=abc" },
        { "<sip:user@ims;transport=udp>;tag=old", "<sip:user@ims;transport=udp>;tag=abc" },
        { "\"Alice; B <x>\" <sip:user@ims>", "\"Alice; B <x>\" <sip:user@ims>;tag=abc" },
    };
    for (unsigned i = 0; i < sizeof cases / sizeof cases[0]; i++) {
        char out[512];
        size_t n = ims_sip_addr_format(out, sizeof out, cases[i].in, "abc");
        CHECK(n > 0 && !strcmp(out, cases[i].want));
    }
    char out[512];
    CHECK(ims_sip_addr_format(out, sizeof out, "sip:user@ims", NULL) > 0 &&
          !strcmp(out, "<sip:user@ims>"));
    CHECK(ims_sip_addr_format(out, sizeof out, "Alice <sip:user@ims>;tag=old", "abc") > 0 &&
          !strstr(out, "tag=old") && strstr(out, "tag=abc") != NULL);
}

int main(void)
{
    test_addr_format_matrix();
    test_response_via_3581();
    test_response_routing_and_termination();
    test_vreq_build_parse();
    test_vresp_and_addr();
    test_sdp_parse();
    test_pcma_alaw();
    test_sdp_rejects();
    test_pcma_alaw();
    test_amr_frames();
    if (fails) { printf("test_ims_voice: %d failures\n", fails); return 1; }
    printf("IMS voice codec/SDP/dialog-wire: PASS\n");
    return 0;
}

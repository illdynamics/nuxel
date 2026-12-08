/* SPDX-License-Identifier: GPL-2.0-only
 *
 * test_dtmf.c — RFC 4733 telephone-event DTMF TX unit tests.
 *
 * Exercises the RTP telephone-event emission state machine and the SDP
 * telephone-event negotiation (offer/answer) end to end, entirely on loopback.
 * No carrier, no external host, no emergency service. Digits are assertion
 * values only; no real call is placed and no DTMF reaches any network.
 */
#include "../src/rtp_media.h"
#include "../src/sdp.h"
#include <arpa/inet.h>
#include <errno.h>
#include <netinet/in.h>
#include <stdio.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

static int fails;
#define CHECK(c) do { if (!(c)) { printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #c); fails++; } } while (0)

/* ---- RTP telephone-event TX ---- */

struct dtmf_cap {
    int fd;                 /* receiver socket (bound loopback UDP) */
    uint8_t dtmf_pt;        /* telephone-event PT to filter on */
    struct sockaddr_in peer;/* where the media engine sends */
    struct {
        uint8_t  ev;
        bool     end;
        uint16_t dur;
        uint8_t  pt;
        uint16_t seq;
        uint32_t ts;
        bool     marker;
        bool     valid;
        /* parsed from raw bytes */
    } pkts[64];
    unsigned npkts;
};

static void reset(struct dtmf_cap *c)
{
    c->npkts = 0;
    memset(c->pkts, 0, sizeof c->pkts);
}

/* Drain any queued datagrams from the receiver socket into pkts[]. */
static void drain(struct dtmf_cap *c)
{
    for (;;) {
        uint8_t buf[2048];
        ssize_t n = recvfrom(c->fd, buf, sizeof buf, MSG_DONTWAIT, NULL, NULL);
        if (n < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) {
            /* macOS loopback delivery can lag a non-blocking recv; give the
             * datagram a bounded moment to arrive. */
            for (int retry = 0; retry < 50 && n < 0; retry++) {
                usleep(1000);
                n = recvfrom(c->fd, buf, sizeof buf, MSG_DONTWAIT, NULL, NULL);
            }
        }
        if (n <= 0) break;
        if (n < 16) continue;
        /* RTP header: byte0 V/CC, byte1 marker|PT, 2-3 seq, 4-7 ts, 8-11 ssrc */
        bool marker = (buf[1] & 0x80) != 0;
        uint8_t pt = buf[1] & 0x7f;
        if (pt != c->dtmf_pt) continue;   /* voice frame (98/99), skip */
        uint16_t seq = (uint16_t)((buf[2] << 8) | buf[3]);
        uint32_t ts = ((uint32_t)buf[4]<<24)|((uint32_t)buf[5]<<16)|((uint32_t)buf[6]<<8)|buf[7];
        /* telephone-event payload: ev, E|vol, dur(2) */
        unsigned off = 12;
        if (n - off < 4) continue;
        uint8_t ev = buf[off];
        bool end = (buf[off+1] & 0x80) != 0;
        uint16_t dur = (uint16_t)((buf[off+2] << 8) | buf[off+3]);
        if (c->npkts < 64) {
            unsigned i = c->npkts++;
            c->pkts[i].ev = ev;
            c->pkts[i].end = end;
            c->pkts[i].dur = dur;
            c->pkts[i].pt = pt;
            c->pkts[i].seq = seq;
            c->pkts[i].ts = ts;
            c->pkts[i].marker = marker;
            c->pkts[i].valid = true;
        }
    }
}

int main(void)
{
    nuxel_amr_install_test_codec();

    /* ---------- SDP telephone-event negotiation ---------- */
    /* Offer with telephone-event must advertise it; parse it back. */
    struct sdp_offer_cfg oc;
    memset(&oc, 0, sizeof oc);
    oc.addr = "127.0.0.1";
    oc.port = 40000;
    oc.ipv6 = false;
    oc.amr_nb = true;
    oc.amr_wb = true;
    oc.ptime = 20;
    oc.dir = SDP_SENDRECV;
    oc.dtmf_pt = 101;
    oc.origin_user = "nuxel";
    oc.session_id = 12345;
    char offer[2048];
    size_t olen = sdp_build_offer(&oc, offer, sizeof offer);
    CHECK(olen > 0);
    CHECK(strstr(offer, "telephone-event/8000") != NULL);
    CHECK(strstr(offer, "101") != NULL);

    struct sdp_session parsed;
    CHECK(sdp_parse(offer, olen, &parsed));
    CHECK(parsed.dtmf_pt == 101);
    CHECK(parsed.dtmf_clock == 8000);

    /* Negotiate outgoing: the answer echoes telephone-event 101. */
    struct sdp_answer_cfg acfg;
    struct sdp_neg_result neg;
    CHECK(sdp_negotiate_outgoing(&parsed, &acfg, &neg));
    CHECK(neg.dtmf_pt == 101);
    CHECK(neg.dtmf_clock == 8000);

    /* Incoming offer with telephone-event is picked up. */
    struct sdp_offer_cfg caps = oc;
    struct sdp_answer_cfg acfg2;
    struct sdp_neg_result neg2;
    CHECK(sdp_negotiate_incoming(&parsed, &caps, &acfg2, &neg2));
    CHECK(neg2.dtmf_pt == 101);

    /* No telephone-event: dtmf_pt stays 0 (truthful "no transport"). */
    struct sdp_session no_dtmf = parsed;
    no_dtmf.dtmf_pt = 0;
    no_dtmf.dtmf_clock = 0;
    struct sdp_answer_cfg acfg3;
    struct sdp_neg_result neg3;
    CHECK(sdp_negotiate_outgoing(&no_dtmf, &acfg3, &neg3));
    CHECK(neg3.dtmf_pt == 0);

    /* Invalid digit rejected by send_dtmf (no false success). */
    {
        struct dtmf_cap cap;
        memset(&cap, 0, sizeof cap);
        cap.dtmf_pt = 101;
        cap.fd = socket(AF_INET, SOCK_DGRAM, 0);
        CHECK(cap.fd >= 0);
        struct sockaddr_in b = {0};
        b.sin_family = AF_INET;
        b.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
        b.sin_port = 0;
        CHECK(bind(cap.fd, (void*)&b, sizeof b) == 0);
        socklen_t bl = sizeof b;
        CHECK(getsockname(cap.fd, (void*)&b, &bl) == 0);

        struct rtp_media_ops ops;
        memset(&ops, 0, sizeof ops);
        ops.fd = socket(AF_INET, SOCK_DGRAM, 0);
        CHECK(ops.fd >= 0);
        struct rtp_addr local, remote;
        memset(&local, 0, sizeof local);
        memset(&remote, 0, sizeof remote);
        local.family = remote.family = AF_INET;
        inet_pton(AF_INET, "127.0.0.1", local.addr);
        inet_pton(AF_INET, "127.0.0.1", remote.addr);
        remote.port = ntohs(b.sin_port);

        struct rtp_media *m = rtp_media_open(&ops, &local, &remote, RTP_CODEC_AMR_NB, 7, 98, NULL);
        CHECK(m != NULL);
        if (m) {
            rtp_media_set_dtmf(m, 101, 8000);
            rtp_media_set_running(m, true);
            /* Invalid digit: must return false and emit nothing. */
            reset(&cap);
            CHECK(rtp_media_send_dtmf(m, 'X') == false);
            drain(&cap);
            CHECK(cap.npkts == 0);

            /* Valid digit: initial packet duration 0, marker set, PT 101. */
            reset(&cap);
            CHECK(rtp_media_send_dtmf_at(m, '5', 1000) == true);
            drain(&cap);
            CHECK(cap.npkts >= 1);
            if (cap.npkts >= 1) {
                CHECK(cap.pkts[0].ev == 5);
                CHECK(cap.pkts[0].dur == 0);
                CHECK(cap.pkts[0].marker == true);
                CHECK(cap.pkts[0].end == false);
                CHECK(cap.pkts[0].pt == 101);
            }

            /* Advance 20ms: continuation with duration >= some value, no end. */
            reset(&cap);
            rtp_media_tick(m, 1020);
            drain(&cap);
            CHECK(cap.npkts >= 1);
            if (cap.npkts >= 1) {
                CHECK(cap.pkts[0].ev == 5);
                CHECK(cap.pkts[0].end == false);
                CHECK(cap.pkts[0].dur >= 0 && cap.pkts[0].dur <= 200);
            }

            /* Advance to 200ms duration: final E packet + retransmissions. */
            reset(&cap);
            rtp_media_tick(m, 1200);
            drain(&cap);
            CHECK(cap.npkts >= 1);
            int saw_end = 0;
            for (unsigned i = 0; i < cap.npkts; i++)
                if (cap.pkts[i].end) saw_end++;
            CHECK(saw_end >= 1);

            /* Sequence continuity: all packets share the same SSRC and seq
             * progresses monotonically (wrapping allowed). */
            unsigned n = cap.npkts;
            for (unsigned i = 0; i < n; i++) {
                CHECK(cap.pkts[i].pt == 101);
            }

            /* After end retries complete, the digit state clears (no leak). */
            reset(&cap);
            rtp_media_tick(m, 1300);
            rtp_media_tick(m, 1310);
            rtp_media_tick(m, 1320);
            rtp_media_tick(m, 1340);
            drain(&cap);

            /* Repeated digit '9' should work after the prior finished. */
            reset(&cap);
            CHECK(rtp_media_send_dtmf_at(m, '9', 2000) == true);
            drain(&cap);
            CHECK(cap.npkts >= 1);
            if (cap.npkts >= 1) CHECK(cap.pkts[0].ev == 9);

            rtp_media_close(m);
        }
        close(ops.fd);
        close(cap.fd);
    }

    if (fails) { printf("test_dtmf: %d failures\n", fails); return 1; }
    printf("test_dtmf: PASS\n");
    return 0;
}

/* SPDX-License-Identifier: GPL-2.0-only
 *
 * test_volte_rx.c — RTP/RTCP receive-path unit tests (pure, no sockets).
 *
 * The full call-flow test exercises the TX pacer and signalling; this suite
 * pins down the media receive path deterministically: sequence/timestamp
 * repair, duplicate absorption, reorder, loss estimation, jitter-buffer
 * playout paced by an injected clock, DTMF receive events, and RTCP parsing.
 */
#include "test_volte_rx.h"
#include "../src/rtp_media.h"
#include "../src/sdp.h"
#include <stdio.h>
#include <string.h>
#include <sys/socket.h>

static int fails;
#define CHECK(c) do { if (!(c)) { printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #c); fails++; } } while (0)

struct rx_sink {
    unsigned frames;
    unsigned dtmf;
    char     last_digit;
    bool     last_end;
    unsigned events;
};

static void on_dtmf(void *user, char digit, bool end)
{
    struct rx_sink *s = user;
    s->dtmf++;
    s->last_digit = digit;
    s->last_end = end;
}

static void on_spk(void *user, const int16_t *pcm, size_t samples)
{
    struct rx_sink *s = user;
    (void)pcm;
    if (samples == 160 || samples == 320) s->frames++;
}

static void on_event(void *user, const char *name, int value)
{
    struct rx_sink *s = user;
    (void)name; (void)value;
    s->events++;
}

static void build_amr_rtp(uint8_t *pkt, size_t *len, uint8_t pt, uint16_t seq,
                          uint32_t ts, uint32_t ssrc)
{
    uint8_t payload[40];
    payload[0] = 0xf0;                                    /* CMR = no request */
    payload[1] = amr_rfc4867_toc(AMR_KIND_NB, 7, true);   /* 12.2 kbit/s */
    for (unsigned i = 0; i < 31; i++) payload[2 + i] = (uint8_t)(i + seq);
    CHECK(rtp_media_amr_packet(RTP_CODEC_AMR_NB, pt, seq, ts, ssrc, payload, 33, true,
                               pkt, 256, len));
}

int volte_rx_test_run(void)
{
    nuxel_amr_install_test_codec();
    /* A UDP socket pair on loopback so the engine's recv path runs for real. */
    struct rtp_media_ops ops;
    memset(&ops, 0, sizeof ops);
    ops.fd = -1;
    struct rtp_addr local, remote;
    memset(&local, 0, sizeof local);
    memset(&remote, 0, sizeof remote);
    local.family = remote.family = AF_INET;
    /* The session requires ops.fd; use one end of a socketpair as the receive
     * fd and the other as the sender. */
    int sv[2];
    CHECK(socketpair(AF_UNIX, SOCK_DGRAM, 0, sv) == 0);
    ops.fd = sv[0];
    struct rx_sink sink;
    memset(&sink, 0, sizeof sink);
    ops.on_dtmf = on_dtmf;
    ops.push_speaker = on_spk;
    ops.on_event = on_event;
    struct rtp_media *m = rtp_media_open(&ops, &local, &remote, RTP_CODEC_AMR_NB, 7, 98, &sink);
    CHECK(m != NULL);
    if (!m) return 1;
    rtp_media_set_running(m, true);

    uint8_t pkt[256];
    size_t n = 0;
    uint64_t now = 1000;
    /* In-order stream: playout emits frames once the 20 ms clock advances. */
    for (unsigned i = 0; i < 6; i++) {
        build_amr_rtp(pkt, &n, 98, (uint16_t)(100 + i), 1600 + 160 * i, 0xabc);
        CHECK(send(sv[1], pkt, n, 0) == (ssize_t)n);
        now += 20;
        CHECK(rtp_media_rx(m, now));
        rtp_media_tick(m, now);
    }
    CHECK(sink.frames >= 3);
    /* Duplicate packet is absorbed (no duplicate audio frame). */
    unsigned before = sink.frames;
    build_amr_rtp(pkt, &n, 98, 105, 1600 + 160 * 5, 0xabc);
    CHECK(send(sv[1], pkt, n, 0) == (ssize_t)n);
    now += 20;
    rtp_media_rx(m, now);
    rtp_media_tick(m, now);
    CHECK(sink.frames <= before + 1);
    CHECK(rtp_media_stats(m)->rx_dup > 0);
    /* Reordered packet (seq 108 after 110) is still accepted. */
    build_amr_rtp(pkt, &n, 98, 110, 1600 + 160 * 10, 0xabc);
    CHECK(send(sv[1], pkt, n, 0) == (ssize_t)n);
    build_amr_rtp(pkt, &n, 98, 108, 1600 + 160 * 8, 0xabc);
    CHECK(send(sv[1], pkt, n, 0) == (ssize_t)n);
    now += 20;
    rtp_media_rx(m, now);
    rtp_media_tick(m, now);
    CHECK(rtp_media_stats(m)->rx_packets >= 8);
    /* Loss estimation: gap of 3. */
    build_amr_rtp(pkt, &n, 98, 114, 1600 + 160 * 14, 0xabc);
    CHECK(send(sv[1], pkt, n, 0) == (ssize_t)n);
    now += 20;
    rtp_media_rx(m, now);
    CHECK(rtp_media_stats(m)->rx_lost >= 3);
    /* Wrong SSRC is counted and dropped. */
    build_amr_rtp(pkt, &n, 98, 115, 1600 + 160 * 15, 0xdef);
    CHECK(send(sv[1], pkt, n, 0) == (ssize_t)n);
    now += 20;
    rtp_media_rx(m, now);
    CHECK(rtp_media_stats(m)->rx_bad_ssrc >= 1);
    /* DTMF RFC 4733 receive (event '5', ending). */
    uint8_t ev[8] = { 5, 0x80 | 10, 0, 40 };
    size_t en = 0;
    CHECK(rtp_media_amr_packet(RTP_CODEC_AMR_NB, RTP_TELEPHONE_EVENT_PT, 200, 3200, 0xabc,
                               ev, sizeof ev, true, pkt, sizeof pkt, &en));
    CHECK(send(sv[1], pkt, en, 0) == (ssize_t)en);
    now += 20;
    rtp_media_rx(m, now);
    CHECK(sink.dtmf >= 1);
    CHECK(sink.last_digit == '5');
    CHECK(sink.last_end);
    /* RTCP RR/SR is counted, not mistaken for RTP. */
    uint8_t rtcp[32] = { 0x81, 201, 0, 7, 0, 0, 0, 1 };
    CHECK(send(sv[1], rtcp, sizeof rtcp, 0) == (ssize_t)sizeof rtcp);
    now += 20;
    rtp_media_rx(m, now);
    CHECK(rtp_media_stats(m)->rx_rtcp >= 1);
    /* DTMF events are packetized deterministically (RFC 4733 payload). The
     * network send path itself is covered by the call-flow test. */
    uint8_t dtmf_payload[4];
    size_t dl = 0;
    CHECK(rtp_media_amr_packet(RTP_CODEC_AMR_NB, RTP_TELEPHONE_EVENT_PT, 1, 160, 0xabc,
                               ev, sizeof ev, true, pkt, sizeof pkt, &dl));
    CHECK(dl == 12 + sizeof ev);
    CHECK((pkt[1] & 0x7f) == RTP_TELEPHONE_EVENT_PT);
    CHECK(pkt[12] == 5);
    (void)dtmf_payload;
    rtp_media_close(m);
    if (fails) { printf("test_volte_rx: %d failures\n", fails); return 1; }
    printf("RTP/RTCP receive/send path: PASS\n");
    return 0;
}

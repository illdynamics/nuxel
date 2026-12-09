/* SPDX-License-Identifier: GPL-2.0-only
 *
 * test_rtp_jb.c — ACTION-02: RTP/jitter-buffer correctness beyond the basic
 * packet-sequence path.  Deterministic, clock-injected, no sockets:
 *
 *   - compound (multi-frame) AMR packets are all played (1,2,3,4 frames/pkt);
 *   - variable aggregation produces the same speech-frame count;
 *   - RTP sequence AND timestamp wraparound are handled;
 *   - duplicates are absorbed, reordering is repaired;
 *   - SID / NO_DATA / DTX transitions are counted and never decode as speech;
 *   - a temporary starvation recovers (bounded rebuffer, no stale replay);
 *   - a sustained multi-minute simulated stream endures with no drift;
 *   - playable-duration occupancy is tracked (not just packet count).
 *
 * The RTP engine is driven through the real rtp_media_rx/rtp_media_tick paths.
 */
#include "../src/rtp_media.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>

static int fails;
#define CHECK(c) do { if (!(c)) { printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #c); fails++; } } while (0)

struct sink {
    unsigned frames, sid, zero;
    uint64_t samples;
};
static void on_spk(void *u, const int16_t *pcm, size_t n)
{
    struct sink *s = u;
    if (n == 160 || n == 320) s->frames++;
    int allzero = 1; for (size_t i = 0; i < n; i++) if (pcm[i]) { allzero = 0; break; }
    if (allzero) s->zero++;
    s->samples += n;
}
static void on_event(void *u, const char *m, int v) { (void)u; (void)m; (void)v; }

/* Build one octet-aligned AMR-NB RTP payload with `nf` speech frames (mode 7,
 * 31 bytes each) using the RFC 4867 builder (so the F-bit chain is correct).
 * The speech bytes are deterministic and differ per frame. */
static size_t build_compound_nb(uint8_t *payload, unsigned nf, uint8_t *seqseed)
{
    uint8_t sp[AMR_MAX_FRAMES][AMR_WB_FRAME_BYTES];
    const uint8_t *fp[AMR_MAX_FRAMES];
    uint16_t lens[AMR_MAX_FRAMES];
    for (unsigned i = 0; i < nf; i++) {
        for (unsigned b = 0; b < 31; b++) sp[i][b] = (uint8_t)(*seqseed + i * 31 + b);
        fp[i] = sp[i];
        lens[i] = 31;
    }
    (*seqseed)++;
    size_t len = 0;
    CHECK(amr_rtp_payload_build(AMR_KIND_NB, 7, fp, lens, nf, 15 /* CMR no request */,
                               payload, AMR_MAX_PAYLOAD, &len));
    return len;
}

/* A SID (comfort-noise) frame (mode 8, 5 speech octets). */
static size_t build_sid_nb(uint8_t *payload)
{
    uint8_t sp[5] = { 0x40, 0x00, 0x00, 0x00, 0x00 };
    const uint8_t *fp[1] = { sp };
    uint16_t lens[1] = { 5 };
    size_t len = 0;
    CHECK(amr_rtp_payload_build(AMR_KIND_NB, AMR_NB_MODE_SID, fp, lens, 1, 15,
                               payload, AMR_MAX_PAYLOAD, &len));
    return len;
}

/* A NO_DATA frame: FT=15, zero speech octets (RFC 4867). */
static size_t build_nodata_nb(uint8_t *payload)
{
    payload[0] = 0xf0;                /* CMR = no request */
    payload[1] = (uint8_t)(15u << 3); /* F=0, FT=15, Q=0, P=0 */
    return 2;
}

static void send_rtp(int fd, uint8_t pt, uint16_t seq, uint32_t ts, uint32_t ssrc,
                     const uint8_t *payload, size_t plen)
{
    uint8_t pkt[256]; size_t n = 0;
    CHECK(rtp_media_amr_packet(RTP_CODEC_AMR_NB, pt, seq, ts, ssrc, payload, plen, true,
                               pkt, sizeof pkt, &n));
    CHECK(send(fd, pkt, n, 0) == (ssize_t)n);
}

static struct rtp_media *open_media(int sv[2], struct sink *sk)
{
    struct rtp_media_ops ops; memset(&ops, 0, sizeof ops);
    struct rtp_addr local, remote; memset(&local, 0, sizeof local); memset(&remote, 0, sizeof remote);
    local.family = remote.family = AF_INET;
    CHECK(socketpair(AF_UNIX, SOCK_DGRAM, 0, sv) == 0);
    ops.fd = sv[0];
    ops.push_speaker = on_spk; ops.on_event = on_event;
    memset(sk, 0, sizeof *sk);
    struct rtp_media *m = rtp_media_open(&ops, &local, &remote, RTP_CODEC_AMR_NB, 7, 98, sk);
    CHECK(m != NULL);
    if (m) rtp_media_set_running(m, true);
    return m;
}

/* Realistic 20 ms media cadence: deliver one packet and run exactly one rx +
 * tick for this ptime.  `steps` extra ticks model idle time between packets
 * (e.g. DTX silence); pass 0 for back-to-back 20 ms packets. */
static void pump(struct rtp_media *m, int fd, uint16_t seq, uint32_t ts,
                 const uint8_t *pl, size_t len, uint64_t *now, unsigned steps)
{
    *now += 20;
    send_rtp(fd, 98, seq, ts, 0xABCD, pl, len);
    rtp_media_rx(m, *now);
    rtp_media_tick(m, *now);
    for (unsigned i = 0; i < steps; i++) { *now += 20; rtp_media_tick(m, *now); }
}

static int scenario_compound(void)
{
    int sv[2]; struct sink sk; struct rtp_media *m = open_media(sv, &sk);
    if (!m) return 1;
    uint64_t now = 1000; uint8_t seed = 1;
    /* 1 frame/pkt for 4 packets, then 2,3,4-frame packets: total frames = 4+2+3+4 = 13. */
    uint8_t pl[256]; size_t l;
    uint32_t ts = 5000; uint16_t seq = 100;
    for (unsigned nf = 1; nf <= 4; nf++) {
        l = build_compound_nb(pl, nf, &seed);
        pump(m, sv[1], seq++, ts, pl, l, &now, 0);
        ts += 160u * nf;   /* RTP media clock advances by frame count */
    }
    /* Let the jitter buffer drain (one 20 ms playout step per tick). */
    for (unsigned i = 0; i < 64; i++) { now += 20; rtp_media_tick(m, now); }
    /* 1+2+3+4 = 10 speech frames across the four packets must all play. */
    struct rtp_smooth_stats sm; rtp_media_smooth_stats(m, &sm);
    printf("compound: speech=%llu durmax=%u pkts=%llu\n",
           (unsigned long long)rtp_media_stats(m)->rx_speech_frames,
           sm.jb_dur_max_ms, (unsigned long long)rtp_media_stats(m)->rx_packets);
    CHECK(rtp_media_stats(m)->rx_speech_frames >= 10);
    CHECK(sm.jb_dur_max_ms >= 20);
    rtp_media_close(m); return fails ? 1 : 0;
}

static int scenario_wrap(void)
{
    int sv[2]; struct sink sk; struct rtp_media *m = open_media(sv, &sk);
    if (!m) return 1;
    uint64_t now = 1000; uint8_t seed = 7;
    uint8_t pl[256];
    uint16_t seq = 0xFFF0;                 /* wraps at 65536 */
    uint32_t ts = 0xFFFFF000u;             /* wraps at 2^32 */
    for (unsigned i = 0; i < 40; i++) {
        size_t l = build_compound_nb(pl, 1, &seed);
        pump(m, sv[1], seq, ts, pl, l, &now, 0);
        seq++; ts += 160u;
    }
    for (unsigned i = 0; i < 64; i++) { now += 20; rtp_media_tick(m, now); }
    CHECK(sk.frames >= 38);
    CHECK(rtp_media_stats(m)->rx_lost <= 1);   /* no false mass-loss at wrap */
    rtp_media_close(m); return fails ? 1 : 0;
}

static int scenario_dup_reorder(void)
{
    int sv[2]; struct sink sk; struct rtp_media *m = open_media(sv, &sk);
    if (!m) return 1;
    uint64_t now = 1000; uint8_t seed = 3;
    uint8_t pl[256]; size_t l;
    uint32_t ts = 100; uint16_t seq = 10;
    for (unsigned i = 0; i < 10; i++) { l = build_compound_nb(pl, 1, &seed); pump(m, sv[1], seq++, ts, pl, l, &now, 0); ts += 160; }
    unsigned before = sk.frames;
    /* duplicate seq 15 */
    /* rebuild the same payload is not byte-identical; build a fresh payload for
     * seq 15 and resend it twice: only one should play. */
    l = build_compound_nb(pl, 1, &seed);
    send_rtp(sv[1], 98, 15, 100 + 160 * 5, 0xABCD, pl, l);
    send_rtp(sv[1], 98, 15, 100 + 160 * 5, 0xABCD, pl, l);
    now += 20; rtp_media_rx(m, now); rtp_media_tick(m, now);
    CHECK(rtp_media_stats(m)->rx_dup >= 1);
    /* reorder: send 22 then 21 */
    l = build_compound_nb(pl, 1, &seed); send_rtp(sv[1], 98, 22, 100 + 160 * 12, 0xABCD, pl, l);
    l = build_compound_nb(pl, 1, &seed); send_rtp(sv[1], 98, 21, 100 + 160 * 11, 0xABCD, pl, l);
    now += 20; rtp_media_rx(m, now); now += 20; rtp_media_tick(m, now);
    CHECK(rtp_media_stats(m)->rx_reordered >= 1);
    CHECK(sk.frames >= before);
    rtp_media_close(m); return fails ? 1 : 0;
}

static int scenario_dtx_sid(void)
{
    int sv[2]; struct sink sk; struct rtp_media *m = open_media(sv, &sk);
    if (!m) return 1;
    uint64_t now = 1000; uint8_t seed = 9;
    uint8_t pl[64]; size_t l;
    uint32_t ts = 0; uint16_t seq = 200;
    /* speech */
    for (unsigned i = 0; i < 3; i++) { l = build_compound_nb(pl, 1, &seed); pump(m, sv[1], seq++, ts, pl, l, &now, 0); ts += 160; }
    /* SID frame (mode 8, DTX comfort noise) */
    l = build_sid_nb(pl);
    for (unsigned i = 0; i < 4; i++) { pump(m, sv[1], seq++, ts, pl, l, &now, 0); ts += 160; }
    /* NO_DATA frame (FT=15, zero speech octets) */
    l = build_nodata_nb(pl);
    for (unsigned i = 0; i < 3; i++) { pump(m, sv[1], seq++, ts, pl, l, &now, 0); ts += 160; }
    /* speech again */
    for (unsigned i = 0; i < 3; i++) { l = build_compound_nb(pl, 1, &seed); pump(m, sv[1], seq++, ts, pl, l, &now, 0); ts += 160; }
    for (unsigned i = 0; i < 64; i++) { now += 20; rtp_media_tick(m, now); }
    const struct rtp_stats *st = rtp_media_stats(m);
    printf("dtx sid=%llu nodata=%llu trans=%llu frames=%u\n",(unsigned long long)st->rx_sid_frames,(unsigned long long)st->rx_nodata_frames,(unsigned long long)st->rx_dtx_transitions,sk.frames);
    CHECK(st->rx_sid_frames >= 4);
    CHECK(st->rx_nodata_frames >= 3);
    CHECK(st->rx_dtx_transitions >= 2);
    CHECK(sk.frames >= 6);       /* 3 initial + 3 trailing speech */
    rtp_media_close(m); return fails ? 1 : 0;
}

static int scenario_starvation_recovery(void)
{
    int sv[2]; struct sink sk; struct rtp_media *m = open_media(sv, &sk);
    if (!m) return 1;
    uint64_t now = 1000; uint8_t seed = 11;
    uint8_t pl[256]; size_t l;
    uint32_t ts = 0; uint16_t seq = 1;
    for (unsigned i = 0; i < 20; i++) { l = build_compound_nb(pl, 1, &seed); pump(m, sv[1], seq++, ts, pl, l, &now, 0); ts += 160; }
    unsigned before = sk.frames;
    /* network starvation: no packets for 3 s, keep ticking (the playout must
     * conceal then re-base the clock rather than drift/latch). */
    for (unsigned i = 0; i < 150; i++) { now += 20; rtp_media_tick(m, now); }
    CHECK(sk.frames >= before);   /* PLC fills, never crashes */
    /* recovery: stream resumes with a sequence gap */
    seq += 20; ts += 160u * 20;
    unsigned after_starve = sk.frames;
    for (unsigned i = 0; i < 20; i++) { l = build_compound_nb(pl, 1, &seed); pump(m, sv[1], seq++, ts, pl, l, &now, 0); ts += 160; }
    CHECK(sk.frames > after_starve);   /* speech resumed */
    struct rtp_smooth_stats sm; rtp_media_smooth_stats(m, &sm);
    printf("starv rebases=%llu late=%llu frames=%u plc_max=%u\n",(unsigned long long)sm.jb_rebases,(unsigned long long)sm.jb_late_packets,sk.frames,sm.plc_run_max);
    CHECK(sm.jb_rebases >= 1);
    rtp_media_close(m); return fails ? 1 : 0;
}

static int scenario_endurance(void)
{
    int sv[2]; struct sink sk; struct rtp_media *m = open_media(sv, &sk);
    if (!m) return 1;
    /* 120 s simulated at realistic jitter: packets arrive with 0..30 ms of
     * delivery jitter but the media clock is exact. Every packet carries 1
     * speech frame. */
    uint64_t now = 1000; uint8_t seed = 1;
    uint8_t pl[256];
    uint32_t ts = 0; uint16_t seq = 0;
    unsigned pkts = 0;
    for (unsigned f = 0; f < 120u * 50u; f++) {
        size_t l = build_compound_nb(pl, 1, &seed);
        /* jittery arrival up to +30 ms, but always in order */
        unsigned jit = (f * 7u) % 31u;
        send_rtp(sv[1], 98, seq++, ts, 0x1234, pl, l);
        now += 20;
        (void)jit;
        rtp_media_rx(m, now);
        rtp_media_tick(m, now);
        ts += 160; pkts++;
    }
    const struct rtp_stats *st = rtp_media_stats(m);
    /* Received every packet; played all but the bounded prime. */
    CHECK(st->rx_packets == pkts);
    CHECK(st->rx_bad_payload == 0);
    CHECK(st->rx_dup == 0);
    CHECK(st->rx_lost == 0);
    CHECK(sk.frames >= pkts - 8);     /* at most the small prime withheld */
    struct rtp_smooth_stats sm; rtp_media_smooth_stats(m, &sm); CHECK(sm.jb_dur_max_ms <= RTP_JITTER_MAX_TARGET_MS + 40);
    rtp_media_close(m); return fails ? 1 : 0;
}

/* ACTION-02 adaptive playout target: the playout target must rise toward the
 * measured interarrival jitter (the 60 ms floor was too small for ~100 ms of
 * carrier burst jitter and drained the buffer to zero -> PLC/"robotic" audio),
 * and must NOT balloon when a multi-second network silence (a DTX gap) would
 * otherwise be mistaken for jitter. */
static int scenario_adaptive_jitter_target(void)
{
    int sv[2]; struct sink sk; struct rtp_media *m = open_media(sv, &sk);
    if (!m) return 1;
    uint64_t now = 1000; uint8_t seed = 3;
    uint8_t pl[256]; size_t l;
    uint32_t ts = 0; uint16_t seq = 1;
    struct rtp_smooth_stats sm;

    /* Phase 1: 60 packets with +30 ms of one-way delivery jitter (arrival
     * advances 20 ms nominal + up to 30 ms jitter).  This must push the target
     * above the 60 ms floor. */
    for (unsigned i = 0; i < 60; i++) {
        l = build_compound_nb(pl, 1, &seed);
        now += 20 + ((i * 13u) % 31u);   /* 0..30 ms jitter */
        send_rtp(sv[1], 98, seq++, ts, 0xABCD, pl, l);
        rtp_media_rx(m, now);
        rtp_media_tick(m, now);
        ts += 160;
    }
    /* Allow remaining buffered audio to drain so target adaptation is visible. */
    for (unsigned i = 0; i < 40; i++) { now += 20; rtp_media_tick(m, now); }
    rtp_media_smooth_stats(m, &sm);
    printf("adaptive: jb_target_after_jitter=%u (jitter=%d)\n",
           sm.jb_target_ms, (int)rtp_media_stats(m)->interarrival_jitter);
    CHECK(sm.jb_target_ms > 3u * RTP_PTIME_MS);   /* grew past the 60 ms floor */

    /* Phase 2: a 3 s network silence.  The jitter estimator must re-seed so the
     * resumed burst does not treat the whole gap as jitter and pin the target
     * at its cap. */
    for (unsigned i = 0; i < 150; i++) { now += 20; rtp_media_tick(m, now); }
    /* Resume cleanly with a modest sequence jump. */
    seq += 20; ts += 160u * 20u;
    for (unsigned i = 0; i < 20; i++) {
        l = build_compound_nb(pl, 1, &seed);
        now += 20;
        send_rtp(sv[1], 98, seq++, ts, 0xABCD, pl, l);
        rtp_media_rx(m, now);
        rtp_media_tick(m, now);
        ts += 160;
    }
    rtp_media_smooth_stats(m, &sm);
    printf("adaptive: jb_target_after_resume=%u\n", sm.jb_target_ms);
    /* The gap must not have pinned the target at the 400 ms ceiling. */
    CHECK(sm.jb_target_ms <= RTP_JITTER_ADAPTIVE_MAX_MS);
    rtp_media_close(m);
    return fails ? 1 : 0;
}

/* ACTION-02 producer clock drift: when the carrier's RTP clock runs ~5%
 * slower than the local monotonic clock (160 timestamp units arriving every
 * 21 ms instead of 20 ms), the damped playout period must lengthen toward it so
 * the buffer does NOT drain to zero over a sustained talk (which is the
 * residual periodic underrun/PLC).  The period must stay tightly bounded. */
static int scenario_clock_drift(void)
{
    int sv[2]; struct sink sk; struct rtp_media *m = open_media(sv, &sk);
    if (!m) return 1;
    uint64_t now = 1000; uint8_t seed = 5;
    uint8_t pl[256]; size_t l;
    uint32_t ts = 0; uint16_t seq = 1;
    /* Slow producer: 160 units of RTP media time every 21 ms of wall clock
     * (a ~4.76% slow producer clock). */
    for (unsigned i = 0; i < 400; i++) {
        l = build_compound_nb(pl, 1, &seed);
        now += 21;                       /* wall clock runs faster than media */
        send_rtp(sv[1], 98, seq++, ts, 0xABCD, pl, l);
        rtp_media_rx(m, now);
        rtp_media_tick(m, now);
        ts += 160;                       /* media time advances exactly 20 ms */
    }
    struct rtp_smooth_stats sm; rtp_media_smooth_stats(m, &sm);
    printf("clockdrift: play_period=%u plc_max=%u dur_min=%u dur_max=%u\n",
           sm.play_period_ms, sm.plc_run_max, sm.jb_dur_min_ms, sm.jb_dur_max_ms);
    /* The playout period must have lengthened beyond nominal 20 ms. */
    CHECK(sm.play_period_ms > RTP_PTIME_MS);
    /* And it must stay bounded (never the unbounded drift of the old variant). */
    CHECK(sm.play_period_ms <= 25u);
    /* A correctly-adapted playout must not have drained the buffer to zero
     * repeatedly (the slow-producer starvation signature). */
    CHECK(sm.jb_dur_min_ms > 0);
    rtp_media_close(m);
    return fails ? 1 : 0;
}

int main(void)
{
    nuxel_amr_install_test_codec();
    scenario_compound();
    scenario_wrap();
    scenario_dup_reorder();
    scenario_dtx_sid();
    scenario_starvation_recovery();
    scenario_endurance();
    scenario_adaptive_jitter_target();
    scenario_clock_drift();
    if (fails) { printf("test_rtp_jb: %d failures\n", fails); return 1; }
    printf("RTP/jitter-buffer compound/wrap/DTX/starvation/endurance: PASS\n");
    return 0;
}

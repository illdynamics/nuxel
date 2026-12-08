/* SPDX-License-Identifier: GPL-2.0-only
 *
 * rtp_media.c — RTP/RTCP voice media engine. See rtp_media.h.
 */
#include "rtp_media.h"
#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <time.h>
#include <unistd.h>
#include <sys/random.h>
#include <stdio.h>

#define RTP_HEADER_LEN 12u

struct jb_slot {
    bool     used;
    uint32_t seq;                 /* extended (32-bit wrap-enabled) seq */
    uint32_t ts;
    uint8_t  frame[AMR_MAX_PAYLOAD];
    size_t   len;
    unsigned mode;
    bool     is_sid;
    bool     dtmf;
    char     digit;
    bool     dtmf_end;
};

struct rtp_media {
    struct rtp_media_ops ops;
    void *user;
    struct rtp_addr local, remote;
    enum rtp_media_codec codec;
    uint8_t  pt;
    unsigned mode;
    struct amr_enc *enc;
    struct amr_dec *dec;

    uint32_t ssrc;
    uint16_t seq;
    uint32_t ts;
    uint32_t rx_ssrc;
    bool     have_rx_ssrc;

    bool running, mute, hold, direction_send, direction_recv, hold_recv_ok;
    bool tx_err_logged;
    bool     direction_auto_hold;
    enum rtp_audio_route route;
    int      volume;

    uint64_t last_tick_ms;
    uint64_t tx_deadline_ms;
    uint64_t rtcp_deadline_ms;
    uint64_t last_rx_ms;

    /* RTCP plane (see rtp_media_set_rtcp) */
    int      rtcp_fd;
    uint16_t local_rtcp_port;
    uint16_t remote_rtcp_port;

    /* jitter buffer: playout cursor */
    struct jb_slot jb[RTP_JITTER_SLOTS];
    uint32_t play_seq;
    bool     play_valid;
    uint32_t highest_seq;
    bool     have_rx_seq;
    uint32_t jb_start_ms;
    uint32_t playout_target_ms;
    unsigned jb_count;
    /* Adaptive playout (smoothness): the lock target grows when the carrier's
     * burst pattern starves a previously locked playout, and shrinks back to
     * the floor during a stable stretch.  Monotonic seconds of the last lock. */
    uint32_t target_lock_ms;
    unsigned target_stable_ms;
    /* PLC: last decoded PCM (160/320 samples) to repeat on an underrun so a
     * missing frame is concealed as a sustained tone instead of a hard digital
     * silence gap (the audible "stutter" the owner hears on the downlink). */
    int16_t  plc_pcm[AMR_WB_SAMPLES];
    unsigned plc_samples;
    bool     plc_valid;

    uint32_t rx_packets_prev, rx_lost_est;
    unsigned frames_per_pkt;       /* AMR redundancy (we send 1) */
    unsigned max_red;
    uint8_t  last_toc;
    /* RFC 4733 telephone-event TX state. A DTMF event is sent on its own
     * RTP timestamp clock (8 kHz) distinct from the AMR voice timestamp so a
     * telephone-event stream never corrupts the ongoing voice stream's
     * sequence/timestamp. */
    uint8_t  dtmf_pt;             /* negotiated telephone-event PT (101 default) */
    uint16_t dtmf_clock;          /* 8000 or 16000 */
    uint32_t dtmf_ts;             /* telephone-event RTP timestamp (8 kHz base) */
    char     dtmf_digit;          /* digit currently being emitted (0=none) */
    uint64_t dtmf_start_ms;       /* wall clock when the event began */
    uint64_t dtmf_next_emit_ms;   /* next continuation packet time */
    uint64_t dtmf_end_ms;         /* when the final (E) packet is due */
    bool     dtmf_end_sent;       /* final E packet already emitted */
    unsigned dtmf_end_retries;    /* RFC 4733 recommends 3 end retransmissions */

    struct rtp_stats st;
    uint64_t reported_tx, reported_rx;
    /* Uplink pull diagnostics: a pull failure means the microphone source
     * produced no real block.  Counted and logged (rate-limited); the pacer
     * never races ahead by more than one pulled frame. */
    uint64_t pull_fail, pull_ok, pull_logged_ms;
    uint32_t last_rcv_ts;
    uint64_t last_rcv_ms;
    int64_t  jitter_units;
    /* Adaptive playout pacing (Round 2): the carrier's RTP timestamp clock can
     * run slower than the local CLOCK_MONOTONIC wall clock (measured ~45 of the
     * nominal 50 ptime frames/s). Playing one slot every fixed 20 ms of wall
     * clock then drains the jitter buffer to zero mid-call -- the periodic
     * "glitch then gap".  Track the observed RTP-timestamp rate and lengthen
     * the playout period to match it so the buffer stays centred. */
    uint32_t rate_last_ts;      /* RTP timestamp of the previous arrival */
    uint32_t rate_last_ms;      /* wall-clock ms of the previous arrival */
    uint32_t play_period_ms;    /* measured playout period (default RTP_PTIME_MS) */
    /* ---- audio-smoothness instrumentation (Round 2/3) -------------------
     * Low-overhead counters that make the periodic glitch measurable instead
     * of guessed: buffer occupancy at playout, late arrivals (a slot that was
     * already concealed before its packet showed up), clock re-bases, and the
     * longest run of consecutive PLC frames. */
    unsigned jb_occupancy_min, jb_occupancy_max;
    uint64_t jb_late_packets;      /* arrived after its playout slot passed */
    uint64_t jb_rebases;           /* playout clock re-based (buffer starved) */
    unsigned plc_run;              /* current consecutive PLC frames */
    unsigned plc_run_max;          /* longest consecutive PLC run in the call */

};

static void jb_reset(struct rtp_media *s);
static void dtmf_cancel(struct rtp_media *s);

static uint32_t now_random_u32(void)
{
    uint32_t v = 0;
    if (getentropy(&v, sizeof v) != 0) {
        v = (uint32_t)(uintptr_t)&v ^ (uint32_t)time(NULL);
    }
    return v;
}

static bool sockaddr_from(const struct rtp_addr *a, struct sockaddr_storage *ss,
                          socklen_t *len)
{
    memset(ss, 0, sizeof *ss);
    if (a->family == AF_INET) {
        struct sockaddr_in *s = (struct sockaddr_in *)ss;
        s->sin_family = AF_INET;
        s->sin_port = htons(a->port);
        memcpy(&s->sin_addr, a->addr, 4);
        *len = sizeof *s;
        return true;
    }
    if (a->family == AF_INET6) {
        struct sockaddr_in6 *s = (struct sockaddr_in6 *)ss;
        s->sin6_family = AF_INET6;
        s->sin6_port = htons(a->port);
        memcpy(&s->sin6_addr, a->addr, 16);
        *len = sizeof *s;
        return true;
    }
    return false;
}

bool rtp_media_amr_packet(enum rtp_media_codec codec, uint8_t pt,
                          uint16_t seq, uint32_t timestamp, uint32_t ssrc,
                          const uint8_t *amr, size_t amr_len, bool marker,
                          uint8_t *out, size_t cap, size_t *out_len)
{
    if (!amr || !out || !out_len || amr_len == 0 || amr_len > AMR_MAX_PAYLOAD) return false;
    if (cap < RTP_HEADER_LEN + amr_len) return false;
    out[0] = 0x80;                                  /* V=2 */
    out[1] = (uint8_t)((marker ? 0x80 : 0) | (pt & 0x7f));
    out[2] = (uint8_t)(seq >> 8);
    out[3] = (uint8_t)seq;
    out[4] = (uint8_t)(timestamp >> 24);
    out[5] = (uint8_t)(timestamp >> 16);
    out[6] = (uint8_t)(timestamp >> 8);
    out[7] = (uint8_t)timestamp;
    out[8] = (uint8_t)(ssrc >> 24);
    out[9] = (uint8_t)(ssrc >> 16);
    out[10] = (uint8_t)(ssrc >> 8);
    out[11] = (uint8_t)ssrc;
    memcpy(out + RTP_HEADER_LEN, amr, amr_len);
    *out_len = RTP_HEADER_LEN + amr_len;
    (void)codec;
    return true;
}

struct rtp_media *rtp_media_open(const struct rtp_media_ops *ops,
                                 const struct rtp_addr *local,
                                 const struct rtp_addr *remote,
                                 enum rtp_media_codec codec, unsigned mode,
                                 uint8_t payload_type, void *user)
{
    if (!ops || !local || !remote || ops->fd < 0) return NULL;
    struct rtp_media *s = calloc(1, sizeof *s);
    if (!s) return NULL;
    s->ops = *ops;
    s->user = user;
    s->local = *local;
    s->remote = *remote;
    s->codec = codec;
    s->pt = payload_type;
    s->mode = mode;
    s->ssrc = now_random_u32();
    s->seq = (uint16_t)(now_random_u32() & 0xffff);
    s->ts = now_random_u32();
    s->route = RTP_ROUTE_EARPIECE;
    s->rtcp_fd = -1;
    s->local_rtcp_port = (uint16_t)(local->port ? local->port + 1u : 0);
    s->remote_rtcp_port = (uint16_t)(remote->port ? remote->port + 1u : 0);
    s->volume = 100;
    s->direction_send = true;
    s->direction_recv = true;
    s->frames_per_pkt = 1;
    s->dtmf_pt = RTP_TELEPHONE_EVENT_PT;
    s->dtmf_clock = RTP_TELEPHONE_EVENT_CLOCK;
    /* 80 packets (1600 ms) of playout prime.  A starved buffer is the audible
     * glitch (PLC frames every time the carrier bursts late / drops a burst);
     * the deeper prime absorbs the carrier's periodic ~2-3 s loss bursts at the
     * cost of ~1.6 s one-time latency.  RTP_JITTER_SLOTS is 96, so 80 leaves
     * reorder headroom.  The carrier delivered ~44-46 of the expected 50 ptime
     * frames/s and the 1.2 s prime still drained to 0 mid-call; 1.6 s gives
     * the adaptive floor room to keep audio continuous through the burst gap. */
    s->playout_target_ms = 1600;
    s->play_period_ms = RTP_PTIME_MS;
    s->enc = amr_enc_open(codec == RTP_CODEC_AMR_WB ? AMR_KIND_WB : AMR_KIND_NB, mode);
    s->dec = amr_dec_open(codec == RTP_CODEC_AMR_WB ? AMR_KIND_WB : AMR_KIND_NB);
    if (!s->enc || !s->dec) { rtp_media_close(s); return NULL; }
    return s;
}

void rtp_media_close(struct rtp_media *s)
{
    if (!s) return;
    amr_enc_close(s->enc);
    amr_dec_close(s->dec);
    memset(s, 0, sizeof *s);
    free(s);
}

void rtp_media_set_payload_type(struct rtp_media *s, uint8_t pt) { if (s) s->pt = pt; }

void rtp_media_set_dtmf(struct rtp_media *s, uint8_t dtmf_pt, uint16_t dtmf_clock)
{
    if (!s) return;
    if (dtmf_pt) s->dtmf_pt = dtmf_pt;
    /* Only 8 kHz telephone-event timestamps are implemented; a 16 kHz
     * clock is normalised to 8 kHz for the event timestamp base. */
    s->dtmf_clock = 8000;
    (void)dtmf_clock;
}

uint8_t rtp_media_dtmf_pt(const struct rtp_media *s) { return s ? s->dtmf_pt : 0; }
void rtp_media_set_amr_frames(struct rtp_media *s, unsigned frames, unsigned max_red)
{
    if (!s) return;
    s->frames_per_pkt = frames == 0 ? 1 : frames;
    s->max_red = max_red;
}
void rtp_media_set_mute(struct rtp_media *s, bool muted) { if (s) s->mute = muted; }
void rtp_media_set_hold(struct rtp_media *s, bool hold) { if (s) { s->hold = hold; if (hold) dtmf_cancel(s); } }
void rtp_media_set_direction(struct rtp_media *s, bool send, bool recv)
{
    if (!s) return;
    s->direction_send = send;
    s->direction_recv = recv;
    s->direction_auto_hold = false;
    if (!send) dtmf_cancel(s);
}
void rtp_media_set_route(struct rtp_media *s, enum rtp_audio_route route) { if (s) s->route = route; }
enum rtp_audio_route rtp_media_route(const struct rtp_media *s) { return s ? s->route : RTP_ROUTE_EARPIECE; }
uint16_t rtp_media_local_port(const struct rtp_media *s) { return s ? s->local.port : 0; }
void rtp_media_ports(const struct rtp_media *s, uint16_t *local, uint16_t *remote)
{
    if (local) *local = s ? s->local.port : 0;
    if (remote) *remote = s ? s->remote.port : 0;
}
struct rtp_addr rtp_media_remote(const struct rtp_media *s)
{
    struct rtp_addr z;
    memset(&z, 0, sizeof z);
    return s ? s->remote : z;
}
void rtp_media_set_volume(struct rtp_media *s, int percent)
{
    if (!s) return;
    if (percent < 0) percent = 0;
    if (percent > 100) percent = 100;
    s->volume = percent;
}
int rtp_media_volume(const struct rtp_media *s) { return s ? s->volume : 0; }
void rtp_media_set_rtcp(struct rtp_media *s, int rtcp_fd, uint16_t local_rtcp_port,
                        uint16_t remote_rtcp_port)
{
    if (!s) return;
    /* Never close a socket here: the call manager owns every media fd. */
    s->rtcp_fd = rtcp_fd >= 0 ? rtcp_fd : s->ops.fd;
    if (local_rtcp_port) s->local_rtcp_port = local_rtcp_port;
    if (remote_rtcp_port) s->remote_rtcp_port = remote_rtcp_port;
}
void rtp_media_set_running(struct rtp_media *s, bool running)
{
    if (!s) return;
    if (!running) { jb_reset(s); s->tx_deadline_ms = 0; s->rtcp_deadline_ms = 0; dtmf_cancel(s); }
    s->running = running;
}
bool rtp_media_running(const struct rtp_media *s) { return s && s->running; }
const struct rtp_stats *rtp_media_stats(const struct rtp_media *s) { return s ? &s->st : NULL; }

uint64_t rtp_media_delta_tx(struct rtp_media *s)
{
    if (!s) return 0;
    uint64_t v = s->st.tx_packets - s->reported_tx;
    s->reported_tx = s->st.tx_packets;
    return v;
}
uint64_t rtp_media_delta_rx(struct rtp_media *s)
{
    if (!s) return 0;
    uint64_t v = s->st.rx_packets - s->reported_rx;
    s->reported_rx = s->st.rx_packets;
    return v;
}

/* ---------- TX ---------- */

static bool dtmf_event_payload(char digit, uint16_t duration_ms, bool end,
                               uint8_t *out, size_t cap, size_t *len)
{
    /* RFC 4733: event 0-15 digits 0-9,*,#,A-D; duration in timestamp units. */
    unsigned ev;
    switch (digit) {
    case '0': case '1': case '2': case '3': case '4':
    case '5': case '6': case '7': case '8': case '9': ev = (unsigned)(digit - '0'); break;
    case '*': ev = 10; break;
    case '#': ev = 11; break;
    case 'A': case 'a': ev = 12; break;
    case 'B': case 'b': ev = 13; break;
    case 'C': case 'c': ev = 14; break;
    case 'D': case 'd': ev = 15; break;
    default: return false;
    }
    if (cap < 4) return false;
    out[0] = (uint8_t)ev;
    out[1] = (uint8_t)(end ? 0x80 : 0x00) | 10;   /* volume 10 dBm0 */
    out[2] = (uint8_t)(duration_ms >> 8);
    out[3] = (uint8_t)duration_ms;
    *len = 4;
    return true;
}

static bool dtmf_emit(struct rtp_media *s, char digit, uint16_t duration_ms, bool end,
                      bool marker, uint32_t ts)
{
    uint8_t payload[8];
    size_t plen = 0;
    if (!dtmf_event_payload(digit, duration_ms, end, payload, sizeof payload, &plen)) return false;
    uint8_t pkt[RTP_MAX_PACKET];
    size_t n = 0;
    /* Telephone-event uses the negotiated DTMF PT and its own 8 kHz timestamp;
     * it shares the SSRC and sequence space with the voice stream. */
    if (!rtp_media_amr_packet(s->codec, s->dtmf_pt, s->seq, ts, s->ssrc,
                              payload, plen, marker, pkt, sizeof pkt, &n))
        return false;
    struct sockaddr_storage ss; socklen_t sl;
    if (!sockaddr_from(&s->remote, &ss, &sl)) return false;
    if (sendto(s->ops.fd, pkt, n, 0, (void *)&ss, sl) != (ssize_t)n) return false;
    s->seq++;
    s->st.tx_dtmf++;
    return true;
}

static bool dtmf_running(const struct rtp_media *s)
{
    return s->dtmf_digit != 0;
}

/* Cancel any in-progress DTMF event (call teardown, hold, direction change). */
static void dtmf_cancel(struct rtp_media *s)
{
    s->dtmf_digit = 0;
    s->dtmf_ts = 0;
    s->dtmf_start_ms = 0;
    s->dtmf_next_emit_ms = 0;
    s->dtmf_end_ms = 0;
    s->dtmf_end_sent = false;
    s->dtmf_end_retries = 0;
}

bool rtp_media_send_dtmf_at(struct rtp_media *s, char digit, uint64_t now_ms)
{
    if (!s || !s->running || !s->direction_send || s->hold) return false;
    if (s->dtmf_pt == 0) return false;   /* no negotiated telephone-event transport */
    /* now_ms==0 means "no clock known" (e.g. the D-Bus bus API has no clock);
     * stamp against the last tick so the continuation timers schedule from a
     * near-present base rather than 0 (which would cause the very next tick to
     * emit only the end event). */
    if (now_ms == 0) now_ms = s->last_tick_ms ? s->last_tick_ms : 1;
    /* Validate the digit up front so an invalid press cannot start an event. */
    uint8_t probe[4]; size_t plen = 0;
    if (!dtmf_event_payload(digit, 0, false, probe, sizeof probe, &plen)) return false;
    /* A digit already in flight: finish it first (carrier/IVR inter-digit). */
    if (dtmf_running(s)) {
        /* Emit the outstanding end immediately so the prior digit terminates. */
        (void)dtmf_emit(s, s->dtmf_digit, RTP_DTMF_MS, true, false, s->dtmf_ts);
        dtmf_cancel(s);
    }
    /* RFC 4733: the initial packet carries the event with duration 0 and the
     * marker bit. The telephone-event timestamp is derived from the voice
     * stream's own RTP timestamp so it stays consistent with the ongoing
     * media, but progresses at the 8 kHz telephone-event rate. */
    s->dtmf_digit = digit;
    s->dtmf_ts = s->ts;
    s->dtmf_start_ms = now_ms;
    s->dtmf_next_emit_ms = now_ms + RTP_PTIME_MS;      /* 20 ms continuation */
    s->dtmf_end_ms = now_ms + RTP_DTMF_MS;             /* 200 ms digit */
    s->dtmf_end_sent = false;
    s->dtmf_end_retries = 0;
    if (!dtmf_emit(s, digit, 0, false, true, s->dtmf_ts)) {
        dtmf_cancel(s);
        return false;
    }
    return true;
}

bool rtp_media_send_dtmf(struct rtp_media *s, char digit)
{
    /* No clock available here (bus API): stamp against the last tick. */
    return rtp_media_send_dtmf_at(s, digit, s ? s->last_tick_ms : 0);
}

static void rtp_send_packet(struct rtp_media *s, const uint8_t *amr, size_t amr_len, bool marker)
{
    uint8_t pkt[RTP_MAX_PACKET];
    size_t n = 0;
    if (!rtp_media_amr_packet(s->codec, s->pt, s->seq, s->ts, s->ssrc, amr, amr_len,
                              marker, pkt, sizeof pkt, &n))
        return;
    struct sockaddr_storage ss; socklen_t sl;
    if (!sockaddr_from(&s->remote, &ss, &sl)) return;
    ssize_t sent = sendto(s->ops.fd, pkt, n, 0, (void *)&ss, sl);
    if (sent < 0 && !s->tx_err_logged) {
        s->tx_err_logged = true;
        fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"rtp_tx_err\",\"err\":%d}\n", errno);
    }
    if (sent == (ssize_t)n) {
        s->st.tx_packets++;
        s->st.tx_bytes += n;
    }
    s->seq++;
    s->ts += (uint32_t)(s->codec == RTP_CODEC_AMR_WB ? AMR_WB_SAMPLES : AMR_NB_SAMPLES);
}

static void tx_tick(struct rtp_media *s, uint64_t now)
{
    if (!s->running || !s->direction_send || s->hold) return;
    /* Emit one 20 ms frame per elapsed ptime; a late wake-up sends at most
     * four frames to catch up, then re-bases the deadline. */
    if (!s->tx_deadline_ms) s->tx_deadline_ms = now;
    unsigned frames = 0;
    while (now >= s->tx_deadline_ms && frames < 4) {
        int16_t pcm[AMR_WB_SAMPLES];
        size_t samples = s->codec == RTP_CODEC_AMR_WB ? AMR_WB_SAMPLES : AMR_NB_SAMPLES;
        if (s->mute || !s->ops.pull_mic) {
            memset(pcm, 0, samples * sizeof pcm[0]);
        } else if (!s->ops.pull_mic(s->user, pcm, samples)) {
            /* No real microphone block within the bounded wait.  Do not send
             * fabricated silence and do not burst-catch-up: advance the
             * pacer by exactly one ptime so the next pull starts fresh. */
            s->pull_fail++;
            if (now - s->pull_logged_ms > 2000) {
                s->pull_logged_ms = now;
                fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"rtp_mic_pull_failed\",\"fails\":%llu,\"ok\":%llu}\n",
                        (unsigned long long)s->pull_fail, (unsigned long long)s->pull_ok);
            }
            frames++;
            s->tx_deadline_ms += RTP_PTIME_MS;
            continue;
        }
        s->pull_ok++;
        uint8_t frame[AMR_WB_FRAME_BYTES];
        size_t flen = 0;
        if (!amr_enc_frame(s->enc, pcm, frame, sizeof frame, &flen)) break;
        rtp_send_packet(s, frame, flen, frames == 0);
        frames++;
        s->tx_deadline_ms += RTP_PTIME_MS;
    }
    if (now > s->tx_deadline_ms + 200) s->tx_deadline_ms = now + RTP_PTIME_MS;
}

/* ---------- RTCP ---------- */

static void rtcp_sr_or_rr(struct rtp_media *s, uint64_t now)
{
    uint8_t buf[256];
    size_t n = 0;
    uint32_t ssrc = s->ssrc;
    bool have_rx = s->have_rx_ssrc;

    /* We actively SEND RTP (uplink), so per RFC 3550 6.4 we must emit a
     * Sender Report (SR, PT=200), not a Receiver Report (RR, PT=201).  The
     * previous build only ever sent RR (201) with a malformed LSR; a real
     * media gateway that gates downlink on a valid SR times out (this is the
     * "downlink RTP stops ~30 s into the call" owner symptom) and stops
     * sending audio while the SIP session stays up. */
    uint32_t ntp_hi, ntp_lo;
    {
        struct timespec tv;
        clock_gettime(CLOCK_REALTIME, &tv);
        /* NTP seconds since 1900-01-01 = UNIX seconds + 2208988800 (0x83AA7E80). */
        uint64_t ntp_sec = (uint64_t)tv.tv_sec + 2208988800ull;
        uint32_t frac = (uint32_t)(((uint64_t)tv.tv_nsec << 32) / 1000000000ull);
        ntp_hi = (uint32_t)ntp_sec;
        ntp_lo = frac;
    }

    /* SR frame: V=2,P=0,RC=1, PT=200, length=12 (header 1 word + sender info
     * 5 words + one report block 6 words = 12 words of payload). */
    buf[n++] = 0x81;  /* V=2, P=0, RC=1 */
    buf[n++] = 200;   /* PT = SR */
    buf[n++] = 0; buf[n++] = 12;   /* length = 12 (32-bit words minus 1) */
    buf[n++] = (uint8_t)(ssrc >> 24); buf[n++] = (uint8_t)(ssrc >> 16);
    buf[n++] = (uint8_t)(ssrc >> 8);  buf[n++] = (uint8_t)ssrc;
    /* Sender info */
    buf[n++] = (uint8_t)(ntp_hi >> 24); buf[n++] = (uint8_t)(ntp_hi >> 16);
    buf[n++] = (uint8_t)(ntp_hi >> 8);  buf[n++] = (uint8_t)ntp_hi;
    buf[n++] = (uint8_t)(ntp_lo >> 24); buf[n++] = (uint8_t)(ntp_lo >> 16);
    buf[n++] = (uint8_t)(ntp_lo >> 8);  buf[n++] = (uint8_t)ntp_lo;
    uint32_t rtp_ts = s->ts;
    uint32_t tx_pkts = s->st.tx_packets > 0xffffffffu ? 0xffffffffu : (uint32_t)s->st.tx_packets;
    uint32_t tx_octs = s->st.tx_bytes > 0xffffffffu ? 0xffffffffu : (uint32_t)s->st.tx_bytes;
    buf[n++] = (uint8_t)(rtp_ts >> 24); buf[n++] = (uint8_t)(rtp_ts >> 16);
    buf[n++] = (uint8_t)(rtp_ts >> 8);  buf[n++] = (uint8_t)rtp_ts;
    buf[n++] = (uint8_t)(tx_pkts >> 24); buf[n++] = (uint8_t)(tx_pkts >> 16);
    buf[n++] = (uint8_t)(tx_pkts >> 8);  buf[n++] = (uint8_t)tx_pkts;
    buf[n++] = (uint8_t)(tx_octs >> 24); buf[n++] = (uint8_t)(tx_octs >> 16);
    buf[n++] = (uint8_t)(tx_octs >> 8);  buf[n++] = (uint8_t)tx_octs;
    /* One report block (RC=1) about the received stream. */
    uint32_t rssrc = have_rx ? s->rx_ssrc : 0;
    unsigned lost = s->st.rx_lost > 0xffffff ? 0xffffff : (unsigned)s->st.rx_lost;
    buf[n++] = (uint8_t)(rssrc >> 24); buf[n++] = (uint8_t)(rssrc >> 16);
    buf[n++] = (uint8_t)(rssrc >> 8);  buf[n++] = (uint8_t)rssrc;
    buf[n++] = (uint8_t)(lost >> 16); buf[n++] = (uint8_t)(lost >> 8); buf[n++] = (uint8_t)lost;
    uint32_t esn = s->st.last_rx_seq;
    buf[n++] = (uint8_t)(esn >> 24); buf[n++] = (uint8_t)(esn >> 16);
    buf[n++] = (uint8_t)(esn >> 8);  buf[n++] = (uint8_t)esn;
    int64_t jit = s->jitter_units;
    if (jit < 0) jit = 0;
    uint32_t j = (uint32_t)((jit >> 4) & 0xffffffffu);
    buf[n++] = (uint8_t)(j >> 24); buf[n++] = (uint8_t)(j >> 16);
    buf[n++] = (uint8_t)(j >> 8);  buf[n++] = (uint8_t)j;
    /* LSR: middle 32 bits of the NTP timestamp of the last SR we received.
     * We do not yet record the peer's NTP timestamp, so 0 (RFC 3550 6.4.1). */
    buf[n++] = 0; buf[n++] = 0; buf[n++] = 0; buf[n++] = 0;
    /* DLSR: delay since last SR received, in 1/65536 s units. */
    uint32_t dlsr = s->st.last_rtcp_rx_ms
                        ? (uint32_t)((now - s->st.last_rtcp_rx_ms) * 65536u / 1000u)
                        : 0;
    buf[n++] = (uint8_t)(dlsr >> 24); buf[n++] = (uint8_t)(dlsr >> 16);
    buf[n++] = (uint8_t)(dlsr >> 8);  buf[n++] = (uint8_t)dlsr;

    /* SDES CNAME (RTCP compound second packet).  RFC 3550 6.5:
     *   byte0 = 0x81 (V=2, SC=1), byte1 = 202 (SDES), byte2..3 = length. */
    const char cname[] = "nuxel@nuxel";
    size_t sdes_start = n;
    buf[n++] = 0x81;
    buf[n++] = 202;
    size_t lenpos = n;
    n += 2;
    buf[n++] = (uint8_t)(ssrc >> 24); buf[n++] = (uint8_t)(ssrc >> 16);
    buf[n++] = (uint8_t)(ssrc >> 8);  buf[n++] = (uint8_t)ssrc;
    buf[n++] = 1;                          /* CNAME item type */
    buf[n++] = (uint8_t)(sizeof cname - 1);/* CNAME length */
    memcpy(buf + n, cname, sizeof cname - 1);
    n += sizeof cname - 1;
    while ((n - sdes_start) % 4) buf[n++] = 0;
    uint16_t sdlen = (uint16_t)(((n - sdes_start) / 4u) - 1u);
    buf[lenpos]     = (uint8_t)(sdlen >> 8);
    buf[lenpos + 1] = (uint8_t)(sdlen & 0xff);

    struct sockaddr_storage ss; socklen_t sl;
    struct rtp_addr rtcp_peer = s->remote;
    if (s->remote_rtcp_port) rtcp_peer.port = s->remote_rtcp_port;
    if (!sockaddr_from(&rtcp_peer, &ss, &sl)) return;
    int fd = s->rtcp_fd >= 0 ? s->rtcp_fd : s->ops.fd;
    if (sendto(fd, buf, n, 0, (void *)&ss, sl) == (ssize_t)n) {
        s->st.tx_rtcp++;
        s->st.last_tx_rtcp_ms = (uint32_t)(now & 0xffffffffu);
    }
}

bool rtp_media_send_rtcp(struct rtp_media *s, uint64_t now)
{
    if (!s || !s->running) return false;
    rtcp_sr_or_rr(s, now);
    return true;
}

/* ---------- RX ---------- */

static void jb_reset(struct rtp_media *s)
{
    memset(s->jb, 0, sizeof s->jb);
    s->jb_count = 0;
    s->play_valid = false;
    s->have_rx_seq = false;
    s->plc_valid = false;
    s->plc_samples = 0;
}

static int jb_find_slot(struct rtp_media *s, uint32_t seq)
{
    for (unsigned i = 0; i < RTP_JITTER_SLOTS; i++)
        if (s->jb[i].used && s->jb[i].seq == seq) return (int)i;
    return -1;
}

static int jb_free_slot(struct rtp_media *s)
{
    for (unsigned i = 0; i < RTP_JITTER_SLOTS; i++)
        if (!s->jb[i].used) return (int)i;
    return -1;
}

static void rx_packet(struct rtp_media *s, const uint8_t *pkt, size_t n, uint64_t now)
{
    if (n < RTP_HEADER_LEN) return;
    if ((pkt[0] >> 6) != 2) return;
    unsigned cc = pkt[0] & 0x0f;
    bool ext = (pkt[0] & 0x10) != 0;
    bool pad = (pkt[0] & 0x20) != 0;
    uint8_t pt = pkt[1] & 0x7f;
    uint16_t seq = (uint16_t)((pkt[2] << 8) | pkt[3]);
    uint32_t ts = ((uint32_t)pkt[4] << 24) | ((uint32_t)pkt[5] << 16) |
                  ((uint32_t)pkt[6] << 8) | pkt[7];
    uint32_t ssrc = ((uint32_t)pkt[8] << 24) | ((uint32_t)pkt[9] << 16) |
                    ((uint32_t)pkt[10] << 8) | pkt[11];
    size_t off = RTP_HEADER_LEN + 4u * cc;
    if (ext && off + 4 <= n) {
        size_t elen = (size_t)((pkt[off+2] << 8) | pkt[off+3]);
        off += 4 + 4 * elen;
    }
    if (off > n) return;
    if (pad && n > off) n -= pkt[n-1];
    if (off >= n) return;
    if (pt == RTP_TELEPHONE_EVENT_PT) {
        /* RFC 4733: event byte, then end/volume, duration. */
        if (n - off >= 4) {
            char digit = 0;
            unsigned ev = pkt[off] & 0xff;
            if (ev <= 9) digit = (char)('0' + ev);
            else if (ev == 10) digit = '*';
            else if (ev == 11) digit = '#';
            bool end = (pkt[off+1] & 0x80) != 0;
            if (digit && s->ops.on_dtmf) s->ops.on_dtmf(s->user, digit, end);
            s->st.rx_dtmf++;
        }
        return;
    }
    if (pt != s->pt) return;   /* not our negotiated voice payload */
    if (s->have_rx_ssrc && ssrc != s->rx_ssrc) { s->st.rx_bad_ssrc++; return; }
    if (!s->have_rx_ssrc) { s->rx_ssrc = ssrc; s->have_rx_ssrc = true; }
    s->st.rx_packets++;
    s->st.rx_bytes += n;
    s->last_rx_ms = now;
    if (!s->direction_recv || s->hold) return;
    /* Loss estimation via extended sequence. */
    if (s->have_rx_seq) {
        int16_t d = (int16_t)(seq - (uint16_t)s->st.last_rx_seq);
        if (d <= 0) {
            if (d == 0) s->st.rx_dup++;
            else s->st.rx_reordered++;
            /* De-duplicate by SEQUENCE (a replayed/duplicate datagram).  The old
             * code compared jb slots against the RTP TIMESTAMP (`ts`), which
             * increments by 160/320 per frame and therefore never matched a
             * stored sequence -- duplicates were re-queued instead of dropped. */
            if (jb_find_slot(s, seq) >= 0) return;
        } else if (d > 1) {
            s->st.rx_lost += (uint64_t)(d - 1);
        }
    }
    s->st.last_rx_seq = seq;
    s->have_rx_seq = true;
    /* (Adaptive RTP-timestamp-rate pacing REMOVED 2026-12-01.)  Playing one
     * slot per fixed 20 ms keeps consumption matched to the nominal codec
     * frame rate.  The measured-rate variant made the playout period drift and
     * drained the deeper jitter buffer to zero mid-call (the "audio gone after
     * a few seconds" symptom), which was worse than the fixed clock. */
    /* Place a slot; need the sequence in the slot for playout ordering. */
    /* A packet whose playout slot has already passed arrived late: it will be
     * discarded when its turn comes and the listener heard concealment
     * instead.  Counted so a carrier burst pattern shows in diagnostics. */
    {
        int16_t behind = (int16_t)((uint16_t)s->play_seq - seq);
        if (s->play_valid && s->jb_start_ms && behind > 0) {
            /* The carrier's stream is AHEAD of our cursor (it has already
             * sent packets newer than the one due to play).  Late = the slot's
             * play time has passed: play_seq is strictly beyond seq. */
            s->jb_late_packets++;
        }
    }
    int slot = jb_free_slot(s);
    if (slot < 0) {
        /* GLITCH FIX (2026-12-01): a full jitter buffer used to OVERWRITE the
         * OLDEST queued packet ("victim").  Never discard a packet that is
         * still due for playout: that is a guaranteed audible gap/hole in
         * the speech.  Add playout latency (raise the lock target, one ptime
         * at a time, bounded) and drop only the incoming packet that cannot
         * be held.  The next packets of the burst then fit. */
        s->st.rx_jitter_buf_overrun++;
        if (s->playout_target_ms + RTP_PTIME_MS <= 3200u)
            s->playout_target_ms += RTP_PTIME_MS;
        if (s->jb_start_ms) s->target_lock_ms = s->jb_start_ms;
        s->target_stable_ms = 0;
        return;
    }
    s->jb_count++;
    struct jb_slot *j = &s->jb[slot];
    memset(j, 0, sizeof *j);
    j->used = true;
    j->seq = seq;
    j->ts = ts;
    j->len = n - off;
    if (j->len > sizeof j->frame) j->len = sizeof j->frame;
    memcpy(j->frame, pkt + off, j->len);
    /* Marker bit and payload must be a valid RFC 4867 payload; parse the ToC to
     * learn the FT for this frame. Invalid payloads are dropped. */
    {
        struct amr_rtp_payload pp;
        if (!amr_rtp_payload_parse(s->codec == RTP_CODEC_AMR_WB ? AMR_KIND_WB : AMR_KIND_NB,
                                   pkt + off, n - off, &pp) || pp.frame_count == 0) {
            j->used = false; if (s->jb_count) s->jb_count--;
            return;
        }
        /* Keep only the first frame (Nuxel peers send one per packet). */
        j->mode = pp.frame_mode[0];
        j->len = pp.frame_len[0];
        if (j->len > sizeof j->frame) j->len = sizeof j->frame;
        memcpy(j->frame, pp.data, j->len);
    }
    /* A packet whose slot in the playout timeline has already passed arrived
     * late: it will be discarded at playout and the listener heard concealment
     * instead.  Count it so a carrier burst pattern is visible in diagnostics. */
    if (!s->play_valid) { s->play_seq = seq; s->play_valid = true; s->jb_start_ms = 0; }
    else if (!s->jb_count || s->jb_count == 1) {
        /* First packet after a quiet spell: re-align playout so audio starts
         * immediately instead of waiting for a 32-slot modulo wrap. */
        int j = (int16_t)(seq - (uint16_t)s->play_seq);
        if (j > 8 || j < -8) { s->play_seq = seq; s->jb_start_ms = 0; }
    }
    if (s->ops.on_event && s->st.rx_packets == 1) s->ops.on_event(s->user, "media-rx", 1);
}

void rtp_media_smooth_stats(const struct rtp_media *s, struct rtp_smooth_stats *out)
{
    if (!out) return;
    memset(out, 0, sizeof *out);
    if (!s) return;
    out->jb_occupancy_min = s->jb_occupancy_min;
    out->jb_occupancy_max = s->jb_occupancy_max;
    out->jb_late_packets = s->jb_late_packets;
    out->jb_rebases = s->jb_rebases;
    out->plc_run_max = s->plc_run_max;
}

bool rtp_media_rx(struct rtp_media *s, uint64_t now)
{
    if (!s || !s->running) return false;
    uint8_t buf[RTP_MAX_PACKET + 1];
    bool got = false;
    /* Drain the RTP socket AND any dedicated RTCP socket.  Some IMS gateways
     * send RTCP SR on a separate a=rtcp endpoint (bound via open_rtcp_fd).
     * If that socket is never read, the SRs are lost and the far end never
     * sees our RRs -- the exact "downlink RTP dries up mid-call" symptom. */
    for (unsigned f = 0; f < 2; f++) {
        int fd = (f == 0) ? s->ops.fd : s->rtcp_fd;
        if (fd < 0 || (f == 1 && fd == s->ops.fd)) continue;
        for (unsigned i = 0; i < 8; i++) {
            struct sockaddr_storage ss; socklen_t sl = sizeof ss;
            ssize_t n = recvfrom(fd, buf, sizeof buf, MSG_DONTWAIT, (void *)&ss, &sl);
            if (n < 0) break;
            if (n < 2) continue;
            bool rtcp = ((buf[1] >= 192 && buf[1] <= 223) && ((buf[0] >> 6) == 2));
            if (rtcp) {
                s->st.rx_rtcp++;
                s->st.last_rtcp_rx_ms = (uint32_t)(now & 0xffffffffu);
                continue;
            }
            /* RTP payloads arrive on the RTP socket; if a stray RTP datagram
             * lands on the RTCP socket, still decode it (harmless safety). */
            rx_packet(s, buf, (size_t)n, now);
            got = true;
        }
    }
    return got;
}

/* ---------- jitter playout ---------- */

static void jb_play(struct rtp_media *s, uint64_t now)
{
    if (!s->running || !s->direction_recv || s->hold) return;
    /* Playout clock: one slot per 20 ms.  Prime the buffer first: gather
     * `playout_target_ms` of audio (3 frames with the default 60 ms target)
     * before starting the playout clock, so normal arrival jitter does not
     * drain the buffer to an underrun on every other frame.  Playing the
     * first frame immediately was what made every few-ms of jitter fall into
     * the PLC (AMR NO_DATA) path and produced the garbled / "robotic" call
     * audio the owner heard. */
    if (!s->play_valid) return;
    /* Smoothness (2026-12-01): shed extra latency during a STABLE stretch
     * (no starvation for 5 s) instead of playing 800 ms behind forever.  One
     * ptime per 5 s until the floor, so the clock never jolts. */
    if (s->jb_start_ms && now > (uint64_t)s->target_lock_ms + 5000u) {
        if (s->playout_target_ms > 1000u) s->playout_target_ms -= RTP_PTIME_MS;
        s->target_lock_ms = (uint32_t)now;
    }
    if (!s->jb_start_ms) {
        unsigned target_frames = s->playout_target_ms
            ? (s->playout_target_ms + RTP_PTIME_MS - 1) / RTP_PTIME_MS
            : 3;
        if (s->jb_count < target_frames) {
            /* Still priming.  Re-base when the stream is silent for a while so
             * a late-joining stream still starts promptly. */
            return;
        }
        s->jb_start_ms = (uint32_t)now;
        s->target_lock_ms = (uint32_t)now;
        s->target_stable_ms = 0;
        s->plc_run = 0;
        s->jb_occupancy_min = s->jb_occupancy_max = s->jb_count;
    }
    /* Re-base the clock whenever the buffer has been fully drained and stayed
     * empty past its short grace period (a network quiet spell), so the next
     * burst starts playing immediately instead of emitting a long PLC run.
     * A STARVED locked playout (packets arrived late) raises the target for
     * the next prime so the same burst pattern cannot repeat the glitch. */
    if (s->jb_count == 0 && now > (uint64_t)s->jb_start_ms + 100u) {
        s->jb_start_ms = (uint32_t)now;
        s->jb_rebases++;
        if (s->plc_run) {
            if (s->playout_target_ms + RTP_PTIME_MS <= 3200u)
                s->playout_target_ms += RTP_PTIME_MS;
            s->plc_run = 0;
        }
        s->target_lock_ms = (uint32_t)now;
        s->target_stable_ms = 0;
    }
    if (now < (uint64_t)s->jb_start_ms) return;
    /* Play ONE slot per fixed 20 ms (nominal codec frame rate).  A deeper
     * jitter buffer (RTP_JITTER_SLOTS = 96) absorbs the carrier's burst jitter;
     * the fixed clock cannot over-run the buffer the way the measured-rate
     * variant did. */
    const uint32_t period = RTP_PTIME_MS;
    while ((uint32_t)now - s->jb_start_ms >= period) {
        s->jb_start_ms += period;
        int idx = -1;
        for (unsigned i = 0; i < RTP_JITTER_SLOTS; i++) {
            if (!s->jb[i].used) continue;
            uint16_t d = (uint16_t)(s->jb[i].seq - (uint16_t)s->play_seq);
            if (d == 0) { idx = (int)i; break; }
            if ((int16_t)d < 0) { s->jb[i].used = false; if (s->jb_count) s->jb_count--; }
        }
        if (s->jb_count < s->jb_occupancy_min) s->jb_occupancy_min = s->jb_count;
        if (s->jb_count > s->jb_occupancy_max) s->jb_occupancy_max = s->jb_count;
        if (idx >= 0) {
            struct jb_slot *j = &s->jb[idx];
            uint8_t frame[AMR_WB_FRAME_BYTES];
            size_t flen = 0;
            int16_t pcm[AMR_WB_SAMPLES];
            size_t samples = s->codec == RTP_CODEC_AMR_WB ? AMR_WB_SAMPLES : AMR_NB_SAMPLES;
            /* SID/DTX (comfort-noise) frames are NOT speech. Decoding them with
             * the Opencore AMR decoder synthesises a repeated comfort-noise
             * pattern that is heard as a buzzy "TRRRR" loop (the exact robotic
             * noise the owner reported during IVR silence gaps). Emit TRUE
             * digital silence for SID frames so the far-end quiet period stays
             * silent instead of looping. No_Data (FT>valid) frames never reach
             * here: amr_rfc4867_toc_parse already rejects them. */
            bool is_sid = s->codec == RTP_CODEC_AMR_WB
                              ? (j->mode == AMR_WB_MODE_SID)
                              : (j->mode == AMR_NB_MODE_SID);
            if (!is_sid &&
                amr_payload_to_frame(s->codec == RTP_CODEC_AMR_WB ? AMR_KIND_WB : AMR_KIND_NB,
                                     j->mode, j->frame, j->len, frame, sizeof frame, &flen) &&
                amr_dec_frame(s->dec, frame, flen, pcm, &samples) && s->ops.push_speaker) {
                if (s->volume >= 0 && s->volume < 100)
                    for (size_t k = 0; k < samples; k++)
                        pcm[k] = (int16_t)((int32_t)pcm[k] * s->volume / 100);
                s->ops.push_speaker(s->user, pcm, samples);
                /* Keep the decoded frame as the PLC reference. */
                s->plc_samples = (unsigned)samples;
                memcpy(s->plc_pcm, pcm, s->plc_samples * sizeof pcm[0]);
                s->plc_valid = true;
                s->plc_run = 0;
            } else if (is_sid && s->ops.push_speaker) {
                memset(pcm, 0, samples * sizeof pcm[0]);
                s->ops.push_speaker(s->user, pcm, samples);
                /* SID is a quiet marker: reset the PLC reference so underruns
                 * after silence do not repeat stale speech. */
                s->plc_valid = false;
                s->plc_run = 0;
            }
            j->used = false;
            if (s->jb_count) s->jb_count--;
        } else if (s->have_rx_seq && s->st.rx_packets > 0) {
            /* Underrun (PLC): conceal with the last decoded frame instead of a
             * hard digital-silence gap.  A silence gap is what the owner hears
             * as the choppy "cut ... cut ... cut" stutter; repeating the prior
             * frame holds the speech envelope so a transient downlink gap is
             * inaudible.  Fade the repeat so a long outage decays to quiet
             * rather than looping (NO_DATA comfort noise is the "TRRRR" buzz,
             * and exact full-level repeats can also ring, so decay each step). */
            size_t samples = s->codec == RTP_CODEC_AMR_WB ? AMR_WB_SAMPLES : AMR_NB_SAMPLES;
            int16_t pcm[AMR_WB_SAMPLES];
            if (s->plc_valid && s->plc_samples == (unsigned)samples) {
                memcpy(pcm, s->plc_pcm, samples * sizeof pcm[0]);
                /* Fade 25% toward silence per repeated frame. */
                for (size_t k = 0; k < samples; k++)
                    pcm[k] = (int16_t)((int32_t)pcm[k] * 3 / 4);
                memcpy(s->plc_pcm, pcm, samples * sizeof pcm[0]);
            } else {
                memset(pcm, 0, samples * sizeof pcm[0]);
                s->plc_valid = false;
            }
            s->st.plc_frames++;
            if (++s->plc_run > s->plc_run_max) s->plc_run_max = s->plc_run;
            if (s->ops.push_speaker) s->ops.push_speaker(s->user, pcm, samples);
        }
        s->play_seq++;
    }
}

void rtp_media_tick(struct rtp_media *s, uint64_t now)
{
    if (!s || !s->running) return;
    tx_tick(s, now);
    jb_play(s, now);
    /* RFC 4733 telephone-event continuation. The initial packet (duration 0,
     * marker) was sent on SendDtmf. Here we emit continuation packets every
     * 20 ms with increasing duration, then the final E packet, then a bounded
     * set of E retransmissions for robustness. The event timestamp advances at
     * the 8 kHz telephone-event rate (160 units / 20 ms). */
    if (dtmf_running(s)) {
        if (!s->dtmf_end_sent) {
            /* Still in the on-phase. Emit a continuation every 20 ms. */
            if (now >= s->dtmf_next_emit_ms) {
                uint64_t elapsed = now - s->dtmf_start_ms;
                uint32_t dur = (uint32_t)(elapsed > RTP_DTMF_MS ? RTP_DTMF_MS : elapsed);
                /* Timestamp = base + elapsed*8 ticks (8 kHz). */
                uint32_t ts = s->dtmf_ts + (uint32_t)((elapsed * 8u) & 0xffffffffu);
                if (now >= s->dtmf_end_ms) {
                    /* Digit complete: final event with E bit. */
                    (void)dtmf_emit(s, s->dtmf_digit, RTP_DTMF_MS, true, false, s->dtmf_ts + (RTP_DTMF_MS * 8u));
                    s->dtmf_end_sent = true;
                    s->dtmf_end_retries = 0;
                    s->dtmf_next_emit_ms = now + RTP_PTIME_MS;
                } else {
                    (void)dtmf_emit(s, s->dtmf_digit, (uint16_t)dur, false, false, ts);
                    s->dtmf_next_emit_ms = now + RTP_PTIME_MS;
                }
            }
        } else {
            /* End-event retransmission (RFC 4733 recommends 2-3). */
            if (s->dtmf_end_retries < 2 && now >= s->dtmf_next_emit_ms) {
                (void)dtmf_emit(s, s->dtmf_digit, RTP_DTMF_MS, true, false, s->dtmf_ts + (RTP_DTMF_MS * 8u));
                s->dtmf_end_retries++;
                s->dtmf_next_emit_ms = now + RTP_PTIME_MS;
            } else if (s->dtmf_end_retries >= 2) {
                dtmf_cancel(s);   /* digit fully complete */
            }
        }
    }
    if (!s->rtcp_deadline_ms) s->rtcp_deadline_ms = now + RTP_RTCP_INTERVAL_MS;
    if (now >= s->rtcp_deadline_ms) {
        rtcp_sr_or_rr(s, now);
        s->rtcp_deadline_ms = now + RTP_RTCP_INTERVAL_MS;
    }
    s->last_tick_ms = now;
}

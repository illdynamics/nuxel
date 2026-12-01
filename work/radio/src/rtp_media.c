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
    char     dtmf_digit;
    uint32_t dtmf_ts;
    uint64_t dtmf_out_end_ms;
    bool     dtmf_pending_end;

    struct rtp_stats st;
    uint64_t reported_tx, reported_rx;
    uint32_t last_rcv_ts;
    uint64_t last_rcv_ms;
    int64_t  jitter_units;
};

static void jb_reset(struct rtp_media *s);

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
    s->playout_target_ms = 600;     /* 30 packets (~600 ms): absorb carrier burst/phase jitter + timer latency (tel14 #1) */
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
void rtp_media_set_amr_frames(struct rtp_media *s, unsigned frames, unsigned max_red)
{
    if (!s) return;
    s->frames_per_pkt = frames == 0 ? 1 : frames;
    s->max_red = max_red;
}
void rtp_media_set_mute(struct rtp_media *s, bool muted) { if (s) s->mute = muted; }
void rtp_media_set_hold(struct rtp_media *s, bool hold) { if (s) s->hold = hold; }
void rtp_media_set_direction(struct rtp_media *s, bool send, bool recv)
{
    if (!s) return;
    s->direction_send = send;
    s->direction_recv = recv;
    s->direction_auto_hold = false;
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
    if (!running) { jb_reset(s); s->tx_deadline_ms = 0; s->rtcp_deadline_ms = 0; }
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
                      bool marker)
{
    uint8_t payload[8];
    size_t plen = 0;
    if (!dtmf_event_payload(digit, duration_ms, end, payload, sizeof payload, &plen)) return false;
    uint8_t pkt[RTP_MAX_PACKET];
    size_t n = 0;
    if (!rtp_media_amr_packet(s->codec, RTP_TELEPHONE_EVENT_PT, s->seq,
                              s->dtmf_ts ? s->dtmf_ts : s->ts,
                              s->ssrc, payload, plen, marker, pkt, sizeof pkt, &n))
        return false;
    struct sockaddr_storage ss; socklen_t sl;
    if (!sockaddr_from(&s->remote, &ss, &sl)) return false;
    if (sendto(s->ops.fd, pkt, n, 0, (void *)&ss, sl) != (ssize_t)n) return false;
    s->seq++;
    s->st.tx_dtmf++;
    return true;
}

bool rtp_media_send_dtmf_at(struct rtp_media *s, char digit, uint64_t now_ms)
{
    if (!s || !s->running || !s->direction_send || s->hold) return false;
    /* RFC 4733: the initial packet carries the event with duration 0 and the
     * marker bit, then the lasting event is retransmitted every 20 ms with an
     * increasing duration (160 timestamp units per 20 ms at 8 kHz). The
     * final packet sets E. */
    if (!dtmf_emit(s, digit, 0, false, true)) return false;
    s->dtmf_digit = digit;
    s->dtmf_ts = s->ts;
    s->dtmf_out_end_ms = now_ms + 200u;
    s->dtmf_pending_end = false;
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
            break;
        }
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
    uint8_t buf[128];
    size_t n = 0;
    uint32_t ssrc = s->ssrc;
    /* If we received anything, emit an SR-like compound (SR + SDES CNAME). */
    bool have_rx = s->have_rx_ssrc;
    /* RR packet (PT=201) length 1, RC=1: one report block. */
    uint32_t rssrc = have_rx ? s->rx_ssrc : 0;
    unsigned lost = s->st.rx_lost > 0xffffff ? 0xffffff : (unsigned)s->st.rx_lost;
    buf[n++] = 0x81;
    buf[n++] = 201;
    buf[n++] = 0; buf[n++] = 1;
    buf[n++] = (uint8_t)(ssrc >> 24); buf[n++] = (uint8_t)(ssrc >> 16);
    buf[n++] = (uint8_t)(ssrc >> 8);  buf[n++] = (uint8_t)ssrc;
    buf[n++] = (uint8_t)(rssrc >> 24); buf[n++] = (uint8_t)(rssrc >> 16);
    buf[n++] = (uint8_t)(rssrc >> 8);  buf[n++] = (uint8_t)rssrc;
    buf[n++] = (uint8_t)(lost >> 16); buf[n++] = (uint8_t)(lost >> 8); buf[n++] = (uint8_t)lost;
    buf[n++] = (uint8_t)(s->st.last_rx_seq >> 24);
    buf[n++] = (uint8_t)(s->st.last_rx_seq >> 16);
    buf[n++] = (uint8_t)(s->st.last_rx_seq >> 8);
    buf[n++] = (uint8_t)s->st.last_rx_seq;
    int64_t jit = s->jitter_units;
    if (jit < 0) jit = 0;
    uint32_t j = (uint32_t)((jit >> 4) & 0xffffffffu);
    buf[n++] = (uint8_t)(j >> 24); buf[n++] = (uint8_t)(j >> 16);
    buf[n++] = (uint8_t)(j >> 8);  buf[n++] = (uint8_t)j;
    uint32_t lsr = 0;
    /* LSR: middle 32 bits of the NTP timestamp of the last SR received. */
    lsr = (uint32_t)(now & 0xffffffffu);
    buf[n++] = (uint8_t)(lsr >> 24); buf[n++] = (uint8_t)(lsr >> 16);
    buf[n++] = (uint8_t)(lsr >> 8);  buf[n++] = (uint8_t)lsr;
    uint32_t dlsr = s->st.last_rtcp_rx_ms ? (uint32_t)(now - s->st.last_rtcp_rx_ms) : 0;
    buf[n++] = (uint8_t)(dlsr >> 24); buf[n++] = (uint8_t)(dlsr >> 16);
    buf[n++] = (uint8_t)(dlsr >> 8);  buf[n++] = (uint8_t)dlsr;
    /* SDES CNAME */
    const char cname[] = "nuxel@nuxel";
    uint8_t *lenp = &buf[n + 1];
    buf[n++] = 0x81;
    buf[n++] = 202;
    buf[n] = 0;
    size_t lenpos = n;
    n += 2;
    buf[n++] = (uint8_t)(ssrc >> 24); buf[n++] = (uint8_t)(ssrc >> 16);
    buf[n++] = (uint8_t)(ssrc >> 8);  buf[n++] = (uint8_t)ssrc;
    buf[n++] = 1;                          /* CNAME */
    buf[n++] = (uint8_t)(sizeof cname - 1);
    memcpy(buf + n, cname, sizeof cname - 1);
    n += sizeof cname - 1;
    while (n % 4) buf[n++] = 0;
    *lenp = (uint8_t)((n - lenpos) / 4 - 1);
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
            if (jb_find_slot(s, ts) >= 0) return;
        } else if (d > 1) {
            s->st.rx_lost += (uint64_t)(d - 1);
        }
    }
    s->st.last_rx_seq = seq;
    s->have_rx_seq = true;
    /* Place a slot; need the sequence in the slot for playout ordering. */
    int slot = jb_free_slot(s);
    if (slot < 0) {
        s->st.rx_jitter_buf_overrun++;
        unsigned victim = 0;
        for (unsigned k = 1; k < RTP_JITTER_SLOTS; k++)
            if ((int32_t)(s->jb[k].seq - (uint32_t)s->jb[victim].seq) < 0) victim = k;
        slot = (int)victim;
    } else {
        s->jb_count++;
    }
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
    if (!s->play_valid) { s->play_seq = seq; s->play_valid = true; s->jb_start_ms = 0; }
    else if (!s->jb_count || s->jb_count == 1) {
        /* First packet after a quiet spell: re-align playout so audio starts
         * immediately instead of waiting for a 32-slot modulo wrap. */
        int j = (int16_t)(seq - (uint16_t)s->play_seq);
        if (j > 8 || j < -8) { s->play_seq = seq; s->jb_start_ms = 0; }
    }
    if (s->ops.on_event && s->st.rx_packets == 1) s->ops.on_event(s->user, "media-rx", 1);
}

bool rtp_media_rx(struct rtp_media *s, uint64_t now)
{
    if (!s || !s->running) return false;
    uint8_t buf[RTP_MAX_PACKET + 1];
    bool got = false;
    for (unsigned i = 0; i < 8; i++) {
        struct sockaddr_storage ss; socklen_t sl = sizeof ss;
        ssize_t n = recvfrom(s->ops.fd, buf, sizeof buf, MSG_DONTWAIT, (void *)&ss, &sl);
        if (n < 0) break;
        if (n < 2) continue;
        bool rtcp = ((buf[1] >= 192 && buf[1] <= 223) && ((buf[0] >> 6) == 2));
        if (rtcp) {
            s->st.rx_rtcp++;
            s->st.last_rtcp_rx_ms = (uint32_t)(now & 0xffffffffu);
            continue;
        }
        rx_packet(s, buf, (size_t)n, now);
        got = true;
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
    }
    /* Re-base the clock whenever the buffer has been fully drained and stayed
     * empty past its short grace period (a network quiet spell), so the next
     * burst starts playing immediately instead of emitting a long PLC run. */
    if (s->jb_count == 0 && now > (uint64_t)s->jb_start_ms + 100u)
        s->jb_start_ms = (uint32_t)now;
    if (now < (uint64_t)s->jb_start_ms) return;
    while ((uint32_t)now - s->jb_start_ms >= RTP_PTIME_MS) {
        s->jb_start_ms += RTP_PTIME_MS;
        int idx = -1;
        for (unsigned i = 0; i < RTP_JITTER_SLOTS; i++) {
            if (!s->jb[i].used) continue;
            uint16_t d = (uint16_t)(s->jb[i].seq - (uint16_t)s->play_seq);
            if (d == 0) { idx = (int)i; break; }
            if ((int16_t)d < 0) { s->jb[i].used = false; if (s->jb_count) s->jb_count--; }
        }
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
            } else if (is_sid && s->ops.push_speaker) {
                memset(pcm, 0, samples * sizeof pcm[0]);
                s->ops.push_speaker(s->user, pcm, samples);
                /* SID is a quiet marker: reset the PLC reference so underruns
                 * after silence do not repeat stale speech. */
                s->plc_valid = false;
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
    if (s->dtmf_digit && s->dtmf_out_end_ms) {
        uint64_t elapsed = now > s->dtmf_out_end_ms - 200u ? now - (s->dtmf_out_end_ms - 200u) : 0;
        uint16_t dur = (uint16_t)(elapsed > 200 ? 200 : elapsed);
        if (now >= s->dtmf_out_end_ms) {
            (void)dtmf_emit(s, s->dtmf_digit, 200, true, false);
            s->dtmf_digit = 0;
            s->dtmf_out_end_ms = 0;
        } else if (now >= s->dtmf_out_end_ms - 100u) {
            /* Last retransmission of the continuing event. */
            (void)dtmf_emit(s, s->dtmf_digit, dur, false, false);
        }
    }
    if (!s->rtcp_deadline_ms) s->rtcp_deadline_ms = now + RTP_RTCP_INTERVAL_MS;
    if (now >= s->rtcp_deadline_ms) {
        rtcp_sr_or_rr(s, now);
        s->rtcp_deadline_ms = now + RTP_RTCP_INTERVAL_MS;
    }
    s->last_tick_ms = now;
}

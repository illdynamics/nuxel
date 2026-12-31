/* SPDX-License-Identifier: GPL-2.0-only
 *
 * rtp_media.h — RTP/RTCP voice media for VoLTE (one call = one session).
 *
 * A bounded, non-blocking media engine for one audio stream:
 *
 *   TX: 20 ms-paced AMR frames from an encoder, RFC 3550 RTP headers,
 *       RFC 4867 payloads (one frame per packet, octet-aligned), RFC 4733
 *       telephone-events DTMF (payload 101, redundancy via re-sending),
 *       RTCP SR every 5 s.
 *   RX: origin validation (SSRC/sequence), reorder buffer / jitter buffer
 *       with playout pacing, loss concealment (AMR NO_DATA frame), RTCP SR/RR,
 *       incoming telephone-event handling.
 *
 * The session does not own the socket: callers pass the IMS-bound UDP fd and
 * the local/remote addresses. It does not own PCM audio either: the caller
 * pulls mic PCM via the tx callback and pushes decoded PCM via the rx callback
 * (see struct rtp_media_ops). All timing is injected (now_ms) for testing.
 */
#ifndef NUXEL_RTP_MEDIA_H
#define NUXEL_RTP_MEDIA_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "amr_codec.h"
#include "pcm_codec.h"

#define RTP_MAX_PACKET        1200u
#define RTP_JITTER_SLOTS      96u
#define RTP_PTIME_MS          20u
/* Never let the adaptive playout target request more buffered audio than the
 * jitter buffer can actually hold.  96 slots * 20 ms = 1920 ms; keep the max at
 * 1900 ms so ceil(1900/20)=95 frames < 96 remains satisfiable (one slot of
 * reorder headroom). */
#define RTP_JITTER_MAX_TARGET_MS 1900u
/* Adaptive-target ceiling driven by MEASURED interarrival jitter (ACTION-02).
 * Conversational audio must not balloon past ~400 ms one-way latency even if a
 * burst pattern suggests more; 400 ms is 20 ptime and far below the 96-slot
 * capacity, so it is always satisfiable. */
#define RTP_JITTER_ADAPTIVE_MAX_MS 400u
#define RTP_TELEPHONE_EVENT_PT 101u
#define RTP_TELEPHONE_EVENT_CLOCK 8000u
#define RTP_DTMF_MS 200u
#define RTP_DTMF_INTERVAL_MS 100u
#define RTP_RTCP_INTERVAL_MS  5000u

struct rtp_addr {
    int      family;          /* AF_INET / AF_INET6 */
    uint8_t  addr[16];
    uint16_t port;
};

enum rtp_media_codec { RTP_CODEC_AMR_NB = 0, RTP_CODEC_AMR_WB = 1,
                       RTP_CODEC_PCMA = 2 };
enum rtp_audio_route { RTP_ROUTE_EARPIECE = 0, RTP_ROUTE_SPEAKER = 1,
                       RTP_ROUTE_HEADSET = 2, RTP_ROUTE_BLUETOOTH = 3 };

struct rtp_media_ops {
    /* Local IMS-bound socket (UDP, connected or not). Media only uses this fd;
     * it never opens a socket to any other interface. */
    int  fd;
    /* TX: fill `pcm` with one 20 ms frame (160 or 320 int16 samples) and return
     * true. Returning false sends nothing (e.g. hold/muted). */
    bool (*pull_mic)(void *user, int16_t *pcm, size_t samples);
    /* RX: decoded PCM for one received speech frame. */
    void (*push_speaker)(void *user, const int16_t *pcm, size_t samples);
    /* Incoming DTMF digit (RFC 4733). */
    void (*on_dtmf)(void *user, char digit, bool end);
    /* Media events for the call manager (e.g. first RTP, losses). */
    void (*on_event)(void *user, const char *name, int value);
};

struct rtp_stats {
    uint64_t tx_packets, tx_bytes, rx_packets, rx_bytes, rx_lost, rx_reordered,
             rx_dup, rx_bad_ssrc, rx_jitter_buf_overrun, tx_dtmf, rx_dtmf,
             rx_rtcp, tx_rtcp, plc_frames;
    /* Fractional / codec-frame accounting kept distinct from packet counts:
     * one RTP packet may carry several 20 ms AMR frames, and a DTX/SID packet
     * carries no speech duration.  These make "received 45 packets/s" vs
     * "heard 50 frames/s" reconcilable. */
    uint64_t rx_speech_frames;     /* decoded-or-concealed 20 ms speech frames */
    uint64_t rx_sid_frames;        /* SID (comfort-noise) frames seen */
    uint64_t rx_nodata_frames;     /* NO_DATA / speech-lost frames seen */
    uint64_t rx_bad_payload;       /* parse failures (malformed RFC 4867)   */
    uint64_t rx_dtx_transitions;   /* speech<->DTX state changes             */
    uint32_t last_rx_seq;
    uint32_t last_rx_ts;           /* last RTP media timestamp (media clock) */
    uint32_t last_rtcp_rx_ms;
    uint32_t last_tx_rtcp_ms;
    int32_t  last_rx_toa_ms;
    int32_t  interarrival_jitter;  /* RFC 3550 jitter, RTP timestamp units   */
};

struct rtp_media;

/* Open one media session bound to `local`/`remote` (RTP ports from SDP).
 * `local_sip_port` is diagnostic only. `codec` selects AMR-NB/WB; `mode` the
 * initial codec mode (e.g. 7 = 12.2 kbit/s NB). */
struct rtp_media *rtp_media_open(const struct rtp_media_ops *ops,
                                 const struct rtp_addr *local,
                                 const struct rtp_addr *remote,
                                 enum rtp_media_codec codec, unsigned mode,
                                 uint8_t payload_type, void *user);
void rtp_media_close(struct rtp_media *s);
void rtp_media_set_payload_type(struct rtp_media *s, uint8_t pt);
/* Switch the codec used by an open media session without changing its UDP
 * endpoint.  Used when an incoming offer negotiates PCMA instead of AMR. */
void rtp_media_set_codec(struct rtp_media *s, enum rtp_media_codec codec);
/* RFC 4733 telephone-event payload type and clock rate (negotiated SDP).
 * Defaults to 101 / 8000 Hz. dtmf_pt=0 disables RTP telephone-event TX. */
void rtp_media_set_dtmf(struct rtp_media *s, uint8_t dtmf_pt, uint16_t dtmf_clock);
uint8_t rtp_media_dtmf_pt(const struct rtp_media *s);
void rtp_media_set_amr_frames(struct rtp_media *s, unsigned frames, unsigned max_red);
void rtp_media_set_mute(struct rtp_media *s, bool muted);
void rtp_media_set_hold(struct rtp_media *s, bool hold);
void rtp_media_set_direction(struct rtp_media *s, bool send, bool recv);
void rtp_media_set_route(struct rtp_media *s, enum rtp_audio_route route);
enum rtp_audio_route rtp_media_route(const struct rtp_media *s);
void rtp_media_set_volume(struct rtp_media *s, int percent);
int  rtp_media_volume(const struct rtp_media *s);
/* RTCP endpoint: RTP lives on the even local port N, RTCP on N+1 (RFC 3550)
 * and is sent to remote.port+1.  `rtcp_fd` is the socket bound to N+1. */
void rtp_media_set_rtcp(struct rtp_media *s, int rtcp_fd, uint16_t local_rtcp_port,
                        uint16_t remote_rtcp_port);
/* Start/stop media: `running` false stops TX/RX/RTCP but keeps state. */
void rtp_media_set_running(struct rtp_media *s, bool running);
bool rtp_media_running(const struct rtp_media *s);
uint16_t rtp_media_local_port(const struct rtp_media *s);
/* Diagnostic: the local (bound) and remote (signalled) UDP ports, so the
 * receive path can be attributed to the right port on a live call (RTP is
 * expected on the even local port; RTCP on local+1). */
void rtp_media_ports(const struct rtp_media *s, uint16_t *local, uint16_t *remote);
struct rtp_addr rtp_media_remote(const struct rtp_media *s);
/* Send one digit with default duration (200 ms on, 100 ms between). */
bool rtp_media_send_dtmf(struct rtp_media *s, char digit);
bool rtp_media_send_dtmf_at(struct rtp_media *s, char digit, uint64_t now_ms);
/* Drain one datagram from ops.fd into the session (and RTCP). Non-blocking. */
bool rtp_media_rx(struct rtp_media *s, uint64_t now_ms);
/* Run the 20 ms TX pacer, jitter playout, and RTCP timers. */
void rtp_media_tick(struct rtp_media *s, uint64_t now_ms);
/* Force one RTCP SR/RR right now (tests). */
bool rtp_media_send_rtcp(struct rtp_media *s, uint64_t now_ms);
const struct rtp_stats *rtp_media_stats(const struct rtp_media *s);
/* Audio-smoothness snapshot (jitter-buffer occupancy, late arrivals, clock
 * re-bases and the longest PLC run).  Read-only diagnostics. */
struct rtp_smooth_stats {
    unsigned jb_occupancy_min, jb_occupancy_max;   /* in packets (legacy) */
    unsigned jb_dur_min_ms, jb_dur_max_ms;         /* playable audio duration */
    unsigned jb_target_ms;                         /* current adaptive target */
    uint64_t jb_late_packets, jb_rebases;
    unsigned plc_run_max;
    unsigned play_period_ms;          /* damped playout period (nominal 20 ms) */
};
void rtp_media_smooth_stats(const struct rtp_media *s, struct rtp_smooth_stats *out);
/* Packets sent/received since the previous call (session-cumulative deltas). */
uint64_t rtp_media_delta_tx(struct rtp_media *s);
uint64_t rtp_media_delta_rx(struct rtp_media *s);
/* Build RTP packets in memory (pure; used by tests and the pacer). */
bool rtp_media_amr_packet(enum rtp_media_codec codec, uint8_t pt,
                          uint16_t seq, uint32_t timestamp, uint32_t ssrc,
                          const uint8_t *amr, size_t amr_len, bool marker,
                          uint8_t *out, size_t cap, size_t *out_len);
#endif

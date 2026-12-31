/* SPDX-License-Identifier: GPL-2.0-only
 *
 * call_manager.h — native VoLTE call manager.
 *
 * Owns the production call lifecycle on top of ims_dialog (signalling) and
 * rtp_media (media). One call at a time plus optional held call; accurate
 * state transitions backed by signalling and media evidence only.
 *
 * Audio is abstracted through struct cm_audio_ops so the same state machine is
 * host-testable (silent stub) and device-testable (ALSA/PipeWire full-duplex).
 *
 * Supports: dial, incoming (answer/reject), cancel, hangup, hold/resume, mute,
 * DTMF, audio route, call duration, failure/timeout, network interruption, and
 * a bounded persistent call log written through cm_log_ops.
 */
#ifndef NUXEL_CALL_MANAGER_H
#define NUXEL_CALL_MANAGER_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "ims_dialog.h"
#include "rtp_media.h"
#include "sdp.h"

#define CM_MAX_CALLS          4u
#define CM_NUMBER_MAX         64u
#define CM_NAME_MAX           96u

enum cm_state {
    CM_IDLE = 0,
    CM_DIALING,
    CM_PROCEEDING,
    CM_RINGING,
    CM_CONNECTING,
    CM_ACTIVE,
    CM_HELD,
    CM_DISCONNECTING,
    CM_ENDED,
    CM_INCOMING,
    CM_FAILED,
};

enum cm_dir { CM_DIR_OUTGOING = 0, CM_DIR_INCOMING = 1 };

struct cm_call_info {
    unsigned id;
    enum cm_state state;
    enum cm_dir direction;
    char number[CM_NUMBER_MAX];
    char name[CM_NAME_MAX];
    char remote_uri[IMS_DLG_URI_MAX];
    bool muted;
    bool on_hold;
    bool speaker;
    enum rtp_audio_route route;
    uint32_t duration_s;
    int last_code;
    char reason[64];
    /* Audio/encoder diagnostic samples (aggregate); snapshot under the lock. */
    bool     media_present, media_running;
    char     media_remote[64];  /* carrier-signalled RTP address (no port) */
    uint16_t media_local_port;
    uint16_t media_remote_port;   /* signalled m=audio port (diagnostic) */
    uint64_t rtp_tx, rtp_rx, rtcp_rx, rtp_rx_lost, rtp_plc;
    uint64_t audio_capture_frames, audio_playback_frames,
             audio_playback_xruns, audio_capture_xruns, audio_dropped,
             audio_playback_written;
    /* Audio-smoothness diagnostics (jitter buffer + hidden PCM gaps). */
    unsigned jb_occupancy_min, jb_occupancy_max, plc_run_max;
    uint64_t jb_late_packets, jb_rebases, pcm_discontinuities;
    /* RTP/jitter timeline (ACTION-02/06): occupancy in playable audio DURATION,
     * the active target, interarrival jitter and DTX/SID/speech-frame counts so
     * an interruption can be attributed to network / jitter / decoder / DTX. */
    unsigned jb_dur_min_ms, jb_dur_max_ms, jb_target_ms;
    int32_t  interarrival_jitter;
    uint64_t rx_speech_frames, rx_sid_frames, rx_nodata_frames,
             rx_bad_payload, rx_dtx_transitions, rtp_rx_dup, rtp_rx_reordered;
};

/* Audio: the manager calls these at the right moments. All may be NULL for
 * tests. The mic/speaker callbacks must be safe to call from the same thread. */
struct cm_audio_ops {
    bool (*open)(void *user);                         /* setup route, devices */
    void (*close)(void *user);                        /* restore after call */
    /* Returns true only when the backend confirms the route is live. A backend
     * that cannot verify it must return false (and leave its old route). */
    bool (*set_route)(void *user, enum rtp_audio_route route);
    void (*set_mute)(void *user, bool mute);
    void (*set_volume)(void *user, int percent);
    void (*set_ring)(void *user, bool on);
    /* Update the runtime codec for a negotiated call (WB flag; NB/PCMA use 0). */
    void (*set_codec)(void *user, int wb);
    /* Aggregate audio counters (never audio content). May be NULL. */
    void (*stats)(void *user, uint64_t *capture_frames, uint64_t *playback_frames,
                  uint64_t *playback_xruns, uint64_t *capture_xruns,
                  uint64_t *dropped_playback, uint64_t *playback_written_frames);
    /* Audio-smoothness scalar (hidden PCM discontinuities). May be NULL. */
    uint64_t (*metrics)(void *user);
    /* Raw PCM taps for real audio fixtures (no recording, no files):
     * fill pcm with exactly samples; returns true when data is available. */
    bool (*inject_mic)(void *user, int16_t *pcm, size_t samples);
    bool (*tap_speaker)(void *user, int16_t *pcm, size_t samples);
    void (*route_query)(void *user, const char **route);
    /* Full-duplex pump: called from cm_tick. Must provide one 20 ms of mic
     * PCM and accept one 20 ms of speaker PCM. */
    bool (*pull_mic)(void *user, int16_t *pcm, size_t samples);
    void (*push_speaker)(void *user, const int16_t *pcm, size_t samples);
    /* Media transport bound to the IMS PDN. Returns fd <0 on failure. */
    int  (*open_media_fd)(void *user, const struct rtp_addr *local, const char *ifname);
    /* RTCP control channel toward the peer's a=rtcp endpoint (may be NULL). */
    int  (*open_rtcp_fd)(void *user, uint16_t port, const char *ifname);
};

struct cm_log_ops {
    /* Persist one call record; called exactly once per ended call. */
    void (*record)(void *user, const struct cm_call_info *info, bool missed);
    /* Persist state transitions for diagnostics (bounded ring in-memory when
     * NULL). */
    void (*event)(void *user, unsigned id, const char *state);
};

struct cm_ops {
    struct cm_audio_ops audio;
    void *audio_user;
    struct cm_log_ops log;
    void *log_user;
    /* Called on each observable call state change (bridge signal). */
    void (*on_state)(void *user, const struct cm_call_info *info);
    void *state_user;
};

struct cm_cfg {
    struct ims_dialog_cfg dialog;
    const char *media_ifname;       /* "rmnet1" — IMS bearer only */
    uint16_t    local_sip_port;
    bool        amr_wb;             /* negotiate WB in addition to NB */
    unsigned    ptime;
    int         speaker_volume;
};

struct cm_call;

/* Sized so the test harness can stack-allocate it without seeing internals. */
struct cm {
    unsigned char opaque[1048576] __attribute__((aligned(8)));
};

void cm_init(struct cm *m, const struct cm_cfg *cfg, const struct cm_ops *ops);
void cm_shutdown(struct cm *m);
/* Re-point the signalling routes after a re-REGISTER. */
void cm_set_dialog_routes(struct cm *m, const char *service_route, const char *pcscf);
/* Feed one inbound datagram from the IMS SIP socket. */
void cm_feed_sip(struct cm *m, const void *msg, size_t len, uint64_t now_ms);
/* Drain dialog-engine output to the SIP socket send callback. */
typedef bool (*cm_send_sip_fn)(const void *msg, size_t len, void *user);
void cm_flush_sip(struct cm *m, cm_send_sip_fn send, void *user);
/* Advance timers and media. */
void cm_tick(struct cm *m, uint64_t now_ms);

/* Application actions. All return false when the action is not valid in the
 * current state (honest refusals). */
bool cm_dial(struct cm *m, const char *number, uint64_t now_ms);
/* Same as cm_dial, but an atomic Dial that also reports the newly created
 * call id (0 when refused). This lets the D-Bus caller bind its dial to the
 * exact call object without a post-hoc GetCalls heuristic that can race a
 * concurrent incoming offer (the phantom/self-call mis-selection defect). */
bool cm_dial_with_id(struct cm *m, const char *number, uint64_t now_ms,
                    unsigned *out_id);
bool cm_answer(struct cm *m, unsigned id);
bool cm_reject(struct cm *m, unsigned id);
bool cm_hangup(struct cm *m, unsigned id);
bool cm_hold(struct cm *m, unsigned id);
bool cm_resume(struct cm *m, unsigned id);
bool cm_set_mute(struct cm *m, unsigned id, bool mute);
bool cm_send_dtmf(struct cm *m, unsigned id, char digit);
bool cm_set_route(struct cm *m, unsigned id, enum rtp_audio_route route);

/* Queries. `out` must hold CM_MAX_CALLS entries. Returns count. */
unsigned cm_list(const struct cm *m, struct cm_call_info *out, unsigned cap);
bool cm_get(const struct cm *m, unsigned id, struct cm_call_info *out);
enum cm_state cm_state_of(const struct cm *m, unsigned id);
const char *cm_state_name(enum cm_state s);
const char *cm_route_name(enum rtp_audio_route r);
bool cm_route_parse(const char *s, enum rtp_audio_route *out);
/* True when the full voice stack is implemented and the network registration
 * is authoritative. Set by the caller (radiod) after REGISTER + capability
 * verification. */
void cm_set_voice_capable(struct cm *m, bool capable);
bool cm_voice_capable(const struct cm *m);
/* Number of ended calls not yet acknowledged (for missed-call policy). */
const struct cm_call_info *cm_last_ended(const struct cm *m);
/* Diagnostics (bounded). */
struct cm_stats {
    unsigned dials, answered, rejected, hangups, failures;
    uint64_t media_tx_packets, media_rx_packets;
};
const struct cm_stats *cm_stats_of(const struct cm *m);

#endif

/* SPDX-License-Identifier: GPL-2.0-only
 *
 * audio_call.h — native full-duplex call audio for radiod.
 *
 * The call manager is audio-agnostic (struct cm_audio_ops). This module is the
 * production backend used by radiod: it talks ALSA directly (no PipeWire
 * session dependency inside the root daemon) and is built so the full-duplex
 * state machine can be unit-tested with an in-memory loopback.
 *
 * Paths (device names are configuration, defaulted to the verified Nuxel S10
 * routes; never guessed as a success):
 *   capture  hw:0,13  -> RDMA0/UAIF0 microphone
 *   playback hw:0,1   -> RDMA1/UAIF1 earpiece amplifier
 *
 * When ALSA is unavailable at build time this compiles to a fail-closed stub:
 * open() reports failure, so the call manager refuses to start a call with
 * no audio path rather than silently producing one-way audio.
 *
 * Buffer contract: pull_mic()/push_speaker() operate on exactly one 20 ms
 * frame (160 samples @ 8 kHz, 320 @ 16 kHz), non-blocking; the backend keeps
 * its own ALSA ring so RTP jitter cannot block the event loop.
 */
#ifndef NUXEL_AUDIO_CALL_H
#define NUXEL_AUDIO_CALL_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "rtp_media.h"

struct audio_call;

enum audio_call_codec { AUDIO_CALL_NB = 0, AUDIO_CALL_WB = 1 };

struct audio_call_cfg {
    const char *capture_dev;      /* default "default" handled by caller */
    const char *playback_dev;
    enum audio_call_codec codec;
    unsigned volume;              /* 0..100 */
    bool     echo_cancel;         /* enable software AEC when available */
};

/* One shared instance process-wide (the device has one voice path). */
struct audio_call *audio_call_open(const struct audio_call_cfg *cfg);
void audio_call_close(struct audio_call *a);
bool audio_call_available(const struct audio_call *a);
/* Call-manager glue (fills struct cm_audio_ops fields). */
bool audio_call_cm_open(void *user);
void audio_call_cm_close(void *user);
bool audio_call_cm_set_route(void *user, enum rtp_audio_route route);
/* Sink actually selected for the running call (earpiece unless a verified
 * loudspeaker route was applied). */
enum rtp_audio_route audio_call_current_route(const struct audio_call *a);
/* True only after production mixer route readback; not acoustic proof. */
bool audio_call_route_verified(const struct audio_call *a);
void audio_call_cm_set_mute(void *user, bool mute);
void audio_call_cm_set_codec(void *user, int wb);
unsigned audio_call_volume(const struct audio_call *a);
void audio_call_cm_set_volume(void *user, int percent);
void audio_call_cm_set_ring(void *user, bool on);
bool audio_call_cm_pull_mic(void *user, int16_t *pcm, size_t samples);
void audio_call_cm_push_speaker(void *user, const int16_t *pcm, size_t samples);
int  audio_call_cm_open_media_fd(void *user, const struct rtp_addr *local, const char *ifname);
int  audio_call_cm_open_rtcp_fd(void *user, uint16_t port, const char *ifname);
/* Aggregate audio counters for diagnostics (never audio content). */
void audio_call_cm_stats(void *user, uint64_t *capture_frames, uint64_t *playback_frames,
                         uint64_t *playback_xruns, uint64_t *capture_xruns,
                         uint64_t *dropped_playback, uint64_t *playback_written_frames);

/* Diagnostics: nothing here records audio content. */
struct audio_call_stats {
    uint64_t capture_frames, playback_frames, capture_xruns, playback_xruns,
             dropped_playback, silence_frames, route_applies, route_failures,
             playback_written_frames;
    /* Audio-smoothness diagnostics (no audio path change). */
    uint64_t pcm_discontinuities;   /* hidden gaps in the handed-off PCM */
    uint64_t pcm_first_frame_drops; /* frame's start != last handed-off sample */
    /* Uplink (encoder-input) diagnostics: proves real speech reached the AMR
     * encoder, independently of the recording tap. */
    uint64_t tx_frames;             /* pull_mic calls that produced a frame */
    uint64_t tx_rms_sum;            /* sum of per-frame RMS (encoder input) */
    unsigned tx_peak;               /* max |sample| over the call */
    uint64_t tx_silent_frames;      /* frames whose encoder input was all zero */
    uint64_t capture_stalls;        /* bounded waits that expired (no frame) */
    uint64_t capture_overruns;      /* staging full (pull path stalled) */
    uint64_t capture_stall_logged;  /* last stall log (monotonic ms) */
    unsigned queued_playback_frames;
    unsigned err;
};
const struct audio_call_stats *audio_call_stats(const struct audio_call *a);
/* cm_audio_ops.metrics: hidden PCM discontinuities (smoothness diagnostic). */
uint64_t audio_call_cm_metrics(void *user);
/* Test-only: install an in-memory duplex loopback instead of ALSA. */
void audio_call_install_loopback(void);
/* Test-only: synthesize a 1 kHz mic tone (local audio fixture). */
void audio_call_install_test_tone(void);
/* Raw PCM taps (used by isolated local fixtures; no recording). */
bool audio_call_cm_inject_mic(void *user, int16_t *pcm, size_t samples);
bool audio_call_cm_tap_speaker(void *user, int16_t *pcm, size_t samples);
void audio_call_cm_route_query(void *user, const char **route);
/* Call recording (both directions -> stereo s16 48 kHz WAV on /run/nuxel). */
void audio_call_cm_start_record(void *user);
void audio_call_cm_stop_record(void *user);
/* One-line JSON uplink diagnostic for radiod logging (no audio content). */
void audio_call_cm_tx_diag(void *user);
/* Returns the path of the last completed recording ("" if none). */
const char *audio_call_cm_record_path(void *user);
bool audio_call_cm_recording(void *user);
#endif

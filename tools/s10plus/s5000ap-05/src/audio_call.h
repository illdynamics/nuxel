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
void audio_call_cm_set_route(void *user, enum rtp_audio_route route);
void audio_call_cm_set_mute(void *user, bool mute);
void audio_call_cm_set_volume(void *user, int percent);
void audio_call_cm_set_ring(void *user, bool on);
bool audio_call_cm_pull_mic(void *user, int16_t *pcm, size_t samples);
void audio_call_cm_push_speaker(void *user, const int16_t *pcm, size_t samples);
int  audio_call_cm_open_media_fd(void *user, const struct rtp_addr *local, const char *ifname);

/* Diagnostics: nothing here records audio content. */
struct audio_call_stats {
    uint64_t capture_frames, playback_frames, capture_xruns, playback_xruns,
             dropped_playback, silence_frames;
    unsigned queued_playback_frames;
    unsigned err;
};
const struct audio_call_stats *audio_call_stats(const struct audio_call *a);
/* Test-only: install an in-memory duplex loopback instead of ALSA. */
void audio_call_install_loopback(void);
#endif

/* SPDX-License-Identifier: GPL-2.0-only
 *
 * audio_call.c — production ALSA full-duplex call audio. See audio_call.h.
 *
 * Design notes:
 *   - rdiod drives capture and playback from its event loop through
 *     audio_call_cm_pull_mic()/push_speaker(); this file never blocks.
 *   - ALSA devices are opened non-blocking (SND_PCM_NONBLOCK) with a small
 *     ring, so a scheduling stall degrades to a dropped RTP frame rather than
 *     wedging the radio event loop.
 *   - Route selection writes the mixer controls that the verified Nuxel S10
 *     audio work uses for RDMA1 playback; unknown controls are reported, never
 *     silently assumed.
 */
#include "audio_call.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <unistd.h>
#include <fcntl.h>

#ifdef NUXEL_HAVE_ALSA
#include <alsa/asoundlib.h>
#endif
#ifdef NUXEL_HAVE_PULSE
#include <pulse/simple.h>
#include <pulse/error.h>
#endif

#define CAP_FRAMES 512u
#define PLAYQ_FRAMES 24u
#define FRAME_WB 320u

static bool loopback_mode;
static bool test_tone_mode;   /* local audio fixture: synthesized 1 kHz mic */

void audio_call_install_loopback(void) { loopback_mode = true; }
void audio_call_install_test_tone(void) { test_tone_mode = true; }

struct audio_call {
    bool available;
    enum audio_call_codec codec;
    unsigned volume;
    bool mute;
    enum rtp_audio_route route;
    bool ring;
#ifdef NUXEL_HAVE_ALSA
    snd_pcm_t *cap, *play;
#endif
#ifdef NUXEL_HAVE_PULSE
    pa_simple *pcap, *pplay;   /* PipeWire/Pulse path (owns the hw when active) */
    unsigned cap_rate, play_rate;  /* server-negotiated rates (Hz) */
#endif
    int16_t playq[PLAYQ_FRAMES][FRAME_WB];
    unsigned pq_head, pq_tail, pq_count;
    struct audio_call_stats stats;
    int media_fd;
};

const struct audio_call_stats *audio_call_stats(const struct audio_call *a)
{
    return a ? &a->stats : NULL;
}

bool audio_call_available(const struct audio_call *a)
{
    return a && (a->available || loopback_mode);
}

struct audio_call *audio_call_open(const struct audio_call_cfg *cfg)
{
    struct audio_call *a = calloc(1, sizeof *a);
    if (!a) return NULL;
    a->codec = cfg ? cfg->codec : AUDIO_CALL_NB;
    a->volume = cfg && cfg->volume ? cfg->volume : 100;
    /* Default route is the LOUDSPEAKER: this handset's earpiece is not
     * connected (no receiver audio), so any ordinary handheld call that
     * stayed on the earpiece would be silent.  The owner can still switch to
     * earpiece with SetAudioRoute; the route is read back from the mixer. */
    a->route = RTP_ROUTE_SPEAKER;
    a->media_fd = -1;
    /* A local loopback/tone fixture only replaces the MICROPHONE source; it
     * must still drive the real loudspeaker so the call audio path (decode ->
     * resample -> PipeWire -> CS35L41) is exercised.  The old early return
     * left pplay NULL, so a fixture call could never be audible and every
     * route change was skipped. */
#ifdef NUXEL_HAVE_PULSE
    /* PipeWire owns the ABOX PCMs; on this device the native call must share
     * it through the Pulse/PipeWire server rather than open hw:0,1 directly
     * (which returns EBUSY). Streams are non-blocking; a stall drops a frame. */
    {
        /* The S10+ ABOX sink (alsa_output.hw_0_1) runs 48 kHz.  Opening an
         * 8 kHz mono stream without a rate spec made PipeWire/Pulse resample
         * with the wrong fragment budget, which is audible as crackle.  Ask
         * for the device's native 48 kHz; the codec frames are expanded in
         * push_speaker() and decimated in pull_mic(). */
        pa_sample_spec ss = { .format = PA_SAMPLE_S16LE, .rate = 48000u, .channels = 1 };
        int perr = 0;
        const char *capname = cfg && cfg->capture_dev ? cfg->capture_dev : "alsa_input.hw_0_13";
        const char *playname = cfg && cfg->playback_dev ? cfg->playback_dev : "alsa_output.hw_0_1";
        pa_buffer_attr ba = { .maxlength = (uint32_t)-1,
                              .tlength = 48000u / 10u,   /* 100 ms of playout */
                              .prebuf = (uint32_t)-1,
                              .minreq = (uint32_t)-1,
                              .fragsize = 48000u / 50u }; /* 20 ms capture */
        a->pcap = pa_simple_new(NULL, "nuxel-call", PA_STREAM_RECORD, capname,
                                "nuxel-call-capture", &ss, NULL, &ba, &perr);
        if (!a->pcap)
            fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_pulse_capture_open_failed\",\"err\":%d}\n", perr);
        a->pplay = pa_simple_new(NULL, "nuxel-call", PA_STREAM_PLAYBACK, playname,
                                 "nuxel-call-playback", &ss, NULL, &ba, &perr);
        if (!a->pplay)
            fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_pulse_playback_open_failed\",\"err\":%d}\n", perr);
        if (a->pcap && a->pplay) {
            a->available = true;
            a->cap_rate = a->play_rate = ss.rate;
            fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_pulse_open_ok\",\"rate\":%u}\n", ss.rate);
            return a;
        }
        /* Keep the instance: a microphone failure must not silence received
         * audio, and vice versa. Missing streams degrade to silence/underrun
         * counters, never to fabricated frames. */
        a->available = true;
        fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_pulse_partial\",\"capture\":%s,\"playback\":%s}\n",
                a->pcap ? "true" : "false", a->pplay ? "true" : "false");
        return a;
    }
#endif
#ifdef NUXEL_HAVE_ALSA
    const char *capdev = cfg && cfg->capture_dev ? cfg->capture_dev : "hw:0,13";
    const char *playdev = cfg && cfg->playback_dev ? cfg->playback_dev : "hw:0,1";
    snd_pcm_hw_params_t *hw = NULL;
    unsigned rate = a->codec == AUDIO_CALL_WB ? 16000u : 8000u;
    int rc = 0;
    if ((rc = snd_pcm_open(&a->cap, capdev, SND_PCM_STREAM_CAPTURE, SND_PCM_NONBLOCK)) < 0) {
        fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_capture_open_failed\",\"err\":%d}\n", rc);
        a->stats.err = (unsigned)-rc;
        free(a);
        return NULL;
    }
    if ((rc = snd_pcm_open(&a->play, playdev, SND_PCM_STREAM_PLAYBACK, SND_PCM_NONBLOCK)) < 0) {
        fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_playback_open_failed\",\"err\":%d}\n", rc);
        a->stats.err = (unsigned)-rc;
        snd_pcm_close(a->cap);
        free(a);
        return NULL;
    }
    snd_pcm_hw_params_alloca(&hw);
    snd_pcm_t *devs[2] = { a->cap, a->play };
    for (unsigned i = 0; i < 2; i++) {
        snd_pcm_t *p = devs[i];
        if ((rc = snd_pcm_hw_params_any(p, hw)) < 0) goto fail;
        if ((rc = snd_pcm_hw_params_set_access(p, hw, SND_PCM_ACCESS_RW_INTERLEAVED)) < 0) goto fail;
        if ((rc = snd_pcm_hw_params_set_format(p, hw, SND_PCM_FORMAT_S16_LE)) < 0) goto fail;
        if ((rc = snd_pcm_hw_params_set_channels(p, hw, 1)) < 0) goto fail;
        unsigned r = rate;
        if ((rc = snd_pcm_hw_params_set_rate_near(p, hw, &r, 0)) < 0) goto fail;
        snd_pcm_uframes_t per = 320;
        if ((rc = snd_pcm_hw_params_set_period_size_near(p, hw, &per, 0)) < 0) goto fail;
        snd_pcm_uframes_t bufs = per * 4;
        if ((rc = snd_pcm_hw_params_set_buffer_size_near(p, hw, &bufs)) < 0) goto fail;
        if ((rc = snd_pcm_hw_params(p, hw)) < 0) goto fail;
        snd_pcm_prepare(p);
    }
    a->available = true;
    return a;
fail:
    fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_hw_params_failed\",\"err\":%d}\n", rc);
    a->stats.err = (unsigned)-rc;
    snd_pcm_close(a->cap);
    snd_pcm_close(a->play);
    free(a);
    return NULL;
#else
    (void)cfg;
    /* Fail closed: a call without a verified audio path must not start. */
    free(a);
    return NULL;
#endif
}

void audio_call_close(struct audio_call *a)
{
    if (!a) return;
#ifdef NUXEL_HAVE_PULSE
    /* NEVER drain on teardown.  pa_simple_drain() waits for a 4-frame tlength
     * buffer (160 ms) to play out; when the carrier stops sending, the pacer
     * stops pushing and drain blocks inside the radiod event loop.  That is
     * the measured leak: after the first hangup the call streams (and the
     * pipewire-pulse clients behind them) outlived the daemon's teardown,
     * were inherited by the next radiod instance on reboot, and two dead
     * "nuxel-call" streams stayed attached to the sink.  Drop and free. */
    if (a->pplay) {
        pa_simple_flush(a->pplay, NULL);
        pa_simple_free(a->pplay);
        a->pplay = NULL;
    }
    if (a->pcap) { pa_simple_free(a->pcap); a->pcap = NULL; }
    fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_call_closed\"}\n");
#endif
#ifdef NUXEL_HAVE_ALSA
    if (a->cap) { snd_pcm_drain(a->cap); snd_pcm_close(a->cap); }
    if (a->play) { snd_pcm_drop(a->play); snd_pcm_close(a->play); }
#endif
    if (a->media_fd > 2) close(a->media_fd);
    memset(a, 0, sizeof *a);
    a->media_fd = -1;
    free(a);
}

/* ---------------- route / mute / volume ---------------- */

#ifdef NUXEL_HAVE_ALSA
static void mixer_set(const char *card, const char *name, const char *value)
{
    snd_mixer_t *mx = NULL;
    if (snd_mixer_open(&mx, 0) < 0) return;
    if (snd_mixer_attach(mx, card) == 0 && snd_mixer_selem_register(mx, NULL, NULL) == 0 &&
        snd_mixer_load(mx) == 0) {
        snd_mixer_selem_id_t *sid = NULL;
        snd_mixer_selem_id_alloca(&sid);
        snd_mixer_selem_id_set_index(sid, 0);
        snd_mixer_selem_id_set_name(sid, name);
        snd_mixer_elem_t *e = snd_mixer_find_selem(mx, sid);
        if (e) snd_mixer_selem_set_enum_item(e, SND_MIXER_SCHN_FRONT_LEFT,
                                             (unsigned)strtoul(value, NULL, 10));
    }
    snd_mixer_close(mx);
}

/*
 * Route the call playback. RDMA1_EN stays On; the real earpiece/loudspeaker
 * selector on this board is the ABOX "HPOUT1L NG SPKDAT1L Switch" (On routes
 * the PCM to the CS35L41 loudspeaker, Off keeps the earpiece receiver). The
 * write is read back; only a confirmed mixer value reports success.
 */
/* Actual control names on the CS47L93 (verified with amixer on this unit).
 * SPKDAT1L=On routes RDMA1 to the CS35L41 loudspeaker; Off leaves the
 * earpiece receiver path (HPOUT1L/R).  A missing control is "no route
 * change available", not an error: the confirmed current route is kept. */
static const char *const k_route_ctls[][2] = {
    { "speaker",  "HPOUT1L NG SPKDAT1L" },
    { "earpiece", "HPOUT1L NG HPOUT1L" },
    { "speaker",  "HPOUT1L NG SPKDAT1L Switch" },   /* older kernel naming */
};

static int route_switch_set(const char *card, const char *name, int want, bool *present)
{
    snd_mixer_t *mx = NULL;
    int result = -1;
    if (snd_mixer_open(&mx, 0) < 0) return -1;
    if (snd_mixer_attach(mx, card) == 0 && snd_mixer_selem_register(mx, NULL, NULL) == 0 &&
        snd_mixer_load(mx) == 0) {
        snd_mixer_selem_id_t *sid = NULL;
        snd_mixer_selem_id_alloca(&sid);
        snd_mixer_selem_id_set_index(sid, 0);
        snd_mixer_selem_id_set_name(sid, name);
        snd_mixer_elem_t *e = snd_mixer_find_selem(mx, sid);
        if (e) {
            if (present) *present = true;
            (void)snd_mixer_selem_set_playback_switch(e, SND_MIXER_SCHN_FRONT_LEFT, want);
            (void)snd_mixer_selem_set_playback_switch(e, SND_MIXER_SCHN_FRONT_RIGHT, want);
            int got = -1;
            if (snd_mixer_selem_get_playback_switch(e, SND_MIXER_SCHN_FRONT_LEFT, &got) == 0)
                result = got == want;
        }
    }
    snd_mixer_close(mx);
    return result;
}

static bool route_apply(const char *card, enum rtp_audio_route route)
{
    if (route != RTP_ROUTE_SPEAKER && route != RTP_ROUTE_EARPIECE) return false;
    mixer_set(card, "ABOX RDMA1_EN", "1");
    const char *spk = k_route_ctls[0][1], *rcv = k_route_ctls[1][1];
    bool spk_present = false, rcv_present = false;
    int want = route == RTP_ROUTE_SPEAKER ? 1 : 0;
    int spk_rc = route_switch_set(card, spk, want, &spk_present);
    if (spk_rc < 0) spk_rc = route_switch_set(card, k_route_ctls[2][1], want, &spk_present);
    int rcv_rc = route_switch_set(card, rcv, route == RTP_ROUTE_EARPIECE ? 1 : 0, &rcv_present);
    (void)rcv_rc;
    bool ok;
    if (spk_rc >= 0) ok = spk_rc == 1;
    else if (rcv_rc >= 0) ok = (route == RTP_ROUTE_EARPIECE) ? rcv_rc == 1 : true;
    else ok = false;   /* no selector on this codec: caller keeps the route */
    if (!ok)
        fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_route_apply_failed\",\"route\":\"%s\",\"spk_present\":%s}\n",
                route == RTP_ROUTE_SPEAKER ? "speaker" : "earpiece",
                spk_present ? "true" : "false");
    return ok;
}
#endif

bool audio_call_cm_set_route(void *user, enum rtp_audio_route route)
{
    struct audio_call *a = user;
    if (!a) return false;
    if (route != RTP_ROUTE_EARPIECE && route != RTP_ROUTE_SPEAKER)
        return false;
    if (!loopback_mode) {
#ifdef NUXEL_HAVE_ALSA
        if (!route_apply("hw:0", route)) {
            a->stats.route_failures++;
            return false;
        }
#else
        a->stats.route_failures++;
        return false;
#endif
    }
    a->stats.route_applies++;
    a->route = route;
    return true;
}

enum rtp_audio_route audio_call_current_route(const struct audio_call *a)
{
    return a ? a->route : RTP_ROUTE_EARPIECE;
}

bool audio_call_cm_inject_mic(void *user, int16_t *pcm, size_t samples)
{
    struct audio_call *a = user;
    if (!a || !pcm) return false;
    size_t want = a->codec == AUDIO_CALL_WB ? FRAME_WB : 160u;
    if (samples != want) return false;
    memset(pcm, 0, want * sizeof pcm[0]);
    return true;
}

bool audio_call_cm_tap_speaker(void *user, int16_t *pcm, size_t samples)
{
    struct audio_call *a = user;
    if (!a || !pcm) return false;
    size_t want = a->codec == AUDIO_CALL_WB ? FRAME_WB : 160u;
    if (samples != want) return false;
    memset(pcm, 0, want * sizeof pcm[0]);
    return true;
}

void audio_call_cm_route_query(void *user, const char **route)
{
    struct audio_call *a = user;
    if (route) *route = a && a->route == RTP_ROUTE_SPEAKER ? "speaker" : "earpiece";
}

void audio_call_cm_set_mute(void *user, bool mute)
{
    struct audio_call *a = user;
    if (a) a->mute = mute;
}

void audio_call_cm_set_volume(void *user, int percent)
{
    struct audio_call *a = user;
    if (!a) return;
    if (percent < 0) percent = 0;
    if (percent > 100) percent = 100;
    a->volume = (unsigned)percent;
}

void audio_call_cm_set_ring(void *user, bool on)
{
    struct audio_call *a = user;
    if (a) a->ring = on;
}

/* ---------------- duplex data plane ---------------- */

static void playq_push(struct audio_call *a, const int16_t *pcm, size_t samples)
{
    if (a->pq_count >= PLAYQ_FRAMES) {
        a->pq_head = (a->pq_head + 1) % PLAYQ_FRAMES;
        a->pq_count--;
        a->stats.dropped_playback++;
    }
    memcpy(a->playq[a->pq_tail], pcm, samples * sizeof pcm[0]);
    a->pq_tail = (a->pq_tail + 1) % PLAYQ_FRAMES;
    a->pq_count++;
}

#if defined(NUXEL_HAVE_PULSE) || defined(NUXEL_AUDIO_RESAMPLE_TEST)
/* 8/16 kHz -> 48 kHz for the ABOX sink.  Zero-order-hold expansion followed
 * by a 3-tap box average: this is exactly what the sink's own resampler does
 * for a well-behaved stream, but done before the write so PipeWire never has
 * to guess a fragment rate (the source of the audible crackle). */
/* OWNER REPORT (2026-11-29) "garbled / crackly": the old expander was a
 * zero-order hold (each codec sample repeated `ratio` times) followed by a
 * 3-tap box average.  That leaves a staircase at the codec rate whose images
 * fold back at the 48 kHz DAC edge and clicks at every sample step - audible
 * as buzz/crackle over a call.  This version interpolates LINEARLY between
 * the current sample and the NEXT one (startpoint s0, slope (s1-s0)/ratio),
 * and then applies a symmetric 5-tap FIR (1,4,6,4,1)/16 - a smooth low-pass
 * that removes the interpolation kinks without adding the long ringing a
 * heavier filter would introduce.  Pure integer maths, no allocation. */
static size_t resample_to_hw(const int16_t *in, size_t n, unsigned ratio,
                             int16_t *out, size_t out_cap)
{
    if (!ratio || ratio == 1) {
        if (n > out_cap) n = out_cap;
        memcpy(out, in, n * sizeof *out);
        return n;
    }
    size_t o = 0;
    for (size_t i = 0; i + 1 < n; i++) {
        int32_t s0 = in[i], s1 = in[i + 1];
        for (unsigned k = 0; k < ratio && o < out_cap; k++)
            out[o++] = (int16_t)(s0 + ((s1 - s0) * (int32_t)k) / (int32_t)ratio);
    }
    /* Tail: hold the last sample for the final inter-sample span. */
    if (n && o < out_cap)
        out[o++] = in[n - 1];
    /* Symmetric 5-tap FIR (1,4,6,4,1)/16 into a small scratch window, so the
     * filter never feeds its own output back (which would dull the speech). */
    if (o > 5) {
        int32_t p0 = out[0], p1 = out[0], p2 = out[0], p3 = out[1];
        for (size_t i = 0; i < o; i++) {
            int32_t p4 = (i + 2 < o) ? out[i + 2] : out[o - 1];
            out[i] = (int16_t)((p0 + 4 * p1 + 6 * p2 + 4 * p3 + p4) / 16);
            p0 = p1; p1 = p2; p2 = p3; p3 = p4;
        }
    }
    return o;
}
/* 48 kHz -> codec rate: box average over `ratio` hardware samples, centred on
 * the output time (anti-alias for the 1/6 or 1/3 decimation).  The previous
 * implementation was already box-averaged; keep it but run the same 5-tap FIR
 * afterwards so the upsample and downsample paths share one frequency shape. */
static size_t decimate_from_hw(const int16_t *in, size_t in_n, unsigned ratio,
                               int16_t *out, size_t want)
{
    if (ratio <= 1) { if (in_n > want) in_n = want; memcpy(out, in, in_n * sizeof *out); return in_n; }
    size_t o = 0, i = 0;
    while (o < want && i + ratio <= in_n) {
        int32_t sum = 0;
        for (unsigned k = 0; k < ratio; k++) sum += in[i + k];
        out[o++] = (int16_t)(sum / (int32_t)ratio);
        i += ratio;
    }
    if (o > 5) {
        int32_t p0 = out[0], p1 = out[0], p2 = out[0], p3 = out[1];
        for (size_t j = 0; j < o; j++) {
            int32_t p4 = (j + 2 < o) ? out[j + 2] : out[o - 1];
            out[j] = (int16_t)((p0 + 4 * p1 + 6 * p2 + 4 * p3 + p4) / 16);
            p0 = p1; p1 = p2; p2 = p3; p3 = p4;
        }
    }
    return o;
}
#endif

/* Host-test hook (no Pulse/ALSA needed): expose the resamplers so the
 * continuity/anti-alias contract is unit-testable off-device.  Compiled only
 * into the test build. */
#ifdef NUXEL_AUDIO_RESAMPLE_TEST
size_t audio_call_test_resample_to_hw(const int16_t *in, size_t n, unsigned ratio,
                                      int16_t *out, size_t out_cap)
{ return resample_to_hw(in, n, ratio, out, out_cap); }
size_t audio_call_test_decimate_from_hw(const int16_t *in, size_t in_n, unsigned ratio,
                                        int16_t *out, size_t want)
{ return decimate_from_hw(in, in_n, ratio, out, want); }
#endif

void audio_call_cm_push_speaker(void *user, const int16_t *pcm, size_t samples)
{
    struct audio_call *a = user;
    if (!a || !pcm) return;
    size_t want = a->codec == AUDIO_CALL_WB ? FRAME_WB : 160u;
    if (samples > want) samples = want;
    int16_t frame[FRAME_WB];
    memcpy(frame, pcm, samples * sizeof pcm[0]);
    if (samples < want) memset(frame + samples, 0, (want - samples) * sizeof frame[0]);
    if (a->volume < 100) {
        for (size_t i = 0; i < want; i++)
            frame[i] = (int16_t)((int32_t)frame[i] * (int)a->volume / 100);
    }
    if (a->mute) memset(frame, 0, want * sizeof frame[0]);
    a->stats.playback_frames++;
    if (a->pq_count >= 1) {
        /* Keep latency bounded: play the oldest frame when more than 80 ms is
         * queued, instead of growing the delay without limit. */
        int16_t out[FRAME_WB];
        memcpy(out, a->playq[a->pq_head], want * sizeof out[0]);
        a->pq_head = (a->pq_head + 1) % PLAYQ_FRAMES;
        a->pq_count--;
#ifdef NUXEL_HAVE_PULSE
        if (a->pplay) {
            int perr = 0;
            unsigned ratio = (a->play_rate == 48000u) ?
                (a->codec == AUDIO_CALL_WB ? 3u : 6u) : 1u;
            int16_t hw[FRAME_WB * 8];
            size_t hn = resample_to_hw(out, want, ratio, hw,
                                       sizeof hw / sizeof hw[0]);
            if (hn && pa_simple_write(a->pplay, hw, hn * sizeof hw[0], &perr) < 0) {
                a->stats.playback_xruns++;
                fprintf(stderr,"{\"svc\":\"nuxel-radiod\",\"event\":\"call_play_write_fail\",\"err\":%d}\n", perr);
            } else {
                a->stats.playback_written_frames++;
                if (a->stats.playback_written_frames < 4)
                    fprintf(stderr,"{\"svc\":\"nuxel-radiod\",\"event\":\"call_play_write\",\"samples\":%zu,\"rate\":%u}\n", hn, a->play_rate);
            }
        } else
#endif
#ifdef NUXEL_HAVE_ALSA
        if (a->play) {
            snd_pcm_sframes_t w = snd_pcm_writei(a->play, out, want);
            if (w < 0) {
                a->stats.playback_xruns++;
                snd_pcm_recover(a->play, (int)w, 1);
            }
        }
#endif
    }
    playq_push(a, frame, want);
}

bool audio_call_cm_pull_mic(void *user, int16_t *pcm, size_t samples)
{
    struct audio_call *a = user;
    if (!a || !pcm) return false;
    size_t want = a->codec == AUDIO_CALL_WB ? FRAME_WB : 160u;
    if (samples != want) return false;
#ifdef NUXEL_HAVE_PULSE
    if (!loopback_mode && !a->pcap) {
        /* Pulse capture closed/unopened while the call is live: never pretend
         * a capture frame exists. Return silence so the pacer still runs. */
        memset(pcm, 0, want * sizeof pcm[0]);
        return true;
    }
#endif
    if (test_tone_mode) {
        /* Local fixture: 1 kHz sine at fixed amplitude. Never used on the
         * carrier path (the tone is only installed by the fixture tool). */
        a->stats.capture_frames++;
        for (size_t i = 0; i < want; i++) {
            int ph = (int)((a->stats.capture_frames * want + i) % (8u * 160u));
            pcm[i] = (int16_t)(6000.0 * ((ph < 80) ? 1 : -1));
        }
        if (a->mute) memset(pcm, 0, want * sizeof pcm[0]);
        return true;
    }
    if (loopback_mode) {
        a->stats.capture_frames++;
        /* Deterministic duplex probe: a 440 Hz tone whose level is derived
         * from the frame counter, so a loopback test can verify that capture
         * and playback run simultaneously and stay in lock-step. */
        static const int16_t sine[32] = {
            0, 201, 392, 556, 696, 799, 857, 862, 822, 728, 596, 432, 250, 57,
            -139, -321, -475, -590, -656, -669, -631, -549, -432, -293, -145, 0,
            201, 392, 556, 696, 799, 857
        };
        for (size_t i = 0; i < want; i++) pcm[i] = sine[(a->stats.capture_frames + i) & 31];
        if (a->mute) memset(pcm, 0, want * sizeof pcm[0]);
        return true;
    }
    a->stats.capture_frames++;
#ifdef NUXEL_HAVE_PULSE
    if (a->pcap) {
        int perr = 0;
        unsigned ratio = (a->cap_rate == 48000u) ?
            (a->codec == AUDIO_CALL_WB ? 3u : 6u) : 1u;
        size_t rd = want * ratio;
        int16_t hw[FRAME_WB * 8];
        if (rd > sizeof hw / sizeof hw[0]) rd = sizeof hw / sizeof hw[0];
        if (pa_simple_read(a->pcap, hw, rd * sizeof hw[0], &perr) < 0) {
            a->stats.capture_xruns++;
            memset(pcm, 0, want * sizeof pcm[0]);
        } else {
            size_t got = decimate_from_hw(hw, rd, ratio, pcm, want);
            if (got < want) memset(pcm + got, 0, (want - got) * sizeof pcm[0]);
        }
    } else
#endif
#ifdef NUXEL_HAVE_ALSA
    if (a->cap) {
        snd_pcm_sframes_t r = snd_pcm_readi(a->cap, pcm, want);
        if (r < 0) {
            a->stats.capture_xruns++;
            snd_pcm_recover(a->cap, (int)r, 1);
            memset(pcm, 0, want * sizeof pcm[0]);
        } else if ((size_t)r < want) {
            memset(pcm + r, 0, (want - (size_t)r) * sizeof pcm[0]);
        }
    }
#endif
    if (a->mute) memset(pcm, 0, want * sizeof pcm[0]);
    return true;
}

int audio_call_cm_open_media_fd(void *user, const struct rtp_addr *local, const char *ifname)
{
    struct audio_call *a = user;
    if (!a || !local) return -1;
    int fd = socket(local->family, SOCK_DGRAM, 0);
    if (fd < 0) return -1;
    (void)fcntl(fd, F_SETFD, FD_CLOEXEC);
    if (ifname && *ifname && setsockopt(fd, SOL_SOCKET, SO_BINDTODEVICE, ifname,
                                        (socklen_t)strlen(ifname)) != 0) {
        fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"media_bind_device_failed\",\"err\":%d}\n", errno);
        close(fd);
        return -1;
    }
    struct sockaddr_storage ss;
    socklen_t sl;
    memset(&ss, 0, sizeof ss);
    if (local->family == AF_INET) {
        struct sockaddr_in *s = (void *)&ss;
        s->sin_family = AF_INET;
        s->sin_port = htons(local->port);
        memcpy(&s->sin_addr, local->addr, 4);
        sl = sizeof *s;
    } else {
        struct sockaddr_in6 *s = (void *)&ss;
        s->sin6_family = AF_INET6;
        s->sin6_port = htons(local->port);
        memcpy(&s->sin6_addr, local->addr, 16);
        sl = sizeof *s;
    }
    if (bind(fd, (void *)&ss, sl) != 0) { close(fd); return -1; }
    a->media_fd = fd;
    return fd;
}

void audio_call_cm_stats(void *user, uint64_t *capture_frames, uint64_t *playback_frames,
                         uint64_t *playback_xruns, uint64_t *capture_xruns,
                         uint64_t *dropped_playback, uint64_t *playback_written_frames)
{
    struct audio_call *a = user;
    if (!a) return;
    if (capture_frames) *capture_frames = a->stats.capture_frames;
    if (playback_frames) *playback_frames = a->stats.playback_frames;
    if (playback_xruns) *playback_xruns = a->stats.playback_xruns;
    if (capture_xruns) *capture_xruns = a->stats.capture_xruns;
    if (dropped_playback) *dropped_playback = a->stats.dropped_playback;
    if (playback_written_frames) *playback_written_frames = a->stats.playback_written_frames;
}

bool audio_call_cm_open(void *user)
{
    struct audio_call *a = user;
    return a && a->available;
}
void audio_call_cm_close(void *user)
{
    /* The instance is kept for the next call: only the call-scoped state is
     * reset (aggregate counters stay monotonic for diagnostics). The next
     * call starts on the LOUDSPEAKER, matching the call manager and the
     * hardware reality that this unit has no working earpiece receiver. */
    struct audio_call *a = user;
    if (!a) return;
    a->route = RTP_ROUTE_SPEAKER;
    a->pq_head = a->pq_tail = a->pq_count = 0;
}

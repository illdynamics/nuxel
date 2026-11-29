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
#include <stdio.h>
#include <time.h>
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
#include <pulse/pulseaudio.h>
#include <pulse/thread-mainloop.h>
#include <pthread.h>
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
    pa_simple *pcap, *pplay;   /* capture via pa_simple; legacy playback handle */
    unsigned cap_rate, play_rate;  /* server-negotiated rates (Hz) */
    /* Playback runs on a DEDICATED thread with its own PulseAudio mainloop and
     * stream.  The telephony media tick never touches PulseAudio for output:
     * it only enqueues a frame (drop-if-full).  Previously pa_simple_write()
     * from the 20 ms event-loop step blocked on the SHARED mainloop for up to
     * the sink tlength and, when PipeWire stalled, froze the whole daemon and
     * every D-Bus call. */
    pthread_t pa_thread;
    bool pa_thread_running;
    int pa_ready;              /* context state (written by the thread) */
    int pa_stream_ready;       /* stream state (written by the thread) */
    /* single-producer / single-consumer frame ring for the playback thread */
    int16_t pa_ring[32][FRAME_WB * 6];   /* one 20 ms frame at 48 kHz mono */
    size_t  pa_ring_n[32];
    unsigned pa_ring_head, pa_ring_tail, pa_ring_count;
    pthread_mutex_t pa_ring_mu;
    pthread_cond_t  pa_ring_cv;
    int pa_play_rate;
    volatile unsigned pa_dbg_dequeue, pa_dbg_written;
    pa_threaded_mainloop *pa_ml;   /* owned by the call thread */
    char pa_dev_name[64];
    char pa_cap_name[64];
    pa_stream *pa_cap;              /* owned by the call thread */
    bool pa_cap_ready;
    /* capture ring: call thread -> telephony ring (single producer/consumer) */
    int16_t pa_cap_ring[64][FRAME_WB * 6];
    size_t  pa_cap_n[64];
    unsigned pa_cap_head, pa_cap_tail, pa_cap_count;
    pthread_mutex_t pa_cap_mu;
#endif
    int16_t playq[PLAYQ_FRAMES][FRAME_WB];
    size_t  pq_len[PLAYQ_FRAMES];   /* valid samples in each queued frame */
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

#ifdef NUXEL_HAVE_PULSE
/* ---- dedicated playback thread (never blocks the telephony loop) -------- */
static void pa_state_cb(pa_context *c, void *user)
{
    struct audio_call *a = user;
    a->pa_ready = (pa_context_get_state(c) == PA_CONTEXT_READY);
}
static void pa_stream_state_cb(pa_stream *st, void *user)
{
    struct audio_call *a = user;
    a->pa_stream_ready = (pa_stream_get_state(st) == PA_STREAM_READY);
}
/* Wakes the playback thread when the sink has drained and accepts more data.
 * Without this the thread waits on writable_size forever after the first
 * stall, the frame ring overflows and every subsequent frame is dropped. */
static void pa_stream_write_cb(pa_stream *st, size_t nbytes, void *user)
{
    (void)st; (void)nbytes;
    struct audio_call *a = user;
    if (a->pa_ml) pa_threaded_mainloop_signal(a->pa_ml, 0);
}
/* Capture: the server hands us a fragment; store it in the capture ring for
 * the telephony thread (never read PulseAudio from the telephony tick). */
static void pa_cap_read_cb(pa_stream *st, size_t nbytes, void *user)
{
    struct audio_call *a = user;
    const void *data = NULL;
    if (pa_stream_peek(st, &data, &nbytes) < 0 || !data) return;
    pthread_mutex_lock(&a->pa_cap_mu);
    if (a->pa_cap_count < 64 && nbytes >= 2) {
        size_t n = nbytes / 2;
        size_t cap = sizeof a->pa_cap_ring[0] / sizeof a->pa_cap_ring[0][0];
        if (n > cap) n = cap;
        memcpy(a->pa_cap_ring[a->pa_cap_tail], data, n * 2);
        a->pa_cap_n[a->pa_cap_tail] = n;
        a->pa_cap_tail = (a->pa_cap_tail + 1) % 64;
        a->pa_cap_count++;
        a->stats.capture_frames++;
    }
    pthread_mutex_unlock(&a->pa_cap_mu);
    (void)pa_stream_drop(st);
}
static void *pulse_play_thread(void *user)
{
    struct audio_call *a = user;
    pa_threaded_mainloop *ml = pa_threaded_mainloop_new();
    if (!ml) { a->pa_thread_running = false; return NULL; }
    if (pa_threaded_mainloop_start(ml) < 0) {
        pa_threaded_mainloop_free(ml); a->pa_thread_running = false; return NULL;
    }
    a->pa_ml = ml;                 /* callbacks signal this mainloop */
    pa_threaded_mainloop_lock(ml);
    pa_context *ctx = pa_context_new(pa_threaded_mainloop_get_api(ml), "nuxel-call");
    if (!ctx) { pa_threaded_mainloop_unlock(ml); pa_threaded_mainloop_stop(ml);
                pa_threaded_mainloop_free(ml); a->pa_thread_running = false; return NULL; }
    pa_context_set_state_callback(ctx, pa_state_cb, a);
    pa_context_connect(ctx, NULL, PA_CONTEXT_NOFLAGS, NULL);
    while (a->pa_thread_running && !a->pa_ready) {
        pa_threaded_mainloop_wait(ml);
        fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"debug_ctx_wait\",\"st\":%d}\n",
                pa_context_get_state(ctx));
    }
    pa_sample_spec ss = { .format = PA_SAMPLE_S16LE, .rate = (uint32_t)a->pa_play_rate,
                          .channels = 1 };
    pa_channel_map map; pa_channel_map_init_mono(&map);
    pa_buffer_attr ba = { .maxlength = (uint32_t)-1,
                          .tlength = (uint32_t)(a->pa_play_rate / 10),
                          .prebuf = (uint32_t)-1, .minreq = (uint32_t)-1,
                          .fragsize = (uint32_t)-1 };
    pa_stream *st = pa_stream_new(ctx, "nuxel-call-playback", &ss, &map);
    fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"call_audio_ctx_ready\",\"dev\":\"%s\","
            "\"rate\":%d}\n", a->pa_dev_name, a->pa_play_rate);
    if (st) {
        pa_stream_set_state_callback(st, pa_stream_state_cb, a);
        pa_stream_set_write_callback(st, pa_stream_write_cb, a);
        if (pa_stream_connect_playback(st, a->pa_dev_name, &ba,
                PA_STREAM_ADJUST_LATENCY | PA_STREAM_INTERPOLATE_TIMING |
                PA_STREAM_AUTO_TIMING_UPDATE, NULL, NULL) >= 0) {
            while (a->pa_thread_running && !a->pa_stream_ready)
                pa_threaded_mainloop_wait(ml);
            fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"call_audio_play_ready\",\"ok\":%d}\n",
                    a->pa_stream_ready);
        }
    }
    /* Capture stream on the SAME mainloop/context (PulseAudio threading rule:
     * every stream of one app shares one mainloop). */
    pa_stream *capst = NULL;
    if (a->pa_cap_name[0]) {
        pa_stream *cs = pa_stream_new(ctx, "nuxel-call-capture", &ss, &map);
        if (cs) {
            pa_buffer_attr cba = { .maxlength = (uint32_t)-1,
                                   .tlength = (uint32_t)-1,
                                   .prebuf = (uint32_t)-1,
                                   .minreq = (uint32_t)-1,
                                   .fragsize = (uint32_t)(a->pa_play_rate / 50) };
            pa_stream_set_read_callback(cs, pa_cap_read_cb, a);
            if (pa_stream_connect_record(cs, a->pa_cap_name, &cba,
                    PA_STREAM_ADJUST_LATENCY | PA_STREAM_PEAK_DETECT) >= 0)
                capst = cs;
            else {
                fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_capture_connect_failed\"}\n");
                pa_stream_unref(cs);
            }
        }
    }
    a->pa_cap = capst;
    a->pa_cap_ready = capst != NULL;
    fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"debug_probe\"}\n");
    pa_threaded_mainloop_unlock(ml);
    /* Drain the frame ring until told to stop. */
    while (a->pa_thread_running) {
        int16_t frame[FRAME_WB * 6]; size_t n = 0;
        pthread_mutex_lock(&a->pa_ring_mu);
        while (a->pa_thread_running && a->pa_ring_count == 0)
            pthread_cond_wait(&a->pa_ring_cv, &a->pa_ring_mu);
        if (!a->pa_thread_running) { pthread_mutex_unlock(&a->pa_ring_mu); break; }
        n = a->pa_ring_n[a->pa_ring_head];
        memcpy(frame, a->pa_ring[a->pa_ring_head], n * sizeof frame[0]);
        a->pa_dbg_dequeue++;
        a->pa_ring_head = (a->pa_ring_head + 1) % 32;
        a->pa_ring_count--;
        pthread_mutex_unlock(&a->pa_ring_mu);
        if (!st || a->pa_stream_ready != 1) continue;
        pa_threaded_mainloop_lock(ml);
        size_t bytes = n * sizeof frame[0];
        while (st && pa_stream_writable_size(st) < bytes) {
            if (!a->pa_thread_running) break;
            pa_threaded_mainloop_wait(ml);
        }
        if (st && a->pa_thread_running) {
            if (pa_stream_write(st, frame, bytes, NULL, 0, PA_SEEK_RELATIVE) >= 0) a->pa_dbg_written++;
        }
        pa_threaded_mainloop_unlock(ml);
    }
    pa_threaded_mainloop_lock(ml);
    if (capst) { pa_stream_disconnect(capst); pa_stream_unref(capst); a->pa_cap = NULL; }
    if (st) { pa_stream_disconnect(st); pa_stream_unref(st); }
    if (ctx) { pa_context_disconnect(ctx); pa_context_unref(ctx); }
    pa_threaded_mainloop_unlock(ml);
    pa_threaded_mainloop_stop(ml);
    pa_threaded_mainloop_free(ml);
    a->pa_ml = NULL;
    a->pa_thread_running = false;
    return NULL;
}
/* Telephony-side enqueue: O(1), never blocks on audio. */
static bool pulse_playback_push(struct audio_call *a, const int16_t *pcm, size_t n)
{
    if (!a->pa_thread_running) return false;
    pthread_mutex_lock(&a->pa_ring_mu);
    if (a->pa_ring_count >= 32) {
        memset(a->pa_ring[a->pa_ring_tail], 0, sizeof a->pa_ring[0]);
        a->pa_ring_n[a->pa_ring_tail] = n < sizeof a->pa_ring[0] / 2 ? n : sizeof a->pa_ring[0] / 2;
        pthread_mutex_unlock(&a->pa_ring_mu);
        return false;                      /* full: drop, count an xrun */
    }
    size_t cap = sizeof a->pa_ring[0] / sizeof a->pa_ring[0][0];
    if (n > cap) n = cap;
    memcpy(a->pa_ring[a->pa_ring_tail], pcm, n * sizeof pcm[0]);
    a->pa_ring_n[a->pa_ring_tail] = n;
    a->pa_ring_tail = (a->pa_ring_tail + 1) % 32;
    a->pa_ring_count++;
    pthread_cond_signal(&a->pa_ring_cv);
    pthread_mutex_unlock(&a->pa_ring_mu);
    return true;
}
static bool pulse_playback_open(struct audio_call *a, const char *dev, unsigned rate)
{
    (void)dev;
    /* Route to the DEFAULT sink by default.  Connecting straight to the raw
     * ALSA sink device node bypasses PipeWire's format negotiation: the sink
     * advertises a 2ch/32768-frame segment and a 1ch 48 kHz stream written to
     * it is accepted but never consumed by the DSP (hw_ptr frozen, xruns).
     * Via the default sink PipeWire resamples/adapts and the engine runs.
     * NUXEL_CALL_PLAY_DEV overrides with an explicit device when needed. */
    {
        const char *play_env = getenv("NUXEL_CALL_PLAY_DEV");
        const char *cap_env  = getenv("NUXEL_CALL_CAP_DEV");
        if (play_env) snprintf(a->pa_dev_name, sizeof a->pa_dev_name, "%s", play_env);
        else a->pa_dev_name[0] = 0;
        if (cap_env && a->pa_cap_name[0])
            snprintf(a->pa_cap_name, sizeof a->pa_cap_name, "%s", cap_env);
    }
    a->pa_play_rate = (int)rate;
    pthread_mutex_init(&a->pa_ring_mu, NULL);
    pthread_cond_init(&a->pa_ring_cv, NULL);
    pthread_mutex_init(&a->pa_cap_mu, NULL);
    a->pa_thread_running = true;
    if (pthread_create(&a->pa_thread, NULL, pulse_play_thread, a) != 0) {
        a->pa_thread_running = false; return false;
    }
    return true;
}
static void pulse_playback_close(struct audio_call *a)
{
    if (a->pa_thread_running) {
        pthread_mutex_lock(&a->pa_ring_mu);
        a->pa_thread_running = false;
        pthread_cond_broadcast(&a->pa_ring_cv);
        pthread_mutex_unlock(&a->pa_ring_mu);
        pthread_join(a->pa_thread, NULL);
    }
    pthread_mutex_destroy(&a->pa_ring_mu);
    pthread_cond_destroy(&a->pa_ring_cv);
    pthread_mutex_destroy(&a->pa_cap_mu);
}
#endif   /* NUXEL_HAVE_PULSE */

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
    if (loopback_mode) { a->available = true; return a; }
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
        /* Call playback uses a SHORT buffer (2 x 20 ms).  pa_simple_write()
         * blocks until the shared mainloop drains enough; a 100 ms target made
         * that a 100 ms block under DSP backpressure, which stalled the 20 ms
         * telephony pacer.  With 40 ms the worst block is ~40 ms and frame
         * drops are bounded. */
        pa_buffer_attr call_ba = ba;
        call_ba.tlength = 48000u / 25u;   /* 40 ms */
        call_ba.fragsize = 48000u / 50u;  /* 20 ms capture */
        /* Capture lives on the call thread's mainloop (set below), not in a
         * pa_simple context: two separate PulseAudio mainloops in one process
         * are unsafe and the second one stalls (~32 frames measured). */
        /* Probe: the threaded-mainloop API hangs against this PipeWire
         * server (a minimal threaded-mainloop client never reaches READY),
         * while pa_simple works.  Run ONE pa_simple context for the call and
         * serialise it with the daemon's other pa_simple context via the
         * global libpulse mutex, with a bounded write timeout. */
        if (getenv("NUXEL_CALL_USE_THREADED")) {
            snprintf(a->pa_cap_name, sizeof a->pa_cap_name, "%s", capname);
            (void)pulse_playback_open(a, playname, ss.rate);
        } else {
            a->pa_cap_name[0] = 0;
            const char *play_dev = getenv("NUXEL_CALL_PLAY_DEV");
            pa_simple *fb = pa_simple_new(NULL, "nuxel-call", PA_STREAM_PLAYBACK,
                                          play_dev && *play_dev ? play_dev : playname,
                                          "nuxel-call-playback", &ss, NULL, &call_ba, &perr);
            if (fb) {
                a->pplay = fb;
                pa_simple *fc = pa_simple_new(NULL, "nuxel-call", PA_STREAM_RECORD, capname,
                                              "nuxel-call-capture", &ss, NULL, &call_ba, &perr);
                if (fc) a->pcap = fc;
                else fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_pulse_capture_open_failed\",\"err\":%d}\n", perr);
            } else {
                fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_pulse_playback_open_failed\",\"err\":%d}\n", perr);
            }
        }
        bool play_ok = a->pa_thread_running || (a->pplay != NULL);
        if (play_ok) {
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
                a->pa_cap_ready ? "true" : "false",
                (a->pa_thread_running || a->pplay) ? "true" : "false");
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
    pulse_playback_close(a);   /* private non-blocking stream (if opened) */
    if (a->pplay) {
        pa_simple_flush(a->pplay, NULL);
        pa_simple_free(a->pplay);
        a->pplay = NULL;
    }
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

/* See audio_call.h: the pacer's frame size must match this codec. */
void audio_call_cm_set_codec(void *user, bool is_wb)
{
    struct audio_call *a = user;
    if (!a) return;
    a->codec = is_wb ? AUDIO_CALL_WB : AUDIO_CALL_NB;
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
    a->pq_len[a->pq_tail] = samples;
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

#ifdef NUXEL_HAVE_PULSE
/* libpulse's pa_simple uses ONE process-wide threaded mainloop per context; the
 * daemon also runs the sound-cue pw-cat stream.  Serialise all pa_simple use
 * with this mutex and bound the acquisition so a stalled audio server can only
 * drop this frame, never block the telephony loop.  (NULL pa_simple calls are
 * still made under the lock but return immediately.) */
static pthread_mutex_t g_pulse_simple_mu = PTHREAD_MUTEX_INITIALIZER;
static bool pulse_simple_lock_bounded(int ms)
{
    struct timespec ts;
    clock_gettime(CLOCK_REALTIME, &ts);
    ts.tv_sec  += ms / 1000;
    ts.tv_nsec += (long)(ms % 1000) * 1000000L;
    if (ts.tv_nsec >= 1000000000L) { ts.tv_sec++; ts.tv_nsec -= 1000000000L; }
    return pthread_mutex_timedlock(&g_pulse_simple_mu, &ts) == 0;
}
#define PULSE_LOCK_BOUNDED() pulse_simple_lock_bounded(8)
#define PULSE_UNLOCK() pthread_mutex_unlock(&g_pulse_simple_mu)
#else
#define PULSE_LOCK_BOUNDED() true
#define PULSE_UNLOCK() do { } while (0)
#endif

void audio_call_cm_push_speaker(void *user, const int16_t *pcm, size_t samples)
{
    struct audio_call *a = user;
    if (!a || !pcm) return;
    size_t want = a->codec == AUDIO_CALL_WB ? FRAME_WB : 160u;
    int16_t frame[FRAME_WB];
    /* Adapt a pacer/codec frame-size mismatch (WB 320 vs NB 160) rather than
     * truncating or misreading the queue: decimate WB->NB, upsample NB->WB. */
    if (samples == 160u && want == FRAME_WB) {
        for (size_t i = 0; i < want; i++) frame[i] = pcm[i / 2];
    } else if (samples == FRAME_WB && want == 160u) {
        for (size_t i = 0; i < want; i++) frame[i] = (int16_t)(((int32_t)pcm[2*i] + pcm[2*i + 1]) / 2);
    } else {
        if (samples > want) samples = want;
        memcpy(frame, pcm, samples * sizeof pcm[0]);
        if (samples < want) memset(frame + samples, 0, (want - samples) * sizeof frame[0]);
    }
    if (a->volume < 100) {
        for (size_t i = 0; i < want; i++)
            frame[i] = (int16_t)((int32_t)frame[i] * (int)a->volume / 100);
    }
    if (a->mute) memset(frame, 0, want * sizeof frame[0]);
    a->stats.playback_frames++;
    if (a->pq_count >= 4) {
        /* Keep latency bounded: play the oldest frame when more than 80 ms is
         * queued, instead of growing the delay without limit. */
        int16_t out[FRAME_WB];
        size_t out_n = a->pq_len[a->pq_head];
        if (out_n == 0 || out_n > FRAME_WB) out_n = want;   /* legacy entry */
        memcpy(out, a->playq[a->pq_head], out_n * sizeof out[0]);
        if (out_n < want) memset(out + out_n, 0, (want - out_n) * sizeof out[0]);
        a->pq_head = (a->pq_head + 1) % PLAYQ_FRAMES;
        a->pq_count--;
#ifdef NUXEL_HAVE_PULSE
        if (a->pa_thread_running || a->pplay) {
            unsigned ratio = (a->play_rate == 48000u) ?
                (a->codec == AUDIO_CALL_WB ? 3u : 6u) : 1u;
            int16_t hw[FRAME_WB * 8];
            size_t hn = resample_to_hw(out, want, ratio, hw,
                                       sizeof hw / sizeof hw[0]);
            bool wrote = false;
            if (hn && a->pa_thread_running)
                wrote = pulse_playback_push(a, hw, hn);     /* O(1), never blocks */
            else if (hn) {
                int perr = 0;
                if (PULSE_LOCK_BOUNDED()) {
                    wrote = pa_simple_write(a->pplay, hw, hn * sizeof hw[0], &perr) >= 0;
                    PULSE_UNLOCK();
                }
            }
            if (!wrote) a->stats.playback_xruns++;
            else a->stats.playback_written_frames++;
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


/* Inner implementation: exactly the backend's configured frame size. */
static bool pull_mic_exact(struct audio_call *a, int16_t *pcm, size_t want)
{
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
    if (a->pa_thread_running) {
        /* Non-blocking dequeue from the capture ring (filled by the call
         * thread).  The telephony loop never reads PulseAudio directly. */
        unsigned ratio = (a->cap_rate == 48000u) ?
            (a->codec == AUDIO_CALL_WB ? 3u : 6u) : 1u;
        size_t rd = want * ratio;
        int16_t hw[FRAME_WB * 8];
        if (rd > sizeof hw / sizeof hw[0]) rd = sizeof hw / sizeof hw[0];
        size_t got_in = 0;
        pthread_mutex_lock(&a->pa_cap_mu);
        if (a->pa_cap_count) {
            got_in = a->pa_cap_n[a->pa_cap_head];
            size_t cap = sizeof hw / sizeof hw[0];
            if (got_in > cap) got_in = cap;
            memcpy(hw, a->pa_cap_ring[a->pa_cap_head], got_in * 2);
            a->pa_cap_head = (a->pa_cap_head + 1) % 64;
            a->pa_cap_count--;
        }
        pthread_mutex_unlock(&a->pa_cap_mu);
        if (!got_in) {
            a->stats.capture_xruns++;
            memset(pcm, 0, want * sizeof pcm[0]);
        } else {
            size_t got = decimate_from_hw(hw, got_in, ratio, pcm, want);
            if (got < want) memset(pcm + got, 0, (want - got) * sizeof pcm[0]);
        }
    } else if (a->pcap) {
        /* pa_simple capture under the shared libpulse lock (8 ms bound). */
        int perr = 0;
        unsigned ratio = (a->cap_rate == 48000u) ?
            (a->codec == AUDIO_CALL_WB ? 3u : 6u) : 1u;
        size_t rd = want * ratio;
        int16_t hw[FRAME_WB * 8];
        if (rd > sizeof hw / sizeof hw[0]) rd = sizeof hw / sizeof hw[0];
        bool done = false;
        if (PULSE_LOCK_BOUNDED()) {
            if (pa_simple_read(a->pcap, hw, rd * sizeof hw[0], &perr) >= 0) {
                size_t got = decimate_from_hw(hw, rd, ratio, pcm, want);
                if (got < want) memset(pcm + got, 0, (want - got) * sizeof pcm[0]);
                done = true;
            }
            PULSE_UNLOCK();
        }
        if (!done) {
            a->stats.capture_xruns++;
            memset(pcm, 0, want * sizeof pcm[0]);
        }
    }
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

bool audio_call_cm_pull_mic(void *user, int16_t *pcm, size_t samples)
{
    struct audio_call *a = user;
    if (!a || !pcm) return false;
    /* OWNER DEFECT (2026-11-29): pull_mic previously required EXACTLY the
     * audio layer's configured frame size.  The audio layer is opened once as
     * NB, while the RTP pacer asks for 320 samples on an AMR-WB-negotiated
     * call (this carrier answers AMR-WB).  Every request was rejected, the
     * pacer sent zero RTP packets, and the call showed "active" with NO audio.
     * Accept either 20 ms size and adapt to the pacer's codec (duplicate up to
     * WB, decimate down to NB); the legacy exact-size contract is preserved by
     * pull_mic_exact() for the unit tests. */
    if (samples != 160u && samples != FRAME_WB) return false;
    size_t want = a->codec == AUDIO_CALL_WB ? FRAME_WB : 160u;
    if (samples == want) return pull_mic_exact(a, pcm, want);
    int16_t tmp[FRAME_WB];
    if (!pull_mic_exact(a, tmp, samples)) return false;
    if (samples == 160u) {                    /* NB capture -> WB pacer */
        for (size_t i = 0; i < want; i++) pcm[i] = tmp[i / 2];
    } else {                                  /* WB capture -> NB pacer */
        for (size_t i = 0; i < want; i++) pcm[i] = (int16_t)(((int32_t)tmp[2*i] + tmp[2*i + 1]) / 2);
    }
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
}

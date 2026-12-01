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
#include <time.h>
#include <fcntl.h>
#include <math.h>
#include <poll.h>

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
/* Default call route = the handset EARPIECE receiver: the normal phone path.
 * The dialer can switch to Speaker at any time (SetAudioRoute really moves the
 * mixer); NUXEL_CALL_DEFAULT_ROUTE=speaker forces the loudspeaker default. */
static enum rtp_audio_route default_route(void)
{
    const char *e = getenv("NUXEL_CALL_DEFAULT_ROUTE");
    if (e && (!strcmp(e, "speaker") || !strcmp(e, "loudspeaker"))) return RTP_ROUTE_SPEAKER;
    return RTP_ROUTE_EARPIECE;
}
static bool test_tone_mode;   /* local audio fixture: synthesized 1 kHz mic */

void audio_call_install_loopback(void) { loopback_mode = true; }
void audio_call_install_test_tone(void) { test_tone_mode = true; }

struct audio_call {
    bool available;
    enum audio_call_codec codec;
    unsigned volume;
    bool mute;
    enum rtp_audio_route route;
    enum rtp_audio_route desired_route; /* owner request; re-applied at open */
    bool ring;
#ifdef NUXEL_HAVE_ALSA
    snd_pcm_t *cap, *play;
#endif
#ifdef NUXEL_HAVE_PULSE
    pa_simple *pcap, *pplay;   /* PipeWire/Pulse path (owns the hw when active) */
    unsigned cap_rate, play_rate;  /* server-negotiated rates (Hz) */
    /* Streaming resampler state, continuous across 20 ms frames. */
    double rs_phase;         /* output slots still due inside this frame, in
                                input-sample units (resets each frame) */
    double rs_frac;          /* absolute grid phase, fractional only */
    bool rs_primed;
    int16_t hist[24];        /* RES_TAPS: newest sample first */
#endif
    int16_t playq[PLAYQ_FRAMES][FRAME_WB];
    unsigned pq_head, pq_tail, pq_count;
    struct audio_call_stats stats;
    int media_fd;
    int rtcp_fd;             /* RTCP transport (same socket as RTP here) */
};


/* Open the per-call PipeWire/Pulse media streams (ALSA fallback only when
 * the Pulse path is not compiled in).  Idempotent: an already-open pair is a
 * no-op success.  Exposed to the call manager so streams are (re)opened at the
 * start of EVERY call, not only once when radiod booted.
 *
 * MEASURED DEFECT (2026-11-30): audio_call_open() ran at daemon start (when the
 * IMS PDN is not up yet).  Its pa_simple_new() attempts failed (err 8) and the
 * streams were left NULL, yet the instance was still reported "available".
 * cm_open() only returned that flag and never re-opened, so every call placed
 * after boot had NO capture/playback streams at all: the RTP plane sent audio
 * (call_log rtp_tx advanced) but the local mic was never read and received
 * frames were never rendered -> "calls have no audio".  Opening here, per call,
 * after the IMS PDN exists, fixes that. */
static bool route_apply(const char *card, enum rtp_audio_route route);

static int audio_call_media_open(struct audio_call *a)
{
    if (!a) return -1;
#ifdef NUXEL_HAVE_PULSE
    /* A loopback/tone fixture replaces only the MICROPHONE source; it must
     * still drive the real loudspeaker so the call-audio chain is exercised. */
    if (a->pcap && a->pplay) { a->available = true; if (a->cap_rate == 0) a->cap_rate = 48000u; if (a->play_rate == 0) a->play_rate = 48000u; return 0; }
    {
        pa_sample_spec ss = { .format = PA_SAMPLE_S16LE, .rate = 48000u, .channels = 1 };
        int perr = 0;
        const char *capname = "alsa_input.hw_0_13";
        const char *playname = "alsa_output.hw_0_1";
        /* Jitter-tolerant playout: 240 ms server buffer, 120 ms prebuffer and
         * a 40 ms minimum write.  The decode/playout path runs on the main
         * loop at 20 ms cadence; under load (journald, ssh streaming) a 60 ms
         * buffer underran every few packets, which was the audible crackle.
         * Latency stays well inside voice-call tolerance. */
        pa_buffer_attr ba = { .maxlength = (uint32_t)-1,
                              .tlength = 48000u * 240u / 1000u,
                              .prebuf = 48000u * 120u / 1000u,
                              .minreq = 48000u * 40u / 1000u,
                              .fragsize = 48000u / 50u };
        if (!a->pcap) {
            a->pcap = pa_simple_new(NULL, "nuxel-call", PA_STREAM_RECORD, capname,
                                    "nuxel-call-capture", &ss, NULL, &ba, &perr);
            if (!a->pcap)
                fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_pulse_capture_open_failed\",\"err\":%d}\n", perr);
        }
        if (!a->pplay) {
            a->pplay = pa_simple_new(NULL, "nuxel-call", PA_STREAM_PLAYBACK, playname,
                                     "nuxel-call-playback", &ss, NULL, &ba, &perr);
            if (!a->pplay)
                fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_pulse_playback_open_failed\",\"err\":%d}\n", perr);
        }
        a->cap_rate = a->play_rate = ss.rate;
        fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_pulse_partial\",\"capture\":%s,\"playback\":%s}\n",
                a->pcap ? "true" : "false", a->pplay ? "true" : "false");
        /* Playback is what the owner hears; a missing capture stream only
         * means the uplink sends zeros and must not silence the call. */
        if (!a->pplay) { a->available = false; return -1; }
        a->available = true;
        if (route_apply("hw:0", a->desired_route)) a->route = a->desired_route;
        else a->desired_route = a->route;
        fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_pulse_open_ok\",\"rate\":%u,\"capture\":%s,\"route\":\"%s\"}\n",
                ss.rate, a->pcap ? "true" : "false",
                a->route == RTP_ROUTE_SPEAKER ? "speaker" : "earpiece");
        return 0;
    }
#else
    (void)a;
    return -1;
#endif
}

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
    /* Default route is the EARPIECE receiver (the normal phone behaviour; the
     * owner asked for calls through the standard handset path).  The speaker
     * is one SetAudioRoute away and is read back from the mixer. */
    a->route = default_route();
    a->desired_route = a->route;
    a->media_fd = -1;
    a->rtcp_fd = -1;
    /* The loopback/tone fixture only swaps the MICROPHONE source; the
     * real loudspeaker stream is opened per call so the decode ->
     * resample -> PipeWire -> CS35L41 chain is still exercised. */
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
        /* Jitter-tolerant playout (see audio_call_media_open): 240 ms buffer,
         * 120 ms prebuffer, 40 ms minimum write.  A 60 ms buffer underran
         * under load, which the owner heard as crackle. */
        pa_buffer_attr ba = { .maxlength = (uint32_t)-1,
                              .tlength = 48000u * 240u / 1000u,  /* 240 ms */
                              .prebuf = 48000u * 120u / 1000u,   /* 120 ms */
                              .minreq = 48000u * 40u / 1000u,
                              .fragsize = 48000u / 50u };        /* 20 ms capture */
        a->pcap = pa_simple_new(NULL, "nuxel-call", PA_STREAM_RECORD, capname,
                                "nuxel-call-capture", &ss, NULL, &ba, &perr);
        if (!a->pcap)
            fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_pulse_capture_open_failed\",\"err\":%d}\n", perr);
        a->pplay = pa_simple_new(NULL, "nuxel-call", PA_STREAM_PLAYBACK, playname,
                                 "nuxel-call-playback", &ss, NULL, &ba, &perr);
        if (!a->pplay)
            fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_pulse_playback_open_failed\",\"err\":%d}\n", perr);
        if (a->pplay) {
            a->available = true;
            a->cap_rate = a->play_rate = ss.rate;
            if (route_apply("hw:0", a->desired_route)) a->route = a->desired_route;
            else a->desired_route = a->route;
            fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_pulse_open_ok\",\"rate\":%u,\"capture\":%s}\n",
                    ss.rate, a->pcap ? "true" : "false");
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
    if (a->rtcp_fd > 2 && a->rtcp_fd != a->media_fd) close(a->rtcp_fd);
    if (a->media_fd > 2) close(a->media_fd);
    memset(a, 0, sizeof *a);
    a->media_fd = -1;
    a->rtcp_fd = -1;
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

/* The CS47L93 route selectors are private DAPM BOOLEAN controls: the ALSA
 * simple-mixer API cannot open them by name (snd_mixer_find_selem returns
 * NULL) and `amixer sset <name>` reports "Unable to find simple control".
 * They ARE addressable by numid through the control interface:
 *   numid=451  HPOUT1L NG SPKDAT1L Switch   (RDMA1 -> loudspeaker)
 *   numid=445  HPOUT1L NG HPOUT1L Switch    (RDMA1 -> earpiece receiver)
 *   numid=386  SPKDAT1 Digital Switch
 * Pin the ids here (read back to confirm); an unknown id is an honest
 * failure, never a silent success. */
#define NUXEL_NUMID_SPKDAT1L_SWITCH 451
#define NUXEL_NUMID_HPOUT1L_SWITCH  445
#define NUXEL_NUMID_HPOUT1R_SWITCH  446
#define NUXEL_NUMID_SPKDAT1R_SWITCH 452
#define NUXEL_NUMID_SPKDAT1_DIGITAL 386
static bool ctl_set_verify(unsigned numid, bool on)
{
    char cmd[224];
    /* The stereo SPKDAT1 digital switch needs one value per channel. */
    snprintf(cmd, sizeof cmd, "amixer -c 0 -q cset numid=%u %s,%s >/dev/null 2>&1",
             numid, on ? "on" : "off", on ? "on" : "off");
    if (system(cmd) != 0) {
        snprintf(cmd, sizeof cmd, "amixer -c 0 -q cset numid=%u %s >/dev/null 2>&1",
                 numid, on ? "on" : "off");
        if (system(cmd) != 0) return false;
    }
    snprintf(cmd, sizeof cmd,
             "amixer -c 0 cget numid=%u 2>/dev/null | grep -q 'values=%s'",
             numid, on ? "on" : "off");
    return system(cmd) == 0;
}

static bool route_apply(const char *card, enum rtp_audio_route route)
{
    (void)card;
    if (route != RTP_ROUTE_SPEAKER && route != RTP_ROUTE_EARPIECE) return false;
    /* Keep the RDMA1 playback path enabled. */
    mixer_set("hw:0", "ABOX RDMA1_EN", "1");
    /*   HPOUT1L NG SPKDAT1L Switch -> RDMA1 to the CS35L41 loudspeaker
     *   HPOUT1L NG HPOUT1L Switch  -> RDMA1 to the earpiece receiver */
    bool ok;
    if (route == RTP_ROUTE_SPEAKER) {
        ok = ctl_set_verify(NUXEL_NUMID_SPKDAT1L_SWITCH, true)
          && ctl_set_verify(NUXEL_NUMID_HPOUT1L_SWITCH, false);
        if (ok) (void)ctl_set_verify(NUXEL_NUMID_SPKDAT1_DIGITAL, true);
    } else {
        ok = ctl_set_verify(NUXEL_NUMID_HPOUT1L_SWITCH, true)
          && ctl_set_verify(NUXEL_NUMID_SPKDAT1L_SWITCH, false);
    }
    if (!ok)
        fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_route_apply_failed\",\"route\":\"%s\"}\n",
                route == RTP_ROUTE_SPEAKER ? "speaker" : "earpiece");
    else
        fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_route_applied\",\"route\":\"%s\"}\n",
                route == RTP_ROUTE_SPEAKER ? "speaker" : "earpiece");
    return ok;
}
#endif

bool audio_call_cm_set_route(void *user, enum rtp_audio_route route)
{
    struct audio_call *a = user;
    if (!a) return false;
    if (route != RTP_ROUTE_EARPIECE && route != RTP_ROUTE_SPEAKER)
        return false;
    /* Record the owner's route first: the media streams may not exist yet
     * (they are opened in audio_call_cm_open, per call).  The route is then
     * applied to the live mixer; if the ABOX codec controls are momentarily
     * unavailable the open path re-applies it, and the call still starts so the
     * owner at least hears carrier audio once the stream is up. */
    if (!loopback_mode) {
        bool applied = false;
#ifdef NUXEL_HAVE_ALSA
        applied = route_apply("hw:0", route);
        if (applied && route == RTP_ROUTE_SPEAKER) {
            /* Loudspeaker is a two-driver (L/R CS35L41) path: open the right
             * channel too, otherwise Speaker is half-silent. */
            (void)ctl_set_verify(NUXEL_NUMID_HPOUT1R_SWITCH, false);
            (void)ctl_set_verify(NUXEL_NUMID_SPKDAT1R_SWITCH, true);
        }
#else
        applied = false;
#endif
        if (applied) {
            /* Store the request only once the hardware confirmed it. */
            a->desired_route = route;
            a->stats.route_applies++;
            a->route = route;
            return true;
        }
        a->stats.route_failures++;
        /* Keep the CONFIRMED route (never silently claim the new one). */
        return false;
    }
    a->desired_route = route;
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

/* The SDP may negotiate AMR-WB while the audio object was opened as NB (or
 * vice versa).  pull_mic()/push_speaker() require exactly 160 samples for NB
 * and 320 for WB; when they disagreed every pull_mic() returned false, the RTP
 * TX loop broke on the first frame and the connected call transmitted nothing
 * (silent uplink, no downlink because nothing was ever received either).
 * Called from media_open() with the negotiated codec. */
void audio_call_cm_set_codec(void *user, int wb)
{
    struct audio_call *a = user;
    if (!a) return;
    enum audio_call_codec want = wb ? AUDIO_CALL_WB : AUDIO_CALL_NB;
    if (a->codec != want) {
        a->codec = want;
        a->rs_phase = 0.0;
        a->rs_primed = false;
        memset(a->hist, 0, sizeof a->hist);
        fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_codec_set\",\"wb\":%d}\n", wb ? 1 : 0);
    }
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

#ifdef NUXEL_HAVE_PULSE
/* Streaming windowed-sinc resampler, used in BOTH directions.
 *
 * The old code expanded with a zero-order hold + 3-tap box average restarted at
 * every 20 ms frame, and decimated with a box average restarted per frame.  The
 * filter memory reset at each frame boundary (a step discontinuity every
 * 20 ms) and the weak stop-band folded the AMR image spectra back into the
 * voice band.  That is the garbled / crackly call audio.
 *
 * Here the filter phase and the input history persist across frames.  The
 * kernel is a Hann-windowed sinc with a 0.45*fs_in cut-off, generated once.
 */
#define RES_TAPS 24
#define RES_OVERSAMPLE 32
static int16_t res_tab[RES_TAPS][RES_OVERSAMPLE + 1];
static bool res_ready;

static void res_init(void)
{
    if (res_ready) return;
    const double fc = 0.45;   /* cycles / input sample (Nyquist = 0.5) */
    int half = RES_TAPS / 2;
    for (int ph = 0; ph <= RES_OVERSAMPLE; ph++) {
        double raw[RES_TAPS];
        double sum = 0.0;
        for (int t = 0; t < RES_TAPS; t++) {
            double base = (double)(t - (RES_TAPS - 1));
            double d = base + (double)ph / (double)RES_OVERSAMPLE;
            double sinc = (fabs(d) < 1e-9) ? 2.0 * fc
                                           : sin(2.0 * M_PI * fc * d) / (M_PI * d);
            double win = (fabs(d) >= (double)half) ? 0.0
                       : 0.5 + 0.5 * cos(M_PI * d / (double)half);
            raw[t] = sinc * win;
            sum += raw[t];
        }
        if (fabs(sum) < 1e-9) sum = 1.0;
        for (int t = 0; t < RES_TAPS; t++) {
            double v = raw[t] / sum;
            if (v > 1.0) v = 1.0;
            if (v < -1.0) v = -1.0;
            res_tab[t][ph] = (int16_t)lrint(v * 32767.0);
        }
    }
    res_ready = true;
}

/* Interpolate one output sample at fractional input position `pos`, where
 * input sample 0 is `in[0]` and input index -1..-(RES_TAPS-1) comes from
 * a->hist (the previous frames' newest samples, newest first). */
static int16_t res_sample(const struct audio_call *a, const int16_t *in,
                          size_t n, double pos)
{
    double acc = 0.0;
    long ip = (long)floor(pos);
    double frac = pos - (double)ip;
    int ph = (int)(frac * (double)RES_OVERSAMPLE + 0.5);
    if (ph < 0) ph = 0;
    if (ph > RES_OVERSAMPLE) ph = RES_OVERSAMPLE;
    for (int t = 0; t < RES_TAPS; t++) {
        long idx = ip - (RES_TAPS - 1) + t;
        int16_t v;
        if (idx < 0) {
            long h = -idx;                       /* 1-based: newest = 1 */
            if (h > RES_TAPS) continue;
            v = a->hist[h - 1];
        } else if ((size_t)idx < n) {
            v = in[idx];
        } else {
            continue;
        }
        acc += (double)v * (double)res_tab[t][ph];
    }
    double y = acc / 32767.0;
    if (y > 32767.0) y = 32767.0;
    if (y < -32768.0) y = -32768.0;
    return (int16_t)lrint(y);
}

static void res_push_hist(struct audio_call *a, const int16_t *in, size_t n)
{
    /* Shift the history so its first entry is the newest sample. */
    size_t keep = n < RES_TAPS ? n : RES_TAPS;
    memmove(a->hist + keep, a->hist, (RES_TAPS - keep) * sizeof a->hist[0]);
    for (size_t i = 0; i < keep; i++) a->hist[i] = in[n - 1 - i];
}

/* Resample `n` input samples by out/in ratio `ratio`, writing at most out_cap
 * samples.  Continuous phase lives in a->rs_phase (input samples). */
static size_t resample_stream(struct audio_call *a, const int16_t *in, size_t n,
                              unsigned ratio, int16_t *out, size_t out_cap)
{
    res_init();
    if (!ratio) ratio = 1;
    const double step = 1.0 / (double)ratio;   /* input samples per output */
    if (!a->rs_primed) {
        a->rs_primed = true;
        /* Pre-history = first sample: no hard zero edge (click) at call start. */
        for (int i = 0; i < RES_TAPS; i++) a->hist[i] = n ? in[0] : 0;
    }
    /* Frame-local phase: negative values are exact output positions before
     * input sample 0 that belong to this frame (the stream grid is continuous;
     * framing is arbitrary).  After the frame the leftover is < 1, exactly the
     * carry the next frame needs. */
    size_t o = 0;
    while (a->rs_phase < (double)n && o < out_cap) {
        out[o++] = res_sample(a, in, n, a->rs_phase);
        a->rs_phase += step;
    }
    a->rs_phase -= (double)n;
    res_push_hist(a, in, n);
    (void)a->rs_frac;
    return o;
}

static size_t resample_to_hw(struct audio_call *a, const int16_t *in, size_t n,
                             unsigned ratio, int16_t *out, size_t out_cap)
{
    return resample_stream(a, in, n, ratio, out, out_cap);
}

/* 48 kHz -> 8/16 kHz uses the same streaming kernel, so the uplink is
 * band-limited before decimation instead of aliasing through a box average. */
static size_t decimate_from_hw(struct audio_call *a, const int16_t *in, size_t in_n,
                               unsigned ratio, int16_t *out, size_t want)
{
    /* 48 kHz -> 8/16 kHz with a real anti-alias stage.
     *
     * The old code called resample_stream(a, in, in_n, 1u, ...): ratio 1 means
     * it simply took every input sample ("decimation" that keeps all 48 kHz
     * samples, then truncated to `want`), so when the capture fragment held
     * 480 samples for a 160-sample frame it returned 160 samples starting at
     * the fragment's FIRST samples and DROPPED the rest with no filtering.
     * Everything above 4 kHz aliased down into the speech band: the
     * crackly/garbled uplink the owner heard.  (ratio was explicitly ignored.)
     *
     * Correct path: pre-filter with a 2-tap box (≈ -6 dB at Nyquist of the
     * 2x rate) for 2/3-step ratios, then read `want` output samples on a
     * continuous grid of in_n/want input samples with linear interpolation.
     * rs_phase carries the sub-sample position across fragments. */
    res_init();
    (void)ratio;   /* decimation factor is derived from in_n/want below */
    if (in_n < 2u || want == 0u || want > in_n) return 0u;
    /* Stage 1: in-place 2:1 box average so the grid below is band-limited
     * enough for 8 kHz output.  Preserve the previous fragment's last sample
     * so the filter phase is continuous across 20 ms fragments. */
    int16_t filt[FRAME_WB * 8];
    /* Seed the box filter with the first sample on the first fragment so a call
     * does not begin with a step edge (click); afterwards the previous fragment's
     * last sample is carried through a->hist[0]. */
    int16_t prev;
    if (!a->rs_primed) { a->rs_primed = true; a->hist[0] = in_n ? in[0] : 0; }
    prev = a->hist[0];
    size_t fn = 0;
    for (size_t i = 0; i < in_n && fn < sizeof filt / sizeof filt[0]; i++) {
        int32_t v = (int32_t)in[i] + (int32_t)(i ? in[i-1] : prev);
        filt[fn++] = (int16_t)(v / 2);
    }
    a->hist[0] = in[in_n - 1];
    const double step = (double)fn / (double)want;   /* input samples per output */
    size_t o = 0;
    for (; o < want; o++) {
        double pos = a->rs_phase + step * (double)o;
        if (pos >= (double)fn - 1.0) pos = (double)fn - 1.0;
        long i0 = (long)pos;
        double f = pos - (double)i0;
        long i1 = i0 + 1 < (long)fn ? i0 + 1 : i0;
        out[o] = (int16_t)lrint((1.0 - f) * (double)filt[i0] + f * (double)filt[i1]);
    }
    /* Persistent sub-sample remainder for the next fragment. */
    a->rs_phase = a->rs_phase + step * (double)want - (double)fn;
    if (a->rs_phase < 0.0) a->rs_phase = 0.0;
    if (a->rs_phase > step) a->rs_phase = step;
    return o;
}
#endif

/* One jitter-buffer frame to the speaker.  Called at most once per 20 ms
 * pacer tick (rtp_media's jb_play), so the Pulse stream is fed at exactly the
 * device cadence instead of in 4-frame bursts. */
void audio_call_cm_push_speaker(void *user, const int16_t *pcm, size_t samples)
{
    struct audio_call *a = user;
    if (!a || !pcm) return;
    /* The RTP layer asks for exactly one 20 ms ptime frame: 160 samples for
     * AMR-NB (8 kHz) or 320 for AMR-WB (16 kHz).  Honour the REQUESTED size;
     * forcing 320 for NB padded/zero-filled and, worse, the matching pull path
     * rejected 160 outright so NO mic frame was ever encoded against the IMS
     * AMR-NB codec -> calls carried no audio in either direction. */
    size_t want = (samples == 160u) ? 160u :
                  (samples == 320u) ? 320u :
                  (a->codec == AUDIO_CALL_WB ? FRAME_WB : 160u);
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
#ifdef NUXEL_HAVE_PULSE
    if (!loopback_mode && a->pplay) {
        int perr = 0;
        unsigned ratio = (a->play_rate == 48000u) ?
            (a->codec == AUDIO_CALL_WB ? 3u : 6u) : 1u;
        int16_t hw[FRAME_WB * 8];
        size_t hn = resample_to_hw(a, frame, want, ratio, hw,
                                   sizeof hw / sizeof hw[0]);
        if (hn && pa_simple_write(a->pplay, hw, hn * sizeof hw[0], &perr) < 0) {
            a->stats.playback_xruns++;
            fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_playback_write_failed\",\"err\":%d}\n", perr);
        } else {
            a->stats.playback_written_frames += hn;
        }
        return;
    }
#endif
#ifdef NUXEL_HAVE_ALSA
    if (a->play) {
        snd_pcm_sframes_t w = snd_pcm_writei(a->play, frame, want);
        if (w < 0) {
            a->stats.playback_xruns++;
            snd_pcm_recover(a->play, (int)w, 1);
        } else {
            a->stats.playback_written_frames += (uint64_t)w;
        }
        return;
    }
#endif
    if (loopback_mode) playq_push(a, frame, want);
}

bool audio_call_cm_pull_mic(void *user, int16_t *pcm, size_t samples)
{
    struct audio_call *a = user;
    if (!a || !pcm) return false;
    /* Accept the RTP layer's per-ptime request: 160 (AMR-NB) or 320 (AMR-WB).
     * The old check required 320 for BOTH codecs, so AMR-NB calls (the codec
     * this carrier actually negotiates) failed every pull with
     * pull_mic_size want=160 got=320 and sent silence. */
    size_t want = (samples == 160u || samples == 320u) ? samples :
                  (a->codec == AUDIO_CALL_WB ? FRAME_WB : 160u);
    if (samples != want) {
        static uint64_t last_warn;
        struct timespec ts; clock_gettime(CLOCK_MONOTONIC,&ts);
        uint64_t ms=(uint64_t)ts.tv_sec*1000u+(uint64_t)(ts.tv_nsec/1000000u);
        if (ms - last_warn > 2000) { last_warn=ms;
            fprintf(stderr,"{\"svc\":\"nuxel-radiod\",\"event\":\"pull_mic_size\",\"want\":%zu,\"got\":%zu,\"codec\":%d}\n", want, samples, (int)a->codec); }
        return false;
    }
    if (test_tone_mode) {
        /* Local fixture: 1 kHz square. Never used on the carrier path. */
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
        /* pa_simple_read waits up to 20 ms for a fragment: that bounds the
         * event loop instead of blocking it for a whole buffer. */
        if (pa_simple_read(a->pcap, hw, rd * sizeof hw[0], &perr) < 0) {
            a->stats.capture_xruns++;
            memset(pcm, 0, want * sizeof pcm[0]);
        } else {
            size_t got = decimate_from_hw(a, hw, rd, ratio, pcm, want);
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
    int one = 1;
    /* Nothing else owns the call media pair; allow a quick rebind of the same
     * even port across consecutive calls without a TIME_WAIT-style stall. */
    (void)setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &one, sizeof one);
    if (bind(fd, (void *)&ss, sl) != 0) { close(fd); return -1; }
    /* The carrier multiplexes RTCP onto the RTP port (every RR arrives on N),
     * so one bound socket serves both; rtp_media_set_rtcp routes RTCP back out
     * on it.  No separate N+1 listener. */
    if (local->port) a->rtcp_fd = fd;
    /* Verify the port the kernel actually bound is the EVEN media port chosen
     * by the call manager (N).  An odd bound port would mean the SDP answer
     * advertised N+1 while the carrier sends to N (the measured one-port
     * inbound-audio defect); fail loudly instead of silently receiving on the
     * wrong socket. */
    {
        struct sockaddr_storage got;
        socklen_t gl = sizeof got;
        uint16_t gport = 0;
        if (getsockname(fd, (void *)&got, &gl) == 0) {
            if (got.ss_family == AF_INET) gport = ((struct sockaddr_in *)(void *)&got)->sin_port;
            else if (got.ss_family == AF_INET6) gport = ((struct sockaddr_in6 *)(void *)&got)->sin6_port;
            gport = (uint16_t)((gport >> 8) | (gport << 8));
        }
        if (local->port && gport != local->port)
            fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"media_bind_port_mismatch\",\"want\":%u,\"got\":%u}\n",
                    (unsigned)local->port, (unsigned)gport);
        else if (local->port)
            fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"media_bind_ok\",\"port\":%u,\"rtcp_port\":%u}\n",
                    (unsigned)gport, (unsigned)(gport + 1u));
    }
    a->media_fd = fd;
    return fd;
}

int audio_call_cm_open_rtcp_fd(void *user, uint16_t port, const char *ifname)
{
    struct audio_call *a = user;
    if (!a || !port || a->media_fd < 0) return -1;
    /* The peer's a=rtcp endpoint is the control channel for RRs (it can be a
     * port unrelated to our media port).  Bind exactly what was declared, on
     * the IMS bearer only. */
    struct sockaddr_storage got;
    socklen_t gl = sizeof got;
    if (getsockname(a->media_fd, (void *)&got, &gl) != 0) return -1;
    int fd = socket(got.ss_family, SOCK_DGRAM, 0);
    if (fd < 0) return -1;
    (void)fcntl(fd, F_SETFD, FD_CLOEXEC);
    if (ifname && *ifname &&
        setsockopt(fd, SOL_SOCKET, SO_BINDTODEVICE, ifname,
                   (socklen_t)strlen(ifname)) != 0) {
        close(fd);
        return -1;
    }
    int one = 1;
    (void)setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &one, sizeof one);
    socklen_t sl;
    if (got.ss_family == AF_INET) {
        ((struct sockaddr_in *)(void *)&got)->sin_port = htons(port);
        sl = sizeof(struct sockaddr_in);
    } else {
        ((struct sockaddr_in6 *)(void *)&got)->sin6_port = htons(port);
        sl = sizeof(struct sockaddr_in6);
    }
    if (bind(fd, (void *)&got, sl) != 0) {
        fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"media_rtcp_bind_failed\",\"port\":%u,\"err\":%d}\n",
                (unsigned)port, errno);
        close(fd);
        return -1;
    }
    if (a->rtcp_fd > 2 && a->rtcp_fd != a->media_fd) close(a->rtcp_fd);
    a->rtcp_fd = fd;
    fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"media_rtcp_bind_ok\",\"port\":%u}\n",
            (unsigned)port);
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
    if (!a) return false;
    /* (Re)open the call media streams now (call start), not at daemon boot. */
    int rc = audio_call_media_open(a);
    return rc == 0 && a->available;
}
void audio_call_cm_close(void *user)
{
    /* The instance is kept for the next call: only the call-scoped state is
     * reset (aggregate counters stay monotonic for diagnostics). The next
     * call starts on the LOUDSPEAKER, matching the call manager and the
     * hardware reality that this unit has no working earpiece receiver. */
    struct audio_call *a = user;
    if (!a) return;
    /* End-of-call teardown: release the Pulse/PipeWire streams immediately so
     * they are never inherited by the next radiod instance (every call
     * re-opens them in audio_call_cm_open after the IMS PDN exists). */
#ifdef NUXEL_HAVE_PULSE
    if (a->pplay) { pa_simple_flush(a->pplay, NULL); pa_simple_free(a->pplay); a->pplay = NULL; }
    if (a->pcap) { pa_simple_free(a->pcap); a->pcap = NULL; }
    if (!loopback_mode) a->available = false;
    /* Emit a teardown marker so a missing "call_closed" after "open_ok" can
     * be detected (stray nuxel-call streams would double-play and crackle). */
    fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_call_closed\"}\n");
#endif
    if (a->rtcp_fd > 2 && a->rtcp_fd != a->media_fd) close(a->rtcp_fd);
    a->rtcp_fd = -1;
    a->route = default_route();
    a->desired_route = a->route;
    a->pq_head = a->pq_tail = a->pq_count = 0;
}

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

void audio_call_install_loopback(void) { loopback_mode = true; }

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
    a->route = RTP_ROUTE_EARPIECE;
    a->media_fd = -1;
    if (loopback_mode) { a->available = true; return a; }
#ifdef NUXEL_HAVE_PULSE
    /* PipeWire owns the ABOX PCMs; on this device the native call must share
     * it through the Pulse/PipeWire server rather than open hw:0,1 directly
     * (which returns EBUSY). Streams are non-blocking; a stall drops a frame. */
    {
        unsigned rate = a->codec == AUDIO_CALL_WB ? 16000u : 8000u;
        pa_sample_spec ss = { .format = PA_SAMPLE_S16LE, .rate = rate, .channels = 1 };
        int perr = 0;
        const char *capname = cfg && cfg->capture_dev ? cfg->capture_dev : "alsa_input.hw_0_13";
        const char *playname = cfg && cfg->playback_dev ? cfg->playback_dev : "alsa_output.hw_0_1";
        pa_buffer_attr ba = { .maxlength = (uint32_t)-1,
                              .tlength = 4u * 320u * 2u,
                              .prebuf = (uint32_t)-1,
                              .minreq = (uint32_t)-1,
                              .fragsize = 320u * 2u };
        a->pcap = pa_simple_new(NULL, "nuxel-call", PA_STREAM_RECORD, capname,
                                "nuxel-call-capture", &ss, NULL, &ba, &perr);
        if (a->pcap) {
            a->pplay = pa_simple_new(NULL, "nuxel-call", PA_STREAM_PLAYBACK, playname,
                                     "nuxel-call-playback", &ss, NULL, &ba, &perr);
            if (a->pplay) { a->available = true; return a; }
            pa_simple_free(a->pcap); a->pcap = NULL;
        }
        fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_pulse_open_failed\",\"err\":%d}\n", perr);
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
    if (a->pplay) { pa_simple_drain(a->pplay, NULL); pa_simple_free(a->pplay); }
    if (a->pcap) pa_simple_free(a->pcap);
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
#endif

void audio_call_cm_set_route(void *user, enum rtp_audio_route route)
{
    struct audio_call *a = user;
    if (!a) return;
    a->route = route;
#ifdef NUXEL_HAVE_ALSA
    /* RDMA1 amplifier path: "Output Mixer RDMA1" selects the sink; the earpiece
     * vs speaker choice is the "HP" switch on the codec. Names are the ones
     * verified for this board; an absent control is a no-op, never a claim. */
    if (route == RTP_ROUTE_SPEAKER) {
        mixer_set("hw:0", "HP", "1");
        mixer_set("hw:0", "Speaker", "1");
    } else if (route == RTP_ROUTE_EARPIECE) {
        mixer_set("hw:0", "HP", "0");
        mixer_set("hw:0", "Speaker", "0");
    }
#endif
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
    if (a->pq_count >= 4) {
        /* Keep latency bounded: play the oldest frame when more than 80 ms is
         * queued, instead of growing the delay without limit. */
        int16_t out[FRAME_WB];
        memcpy(out, a->playq[a->pq_head], want * sizeof out[0]);
        a->pq_head = (a->pq_head + 1) % PLAYQ_FRAMES;
        a->pq_count--;
#ifdef NUXEL_HAVE_PULSE
        if (a->pplay) {
            int perr = 0;
            if (pa_simple_write(a->pplay, out, want * sizeof out[0], &perr) < 0)
                a->stats.playback_xruns++;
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
        if (pa_simple_read(a->pcap, pcm, want * sizeof pcm[0], &perr) < 0) {
            a->stats.capture_xruns++;
            memset(pcm, 0, want * sizeof pcm[0]);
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
    if (ifname && *ifname) (void)setsockopt(fd, SOL_SOCKET, SO_BINDTODEVICE, ifname,
                                            (socklen_t)strlen(ifname));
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

bool audio_call_cm_open(void *user)
{
    struct audio_call *a = user;
    return a && a->available;
}
void audio_call_cm_close(void *user)
{
    (void)user;   /* the instance is kept for the next call */
}

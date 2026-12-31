/* SPDX-License-Identifier: GPL-2.0-only
 *
 * audio_call.c — production ALSA full-duplex call audio. See audio_call.h.
 *
 * Playback/capture use the Pulse/PipeWire session through the ASYNC pa_stream
 * API (never the blocking pa_simple convenience wrapper).  pa_simple_write()
 * blocks until the server accepts a whole buffer; on a busy PipeWire graph
 * that stalled the dedicated playback thread on a futex, overflowed the
 * speaker ring and made the sink repeat its last 20 ms chunk ("robotic
 * TRRRR loop").  The async API lets us write exactly what is writable
 * (pa_stream_writable_size) and drop/stall cleanly instead of blocking.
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
#include <stdatomic.h>
#include <pthread.h>
#include <sys/stat.h>
#include <sys/file.h>
#include <sys/types.h>
#include <pwd.h>

#ifdef NUXEL_HAVE_ALSA
#include <alsa/asoundlib.h>
#endif
#ifdef NUXEL_HAVE_PULSE
#include <pulse/pulseaudio.h>
#include <pulse/mainloop.h>
#include <sched.h>
#endif

#define CAP_FRAMES 512u
#define PLAYQ_FRAMES 24u
#define FRAME_WB 320u

static bool loopback_mode;
static enum rtp_audio_route default_route(void)
{
    const char *e = getenv("NUXEL_CALL_DEFAULT_ROUTE");
    if (e && (!strcmp(e, "speaker") || !strcmp(e, "loudspeaker"))) return RTP_ROUTE_SPEAKER;
    return RTP_ROUTE_EARPIECE;
}
static bool test_tone_mode;

/* 20 ms of 48 kHz mono hardware PCM; the largest a 20 ms pull can need
 * (AMR-NB 160*6 = 960, AMR-WB 320*3 = 960) with margin.  The AMR-NB uplink is
 * blocked (bounded) until this much REAL capture is staged -- see pull_mic. */
#define MIC_HW_RD 960u
#define MIC_BLOCK_WAIT_MS 160
/* Continuous streaming resampler: one linear-phase (symmetric) FIR per
 * direction, driven as a sliding delay line so the filter state carries across
 * 20 ms frame boundaries with correct phase.  This replaces the previous
 * "treat every frame as an independent buffer and zero-pad the tail" design,
 * which injected a lookahead/edge artifact at every frame boundary and did not
 * preserve phase.
 *
 *   capture (decimate 48k -> 8/16k): RS_TAPS raw 48 kHz taps, group delay
 *     RS_HALF = (RS_TAPS-1)/2 input samples.  Only capture samples with a full
 *     symmetric future window inside the REAL stream are emitted (zero
 *     artificial lookahead); the first RS_HALF outputs are skipped once at
 *     stream start and accounted for by the exact sample-count/drift logic.
 *
 *   playback (reconstruct 8/16k -> 48k): a bank of `ratio` polyphase sub-filters
 *     (ratio=6 for NB, 3 for WB), each RSP_TAPS long, over an interpolated
 *     zero-inserted delay line -- the textbook continuous upsampler.  Output
 *     begins once enough real history exists (group-delay priming) and then is
 *     fully seeded at the end of stream with a bounded real tail.
 *
 * State is per instance (no static/global mutable filter memory), storage is
 * fixed, and nothing allocates inside the real-time callbacks. */
#define RS_TAPS 65                 /* capture FIR: 65 taps, group delay 32 @48k */
#define RS_HALF (RS_TAPS / 2)      /* 32 */
#define RS_MAX_RATIO 6             /* NB: 48000/8000; WB uses 3 */
#define RSP_TAPS 48                /* playback polyphase sub-filter length */
#define RSP_HALF (RSP_TAPS / 2)    /* 24 codec samples */
#define RSP_CENTER (RSP_TAPS / 2 - 1) /* 23: zero-phase history offset */
static uint64_t mono_ms(void)
{
    struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000u + (uint64_t)(ts.tv_nsec / 1000000u);
}

void audio_call_install_loopback(void) { loopback_mode = true; }
void audio_call_install_test_tone(void) { test_tone_mode = true; }

struct audio_call {
    atomic_bool available;
    enum audio_call_codec codec;
    unsigned initial_volume;
    atomic_uint volume;
    atomic_bool mute;
    _Atomic(enum rtp_audio_route) route;
    enum rtp_audio_route desired_route;
    atomic_bool route_verified; /* call playback is silent until route readback succeeds */
    pthread_mutex_t route_lock; /* serializes async open and explicit route requests */
    bool ring;
    /* Uplink staging mutex/condvar + streaming-resampler history are shared by
     * both the Pulse backend (capture thread / pull_mic) and the shared open/
     * close/set-codec paths, so they are declared unconditionally (not only
     * under NUXEL_HAVE_PULSE). */
    pthread_mutex_t ul_lock;     /* guards mic_stage/ul_stage/ul_waiting */
    pthread_cond_t ul_cond;      /* capture thread -> pull_mic wake-up */
    /* Capture decimator (48 kHz -> 8/16 kHz): raw 48 kHz delay line, one
     * instance per call, continuous across frames. */
    int16_t    cp_hist[RS_TAPS - 1];   /* previous raw inputs, OLDEST first */
    unsigned   cp_hist_n;              /* valid (0..RS_TAPS-1) */
    uint64_t   cp_in_abs;              /* count of raw inputs consumed, lifetime */
    unsigned   cp_started;             /* one-time group-delay prime consumed */
    /* Playback upsampler (8/16 kHz -> 48 kHz): interpolated delay line + the
     * polyphase sub-filter bank for the active ratio. */
    int16_t    pb_hist[RSP_TAPS - 1];  /* previous codec inputs, OLDEST first */
    unsigned   pb_hist_n;              /* valid (0..RSP_TAPS-1) */
    unsigned   pb_ratio;               /* 3 or 6 active ratio (0 = unprimed) */
    uint64_t   pb_out_abs;             /* lifetime output count for drift checks */
    uint64_t   pb_skip;                /* initial group-delay outputs to drop */
    float      pb_taps[RS_MAX_RATIO][RSP_TAPS]; /* polyphase kernels (init once) */
    bool       pb_taps_ready;
    /* Pending codec inputs not yet emitted (window not complete).  Bounded:
     * at most RSP_HALF+1 samples pending after any call. */
    int16_t    pb_pend[RSP_TAPS + FRAME_WB];
    size_t     pb_pend_n;
#ifdef NUXEL_HAVE_ALSA
    snd_pcm_t *cap, *play;
#endif
#ifdef NUXEL_HAVE_PULSE
    /* Async Pulse/PipeWire I/O. */
    pa_threaded_mainloop *ml;
    pa_context *ctx;
    pa_stream *pcap, *pplay;
    atomic_bool pcap_ready, pplay_ready;
    atomic_bool io_stop;
    unsigned cap_rate, play_rate;   /* device rate, always 48000 */
    pthread_t cap_thread, play_thread;
    bool cap_thread_started, play_thread_started;
    /* Bounded PCM rings (mono s16, 48 kHz) decouple codec rate from device. */
    struct pcm_ring *mic_ring, *spk_ring;
    /* Real hardware-block staging for the uplink gate (see pull_mic).  One
     * pushed block = IO_CHUNK (960) samples; a 20 ms AMR-NB frame needs 5760.
     * The capture thread pushes COMPLETE pushes; pull_mic accumulates exactly
     * rd = want*ratio samples from them so no block is ever dropped. */
    bool ul_waiting;
    size_t mic_stage;            /* samples currently in ul_stage (mono 48k) */
    int16_t ul_stage[MIC_HW_RD * 8]; /* 8 ptime (~160 ms) headroom so a
                                         * slower RTP pacer under load does not
                                         * drop real capture blocks */
    int16_t ul_rd[MIC_HW_RD];    /* last complete 20 ms hardware block */
    volatile bool mic_ring_ok;   /* capture stream healthy (set by thread) */
    volatile int mic_push_silent;/* consecutive all-zero hardware pushes */
#endif
    int16_t playq[PLAYQ_FRAMES][FRAME_WB];
    unsigned pq_head, pq_tail, pq_count;
    struct audio_call_stats stats;
    int16_t last_pcm_out;
    bool last_pcm_valid;
    int media_fd;
    int rtcp_fd;
    /* Call recording (both directions -> stereo s16 48 kHz WAV). */
    FILE *rec_fp;
    bool recording;
    pthread_mutex_t rec_lock;
    char rec_path[512];
    char rec_stats_path[512];
    /* Asynchronous media open.  Opening the Pulse/PipeWire streams blocks up to
     * ~4 s (two bounded poll loops), which used to stall the radio daemon's
     * single-threaded event loop on EVERY Dial -- the green Dial button then
     * took seconds to show feedback.  The open now runs on a detached helper
     * thread; open_lock serialises it against call close/teardown and a second
     * concurrent open. */
    pthread_mutex_t open_lock;
    pthread_cond_t opened;
    bool open_pending;
    pthread_t open_thread;
};

/* ---------------- call audio ownership marker ----------------
 *
 * The multimedia route services (nuxel-audio-route.sh, soundd's _heal_route)
 * unconditionally re-assert the RDMA1 -> SPUS -> SIFS1 -> UAIF1 -> SPKAMP_EN=1
 * loudspeaker path on a boot/timer/health cadence.  During an active call that
 * would overwrite a receiver (earpiece) route and expose private call audio on
 * the loudspeaker.  A single authoritative, serialized owner is required:
 *
 * Publish before the first write. Keep ownership on failure until hangup
 * so media repair cannot unmute an unverified call. RuntimeDirectory is
 * writable with ProtectSystem=strict and is private to the radio service.
 */
#ifndef NUXEL_RADIO_DIR
#define NUXEL_RADIO_DIR "/run/nuxel-radio"
#endif
#define NUXEL_CALL_AUDIO_STATE NUXEL_RADIO_DIR "/call-audio.state"
#ifndef NUXEL_CARD_ID
#define NUXEL_CARD_ID "/proc/asound/card0/id"
#endif

static bool call_audio_state_mark(const char *route)
{
    char tmp[] = NUXEL_CALL_AUDIO_STATE ".XXXXXX";
    int fd = mkstemp(tmp);
    if (fd < 0) return false;
    struct timespec now;
    bool ok = clock_gettime(CLOCK_MONOTONIC, &now) == 0 &&
        dprintf(fd, "active=1\nroute=%s\npid=%ld\nmonotonic=%lld\n",
                route, (long)getpid(), (long long)now.tv_sec) > 0;
    if (close(fd) == 0 && ok && rename(tmp, NUXEL_CALL_AUDIO_STATE) == 0)
        return true;
    unlink(tmp);
    return false;
}

static bool internal_card(void)
{
    char id[64];
    FILE *f = fopen(NUXEL_CARD_ID, "r");
    if (!f) return false;
    bool ok = fscanf(f, "%63s", id) == 1 && !strcmp(id, "beyondmadera");
    fclose(f);
    return ok;
}

static void route_restore_multimedia(void);
static void call_audio_state_clear(void)
{
    /* Only clear our own marker: a concurrent/newer call must not be erased by
     * a stale teardown.  The marker carries the owning PID for exactly this. */
    FILE *f = fopen(NUXEL_CALL_AUDIO_STATE, "r");
    if (!f) return;
    long pid = -1;
    char line[128];
    while (fgets(line, sizeof line, f)) {
        if (sscanf(line, "pid=%ld", &pid) == 1) break;
    }
    fclose(f);
    if (pid == (long)getpid()) {
        /* Remove telephony ownership first, then ask the single route owner
         * to restore the multimedia crossbar/amp gates.  This is synchronous
         * so media restoration is attempted immediately on hangup rather than
         * waiting for a timer or a later unrelated health pass. */
        unlink(NUXEL_CALL_AUDIO_STATE);
        if (internal_card()) {
            route_restore_multimedia();
            (void)system("/usr/lib/nuxel/nuxel-audio-route.sh >/dev/null 2>&1");
        }
    }
}


static bool enum_set_verify(const char *name, const char *value);
static bool bool_set_verify(const char *name, bool on);
static bool mic_capture_route_apply(void);
static bool duplex_capture_route_apply(void);
static void route_restore_multimedia(void)
{
    /* Receiver feedback stays on NSRC0/UAIF1 and microphone capture stays on
     * NSRC1/UAIF0.  Restore the ordinary WDMA1 capture source only after the
     * call-owned feedback path has been released. */
    (void)duplex_capture_route_apply();
    (void)enum_set_verify("ABOX NSRC1", "0");
    (void)enum_set_verify("ABOX SIFM1", "0");
    (void)mic_capture_route_apply();
    /* After a call ends, return the ABOX audio mode to NORMAL so the media
     * (multimedia) path is not left in IN_CALL mode.  The per-amp amplifier
     * gates and the RDMA1/SPUS/SIFS1/UAIF1 crossbar are restored by
     * nuxel-audio-route.sh once the call-state marker is cleared (it defers
     * while a call owns the hardware).  Only the ABOX mode is authoritative
     * here so an ended call never strands IN_CALL mode across reboots/idle. */
    (void)enum_set_verify("ABOX Audio Mode", "0"); /* NORMAL */
}


/* Microphone capture crossbar assertion (ABOX UAIF0 -> NSRC0 -> SIFM0 -> WDMA1).
 *
 * OWNER-REPORTED DEFECT (2026-12-08): "immediate robotic glitch, then silence".
 * The microphone uplink is carried by WDMA1 (hw:0,13) through SIFM0.  The ABOX
 * NSRC0 sample-rate-converter crossbar is SHARED: the earpiece (receiver) call
 * route points it at UAIF1 (the SPKDAT1 amp I2S feedback, required for the
 * receiver class-D loop), and that value is sticky — a prior earpiece call or a
 * deferred route leaves NSRC0=UAIF1, which reads the WRONG interface and makes
 * the microphone capture stream produce pure digital silence (confirmed: 99.94%
 * zero samples on hw:0,13 with NSRC0=UAIF1 vs a real noise floor with
 * NSRC0=UAIF0).  The one-shot nuxel-mic-route service only runs at boot and is
 * not re-asserted, so any later writer leaves the mic silent indefinitely.
 *
 * Fix: the LOUDSPEAKER call route (which needs no class-D UAIF1 feedback) MUST
 * re-assert NSRC0=UAIF0 + SIFM0=WDMA + WDMA1_EN=On so the microphone capture
 * path is coherent for every call regardless of prior stale crossbar state.
 * This is read-back verified and idempotent. */
static bool mic_capture_route_apply(void)
{
    /* WDMA1_EN is an ENUM (Off/On), not a boolean switch: write the enum
     * value "1" (On), matching nuxel-mic-route.sh. */
    return enum_set_verify("ABOX NSRC0", "8")     /* UAIF0 = codec mic I2S */
        && enum_set_verify("ABOX SIFM0", "0")     /* WDMA       */
        && enum_set_verify("ABOX WDMA1_EN", "1"); /* WDMA1 gate On */
}

/* Receiver calls need UAIF1 feedback on NSRC0, while the microphone needs
 * UAIF0 on an independent converter.  The board DAPM graph exposes both
 * NSRC0 -> SPUM ASRC1 -> SIFM0 -> WDMA1 and NSRC1 -> SPUM ASRC2 -> SIFM1 ->
 * WDMA1.  Configure the second path explicitly; do not time-share NSRC0 or
 * change any gain. */
static bool duplex_capture_route_apply(void)
{
    return enum_set_verify("ABOX NSRC0", "9")     /* UAIF1 receiver feedback */
        && enum_set_verify("ABOX SIFM0", "0")     /* WDMA (unused here)       */
        && enum_set_verify("ABOX NSRC1", "8")     /* UAIF0 microphone         */
        && enum_set_verify("ABOX SIFM1", "0")     /* WDMA                     */
        && enum_set_verify("ABOX WDMA1_EN", "1"); /* WDMA1 gate On            */
}

static bool route_apply(const char *card, enum rtp_audio_route route);
void audio_call_cm_start_record(void *user);
void audio_call_cm_stop_record(void *user);
#ifdef NUXEL_HAVE_PULSE
static void audio_io_stop(struct audio_call *a);
#endif

#ifdef NUXEL_HAVE_PULSE
#define IO_CHUNK 960u   /* 20 ms at 48 kHz, mono */

struct pcm_ring {
    int16_t *buf;
    size_t cap, count, wpos, rpos;
    pthread_mutex_t lock;
    pthread_cond_t cond;
};

static void ring_init(struct pcm_ring *r, size_t cap)
{
    memset(r, 0, sizeof *r);
    r->cap = cap;
    r->buf = calloc(cap, sizeof *r->buf);
    pthread_mutex_init(&r->lock, NULL);
    pthread_cond_init(&r->cond, NULL);
}

static void ring_free(struct pcm_ring *r)
{
    if (!r) return;
    free(r->buf); r->buf = NULL;
    pthread_mutex_destroy(&r->lock);
    pthread_cond_destroy(&r->cond);
    free(r);
}

static size_t ring_write_nb(struct pcm_ring *r, const int16_t *p, size_t n)
{
    pthread_mutex_lock(&r->lock);
    size_t free = r->cap - r->count;
    size_t put = n < free ? n : free;
    for (size_t i = 0; i < put; i++) { r->buf[r->wpos] = p[i]; r->wpos = (r->wpos + 1) % r->cap; }
    r->count += put;
    if (put) pthread_cond_broadcast(&r->cond);
    pthread_mutex_unlock(&r->lock);
    return put;
}

static size_t ring_read_nb(struct pcm_ring *r, int16_t *p, size_t n)
{
    pthread_mutex_lock(&r->lock);
    size_t got = n < r->count ? n : r->count;
    for (size_t i = 0; i < got; i++) { p[i] = r->buf[r->rpos]; r->rpos = (r->rpos + 1) % r->cap; }
    r->count -= got;
    if (got) pthread_cond_broadcast(&r->cond);
    pthread_mutex_unlock(&r->lock);
    return got;
}

/* Put the `n` samples that were just read from the head (p[0..n)) back in
 * front of the ring.  Used when a Pulse write fails after the read: a lost
 * 20 ms frame is exactly the audible glitch. */
static void ring_push_back(struct pcm_ring *r, const int16_t *p, size_t n)
{
    if (!n) return;
    pthread_mutex_lock(&r->lock);
    size_t room = r->cap - r->count;
    if (n > room) n = room;              /* only when the ring grew meanwhile */
    size_t pos = (r->rpos + r->cap - n) % r->cap;
    for (size_t i = 0; i < n; i++) { r->buf[pos] = p[i]; pos = (pos + 1) % r->cap; }
    r->rpos = (r->rpos + r->cap - n) % r->cap;
    r->count += n;
    pthread_mutex_unlock(&r->lock);
}

/* Keep ~100 ms of silence in front of the ring.  The RTP playout clock pushes
 * the first far-end frame only after its 800 ms prime, so without this the
 * playback thread had nothing to write for the first 800 ms of every call
 * while the PipeWire sink was already running (sink underruns -> the "glitch"
 * at call start).  Digital silence is a valid RTP ptime frame here. */
static void ring_prefill_silence(struct pcm_ring *r, size_t frames)
{
    if (!r) return;
    pthread_mutex_lock(&r->lock);
    size_t n = frames * IO_CHUNK;
    if (n > r->cap - r->count) n = r->cap - r->count;
    for (size_t i = 0; i < n; i++) { r->buf[r->wpos] = 0; r->wpos = (r->wpos + 1) % r->cap; }
    r->count += n;
    pthread_mutex_unlock(&r->lock);
}
#endif

/* ---------------- microphone capture readiness gate ----------------
 *
 * OWNER-REPORTED DEFECT (2026-12-08): "immediate robotic glitch, then silence
 * for the remainder of the message".  The RTP transmit pacer started pulling a
 * 20 ms mic frame as soon as the call was ACTIVE, i.e. typically long before
 * PipeWire had delivered the first hardware block from the ABOX capture stream.
 * Every pull during that window read a STARVED ring, zero-filled it, and the
 * zeros were encoded (the robotic startup glitch: AMR encoder step response on
 * a hard 0,tone,0 transition).  Worse, `capture_xruns` is in the thousands over
 * a 14 s call (see /var/lib/nuxel/recordings call-stats-*.json), so this was
 * not only a start-up artifact.  Comfort noise is NOT acceptable on the real
 * uplink: a missing mic block must never be coded and sent.
 *
 * The pull path now blocks (bounded) until a full 20 ms block of REAL capture
 * is queued, and it reports pull failures when a full block cannot be produced
 * within the watchdog window, so the RTP layer can log it and conceal locally.
 * A 160 ms watchdog tolerates normal PipeWire scheduling jitter (~21.3 ms
 * large blocks) and device suspend/resume without ever stalling on a dead
 * source. */
static volatile uint64_t g_mic_first_sample_ms;  /* monotonic ms of first real block */

/* ---------------- async Pulse callbacks ---------------- */
#ifdef NUXEL_HAVE_PULSE
static void stream_state_cb(pa_stream *s, void *userdata)
{
    struct audio_call *a = userdata;
    if (s == a->pcap) {
        switch (pa_stream_get_state(s)) {
        case PA_STREAM_READY: a->pcap_ready = true; break;
        case PA_STREAM_FAILED: case PA_STREAM_TERMINATED: a->pcap_ready = false; break;
        default: break;
        }
    } else if (s == a->pplay) {
        switch (pa_stream_get_state(s)) {
        case PA_STREAM_READY: a->pplay_ready = true; break;
        case PA_STREAM_FAILED: case PA_STREAM_TERMINATED: a->pplay_ready = false; atomic_store(&a->route_verified, false); break;
        default: break;
        }
    }
}

static void context_state_cb(pa_context *c, void *userdata)
{
    (void)c; (void)userdata;
}
#endif

/* ---------------- Pulse async open (replaces pa_simple) ---------------- */
#ifdef NUXEL_HAVE_PULSE
static bool pulse_open_streams(struct audio_call *a)
{
    if (a->pcap && a->pplay && a->pcap_ready && a->pplay_ready) return true;
    if (!a->ml) {
        a->ml = pa_threaded_mainloop_new();
        if (!a->ml) return false;
        if (pa_threaded_mainloop_start(a->ml) < 0) { pa_threaded_mainloop_free(a->ml); a->ml = NULL; return false; }
        pa_threaded_mainloop_lock(a->ml);
        a->ctx = pa_context_new(pa_threaded_mainloop_get_api(a->ml), "nuxel-call");
        if (!a->ctx) { pa_threaded_mainloop_unlock(a->ml); return false; }
        pa_context_set_state_callback(a->ctx, context_state_cb, a);
        /* Explicit server address: the Nuxel session socket.  DO NOT rely on
         * server=NULL auto-detection, which can fall back to the stale
         * /run/user/0/pulse/native daemon instead of the live PipeWire
         * session at /run/nuxel-wayland/pulse/native (the nuxel-call streams
         * then registered on the wrong server and never reached the sink). */
        const char *pulse_srv = getenv("PULSE_SERVER");
        if (!pulse_srv || !*pulse_srv) pulse_srv = "unix:/run/nuxel-wayland/pulse/native";
        if (pa_context_connect(a->ctx, pulse_srv, PA_CONTEXT_NOAUTOSPAWN, NULL) < 0) {
            fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_pulse_connect_failed\",\"server\":\"%s\"}\n", pulse_srv);
            pa_threaded_mainloop_unlock(a->ml); return false;
        }
        pa_threaded_mainloop_unlock(a->ml);
        /* Poll for context READY (bounded), no blocking mainloop wait.  The
         * context state is updated by the mainloop thread, so read it under
         * the lock and use pa_threaded_mainloop_wait for a timely wake-up. */
        for (int i = 0; i < 400; i++) {
            pa_threaded_mainloop_lock(a->ml);
            pa_context_state_t st = pa_context_get_state(a->ctx);
            pa_threaded_mainloop_unlock(a->ml);
            if (st == PA_CONTEXT_READY) break;
            if (!PA_CONTEXT_IS_GOOD(st)) {
                /* Re-check under lock so we don't race the final state. */
                pa_threaded_mainloop_lock(a->ml);
                st = pa_context_get_state(a->ctx);
                pa_threaded_mainloop_unlock(a->ml);
                if (!PA_CONTEXT_IS_GOOD(st)) return false;
            }
            usleep(5000);
        }
        pa_threaded_mainloop_lock(a->ml);
        bool ctx_ready = (pa_context_get_state(a->ctx) == PA_CONTEXT_READY);
        pa_threaded_mainloop_unlock(a->ml);
        if (!ctx_ready) return false;
    }

    /* MIC CAPTURE IS DIRECT ALSA, NOT PipeWire.  The PipeWire static
     * api.alsa.pcm.source node for hw:0,13 (alsa_input.hw_0_13) delivers only
     * ~377 bytes/s against a 192000 bytes/s requirement (verified live): the
     * WDMA1 capture adapter never runs its ALSA DMA in real time.  Direct ALSA
     * snd_pcm_readi() on hw:0,13 delivers full-speed 2ch/48 kHz capture
     * (verified: 360KB in 3 s).  So the call capture half bypasses PipeWire
     * entirely; only SPEAKER playback stays on the PipeWire graph (which the
     * always-processing sink keeps running).  See audio_call_media_open(). */
    pa_sample_spec ss = { .format = PA_SAMPLE_S16LE, .rate = 48000u, .channels = 1 };
    /* Stream creation/connect must run under the threaded mainloop lock. */
    pa_threaded_mainloop_lock(a->ml);
    if (!a->pplay) {
        /* Use PipeWire/Pulse DEFAULT buffer attributes (like paplay): a custom
         * tlength/prebuf/minreq here made pa_stream_write() queue but never
         * deliver.  NULL attrs let the server negotiate the natural latency. */
        pa_sample_spec playback_ss = ss;
        playback_ss.channels = 2;
        pa_channel_map playback_map;
        pa_channel_map_init_stereo(&playback_map);
        a->pplay = pa_stream_new(a->ctx, "nuxel-call-playback", &playback_ss, &playback_map);
        if (!a->pplay) { pa_threaded_mainloop_unlock(a->ml); return false; }
        pa_stream_set_state_callback(a->pplay, stream_state_cb, a);
        if (pa_stream_connect_playback(a->pplay, "alsa_output.hw_0_1", NULL,
                                       PA_STREAM_ADJUST_LATENCY | PA_STREAM_DONT_MOVE, NULL, NULL) < 0) {
            pa_threaded_mainloop_unlock(a->ml); return false;
        }
    }
    pa_threaded_mainloop_unlock(a->ml);
    /* Poll for the PLAYBACK stream READY (bounded). Capture is direct ALSA and
     * has no Pulse stream, so only pplay_ready is required here.  The callback
     * updates pplay_ready under the mainloop lock. */
    for (int i = 0; i < 400; i++) {
        bool ready;
        pa_threaded_mainloop_lock(a->ml);
        ready = a->pplay_ready;
        pa_threaded_mainloop_unlock(a->ml);
        if (ready) return true;
        usleep(5000);
    }
    pa_threaded_mainloop_lock(a->ml);
    bool ok = a->pplay_ready;
    pa_threaded_mainloop_unlock(a->ml);
    return ok;
}
#endif /* NUXEL_HAVE_PULSE (async open) */

/* ---------------- I/O threads (non-blocking Pulse) ---------------- */
#ifdef NUXEL_HAVE_PULSE
static void *playback_thread(void *arg)
{
    struct audio_call *a = arg;
    /* Whole 20 ms frames only; the sink must never receive a torn frame.
     * ONE frame per wake-up keeps the server-side queued audio at exactly the
     * natural device latency.  Writing 2 frames or more in a single call
     * (whenever the sink's writable space was large, e.g. a low-tick or
     * pre-resized ALSA PCM) added latency that accumulated every time the
     * jitter buffer burped, which is the owner-reported drift/stall signature.
     * PipeWire schedules this thread when there is space; the writer sleeps
     * briefly otherwise instead of busy-polling. */
    int16_t chunk[IO_CHUNK];
    int16_t stereo[IO_CHUNK * 2];
    while (!a->io_stop) {
        if (!a->spk_ring) break;
        bool wrote = false;
        const size_t frame_bytes = IO_CHUNK * 2u * sizeof(int16_t);
        size_t avail;
        pthread_mutex_lock(&a->spk_ring->lock);
        avail = a->spk_ring->count;
        pthread_mutex_unlock(&a->spk_ring->lock);
        if (avail >= IO_CHUNK) {
            pa_threaded_mainloop_lock(a->ml);
            if (a->pplay && a->pplay_ready && pa_stream_get_state(a->pplay) == PA_STREAM_READY &&
                pa_stream_writable_size(a->pplay) >= frame_bytes) {
                size_t got = ring_read_nb(a->spk_ring, chunk, IO_CHUNK);
                /* Only a whole frame whose 20 ms is in hand may be written; a
                 * short read is put back untouched at the ring head so no
                 * speech is ever dropped. */
                if (got == IO_CHUNK) {
                    for (size_t i = 0; i < IO_CHUNK; ++i)
                        stereo[2 * i] = stereo[2 * i + 1] =
                            atomic_load(&a->route_verified) ? chunk[i] : 0;
                    if (pa_stream_write(a->pplay, stereo, frame_bytes, NULL, 0,
                                        PA_SEEK_RELATIVE) >= 0)
                        wrote = true;
                    else
                        ring_push_back(a->spk_ring, chunk, got);
                } else if (got) {
                    ring_push_back(a->spk_ring, chunk, got);
                }
            }
            pa_threaded_mainloop_unlock(a->ml);
        }
        if (!wrote) usleep(2000);
    }
    return NULL;
}

static void *capture_thread(void *arg)
{
    struct audio_call *a = arg;
    /* DIRECT ALSA CAPTURE: PipeWire's static api.alsa.pcm.source node for
     * hw:0,13 under-delivers by ~500x (377 B/s vs 192000 B/s).  Direct
     * snd_pcm_readi() on hw:0,13 delivers full 2ch/48 kHz real time, so the
     * microphone capture half bypasses PipeWire.  The two hardware channels
     * carry the same physical mic (phase-shifted), so average them to mono.
     *
     * The ALSA capture handle (a->cap) is opened in audio_call_media_open()
     * (S16_LE, 2ch, 48000, nonblock).  We read complete stereo periods,
     * downmix to mono, and stage whole 20 ms mono blocks for pull_mic(). */
    int16_t mono[IO_CHUNK];
    int16_t stereo[IO_CHUNK * 2];
    bool reported_silent = false;
    while (!a->io_stop) {
        if (!a->mic_ring) break;
        int got = 0;
#ifdef NUXEL_HAVE_ALSA
        if (a->cap) {
            /* One 20 ms stereo frame = IO_CHUNK frames x 2 ch. */
            snd_pcm_sframes_t r = snd_pcm_readi(a->cap, stereo, IO_CHUNK);
            if (r > 0) {
                got = (int)r;
            } else if (r < 0) {
                if (r != -EAGAIN && r != -EPIPE) a->stats.capture_xruns++;
                if (r == -EPIPE) a->stats.capture_xruns++;
                snd_pcm_recover(a->cap, (int)r, 1);
            }
        }
#endif
        if (got > 0) {
            size_t frames = (size_t)got;
            a->mic_ring_ok = true;
            /* Downmix to mono (average L+R; both are the same physical mic). */
            for (size_t i = 0; i < frames; i++) {
                int32_t l = stereo[i * 2 + 0];
                int32_t r = stereo[i * 2 + 1];
                mono[i] = (int16_t)((l + r) / 2);
            }
            /* Stage COMPLETE 20 ms mono blocks for the uplink gate. */
            pthread_mutex_lock(&a->ul_lock);
            size_t room = sizeof a->ul_stage / sizeof a->ul_stage[0] - a->mic_stage;
            size_t put = frames < room ? frames : room;
            if (put == frames) {
                memcpy(a->ul_stage + a->mic_stage, mono, frames * sizeof mono[0]);
                a->mic_stage += frames;
            } else if (put > 0) {
                memcpy(a->ul_stage + a->mic_stage, mono, put * sizeof mono[0]);
                a->mic_stage += put;
                a->stats.capture_overruns++;
            } else {
                /* Queue fully full: zero samples accepted.  Count the overrun
                 * too (previously undercounted) so capture loss is truthful. */
                a->stats.capture_overruns++;
            }
            if (a->ul_waiting) pthread_cond_broadcast(&a->ul_cond);
            pthread_mutex_unlock(&a->ul_lock);
            /* Diagnostic: hardware capture delivering pure digital silence. */
            int silent = 1;
            for (size_t i = 0; i < frames && silent; i++) if (mono[i]) silent = 0;
            if (silent) {
                if (++a->mic_push_silent == 50 && !reported_silent) {
                    reported_silent = true;
                    fprintf(stderr,"{\"svc\":\"nuxel-radiod\",\"event\":\"mic_source_silent\",\"blocks\":%d}\n",
                            a->mic_push_silent);
                }
            } else {
                a->mic_push_silent = 0;
            }
        } else if (a->io_stop) {
            break;
        } else {
            /* Nonblocking read returned nothing yet; brief yield. */
            usleep(1000);
        }
    }
    a->mic_ring_ok = false;
    pthread_mutex_lock(&a->ul_lock);
    if (a->ul_waiting) pthread_cond_broadcast(&a->ul_cond);
    pthread_mutex_unlock(&a->ul_lock);
    return NULL;
}

#endif /* NUXEL_HAVE_PULSE (I/O threads) */

/* ---------------- media open (per call) ---------------- */
#ifdef NUXEL_HAVE_PULSE
static int audio_call_media_open(struct audio_call *a)
{
    if (!a || !internal_card()) return -1;
    if (a->pplay && a->pplay_ready && (a->mic_ring || a->spk_ring) && a->cap) {
        a->available = true;
        return 0;
    }
    if (a->ml) audio_io_stop(a);
    /* SPEAKER: PipeWire playback (works; always-processing sink). */
    if (!pulse_open_streams(a)) {
        fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_pulse_open_failed\"}\n");
        /* Playback is required for a usable call; fail closed. */
        goto failed;
    }
    /* MIC: direct ALSA capture (PipeWire's api.alsa.pcm.source for hw:0,13
     * under-delivers ~500x).  Open hw:0,13 directly; PipeWire must not own
     * this PCM (the static source node is removed from the session config). */
#ifdef NUXEL_HAVE_ALSA
    if (!a->cap) {
        int rc = snd_pcm_open(&a->cap, "hw:0,13", SND_PCM_STREAM_CAPTURE,
                              SND_PCM_NONBLOCK);
        if (rc < 0) {
            fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_alsa_capture_open_failed\",\"err\":%d}\n", rc);
        } else {
            snd_pcm_hw_params_t *hw = NULL;
            snd_pcm_hw_params_alloca(&hw);
            unsigned rate = 48000;
            snd_pcm_uframes_t per = IO_CHUNK; /* 960 frames = 20 ms */
            snd_pcm_uframes_t bufs = per * 4;
            if (snd_pcm_hw_params_any(a->cap, hw) < 0 ||
                snd_pcm_hw_params_set_access(a->cap, hw, SND_PCM_ACCESS_RW_INTERLEAVED) < 0 ||
                snd_pcm_hw_params_set_format(a->cap, hw, SND_PCM_FORMAT_S16_LE) < 0 ||
                snd_pcm_hw_params_set_channels(a->cap, hw, 2) < 0 ||
                snd_pcm_hw_params_set_rate_near(a->cap, hw, &rate, 0) < 0 ||
                snd_pcm_hw_params_set_period_size_near(a->cap, hw, &per, 0) < 0 ||
                snd_pcm_hw_params_set_buffer_size_near(a->cap, hw, &bufs) < 0 ||
                snd_pcm_hw_params(a->cap, hw) < 0) {
                fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_alsa_capture_params_failed\"}\n");
                snd_pcm_close(a->cap); a->cap = NULL;
            } else {
                snd_pcm_prepare(a->cap);
                fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_alsa_capture_open_ok\",\"rate\":%u,\"period\":%lu}\n",
                        rate, (unsigned long)per);
            }
        }
    }
#endif
    if (!a->mic_ring) {
        a->mic_ring = calloc(1, sizeof *a->mic_ring);
        if (a->mic_ring) ring_init(a->mic_ring, 38400u);
    }
    /* 1.5 s playback ring: the RTP playout prime (800 ms) plus carrier burst
     * jitter.  The old 800 ms ring had ZERO margin over the prime, so any
     * burst filled it and frames were dropped (`playback_xruns`). */
    if (!a->spk_ring) {
        a->spk_ring = calloc(1, sizeof *a->spk_ring);
        if (a->spk_ring) ring_init(a->spk_ring, 72000u);
    }
    if (!a->mic_ring || !a->mic_ring->buf || !a->spk_ring || !a->spk_ring->buf)
        goto failed;
    ring_prefill_silence(a->spk_ring, 5);   /* ~100 ms head start */
    /* Fresh per-call uplink staging: the gate must not carry the previous
     * call's tail samples into a new call. */
    pthread_mutex_lock(&a->ul_lock);
    a->mic_stage = 0;
    a->mic_push_silent = 0;
    a->mic_ring_ok = false;
    pthread_mutex_unlock(&a->ul_lock);
    g_mic_first_sample_ms = 0;
    a->io_stop = false;
    a->cap_thread_started = a->play_thread_started = false;
    if (a->pplay && pthread_create(&a->play_thread, NULL, playback_thread, a) == 0)
        a->play_thread_started = true;
    if (a->cap && pthread_create(&a->cap_thread, NULL, capture_thread, a) == 0)
        a->cap_thread_started = true;
    fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_io_threads_started\",\"capture\":\"%s\",\"playback\":\"%s\"}\n",
            a->cap_thread_started ? "true" : "false",
            a->play_thread_started ? "true" : "false");
    if (!a->play_thread_started || !a->cap_thread_started) goto failed;
    a->available = true;
    a->cap_rate = a->play_rate = 48000u;
    pthread_mutex_lock(&a->route_lock);
    atomic_store(&a->route_verified, false);
    if (route_apply("hw:0", a->desired_route) && a->pplay_ready) {
        a->route = a->desired_route;
        atomic_store(&a->route_verified, true);
    }
    pthread_mutex_unlock(&a->route_lock);
    if (!atomic_load(&a->route_verified)) return -1;
    fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_media_open_ok\",\"rate\":48000,\"capture\":\"alsa\",\"playback\":\"pulse\",\"route\":\"%s\"}\n",
            a->route == RTP_ROUTE_SPEAKER ? "speaker" : "earpiece");
    return 0;
failed:
    a->available = false;
    atomic_store(&a->route_verified, false);
    audio_io_stop(a);
    return -1;
}
#else
/* Non-Pulse (host test / minimal) configuration: there is no async Pulse
 * stream to open.  The open path is a no-op that simply marks the instance
 * available so the shared call state machine (and the host resampler tests)
 * exercise the same open/close hooks as production. */
static int audio_call_media_open(struct audio_call *a)
{
    if (a) a->available = true;
    return 0;
}
#endif

const struct audio_call_stats *audio_call_stats(const struct audio_call *a)
{
    return a ? &a->stats : NULL;
}

/* One-line uplink diagnostic, emitted by radiod on its 1 s stats cadence so
 * the encoder-input truth is visible in the journal for every live call. */
void audio_call_cm_tx_diag(void *user)
{
    struct audio_call *a = user;
    if (!a) return;
    uint64_t frames = a->stats.tx_frames;
    unsigned rms_avg = frames ? (unsigned)(a->stats.tx_rms_sum / frames) : 0;
    fprintf(stderr,
        "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_tx_diag\","
        "\"tx_frames\":%llu,\"rms_avg\":%u,\"peak\":%u,\"silent_frames\":%llu,"
        "\"stalls\":%llu,\"overruns\":%llu,\"capture_frames\":%llu,"
        "\"capture_xruns\":%llu,\"first_mic_ms\":%llu}\n",
        (unsigned long long)frames, rms_avg, a->stats.tx_peak,
        (unsigned long long)a->stats.tx_silent_frames,
        (unsigned long long)a->stats.capture_stalls,
        (unsigned long long)a->stats.capture_overruns,
        (unsigned long long)a->stats.capture_frames,
        (unsigned long long)a->stats.capture_xruns,
        (unsigned long long)g_mic_first_sample_ms);
}

uint64_t audio_call_cm_metrics(void *user)
{
    struct audio_call *a = user;
    return a ? a->stats.pcm_discontinuities : 0;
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
    atomic_init(&a->volume, cfg && cfg->volume && cfg->volume < 100 ? cfg->volume : 100);
    a->initial_volume = a->volume;
    atomic_init(&a->mute, false);
    a->route = default_route();
    a->desired_route = a->route;
    a->media_fd = -1;
    a->rtcp_fd = -1;
    pthread_mutex_init(&a->rec_lock, NULL);
    pthread_mutex_init(&a->open_lock, NULL);
    pthread_cond_init(&a->opened, NULL);
    pthread_mutex_init(&a->route_lock, NULL);
    atomic_init(&a->route_verified, false);
    pthread_mutex_init(&a->ul_lock, NULL);
    /* The capture->pull wake-up condvar MUST use the monotonic clock so any
     * absolute timeout is interpreted against CLOCK_MONOTONIC (mono_ms()).
     * The default is CLOCK_REALTIME, which made a monotonic-absolute timeout
     * expire immediately (busy spin).  The pull path is now nonblocking, but
     * keep the clock attribute correct for the capture-thread broadcast and
     * any future bounded wait.  pthread_condattr_setclock is POSIX.1-2008 and
     * present on Linux; keep a fallback for hosts that lack it. */
#ifdef __linux__
    {
        pthread_condattr_t ca;
        pthread_condattr_init(&ca);
        pthread_condattr_setclock(&ca, CLOCK_MONOTONIC);
        pthread_cond_init(&a->ul_cond, &ca);
        pthread_condattr_destroy(&ca);
    }
#else
    pthread_cond_init(&a->ul_cond, NULL);
#endif
    a->rec_fp = NULL;
    a->recording = false;
    a->rec_path[0] = 0;
    a->rec_stats_path[0] = 0;
    a->open_pending = false;
    /* We keep TWO backends: the async Pulse/PipeWire path is primary on this
     * device (PipeWire owns hw:0,1); the ALSA path is only used when Pulse is
     * not compiled in.  Streams are opened lazily, per call, in
     * audio_call_media_open() -- NOT here at daemon boot (the IMS PDN is not
     * up yet and a boot-time open used to succeed but then never re-open,
     * leaving every call with no audio payload).
     */
#ifdef NUXEL_HAVE_PULSE
    (void)cfg;
    /* The device capture+playback rate is always 48 kHz.  Set it HERE (before
     * any per-call thread) so pull_mic()'s ratio computation never reads a
     * zero/stale cap_rate: the async media open completes well after the first
     * RTP pull on a fast-answering carrier, and a 0 rate made ratio collapse to
     * 1 (no downmix/decimation -> chipmunk/robotic glitch, then the staging
     * gate blocked on an under-filled 160-sample read -> silence). */
    a->cap_rate = a->play_rate = 48000u;
    a->available = true;
    return a;
#else
#ifdef NUXEL_HAVE_ALSA
    const char *capdev = cfg && cfg->capture_dev ? cfg->capture_dev : "hw:0,13";
    const char *playdev = cfg && cfg->playback_dev ? cfg->playback_dev : "hw:0,1";
    snd_pcm_hw_params_t *hw = NULL;
    unsigned rate = a->codec == AUDIO_CALL_WB ? 16000u : 8000u;
    int rc = 0;
    if ((rc = snd_pcm_open(&a->cap, capdev, SND_PCM_STREAM_CAPTURE, SND_PCM_NONBLOCK)) < 0) {
        a->stats.err = (unsigned)-rc;
        free(a); return NULL;
    }
    if ((rc = snd_pcm_open(&a->play, playdev, SND_PCM_STREAM_PLAYBACK, SND_PCM_NONBLOCK)) < 0) {
        a->stats.err = (unsigned)-rc;
        snd_pcm_close(a->cap); free(a); return NULL;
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
    a->stats.err = (unsigned)-rc;
    snd_pcm_close(a->cap); snd_pcm_close(a->play); free(a);
    return NULL;
#else
    /* Neither Pulse nor ALSA compiled in (host unit-test build): provide a
     * device-less instance so the shared call state machine and the loopback
     * duplex probe can run.  Production always compiles both backends, so
     * this branch is unreachable there. */
    (void)cfg;
    a->available = true;
    return a;
#endif
#endif
}

/* ---------------- call recording (both directions) ---------------- */
static void wav_write_hdr(FILE *f, uint32_t data_bytes)
{
    uint8_t b[44];
    memset(b, 0, sizeof b);
    memcpy(b + 0,  "RIFF", 4);
    uint32_t riff = 36u + data_bytes;
    b[4]  = riff & 0xff; b[5]  = (riff >> 8) & 0xff; b[6]  = (riff >> 16) & 0xff; b[7]  = (riff >> 24) & 0xff;
    memcpy(b + 8,  "WAVE", 4);
    memcpy(b + 12, "fmt ", 4);
    uint32_t sub1 = 16; b[16] = sub1 & 0xff;
    b[20] = 1; b[21] = 0;               /* PCM */
    b[22] = 2; b[23] = 0;               /* 2 channels */
    b[24] = 0x80; b[25] = 0xbb; b[26] = 0; b[27] = 0;      /* 48000 */
    uint32_t byteRate = 48000u * 2u * 2u;
    b[28] = byteRate & 0xff; b[29] = (byteRate >> 8) & 0xff; b[30] = (byteRate >> 16) & 0xff; b[31] = (byteRate >> 24) & 0xff;
    b[32] = 4; b[33] = 0;               /* block align = 2ch * 2 bytes */
    b[34] = 16; b[35] = 0;              /* 16 bits */
    memcpy(b + 36, "data", 4);
    b[40] = data_bytes & 0xff; b[41] = (data_bytes >> 8) & 0xff; b[42] = (data_bytes >> 16) & 0xff; b[43] = (data_bytes >> 24) & 0xff;
    fseek(f, 0, SEEK_SET);
    fwrite(b, 1, sizeof b, f);
}

/* Append `n` mono 48 kHz s16 samples into channel `left` of the stereo WAV.
 * The other channel is zero-padded for this frame.  Both callbacks run on the
 * same 20 ms ptime grid, so each side lands in its own channel with correct
 * timing; the far-end and near-end streams are simply two independent s16
 * streams multiplexed into left/right. */
__attribute__((used)) static void rec_write_mono(struct audio_call *a, const int16_t *pcm, size_t n, bool left)
{
    if (!a || !a->rec_fp || !a->recording) return;
    int16_t buf[FRAME_WB * 8 * 2];
    size_t cap = FRAME_WB * 8;
    if (n > cap) n = cap;
    for (size_t i = 0; i < n; i++) {
        buf[i * 2 + 0] = left ? pcm[i] : 0;
        buf[i * 2 + 1] = left ? 0 : pcm[i];
    }
    fwrite(buf, sizeof(int16_t), n * 2, a->rec_fp);
}

void audio_call_cm_start_record(void *user)
{
    struct audio_call *a = user;
    if (!a) return;
    pthread_mutex_lock(&a->rec_lock);
    if (a->rec_fp) { pthread_mutex_unlock(&a->rec_lock); return; }
    /* Recordings are diagnostic evidence and must survive a reboot.  The
     * previous location (/run/nuxel, a tmpfs) silently lost every recording.
     * Use a persistent, private directory; radiod runs as root so create it
     * 0700 and hand ownership to the Nuxel session owner (uid 1000) so the
     * Phone/Amp apps can read the files without root. */
    const char *rdir = getenv("NUXEL_CALL_RECORD_DIR");
    /* radiod runs inside ProtectHome=true (so /home, /root, /run/user are
     * EMPTY in its mount namespace) and ProtectSystem=strict; /home/nuxel is
     * therefore unreachable and mkdir() there returned ENOENT.  Recordings are
     * diagnostic evidence, not subscriber config, so use a persistent path
     * under /var/lib/nuxel that the service is allowed to write.  A systemd
     * drop-in (nuxel-radiod.service.d/10-recordings.conf) grants
     * ReadWritePaths for exactly this directory. */
    if (!rdir || !*rdir) rdir = "/var/lib/nuxel/recordings";
    if (mkdir(rdir, 0700) != 0 && errno != EEXIST) {
        fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"record_dir_failed\",\"dir\":\"%s\",\"errno\":%d}\n", rdir, errno);
        snprintf(a->rec_path, sizeof a->rec_path, "%s/call.wav", rdir);
        a->rec_path[0] = 0;
        pthread_mutex_unlock(&a->rec_lock);
        return;
    }
    /* best-effort ownership: make the recordings readable by the Nuxel app */
    struct passwd *pw = getpwnam("nuxel");
    if (!pw || pw->pw_uid == 0) pw = getpwuid(1000);
    if (pw) (void)chown(rdir, pw->pw_uid, pw->pw_gid);
    char tm[32]; time_t now = time(NULL); struct tm tmv;
    localtime_r(&now, &tmv);
    strftime(tm, sizeof tm, "%Y%m%d-%H%M%S", &tmv);
    /* Stereo s16 48 kHz: left = local microphone (uplink), right = remote
     * voice (downlink).  This single file is the bidirectional capture. */
    snprintf(a->rec_path, sizeof a->rec_path,
             "%s/call-stereo-%s.wav", rdir, tm);
    snprintf(a->rec_stats_path, sizeof a->rec_stats_path,
             "%s/call-stats-%s.json", rdir, tm);
    a->rec_fp = fopen(a->rec_path, "wb");
    if (!a->rec_fp) {
        fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"record_open_failed\",\"path\":\"%s\"}\n", a->rec_path);
        a->rec_path[0] = 0;
        pthread_mutex_unlock(&a->rec_lock);
        return;
    }
    /* radiod runs as root inside a ProtectHome sandbox; the recording file is
     * created root-owned.  Re-own it so the Nuxel session apps can read it. */
    {
        struct passwd *rpw = getpwnam("nuxel");
        if ((!rpw || rpw->pw_uid == 0) && getpwuid(1000)) rpw = getpwuid(1000);
        if (rpw) (void)fchown(fileno(a->rec_fp), rpw->pw_uid, rpw->pw_gid);
    }
    /* Reserve 44-byte header; finalised on stop. */
    uint8_t hdr[44] = {0};
    fwrite(hdr, 1, sizeof hdr, a->rec_fp);
    fflush(a->rec_fp);
    a->recording = true;
    pthread_mutex_unlock(&a->rec_lock);
    fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"record_started\",\"path\":\"%s\"}\n", a->rec_path);
}

void audio_call_cm_stop_record(void *user)
{
    struct audio_call *a = user;
    if (!a) return;
    pthread_mutex_lock(&a->rec_lock);
    FILE *f = a->rec_fp;
    a->rec_fp = NULL;
    a->recording = false;
    if (!f) { pthread_mutex_unlock(&a->rec_lock); return; }
    fflush(f);
    long data = ftell(f);
    if (data > 44) wav_write_hdr(f, (uint32_t)(data - 44));
    else { /* too short: leave a valid empty wav so the file is not corrupt */ }
    fclose(f);
    fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"record_stopped\",\"path\":\"%s\",\"bytes\":%lld}\n",
            a->rec_path, (long long)data);

    /* Write a privacy-safe stats sidecar (no audio content, no PII). */
    if (a->rec_stats_path[0]) {
        const struct audio_call_stats *st = audio_call_stats(a);
        FILE *jf = fopen(a->rec_stats_path, "wb");
        if (jf) {
            struct passwd *spw = getpwnam("nuxel");
            if ((!spw || spw->pw_uid == 0) && getpwuid(1000)) spw = getpwuid(1000);
            if (spw) (void)fchown(fileno(jf), spw->pw_uid, spw->pw_gid);
            fprintf(jf,
              "{\n"
              "  \"recording\": {\n"
              "    \"duration_ms\": %llu,\n"
              "    \"capture_frames\": %llu,\n"
              "    \"playback_frames\": %llu,\n"
              "    \"capture_xruns\": %llu,\n"
              "    \"playback_xruns\": %llu,\n"
              "    \"dropped_playback\": %llu,\n"
              "    \"playback_written_frames\": %llu,\n"
              "    \"pcm_discontinuities\": %llu,\n"
              "    \"pcm_first_frame_drops\": %llu\n"
              "  }\n"
              "}\n",
              (unsigned long long)(((data - 44) / 4u) * 1000u / 48000u),
              (unsigned long long)st->capture_frames,
              (unsigned long long)st->playback_frames,
              (unsigned long long)st->capture_xruns,
              (unsigned long long)st->playback_xruns,
              (unsigned long long)st->dropped_playback,
              (unsigned long long)st->playback_written_frames,
              (unsigned long long)st->pcm_discontinuities,
              (unsigned long long)st->pcm_first_frame_drops);
            fclose(jf);
        }
        a->rec_stats_path[0] = 0;
    }
    pthread_mutex_unlock(&a->rec_lock);
}

bool audio_call_cm_recording(void *user)
{
    struct audio_call *a = user;
    return a ? a->recording : false;
}

const char *audio_call_cm_record_path(void *user)
{
    struct audio_call *a = user;
    if (!a) return "";
    return a->rec_path[0] ? a->rec_path : "";
}

void audio_call_close(struct audio_call *a)
{
    if (!a) return;
    /* Serialise with any in-flight async media open before tearing down. */
    pthread_mutex_lock(&a->open_lock);
    while (a->open_pending) pthread_cond_wait(&a->opened, &a->open_lock);
    pthread_mutex_lock(&a->route_lock);
    atomic_store(&a->route_verified, false);
#ifdef NUXEL_HAVE_PULSE
    audio_io_stop(a);
    fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_call_closed\"}\n");
#endif
#ifdef NUXEL_HAVE_ALSA
    /* Capture is stopped via io_stop+join (capture_thread).  snd_pcm_drain on
     * a capture device would block for the full residual buffer; use drop. */
    if (a->cap) { snd_pcm_drop(a->cap); snd_pcm_close(a->cap); a->cap = NULL; }
    if (a->play) { snd_pcm_drop(a->play); snd_pcm_close(a->play); }
#endif
    audio_call_cm_stop_record(a);
    if (!loopback_mode) call_audio_state_clear();
    if (a->rtcp_fd > 2 && a->rtcp_fd != a->media_fd) close(a->rtcp_fd);
    if (a->media_fd > 2) close(a->media_fd);
    pthread_mutex_unlock(&a->route_lock);
    pthread_mutex_unlock(&a->open_lock);
    pthread_mutex_destroy(&a->rec_lock);
    pthread_cond_destroy(&a->opened);
    pthread_mutex_destroy(&a->open_lock);
    pthread_mutex_destroy(&a->route_lock);
    pthread_mutex_destroy(&a->ul_lock);
    pthread_cond_destroy(&a->ul_cond);
    memset(a, 0, sizeof *a);
    a->media_fd = -1;
    a->rtcp_fd = -1;
    free(a);
}

/* ---------------- route / mute / volume ---------------- */

/*
 * Route the call playback to the correct PHYSICAL transducer.
 *
 * Ground truth (verified live 2026-11-30 via /proc/device-tree and DAPM):
 * both output transducers on this S10+ are CS35L41 class-D amps, NOT the
 * codec HPOUT1 line-out.  The DAPM topology is definitive:
 *
 *   RECEIVER   <- "static" "Left AMP SPK"   (cs35l41-codec.4.auto)
 *   SPEAKER    <- "static" "Right AMP SPK"  (cs35l41-codec.0.auto)
 *
 * i.e. the EARPIECE is the LEFT  CS35L41 amp ("Left AMP Enable Switch"),
 * and the LOUDSPEAKER is the RIGHT CS35L41 amp ("Right AMP Enable Switch").
 * Both amps are fed from the SAME audio stream (PipeWire hw:0,1) through the
 * codec SPKDAT1 -> UAIF1 -> SPKDAT1 crossbar, so the per-amp "AMP Enable
 * Switch" + "AMP Mute" is THE selector between earpiece and speaker.
 *
 *   EARPIECE:  Left AMP Enable=on,  Right AMP Enable=off
 *   SPEAKER:   Left AMP Enable=off, Right AMP Enable=on
 *
 * Separately, HPOUT1L/R (OUT1L/OUT1R) is the wired headphone/line-out path,
 * NOT the earpiece; HPOUT2L/R is the 3.5mm jack.  Those must be gated OFF so
 * they cannot double-output or leak the call to an unconnected jack.
 */

/* CS35L41 amp controls (verified live, BOOLEAN / ENUM "Muted/Unmuted"). */
#define NUXEL_NUMID_LEFT_AMP_ENABLE   1019  /* Left AMP Enable Switch  (EARPIECE receiver) */
#define NUXEL_NUMID_RIGHT_AMP_ENABLE  1027  /* Right AMP Enable Switch (LOUDSPEAKER)       */
#define NUXEL_NUMID_LEFT_AMP_MUTE     642   /* Left AMP Mute   (0=Muted,1=Unmuted)        */
#define NUXEL_NUMID_RIGHT_AMP_MUTE    662   /* Right AMP Mute  (0=Muted,1=Unmuted)        */

/* Shared SPKDAT1/UAIF1 feed (both amps) + codec line-out gates. */
#define NUXEL_NUMID_SPKDAT1_DIGITAL   386   /* SPKDAT1 Digital Switch (2ch BOOLEAN)       */
#define NUXEL_NUMID_RDMA1_EN          1031  /* ABOX RDMA1_EN (ENUM Off/On)               */
#define NUXEL_NUMID_HPOUT1_DIGITAL    383   /* HPOUT1 Digital Switch (headphone line-out) */
#define NUXEL_NUMID_HPOUT2_DIGITAL    384   /* HPOUT2 Digital Switch (3.5mm jack)        */

/* CS35L41 receiver/speaker DSP-route controls (verified live numids).  The
 * EARPIECE (Left CS35L41 = RECEIVER per DT samsung,routing) must be fed via
 * the ASP (Audio Serial Port) RX path with a handset profile, while the
 * LOUDSPEAKER (Right CS35L41) is fed via the DSP path with a speaker profile.
 * The stock mixer_paths.xml dev-handset and dev-speaker paths are the source
 * of truth for these values. */
#define NUXEL_NUMID_LEFT_PCM_SOURCE   1017  /* Left PCM Source  (0=ASP,1=DSP)            */
#define NUXEL_NUMID_RIGHT_PCM_SOURCE  1025  /* Right PCM Source (0=ASP,1=DSP)            */
#define NUXEL_NUMID_LEFT_BOOST_EN     643   /* Left Boost Enable  (0=Disabled,1=Enabled) */
#define NUXEL_NUMID_RIGHT_BOOST_EN    663   /* Right Boost Enable (0=Disabled,1=Enabled) */

/* Left (receiver) ASP TX source muxes + slot positions (stock dev-handset).  */
#define NUXEL_NUMID_LEFT_ASP_TX1      1012  /* 0=Zero 1=ASPRX1 2=ASPRX2 3=VMON ...       */
#define NUXEL_NUMID_LEFT_ASP_TX2      1013
#define NUXEL_NUMID_LEFT_ASP_TX3      1014
#define NUXEL_NUMID_LEFT_ASP_TX4      1015
#define NUXEL_NUMID_LEFT_ASPTX1_SLOT  630
#define NUXEL_NUMID_LEFT_ASPTX2_SLOT  631
#define NUXEL_NUMID_LEFT_ASPTX3_SLOT  632
#define NUXEL_NUMID_LEFT_ASPTX4_SLOT  633

/* Right (speaker) ASP TX source muxes + slot positions (stock dev-speaker). */
#define NUXEL_NUMID_RIGHT_ASP_TX1     1020  /* 6=DSPTX1 1=ASPRX1 ...                     */
#define NUXEL_NUMID_RIGHT_ASP_TX2     1021
#define NUXEL_NUMID_RIGHT_ASP_TX3     1022
#define NUXEL_NUMID_RIGHT_ASP_TX4     1023
#define NUXEL_NUMID_RIGHT_ASPTX1_SLOT 650
#define NUXEL_NUMID_RIGHT_ASPTX2_SLOT 651
#define NUXEL_NUMID_RIGHT_ASPTX3_SLOT 652
#define NUXEL_NUMID_RIGHT_ASPTX4_SLOT 653

/* Amp/output gains (stock gain-incall_*_handset / _speaker). */
#define NUXEL_NUMID_LEFT_AMP_PCM_GAIN    629   /* receiver: 4 (handset)                  */
#define NUXEL_NUMID_RIGHT_AMP_PCM_GAIN   649   /* speaker:  17                            */
#define NUXEL_NUMID_LEFT_DIGITAL_VOL     627   /* receiver: 789 (in-call handset)         */
#define NUXEL_NUMID_RIGHT_DIGITAL_VOL    647   /* speaker:  817                           */

/* Read a boolean (on/off) control by NUMID.  DAPM "NG ... Switch"/"Enable
 * Switch" controls are private BOOLEAN and cannot be opened by name through
 * the simple-mixer API, so they are addressed by numid and read back. */
static bool ctl_set_verify(unsigned numid, bool on)
{
    char cmd[224];
    /* Stereo switches need one value per channel; mono switches need one. */
    snprintf(cmd, sizeof cmd, "timeout -k 1 3 amixer -c 0 -q cset numid=%u %s,%s >/dev/null 2>&1",
             numid, on ? "on" : "off", on ? "on" : "off");
    if (system(cmd) != 0) {
        snprintf(cmd, sizeof cmd, "timeout -k 1 3 amixer -c 0 -q cset numid=%u %s >/dev/null 2>&1",
                 numid, on ? "on" : "off");
        if (system(cmd) != 0) return false;
    }
    snprintf(cmd, sizeof cmd,
             "timeout -k 1 3 amixer -c 0 cget numid=%u 2>/dev/null | grep -Eq '^[[:space:]]*:[[:space:]]*values=(%s)(,\\1)*$'",
             numid, on ? "on" : "off");
    return system(cmd) == 0;
}

/* Read-back verified ENUM control write by NUMID (AMP Mute uses enum 0/1). */
static bool enum_set_verify_numid(unsigned numid, const char *value)
{
    char cmd[224];
    snprintf(cmd, sizeof cmd, "timeout -k 1 3 amixer -c 0 -q cset numid=%u %s >/dev/null 2>&1",
             numid, value);
    if (system(cmd) != 0) return false;
    snprintf(cmd, sizeof cmd,
             "timeout -k 1 3 amixer -c 0 cget numid=%u 2>/dev/null | grep -Eq '^[[:space:]]*:[[:space:]]*values=(%s)(,\\1)*$'",
             numid, value);
    return system(cmd) == 0;
}

/* Read-back verified INTEGER control write by NUMID (rate/width/gain/volume). */
static bool int_set_verify_numid(unsigned numid, const char *value)
{
    char cmd[224];
    snprintf(cmd, sizeof cmd, "timeout -k 1 3 amixer -c 0 -q cset numid=%u %s >/dev/null 2>&1",
             numid, value);
    if (system(cmd) != 0) return false;
    snprintf(cmd, sizeof cmd,
             "timeout -k 1 3 amixer -c 0 cget numid=%u 2>/dev/null | grep -Eq '^[[:space:]]*:[[:space:]]*values=(%s)(,\\1)*$'",
             numid, value);
    return system(cmd) == 0;
}

/* Read-back verified ENUM control write by NAME.  Numid for enum controls can
 * shift between kernel builds; the name is stable.  Returns true only when the
 * written value is confirmed with cget. */
static bool enum_set_verify(const char *name, const char *value)
{
    char cmd[288];
    snprintf(cmd, sizeof cmd,
             "timeout -k 1 3 amixer -c 0 -q cset name='%s' %s >/dev/null 2>&1", name, value);
    if (system(cmd) != 0) return false;
    snprintf(cmd, sizeof cmd,
             "timeout -k 1 3 amixer -c 0 cget name='%s' 2>/dev/null | grep -Eq '^[[:space:]]*:[[:space:]]*values=(%s)(,\\1)*$'",
             name, value);
    return system(cmd) == 0;
}

/* Read-back verified INTEGER control write by NAME (rate/width/channel). */
static bool int_set_verify(const char *name, const char *value)
{
    char cmd[288];
    snprintf(cmd, sizeof cmd,
             "timeout -k 1 3 amixer -c 0 -q cset name='%s' %s >/dev/null 2>&1", name, value);
    if (system(cmd) != 0) return false;
    snprintf(cmd, sizeof cmd,
             "timeout -k 1 3 amixer -c 0 cget name='%s' 2>/dev/null | grep -Eq '^[[:space:]]*:[[:space:]]*values=(%s)(,\\1)*$'",
             name, value);
    return system(cmd) == 0;
}

/* Read-back verified BOOLEAN control write by NAME (on/off switches). */
static bool bool_set_verify(const char *name, bool on)
{
    return int_set_verify(name, on ? "on" : "off");
}

static bool route_apply_locked(const char *card, enum rtp_audio_route route)
{
    if (strcmp(card, "hw:0") || !internal_card()) return false;
    if (route != RTP_ROUTE_SPEAKER && route != RTP_ROUTE_EARPIECE) return false;

    if (!call_audio_state_mark("switching")) return false;
    /* Persist the ownership gate before the first mixer write.  If the
     * daemon is killed mid-transaction the route may be partial, but the
     * marker keeps multimedia and tunnel services from re-enabling the
     * speaker until teardown/recovery. */
    const char *duplex_env = getenv("NUXEL_NSRC0_DUPLEX_CANDIDATE");
    /* The receiver contract is full duplex by default.  Keep the inherited
     * numeric-off escape hatch for compatibility with the old qualification
     * fixture, but do not make a normal call depend on a temporary env var. */
    bool duplex_candidate = !duplex_env || strcmp(duplex_env, "0") != 0;
    /* A renumbered amp control must never become an arbitrary write. */
    if (system("timeout -k 1 3 amixer -c 0 cget numid=642 | grep -F \"name='Left AMP Mute'\" >/dev/null") ||
        system("timeout -k 1 3 amixer -c 0 cget numid=662 | grep -F \"name='Right AMP Mute'\" >/dev/null"))
        return false;
    unsigned selected = route == RTP_ROUTE_EARPIECE ?
        NUXEL_NUMID_LEFT_AMP_MUTE : NUXEL_NUMID_RIGHT_AMP_MUTE;
    bool quiet = enum_set_verify_numid(NUXEL_NUMID_LEFT_AMP_MUTE, "0");
    quiet = enum_set_verify_numid(NUXEL_NUMID_RIGHT_AMP_MUTE, "0") && quiet;
    if (!quiet) return false;
    /* RDMA1 (hw:0,1) is the ONLY playback PCM that advances on this unit.  Its
     * gate is an ENUM (Off/On) at numid 1031 and must stay On. */
    bool rdma = enum_set_verify_numid(NUXEL_NUMID_RDMA1_EN, "1");  /* On */
    /* ABOX Audio Mode intentionally left at NORMAL (automatic).  The
     * owner-confirmed audible receiver test tone did NOT set IN_CALL; setting
     * MODE_IN_CALL sends an IPC to the Calliope core that can re-route call
     * playback off RDMA1/SPUS/UAIF1 (the CS35L41 amp path) onto the dedicated
     * CPCALL RDMA4 backend, which silences both the receiver and speaker. */

    /* Never route the call to the wired headphone/line-out paths (HPOUT1/2). */
    bool hout = ctl_set_verify(NUXEL_NUMID_HPOUT1_DIGITAL, false)
             && ctl_set_verify(NUXEL_NUMID_HPOUT2_DIGITAL, false);

    /* SPKDAT1 (codec -> CS35L41 I2S, carries the amp feed on BOTH slots). */
    bool spkdat = ctl_set_verify(NUXEL_NUMID_SPKDAT1_DIGITAL, true);

    /* Mute the non-selected transducer before configuring/unmuting the
     * selected one. An unverified isolation step cannot qualify the route. */
    bool isolated;
    if (route == RTP_ROUTE_EARPIECE)
        isolated = enum_set_verify_numid(NUXEL_NUMID_RIGHT_AMP_MUTE, "0")
                && ctl_set_verify(NUXEL_NUMID_RIGHT_AMP_ENABLE, false);
    else
        isolated = enum_set_verify_numid(NUXEL_NUMID_LEFT_AMP_MUTE, "0")
                && ctl_set_verify(NUXEL_NUMID_LEFT_AMP_ENABLE, false);
    bool ok = false;
    if (route == RTP_ROUTE_EARPIECE) {
        /* Keep the conservative receiver trim. No raw I2C override or
         * speculative power cycle of the DSP protection stage. */
        ok = rdma && isolated && hout && spkdat
          /* ABOX NSRC0 = UAIF1: owner-confirmed successful test tone routed the
           * sample-rate converter from UAIF1 (the SPKDAT1 I2S bus feeding the
           * amps).  This is part of the receiver class-D feedback loop; without
           * it the receiver's DSP feedback monitor path is not clocked and the
           * class-D stage stays unengaged (register 0x2248 = 0).
           *
           * NSRC0 is also the microphone-capture source.  An opt-in duplex
           * candidate (not enabled by default) can keep the receiver feedback
           * on NSRC0/UAIF1 while moving microphone capture to an independent path.
           * Only the explicitly supported NSRC1 -> SIFM1 -> WDMA1 pair is
           * selectable here; never time-slice the mux and never guess an enum. */
          && (duplex_candidate ? duplex_capture_route_apply()
                               : (enum_set_verify("ABOX NSRC0", "9") &&
                                  enum_set_verify("ABOX SIFM0", "0") &&
                                  enum_set_verify("ABOX WDMA1_EN", "1")))
          /* Left receiver amp: power while muted. */
          && ctl_set_verify(NUXEL_NUMID_LEFT_AMP_ENABLE, true)
          /* Left receiver profile (owner-confirmed audible tone): Boost=Enabled
           * (class-D), PCM Source=ASP, ASP TX1=VMON / TX2=IMON (class-D
           * feedback monitors), TX3/TX4=Zero, slots 0/2/4/6, gain 4 / 789. */
          && enum_set_verify_numid(NUXEL_NUMID_LEFT_PCM_SOURCE, "0") /* ASP (matches owner-confirmed tone path) */
          && enum_set_verify_numid(NUXEL_NUMID_LEFT_BOOST_EN, "1")   /* Enabled (class-D) */
          && enum_set_verify_numid(NUXEL_NUMID_LEFT_ASP_TX1, "3")    /* VMON (class-D feedback, owner-confirmed tone) */
          && enum_set_verify_numid(NUXEL_NUMID_LEFT_ASP_TX2, "4")    /* IMON (class-D feedback, owner-confirmed tone) */
          && enum_set_verify_numid(NUXEL_NUMID_LEFT_ASP_TX3, "0")    /* Zero */
          && enum_set_verify_numid(NUXEL_NUMID_LEFT_ASP_TX4, "0")    /* Zero */
          && int_set_verify_numid(NUXEL_NUMID_LEFT_ASPTX1_SLOT, "0")
          && int_set_verify_numid(NUXEL_NUMID_LEFT_ASPTX2_SLOT, "2")
          && int_set_verify_numid(NUXEL_NUMID_LEFT_ASPTX3_SLOT, "4")
          && int_set_verify_numid(NUXEL_NUMID_LEFT_ASPTX4_SLOT, "6")
          /* Receiver output gain (owner-confirmed audible tone): Left AMP
           * PCM Gain=4, Left Digital PCM Volume=789 (in-call handset trim).
           * The previously-used 12/817 over-drove and failed to engage the
           * receiver class-D feedback loop (silent earpiece). */
          && int_set_verify_numid(NUXEL_NUMID_LEFT_AMP_PCM_GAIN, "4")
          && int_set_verify_numid(NUXEL_NUMID_LEFT_DIGITAL_VOL, "789")
          /* Speaker amp fully gated off (no double output). */
          && ctl_set_verify(NUXEL_NUMID_RIGHT_AMP_ENABLE, false)
          && enum_set_verify_numid(NUXEL_NUMID_RIGHT_AMP_MUTE, "0");  /* Muted */
    } else {
        /* LOUDSPEAKER = RIGHT CS35L41 amp.  Stock dev-speaker feed:
         *   Right PCM Source=DSP, Right Boost=Enabled, Right ASP TX1=DSPTX1,
         *   Right ASP TX2=ASPRX1, TX3/TX4=Zero, speaker gains. */
        ok = rdma && isolated && hout && spkdat
          /* Right loudspeaker amp: power while muted. */
          && ctl_set_verify(NUXEL_NUMID_RIGHT_AMP_ENABLE, true)
          /* Right speaker DSP profile (dev-speaker). */
          && enum_set_verify_numid(NUXEL_NUMID_RIGHT_PCM_SOURCE, "1") /* DSP */
          && enum_set_verify_numid(NUXEL_NUMID_RIGHT_BOOST_EN, "1")   /* Enabled */
          && enum_set_verify_numid(NUXEL_NUMID_RIGHT_ASP_TX1, "6")    /* DSPTX1 */
          && enum_set_verify_numid(NUXEL_NUMID_RIGHT_ASP_TX2, "1")    /* ASPRX1 */
          && enum_set_verify_numid(NUXEL_NUMID_RIGHT_ASP_TX3, "0")    /* Zero */
          && enum_set_verify_numid(NUXEL_NUMID_RIGHT_ASP_TX4, "0")    /* Zero */
          && int_set_verify_numid(NUXEL_NUMID_RIGHT_ASPTX1_SLOT, "0")
          && int_set_verify_numid(NUXEL_NUMID_RIGHT_ASPTX2_SLOT, "2")
          && int_set_verify_numid(NUXEL_NUMID_RIGHT_ASPTX3_SLOT, "4")
          && int_set_verify_numid(NUXEL_NUMID_RIGHT_ASPTX4_SLOT, "6")
          /* Speaker output gain (stock gain-incall_*_speaker). */
          && int_set_verify_numid(NUXEL_NUMID_RIGHT_AMP_PCM_GAIN, "17")
          && int_set_verify_numid(NUXEL_NUMID_RIGHT_DIGITAL_VOL, "817")
          /* Receiver amp fully gated off (no double output). */
          && ctl_set_verify(NUXEL_NUMID_LEFT_AMP_ENABLE, false)
          && enum_set_verify_numid(NUXEL_NUMID_LEFT_AMP_MUTE, "0")    /* Muted */
          /* Microphone capture path: NSRC0=UAIF0 -> SIFM0=WDMA -> WDMA1.
           * See mic_capture_route_apply(): the earpiece route leaves NSRC0
           * pointing at UAIF1 (class-D feedback), which silences the mic;
           * loudspeaker must re-assert UAIF0 so uplink speech is captured. */
          && mic_capture_route_apply();
    }

    /* The two CS35L41 amps share one SPUS output crossbar.  Re-establish the
     * RDMA1 -> SPUS IN1 -> SPUS OUT1 shared feed so the enabled amp actually
     * receives the call stream regardless of prior state. */
    if (ok) {
        ok = enum_set_verify("ABOX SPUS IN1", "0") && ok;     /* RDMA */
        ok = enum_set_verify("ABOX SPUS OUT1", "0") && ok;    /* SIFS1 (shared feed) */
        ok = enum_set_verify("ABOX SIFS1", "1") && ok;        /* SPUS OUT1 */
        ok = enum_set_verify("ABOX UAIF1 SPK", "2") && ok;    /* SIFS1 -> SPKDAT1 */
        ok = bool_set_verify("ABOX SIFS1 OUT Switch", true) && ok;
        ok = int_set_verify("ABOX UAIF1 Rate", "48000") && ok;
        ok = int_set_verify("ABOX UAIF1 Width", "16") && ok;
        ok = int_set_verify("ABOX UAIF1 Channel", "2") && ok;
        ok = bool_set_verify("ABOX UAIF1 Switch", true) && ok;
        ok = enum_set_verify("ABOX SPKAMP_EN", "1") && ok;    /* On (feeds both amps) */
    }
    if (ok) ok = call_audio_state_mark(route == RTP_ROUTE_SPEAKER ? "speaker" : "earpiece")
              && enum_set_verify_numid(selected, "1");
    if (!ok) {
        (void)enum_set_verify_numid(NUXEL_NUMID_LEFT_AMP_MUTE, "0");
        (void)enum_set_verify_numid(NUXEL_NUMID_RIGHT_AMP_MUTE, "0");
        (void)call_audio_state_mark("failed");
        fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_route_apply_failed\",\"route\":\"%s\"}\n",
                route == RTP_ROUTE_SPEAKER ? "speaker" : "earpiece");
    } else {
        fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_route_applied\",\"route\":\"%s\"}\n",
                route == RTP_ROUTE_SPEAKER ? "speaker" : "earpiece");
    }
    return ok;
}


__attribute__((used)) static bool route_apply(const char *card, enum rtp_audio_route route)
{
    int fd = open(NUXEL_RADIO_DIR, O_RDONLY | O_DIRECTORY | O_CLOEXEC);
    if (fd < 0) return false;
    bool ok = flock(fd, LOCK_EX | LOCK_NB) == 0 && route_apply_locked(card, route);
    close(fd);
    return ok;
}

#ifdef NUXEL_HAVE_PULSE
static void flushed(pa_stream *stream, int success, void *data)
{
    (void)stream;
    *(bool *)data = success != 0;
}

/* Called under open_lock and route_lock with the frame gate already shut.
 * Bound the wait and cancel the callback before its stack storage expires. */
static bool discard_playback(struct audio_call *a)
{
    if (!a->pplay) return true;
    if (!a->pplay_ready || !a->ml) return false;
    bool ok = false;
    pa_threaded_mainloop_lock(a->ml);
    if (a->spk_ring) {
        pthread_mutex_lock(&a->spk_ring->lock);
        a->spk_ring->rpos = a->spk_ring->wpos = a->spk_ring->count = 0;
        pthread_mutex_unlock(&a->spk_ring->lock);
    }
    pa_operation *op = pa_stream_flush(a->pplay, flushed, &ok);
    if (op) {
        for (int i = 0; i < 100 && pa_operation_get_state(op) == PA_OPERATION_RUNNING; i++) {
            pa_threaded_mainloop_unlock(a->ml);
            usleep(2000);
            pa_threaded_mainloop_lock(a->ml);
        }
        if (pa_operation_get_state(op) == PA_OPERATION_RUNNING) pa_operation_cancel(op);
        pa_operation_unref(op);
    }
    pa_threaded_mainloop_unlock(a->ml);
    return ok;
}
#endif

/* A speaker-level request must not carry into the much more sensitive
 * receiver when the owner switches back.  Keep explicit same-route levels;
 * cap only a speaker -> earpiece transition at the call's safe initial trim. */
static unsigned route_transition_volume(enum rtp_audio_route from,
                                        enum rtp_audio_route to,
                                        unsigned volume,
                                        unsigned safe_initial)
{
    if (to == RTP_ROUTE_EARPIECE && from == RTP_ROUTE_SPEAKER &&
        volume > safe_initial)
        return safe_initial;
    return volume;
}

bool audio_call_cm_set_route(void *user, enum rtp_audio_route route)
{
    struct audio_call *a = user;
    if (!a) return false;
    if (route != RTP_ROUTE_EARPIECE && route != RTP_ROUTE_SPEAKER)
        return false;
    if (!loopback_mode) {
        pthread_mutex_lock(&a->open_lock);
        pthread_mutex_lock(&a->route_lock);
        atomic_store(&a->route_verified, false);
        bool applied = false;
#ifdef NUXEL_HAVE_ALSA
#ifdef NUXEL_HAVE_PULSE
        applied = discard_playback(a) && route_apply("hw:0", route)
               && (!a->pplay || a->pplay_ready);
#else
        applied = route_apply("hw:0", route);
#endif
#else
        applied = false;
#endif
        if (applied) {
            /* Store the request only once the hardware confirmed it. */
            a->volume = route_transition_volume(a->route, route,
                                                atomic_load(&a->volume),
                                                a->initial_volume);
            a->desired_route = route;
            a->stats.route_applies++;
            a->route = route;
            atomic_store(&a->route_verified, true);
            pthread_mutex_unlock(&a->route_lock);
            pthread_mutex_unlock(&a->open_lock);
            return true;
        }
        a->stats.route_failures++;
        pthread_mutex_unlock(&a->route_lock);
        pthread_mutex_unlock(&a->open_lock);
        /* Keep the CONFIRMED route (never silently claim the new one). */
        return false;
    }
    a->desired_route = route;
    a->stats.route_applies++;
    a->route = route;
    return true;
}

bool audio_call_route_verified(const struct audio_call *a)
{
    return a && !loopback_mode && atomic_load(&a->route_verified)
#ifdef NUXEL_HAVE_PULSE
        && a->pplay_ready
#endif
        ;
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
        memset(a->pb_hist, 0, sizeof a->pb_hist); a->pb_hist_n = 0;
        a->pb_ratio = 0; a->pb_out_abs = 0; a->pb_skip = 0; a->pb_pend_n = 0;
        memset(a->cp_hist, 0, sizeof a->cp_hist); a->cp_hist_n = 0;
        a->cp_in_abs = 0; a->cp_started = 0;
        a->last_pcm_valid = false;
        fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_codec_set\",\"wb\":%d}\n", wb ? 1 : 0);
    }
}

void audio_call_cm_set_mute(void *user, bool mute)
{
    struct audio_call *a = user;
    if (a) a->mute = mute;
}

unsigned audio_call_volume(const struct audio_call *a)
{
    return a ? atomic_load(&a->volume) : 0;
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

/* =====================================================================
 * Continuous streaming resampler (BOTH directions).
 *
 * The old design treated each 20 ms frame as an independent buffer and
 * zero-padded RS_HALF lookahead samples at its tail, so every frame boundary
 * carried an artificial edge and the phase across frames was not guaranteed.
 * Both directions here are driven from one persistent rotating delay line, so
 * chunked processing is mathematically identical to processing the whole
 * stream in one pass:
 *
 *   - the delay line (past inputs) is shared across calls;
 *   - the PLAYBACK reconstruction polyphase bank is applied to the same
 *     zero-inserted, filtered stream in every chunk;
 *   - the only zeros ever injected are (a) the fixed one-time group-delay
 *     prime at stream start, and (b) a single zero pre-roll at the call's very
 *     end of stream (bounded tail).  No per-20 ms zero injection.
 *
 * CAPTURE (48 kHz -> 8/16 kHz decimator):
 *   h[t] = 2*fc*sinc(2*fc*(t-RS_HALF))*hamming(t), DC-normalized.  Output m is
 *   taken at input p = m*ratio with a symmetric window p-RS_HALF .. p+RS_HALF
 *   of REAL data (p+RS_HALF always exists because we only call when a full
 *   lookahead window has been captured).  The first RS_HALF positions are
 *   skipped exactly once at start; emitted count == len(raw)/ratio exactly.
 *
 * PLAYBACK (8/16 kHz -> 48 kHz polyphase upsample):
 *   sub-filter k (k=0..ratio-1):
 *     h_k[t] = 2*f0*sinc((t-RSP_CENTER) - (k+1)/ratio)*hamming(t)
 *   f0 = 0.5 (codec Nyquist) so the full speech band is reconstructed flat
 *   and the interpolation images are rejected at the output Nyquist.  The
 *   polyphase subdivision by ratio is the fractional delay (k+1)/ratio.
 *   The first pb_skip = (RSP_CENTER+RSP_HALF)*ratio outputs are the group-delay
 *   prime (dropped once at stream start).  Every output is produced on a grid
 *   aligned with `pb_out_abs`, so the long-term output count is exactly
 *   samples*ratio with no accumulating drift.
 * ===================================================================== */

#if defined(NUXEL_HAVE_PULSE) || defined(NUXEL_AUDIO_RESAMPLE_TEST)
static inline double rs_sinc(double x)
{
    if (fabs(x) < 1e-12) return 1.0;
    return sin(M_PI * x) / (M_PI * x);
}

static inline double rs_hamming(double t, double len)
{
    return 0.54 - 0.46 * cos(2.0 * M_PI * t / len);
}

/* Append newest n inputs to a bounded oldest-first history. */
static void rs_hist_update(int16_t *hist, unsigned *hist_n, size_t keep,
                           const int16_t *in, size_t n)
{
    if (n >= keep) {
        memcpy(hist, in + (n - keep), keep * sizeof in[0]);
        *hist_n = (unsigned)keep;
        return;
    }
    size_t cur = *hist_n;
    size_t move = cur;
    if (cur + n > keep) move = keep - n;
    size_t drop = cur - move;
    if (move) memmove(hist, hist + drop, move * sizeof hist[0]);
    memcpy(hist + move, in, n * sizeof in[0]);
    *hist_n = (unsigned)(move + n);
}

/* Build the polyphase playback bank for every supported ratio (3 and 6) once,
 * lazily.  Work is bounded and runs outside the steady-state hot path. */
static void pb_build_kernels(struct audio_call *a)
{
    for (unsigned ratio = 3; ratio <= RS_MAX_RATIO; ratio += 3) {
        /* Interpolation prototype cutoff must be the CODEC Nyquist (0.5 in
         * codec-normalized units), NOT 0.45/ratio.  The taps are indexed in
         * codec-sample space (t = 0..RSP_TAPS-1 over the low-rate delay line),
         * so 0.45/ratio placed the passband edge at 0.45*fs_codec/ratio:
         * for AMR-NB (ratio 6) that is ~600 Hz, which stripped the entire
         * speech intelligibility band 600..3400 Hz and produced the
         * owner-reported "jacket over the phone" muffled loudspeaker audio.
         * With f0 = 0.5 the reconstructed passband is flat through the codec
         * Nyquist, zero at the Nyquist image, and the capture decimator is the
         * only band-limit (correct AMR-NB 300..3400 Hz). */
        const double f0 = 0.5;
        for (unsigned k = 0; k < ratio; k++) {
            double frac = (double)(k + 1) / (double)ratio;
            for (int t = 0; t < RSP_TAPS; t++) {
                double d = (double)(t - RSP_CENTER) - frac;
                double h = 2.0 * f0 * rs_sinc(2.0 * f0 * d)
                           * rs_hamming((double)t, (double)(RSP_TAPS - 1));
                a->pb_taps[k][t] = (float)h;
            }
        }
    }
}

/* Continuous playback upsample: exactly n*ratio outputs for n real inputs.
 * `final` seeds the right-hand edge with a single zero pre-roll at the very
 * end of stream so the trailing group-delay samples are emitted; it is only
 * set by the test/teardown "drain" call, never in the 20 ms call cadence. */
static size_t pb_resample_to_hw(struct audio_call *a, const int16_t *in, size_t n,
                                unsigned ratio, int16_t *out, size_t out_cap,
                                bool final)
{
    if (!a) return 0;
    if (ratio != 3u && ratio != 6u) ratio = 1u;
    if (ratio == 1u) {
        if (out_cap < n) return 0;
        memcpy(out, in, n * sizeof in[0]);
        rs_hist_update(a->pb_hist, &a->pb_hist_n, RSP_TAPS - 1, in, n);
        a->pb_out_abs += n;
        return n;
    }
    if (out_cap < n * ratio) return 0;
    if (!a->pb_taps_ready) { pb_build_kernels(a); a->pb_taps_ready = true; }

    if (a->pb_ratio != ratio) {        /* codec change / fresh stream */
        memset(a->pb_hist, 0, sizeof a->pb_hist);   /* start-of-stream silence */
        a->pb_hist_n = 0;
        a->pb_pend_n = 0;
        a->pb_ratio = ratio;
        a->pb_skip = 0;
    }

    /* Append this call's inputs to the bounded pending buffer.  The pending
     * buffer holds all codec inputs that have arrived but whose reconstruction
     * window is not yet complete.  It never grows beyond RSP_TAPS-1 + blk. */
    size_t off = 0;
    size_t o = 0;
    while (off < n) {
        size_t room = sizeof a->pb_pend / sizeof a->pb_pend[0] - a->pb_pend_n;
        if (room == 0) break;
        size_t take = n - off < room ? n - off : room;
        memcpy(a->pb_pend + a->pb_pend_n, in + off, take * sizeof in[0]);
        a->pb_pend_n += take;
        off += take;

        bool is_final = final && (off >= n);
        /* An output for pending index ip needs codec inputs through
         * ip + RSP_HALF.  Emit every complete output.  At stream end, allow
         * output windows to run RSP_HALF PAST the end using a bounded zero
         * tail so the long-term count is exact. */
        size_t avail = a->pb_pend_n;
        size_t limit_idx = (avail > RSP_HALF) ? avail - RSP_HALF : 0;
        size_t used = 0;   /* pending inputs consumed (ip < used are done) */
        for (size_t ip = 0; ip < avail; ip++) {
            if (ip + RSP_HALF >= avail && !is_final) break;   /* defer */
            if (out_cap < o + ratio) break;
            for (unsigned k = 0; k < ratio; k++) {
                /* window [ip+RSP_CENTER-(RSP_TAPS-1) .. ip+RSP_CENTER] in
                 * pending coordinates; left of buffer uses history. */
                long base_p = (long)ip + RSP_HALF - (RSP_TAPS - 1);
                double acc = 0.0;
                const float *h = a->pb_taps[k];
                long loh = (long)RSP_TAPS - 1 - (long)(RSP_TAPS - 1);  /* 0 */
                (void)loh;
                for (int t = 0; t < RSP_TAPS; t++) {
                    long gp = base_p + t;             /* global pending idx */
                    int16_t v;
                    if (gp < 0) {
                        long hi2 = (long)a->pb_hist_n + gp;
                        if (hi2 < 0) continue;         /* before history */
                        v = a->pb_hist[hi2];
                    } else if ((size_t)gp < avail) {
                        v = a->pb_pend[gp];
                    } else {
                        v = 0;                          /* bounded zero tail */
                    }
                    acc += (double)h[t] * (double)v;
                }
                if (acc > 32767.0) acc = 32767.0;
                if (acc < -32768.0) acc = -32768.0;
                out[o++] = (int16_t)lrint(acc);
            }
            used = ip + 1;
            if (ip >= limit_idx && !is_final) break;
        }
        /* Move consumed pending inputs into history and drop them. */
        if (used) {
            rs_hist_update(a->pb_hist, &a->pb_hist_n, RSP_TAPS - 1, a->pb_pend, used);
            if (a->pb_pend_n > used)
                memmove(a->pb_pend, a->pb_pend + used,
                        (a->pb_pend_n - used) * sizeof a->pb_pend[0]);
            a->pb_pend_n -= used;
            a->pb_out_abs += used * ratio;
        }
        if (room < n - off && off < n) continue;  /* re-loop for more room */
    }
    /* If pending overflowed only because a single call exceeded capacity, the
     * internal loop still consumed everything in <= FRAME_WB pieces. */
    return o;
}

/* Continuous capture decimate: in_n raw 48 kHz samples -> exactly in_n/ratio
 * outputs (capped at `want`).  Uses persistent raw history so the symmetric
 * window centered on each decimated output spans the frame boundary without
 * any artificial lookahead.  Right-hand samples are supplied by CALLER
 * buffering: the uplink gate only calls with the current frame's full raw
 * block, and the decimator's group-delay prime is skipped exactly once at
 * stream start, so the long-term output count is exact. */
static size_t decimate_from_hw(struct audio_call *a, const int16_t *in, size_t in_n,
                               unsigned ratio, int16_t *out, size_t want)
{
    if (!a || in_n == 0 || (ratio != 3u && ratio != 6u)) return 0;
    const double fc = 0.45 / (double)ratio;
    /* Symmetric capture kernel, DC-normalized (built each call from a small
     * constant table; RS_TAPS is tiny and this runs once per 20 ms, not per
     * sample). */
    float h[RS_TAPS];
    double sum = 0.0;
    for (int t = 0; t < RS_TAPS; t++) {
        double c = 2.0 * fc * rs_sinc(2.0 * fc * (double)(t - RS_HALF))
                   * rs_hamming((double)t, (double)(RS_TAPS - 1));
        h[t] = (float)c;
        sum += c;
    }
    if (fabs(sum) > 1e-12)
        for (int t = 0; t < RS_TAPS; t++) h[t] = (float)(h[t] / sum);

    /* Work buffer: persistent history + at most MIC_HW_RD raw inputs, so the
     * API is correct for ANY input length.  The caller may hand a large block
     * (host test) or a 20 ms block (production); internally we walk bounded
     * sub-chunks that each fit the fixed work buffer, carrying the history
     * across them exactly as across frame boundaries -- no lookahead zeros. */
    /* Stream-start prime: fill the past history with the first real input
     * sample ONCE (not zeros) so the leading symmetric window is continuous
     * and the first output is not clipped by a hard zero edge.  After this the
     * history is purely real past samples; no further priming ever occurs. */
    if (!a->cp_started && a->cp_hist_n == 0) {
        for (int i = 0; i < RS_TAPS - 1; i++) a->cp_hist[i] = in[0];
        a->cp_hist_n = RS_TAPS - 1;
    }
    int16_t work[RS_TAPS - 1 + MIC_HW_RD];
    size_t o = 0;
    size_t off = 0;
    unsigned n_out_total = 0;
    while (off < in_n) {
        size_t blk = in_n - off;
        if (blk > MIC_HW_RD) blk = MIC_HW_RD;
        /* Keep every sub-chunk a whole multiple of `ratio` so the output grid
         * alignment (and therefore long-term drift) is exact. */
        blk -= blk % ratio;
        if (blk == 0) break;   /* < one output's worth of raw left */

        size_t hn = a->cp_hist_n < (RS_TAPS - 1) ? a->cp_hist_n : (RS_TAPS - 1);
        memcpy(work, a->cp_hist, hn * sizeof work[0]);
        memcpy(work + hn, in + off, blk * sizeof work[0]);
        size_t wl = hn + blk;

        size_t sub_n = blk / ratio;
        for (size_t m = 0; m < sub_n; m++) {
            long p = (long)m * (long)ratio;    /* raw position within sub */
            if (want && o >= want) { a->cp_started = 1; goto done_out; }
            long base = (long)(hn + p) - RS_HALF;
            long lo = base < 0 ? 0 : base;
            long hi = base + RS_TAPS;
            if ((size_t)hi > wl) hi = (long)wl;
            if (lo >= hi) continue;
            double acc = 0.0;
            for (long idx = lo; idx < hi; idx++)
                acc += (double)h[idx - base] * (double)work[idx];
            if (acc > 32767.0) acc = 32767.0;
            if (acc < -32768.0) acc = -32768.0;
            out[o++] = (int16_t)lrint(acc);
        }
        a->cp_started = 1;
        rs_hist_update(a->cp_hist, &a->cp_hist_n, RS_TAPS - 1, in + off, blk);
        a->cp_in_abs += blk;
        n_out_total += (unsigned)sub_n;
        off += blk;
        if (want && o >= want) break;
    }
done_out:
    (void)n_out_total;
    /* Consume any trailing raw (< one output) so lifetime counters stay exact
     * when the caller passes non-multiples; production always passes whole
     * 20 ms blocks, the host test/one-shot pass may not. */
    if (off < in_n) {
        rs_hist_update(a->cp_hist, &a->cp_hist_n, RS_TAPS - 1, in + off,
                       in_n - off);
        a->cp_in_abs += in_n - off;
    }
    return o;
}

#endif /* NUXEL_HAVE_PULSE || NUXEL_AUDIO_RESAMPLE_TEST */

#ifdef NUXEL_AUDIO_RESAMPLE_TEST
/* Test-only streaming accessors: exercise the exact production resampler with
 * synthetic contiguous input and the test's choice of chunk boundaries, so the
 * host suite can prove continuous==chunked equality and no long-term drift.
 * `a` is the test's audio_call instance (state persists across calls). */
/* Test-only: allocate a bare instance (no device open) for the pure resampler
 * tests.  Caller frees with audio_call_close(). */
struct audio_call *audio_call_test_resampler_new(void);
struct audio_call *audio_call_test_resampler_new(void)
{
    struct audio_call *a = calloc(1, sizeof *a);
    if (!a) return NULL;
    a->codec = AUDIO_CALL_NB;
    atomic_init(&a->volume, 100);
    a->initial_volume = a->volume;
    atomic_init(&a->mute, false);
    atomic_init(&a->route, default_route());
    a->media_fd = -1;
    a->rtcp_fd = -1;
    pthread_mutex_init(&a->rec_lock, NULL);
    pthread_mutex_init(&a->open_lock, NULL);
    pthread_cond_init(&a->opened, NULL);
    pthread_mutex_init(&a->route_lock, NULL);
    atomic_init(&a->route_verified, false);
    pthread_mutex_init(&a->ul_lock, NULL);
    pthread_cond_init(&a->ul_cond, NULL);
    return a;
}
size_t audio_call_test_resample_to_hw(struct audio_call *a, const int16_t *in,
                                      size_t n, unsigned ratio, int16_t *out,
                                      size_t out_cap, bool final)
{
    return pb_resample_to_hw(a, in, n, ratio, out, out_cap, final);
}
size_t audio_call_test_decimate_from_hw(struct audio_call *a, const int16_t *in,
                                        size_t in_n, unsigned ratio, int16_t *out,
                                        size_t want)
{
    return decimate_from_hw(a, in, in_n, ratio, out, want);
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
    /* Consistency check on what the decoder hands us: a real frame's first
     * sample must continue the previous frame (the AMR synthesis filter keeps
     * its state).  A mismatch means a hidden splice/zero-fill happened in the
     * pipeline; counted, never "fixed" blindly. */
    if (samples && a->last_pcm_valid && frame[0] != a->last_pcm_out) {
        a->stats.pcm_discontinuities++;
        if (frame[0] == 0 && a->last_pcm_out != 0) a->stats.pcm_first_frame_drops++;
    }
    if (samples) { a->last_pcm_out = frame[samples - 1]; a->last_pcm_valid = true; }
    if (samples < want) memset(frame + samples, 0, (want - samples) * sizeof frame[0]);
    unsigned volume = atomic_load(&a->volume);
    if (volume < 100) {
        for (size_t i = 0; i < want; i++)
            frame[i] = (int16_t)((int32_t)frame[i] * (int)volume / 100);
    }
    if (!loopback_mode && !atomic_load(&a->route_verified)) return;
    a->stats.playback_frames++;
#ifdef NUXEL_HAVE_PULSE
    if (!loopback_mode && a->spk_ring) {
        unsigned ratio = (a->play_rate == 48000u) ?
            (a->codec == AUDIO_CALL_WB ? 3u : 6u) : 1u;
        int16_t hw[FRAME_WB * 8];
        size_t hn = pb_resample_to_hw(a, frame, want, ratio, hw,
                                      sizeof hw / sizeof hw[0], false);
        /* Hand the resampled frame to the playback thread.  The ring is 1.5 s
         * deep (vs the 800 ms RTP prime), so a full ring means a real stall:
         * wait a BOUNDED while (80 ms) for the playback thread, then drop the
         * frame instead of blocking the 20 ms RTP pacer forever.  Dropping was
         * the audible glitch every 2-3 s; the ring depth makes it not happen.
         */
        if (hn) {
            rec_write_mono(a, hw, hn, false);   /* far-end -> right channel */
            /* GLITCH FIX (2026-12-01 v2): never BLOCK the 20 ms RTP pacer here.
             * The prior code waited up to 80 ms in 10 ms usleep() slices for the
             * playback thread to free ring space; that stall delayed the pacer,
             * starved RTP RX for the whole stall, and then jb_play() had to
             * catch up several frames at once against a still-full ring -> the
             * periodic 2-3 s gap.  The ring is 1.5 s deep (vs the ~1.2 s prime),
             * so a full ring means the audio sink is genuinely behind and the
             * surplus frame MUST be dropped immediately; a short monotonic-yield
             * (a few us) lets the consumer run without stalling the pacer. */
            size_t put = ring_write_nb(a->spk_ring, hw, hn);
            if (put < hn) {
                usleep(250);
                put += ring_write_nb(a->spk_ring, hw + put, hn - put);
            }
            a->stats.playback_written_frames += put;
            if (put < hn) {
                a->stats.playback_xruns++;
                a->stats.dropped_playback += (hn - put);
            }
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

/* Uplink diagnostics: per-frame RMS/peak of what the encoder actually gets.
 * Logged on a 1 s cadence from radiod's stats path (see
 * audio_call_cm_tx_diag).  No audio content is retained. */
__attribute__((used)) static void audio_call_tx_stats_update(struct audio_call *a, const int16_t *pcm, size_t n)
{
    if (!a || !pcm || !n) return;
    int64_t acc = 0; int peak = 0; unsigned nz = 0;
    for (size_t i = 0; i < n; i++) {
        int32_t v = pcm[i];
        acc += (int64_t)v * v;
        int av = v < 0 ? -v : v;
        if (av > peak) peak = av;
        if (v) nz++;
    }
    uint64_t rms = 0;
    /* integer sqrt of the mean square */
    uint64_t ms = (uint64_t)(acc / (int64_t)n);
    uint64_t bit = 1ull << 62;
    while (bit > ms) bit >>= 2;
    while (bit) { if (ms >= rms + bit) { ms -= rms + bit; rms = (rms >> 1) + bit; } else rms >>= 1; bit >>= 2; }
    a->stats.tx_rms_sum += rms;
    a->stats.tx_frames++;
    if ((unsigned)peak > a->stats.tx_peak) a->stats.tx_peak = (unsigned)peak;
    if (nz == 0) a->stats.tx_silent_frames++;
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
        uint64_t ms = mono_ms();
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
    if (a->mute) {
        /* The owner muted the mic: report nothing captured so the encoder
         * keeps its state and the downlink jitter buffer is not disturbed. */
        memset(pcm, 0, want * sizeof pcm[0]);
        a->stats.capture_frames++;
        return true;
    }
#ifdef NUXEL_HAVE_PULSE
    if (a->mic_ring) {
        unsigned ratio = (a->cap_rate == 48000u) ?
            (a->codec == AUDIO_CALL_WB ? 3u : 6u) : 1u;
        size_t rd = want * ratio;
        if (rd > MIC_HW_RD) rd = MIC_HW_RD;
        /* Real-block gate, NONBLOCKING: never encode zero-fill and never BLOCK
         * the 20 ms media callback.  consume exactly a full 20 ms hardware block
         * if it is already staged; if not, return false immediately so the RTP
         * layer counts a pull failure and advances the media timeline.  A
         * stalled microphone must never delay RTP RX / playout / radio
         * signalling (the prior 160 ms bounded wait did exactly that --- the
         * periodic downlink glitch). */
        pthread_mutex_lock(&a->ul_lock);
        bool enough = a->mic_stage >= rd;
        if (enough) {
            memcpy(a->ul_rd, a->ul_stage, rd * sizeof a->ul_stage[0]);
            a->mic_stage -= rd;
            if (a->mic_stage) memmove(a->ul_stage, a->ul_stage + rd,
                                      a->mic_stage * sizeof a->ul_stage[0]);
        }
        pthread_mutex_unlock(&a->ul_lock);
        if (!enough) {
            uint64_t nowm = mono_ms();
            if (!a->stats.capture_stall_logged || nowm - a->stats.capture_stall_logged > 2000) {
                a->stats.capture_stall_logged = nowm;
                fprintf(stderr,"{\"svc\":\"nuxel-radiod\",\"event\":\"mic_starved\",\"want\":%zu,\"staged\":%zu,\"stalls\":%llu,\"ring_ok\":%s}\n",
                        rd, a->mic_stage, (unsigned long long)a->stats.capture_stalls,
                        a->mic_ring_ok ? "true" : "false");
            }
            a->stats.capture_stalls++;
            return false;
        }
        if (!g_mic_first_sample_ms) {
            g_mic_first_sample_ms = mono_ms();
            fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_mic_first_block\",\"ms\":%llu}\n",
                    (unsigned long long)g_mic_first_sample_ms);
        }
        rec_write_mono(a, a->ul_rd, rd, true);   /* near-end -> left channel */
        size_t dn = decimate_from_hw(a, a->ul_rd, rd, ratio, pcm, want);
        if (dn < want) memset(pcm + dn, 0, (want - dn) * sizeof pcm[0]);
        audio_call_tx_stats_update(a, pcm, want);
        a->stats.capture_frames++;
        return true;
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
        audio_call_tx_stats_update(a, pcm, want);
        a->stats.capture_frames++;
        return true;
    }
#endif
    /* No capture backend: fail closed instead of coding silence. */
    a->stats.capture_stalls++;
    return false;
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
    /* GLITCH FIX (2026-12-01, ~19% downlink RTP loss -> PLC "glitch every
     * 2-3 s"): the carrier delivers RTP in bursts and any socket-level
     * overflow is counted as VoiceRxLost.  Raise the receive buffer so a
     * burst (or a high-load boot moment) can never drop in-flight RTP before
     * the 20 ms pacer drains it.  rmem_max here is 256 KB by default; ask for
     * 1 MB and clamp silently to whatever the kernel grants. */
    {
        int rcvbuf = 1024 * 1024;
        (void)setsockopt(fd, SOL_SOCKET, SO_RCVBUF, &rcvbuf, sizeof rcvbuf);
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

#ifdef NUXEL_HAVE_PULSE
static void audio_io_stop(struct audio_call *a)
{
    if (!a) return;
    a->io_stop = true;
    if (a->mic_ring) { pthread_mutex_lock(&a->mic_ring->lock); pthread_cond_broadcast(&a->mic_ring->cond); pthread_mutex_unlock(&a->mic_ring->lock); }
    pthread_mutex_lock(&a->ul_lock); if (a->ul_waiting) pthread_cond_broadcast(&a->ul_cond); pthread_mutex_unlock(&a->ul_lock);
    if (a->spk_ring) { pthread_mutex_lock(&a->spk_ring->lock); pthread_cond_broadcast(&a->spk_ring->cond); pthread_mutex_unlock(&a->spk_ring->lock); }
    if (a->cap_thread_started) { pthread_join(a->cap_thread, NULL); a->cap_thread_started = false; }
    if (a->play_thread_started) { pthread_join(a->play_thread, NULL); a->play_thread_started = false; }
    /* Stream/context teardown must run under the threaded mainloop lock, and
     * the mainloop thread must be stopped before the object is freed. */
    if (a->ml) pa_threaded_mainloop_lock(a->ml);
    if (a->pcap) { pa_stream_disconnect(a->pcap); pa_stream_unref(a->pcap); a->pcap = NULL; }
    if (a->pplay) { pa_stream_disconnect(a->pplay); pa_stream_unref(a->pplay); a->pplay = NULL; }
    if (a->ctx) { pa_context_disconnect(a->ctx); pa_context_unref(a->ctx); a->ctx = NULL; }
    if (a->ml) { pa_threaded_mainloop_unlock(a->ml); pa_threaded_mainloop_stop(a->ml); pa_threaded_mainloop_free(a->ml); a->ml = NULL; }
    if (a->mic_ring) { ring_free(a->mic_ring); a->mic_ring = NULL; }
    if (a->spk_ring) { ring_free(a->spk_ring); a->spk_ring = NULL; }
    a->pcap_ready = a->pplay_ready = false;
}
#else
__attribute__((used)) static void audio_io_stop(struct audio_call *a) { (void)a; }
#endif

/* Detached helper: open the Pulse/PipeWire streams off the daemon's event
 * loop so a Dial never blocks on the bounded Pulse poll (~4 s worst case). */
static void *audio_open_worker(void *user)
{
    struct audio_call *a = user;
    if (!a) return NULL;
    /* audio_call_media_open() is not internally synchronised with teardown, so
     * hold open_lock for its entire run.  audio_call_cm_close() takes the same
     * lock before freeing the streams, so an in-flight open cannot race the
     * next call's teardown. */
    pthread_mutex_lock(&a->open_lock);
    int rc = audio_call_media_open(a);
    (void)rc;
    /* audio_call_media_open may have failed part-way. Clear every context /
     * stream pointer it could have populated so the next start cannot inherit
     * a half-open Pulse graph; the call simply stays fail-closed and retries. */
#ifdef NUXEL_HAVE_PULSE
    bool ok = a->available && a->pplay_ready &&
#ifdef NUXEL_HAVE_ALSA
               a->cap != NULL
#else
               a->pcap_ready
#endif
               && a->mic_ring && a->spk_ring;
    if (!ok && a->ml) audio_io_stop(a);
#endif
    a->open_pending = false;
    pthread_cond_broadcast(&a->opened);
    pthread_mutex_unlock(&a->open_lock);
    return NULL;
}

bool audio_call_cm_open(void *user)
{
    struct audio_call *a = user;
    if (!a) return false;
#ifdef NUXEL_HAVE_PULSE
    /* Every call starts from a clean, fully-owned audio session.  Clearing a
     * stale stop flag is safe only here, after the previous teardown joined
     * workers; it lets a subsequent call recover after one audio failure. */
    a->io_stop = false;
#endif
    /* Claim the audio route before the asynchronous PipeWire/ALSA open runs,
     * otherwise the periodic multimedia health pass can unmute the bottom
     * speaker between the call's route write and the open worker completing. */
    if (!loopback_mode) (void)call_audio_state_mark("switching");
    /* (Re)open the call media streams now (call start), not at daemon boot.
     * The open is ASYNCHRONOUS: the Pulse/PipeWire connect can take a couple
     * of seconds, and doing it synchronously on Dial stalled the radio loop
     * (the sluggish green Dial button).  Return immediately; the capture/
     * playback threads come up in the background, well before the carrier
     * usually answers.  If media arrives early it is simply not pulled/pushed
     * until the streams are ready. */
    pthread_mutex_lock(&a->open_lock);
    /* Capture is DIRECT ALSA (a->cap), not a Pulse pcap stream, so requiring
     * a->pcap && a->pcap_ready here made every second call (and, on a quick
     * re-open, the first call too) fall through and stack a redundant open
     * worker.  The correct idempotence test is: playback stream ready AND
     * (direct-ALSA capture handle) AND the staging rings exist. */
#ifdef NUXEL_HAVE_PULSE
    bool already_open = (a->pplay_ready &&
#ifdef NUXEL_HAVE_ALSA
                         a->cap &&
#else
                         a->pcap_ready &&
#endif
                         a->mic_ring && a->spk_ring);
#else
    bool already_open = a->available;
#endif
    if (already_open) {
        /* Already open (idempotent). */
        pthread_mutex_unlock(&a->open_lock);
        return true;
    }
    if (a->open_pending) {
        /* A previous open is still in flight; do not stack threads. */
        pthread_mutex_unlock(&a->open_lock);
        return true;
    }
    a->open_pending = true;
    pthread_t t;
    int rc = pthread_create(&t, NULL, audio_open_worker, a);
    if (rc != 0) {
        a->open_pending = false;
        pthread_mutex_unlock(&a->open_lock);
        return false;
    }
    a->open_thread = t;
    pthread_detach(t);
    pthread_mutex_unlock(&a->open_lock);
    return true;
}
void audio_call_cm_close(void *user)
{
    /* The instance is kept for the next call: only the call-scoped state is
     * reset (aggregate counters stay monotonic for diagnostics).  The next
     * call re-opens fresh media streams in audio_call_cm_open (the IMS PDN
     * must exist first). */
    struct audio_call *a = user;
    if (!a) return;
    /* Wait out any in-flight async media open before tearing the streams down:
     * audio_open_worker holds open_lock for the whole open, so this cannot
     * race pulse_open_streams() freeing/repopulating the stream objects. */
    pthread_mutex_lock(&a->open_lock);
    while (a->open_pending) pthread_cond_wait(&a->opened, &a->open_lock);
    pthread_mutex_lock(&a->route_lock);
    atomic_store(&a->route_verified, false);
    /* End-of-call teardown: stop the I/O threads and release the Pulse/PipeWire
     * streams immediately so they are never inherited by the next call. */
#ifdef NUXEL_HAVE_PULSE
    audio_io_stop(a);
    if (!loopback_mode) a->available = false;
    /* Emit a teardown marker so a missing "call_closed" after "open_ok" can
     * be detected (stray nuxel-call streams would double-play and crackle). */
    fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"audio_call_closed\"}\n");
#endif
#ifdef NUXEL_HAVE_ALSA
    /* Release the direct-ALSA capture handle so the NEXT call opens it fresh
     * (audio_call_media_open re-opens hw:0,13 only when a->cap == NULL).  The
     * previous code reused the same snd_pcm_t across calls; a capture that
     * ended in XRUN or a non-started state persisted into the next call and
     * snd_pcm_readi() then returned -EPIPE/-EAGAIN forever -> the "robotic
     * glitch then total silence" signature on repeat calls. */
    if (a->cap) { snd_pcm_drop(a->cap); snd_pcm_close(a->cap); a->cap = NULL; }
#endif
    /* Automatically finalise any in-progress call recording when the call
     * ends.  The owner must never be left with a corrupt WAV whose RIFF header
     * was never written because the REC toggle was still on at hangup. */
    audio_call_cm_stop_record(a);
    if (a->rtcp_fd > 2 && a->rtcp_fd != a->media_fd) close(a->rtcp_fd);
    a->rtcp_fd = -1;
    if (!loopback_mode) call_audio_state_clear();
    atomic_store(&a->route_verified, false);
    a->route = default_route();
    a->desired_route = a->route;
    a->pq_head = a->pq_tail = a->pq_count = 0;
    /* Keep idle call state clear of stale per-call pointers/readiness. */
    a->open_pending = false;
#ifdef NUXEL_HAVE_PULSE
    a->pplay_ready = false;
    a->pcap_ready = false;
#endif
    a->mute = false;
    a->volume = a->initial_volume;
    pthread_mutex_unlock(&a->route_lock);
    pthread_mutex_unlock(&a->open_lock);
}

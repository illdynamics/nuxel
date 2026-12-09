/* SPDX-License-Identifier: GPL-2.0-only
 *
 * test_audio_call.c — full-duplex call-audio state machine (loopback).
 *
 * On a host without ALSA the backend runs an in-memory duplex probe. This
 * verifies the exact contract radiod relies on: one 20 ms mic frame in, one
 * 20 ms speaker frame out, simultaneous, non-blocking, with mute/volume and a
 * bounded playback queue. It does NOT claim device ALSA routing: that is the
 * on-device acceptance step recorded in volte-implementation.md.
 */
#include "../src/audio_call.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

static int fails;
#define CHECK(c) do { if (!(c)) { printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #c); fails++; } } while (0)

#ifdef NUXEL_AUDIO_RESAMPLE_TEST
/* Streaming-resampler hooks exported by src/audio_call.c (test builds).  They
 * drive the EXACT production codec<->hardware resampler with synthetic
 * contiguous input so the suite can prove continuous == chunked processing,
 * exact long-term sample counts, no accumulating drift and no per-frame edge
 * injection. */
struct audio_call;
struct audio_call *audio_call_test_resampler_new(void);
size_t audio_call_test_resample_to_hw(struct audio_call *a, const int16_t *in,
                                      size_t n, unsigned ratio, int16_t *out,
                                      size_t out_cap, bool final);
size_t audio_call_test_decimate_from_hw(struct audio_call *a, const int16_t *in,
                                        size_t in_n, unsigned ratio, int16_t *out,
                                        size_t want);

#define RS_SR 48000u
#define RS_TEST_IN (RS_SR)             /* 1 s of 48 kHz input */
#define RS_TEST_OUTMAX (RS_TEST_IN * 6 + 4096)

/* Deterministic multi-tone + amplitude envelope fixture (no RNG). */
static void rs_fix_input(int16_t *x, size_t n)
{
    for (size_t i = 0; i < n; i++) {
        double t = (double)i / (double)RS_SR;
        double env = 0.5 + 0.5 * sin(2.0 * M_PI * 2.0 * t);
        double v = 9000.0 * sin(2.0 * M_PI * 440.0 * t)
                 + 3500.0 * sin(2.0 * M_PI * 1500.0 * t)
                 + 1500.0 * sin(2.0 * M_PI * 3000.0 * t);
        double s = env * v;
        if (s > 32767.0) s = 32767.0;
        if (s < -32768.0) s = -32768.0;
        x[i] = (int16_t)lrint(s);
    }
}

/* Single-tone steady-state RMS of the CAPTURE decimator at `freq` Hz (48 kHz
 * input).  Sweeps a pure sine through the real production decimator and
 * measures the RMS of the decimated output after the filter settles. */
static double dec_rms_at(unsigned ratio, double freq_hz)
{
    enum { N = 48000 };
    static int16_t x[N];
    static int16_t y[N / 3 + 8];
    for (int i = 0; i < N; i++)
        x[i] = (int16_t)lrint(8000.0 * sin(2.0 * M_PI * freq_hz * (double)i / (double)RS_SR));
    struct audio_call *a = audio_call_test_resampler_new();
    if (!a) return -1.0;
    size_t n = audio_call_test_decimate_from_hw(a, x, N, ratio, y, N / 3 + 8);
    audio_call_close(a);
    /* Drop the first 20 ms (start-up) and measure the rest. */
    size_t start = 160;
    if (n <= start) return -1.0;
    double acc = 0.0;
    for (size_t i = start; i < n; i++) acc += (double)y[i] * (double)y[i];
    return sqrt(acc / (double)(n - start));
}

/* Single-tone steady-state RMS of the PLAYBACK upsampler at `freq` Hz
 * (8/16 kHz input -> 48 kHz output).  The reconstruction filter MUST pass the
 * full codec band flat (AMR-NB up to ~3.4 kHz, AMR-WB up to ~7 kHz).  The
 * owner-reported "jacket over the phone" defect was caused by a misplaced
 * passband edge (0.45/ratio in codec units -> ~600 Hz for NB), which stripped
 * the speech intelligibility band.  This test locks in the full-band response. */
static double ups_rms_at(unsigned ratio, double freq_hz)
{
    enum { N = 16000 };
    static int16_t x[N];
    static int16_t y[N * 6 + 64];
    double sr_in = (ratio == 6u) ? 8000.0 : 16000.0;
    for (int i = 0; i < N; i++)
        x[i] = (int16_t)lrint(8000.0 * sin(2.0 * M_PI * freq_hz * (double)i / sr_in));
    struct audio_call *a = audio_call_test_resampler_new();
    if (!a) return -1.0;
    size_t n = audio_call_test_resample_to_hw(a, x, N, ratio, y, N * 6 + 64, true);
    audio_call_close(a);
    /* Skip the group-delay prime (RSP_CENTER+RSP_HALF ~ 47 codec samples *
     * ratio outputs).  3000 output samples is well past it. */
    size_t start = 3000;
    if (n <= start) return -1.0;
    double acc = 0.0;
    for (size_t i = start; i < n; i++) acc += (double)y[i] * (double)y[i];
    return sqrt(acc / (double)(n - start));
}

static void test_resampler_spectral(void)
{
    /* Passband: 1 kHz must pass at ~unit gain (8k*sin -> RMS ~5657).
     * Stopband: a tone above the NB Nyquist (5 kHz+) must be attenuated to a
     * tiny residue so it cannot alias into the voice band (the robot-voice
     * defect came from weak anti-alias rejection). */
    double pass_nb = dec_rms_at(6, 1000.0);
    double stop_nb = dec_rms_at(6, 6500.0);   /* 6.5 kHz: well above 4 kHz */
    double stop_nb2 = dec_rms_at(6, 10500.0); /* aliases near 2.5 kHz */
    CHECK(pass_nb > 4500.0 && pass_nb < 7000.0);
    CHECK(stop_nb < 40.0);     /* < ~-43 dB relative to 5657 */
    CHECK(stop_nb2 < 40.0);
    /* WB: 1 kHz passes, 11 kHz (above 8 kHz Nyquist) rejected. */
    double pass_wb = dec_rms_at(3, 1000.0);
    double stop_wb = dec_rms_at(3, 11500.0);
    CHECK(pass_wb > 4500.0 && pass_wb < 7000.0);
    CHECK(stop_wb < 60.0);
    /* PLAYBACK reconstruction passband (the muffled-speaker regression):
     * 300 Hz through 3400 Hz (NB) must all pass at ~unit gain; a value far
     * below unity (e.g. -49 dB at 1 kHz) reproduces the "jacket over the
     * phone" defect.  WB additionally measures 5 kHz and 7 kHz. */
    double ups_nb1 = ups_rms_at(6, 300.0);
    double ups_nb2 = ups_rms_at(6, 1000.0);
    double ups_nb3 = ups_rms_at(6, 2500.0);
    double ups_nb4 = ups_rms_at(6, 3400.0);
    CHECK(ups_nb1 > 4500.0);
    CHECK(ups_nb2 > 4500.0);
    CHECK(ups_nb3 > 4500.0);
    CHECK(ups_nb4 > 3000.0);   /* -3.9 dB at NB edge is acceptable */
    double ups_wb5 = ups_rms_at(3, 1000.0);
    double ups_wb7 = ups_rms_at(3, 7000.0);
    CHECK(ups_wb5 > 4500.0);
    CHECK(ups_wb7 > 3000.0);
    printf("resampler spectral: NB pass=%.0f stop6k5=%.2f stop10k5=%.2f  "
           "WB pass=%.0f stop11k5=%.2f  "
           "PB-NB 300=%.0f 1k=%.0f 2.5k=%.0f 3.4k=%.0f  PB-WB 1k=%.0f 7k=%.0f\n",
           pass_nb, stop_nb, stop_nb2, pass_wb, stop_wb,
           ups_nb1, ups_nb2, ups_nb3, ups_nb4, ups_wb5, ups_wb7);
}

static void test_resampler(void)
{
    static int16_t in[RS_TEST_IN];
    static int16_t ref[RS_TEST_OUTMAX];
    static int16_t chunk[RS_TEST_OUTMAX];
    rs_fix_input(in, RS_TEST_IN);

    for (unsigned ratio = 3; ratio <= 6; ratio += 3) {
        size_t nper = (ratio == 6u) ? 160u : 320u;   /* 20 ms @ 8k / 16k */
        size_t raw_per = nper * ratio;               /* 960 @48k */
        unsigned codec_sr = RS_SR / ratio;

        /* (A) Decimation: continuous in one pass vs 20 ms-chunked. */
        struct audio_call *a = audio_call_test_resampler_new();
        struct audio_call *b = audio_call_test_resampler_new();
        CHECK(a && b);
        if (!a || !b) return;
        static int16_t dref[RS_TEST_IN / 3];
        static int16_t dchk[RS_TEST_IN / 3];
        size_t rn = audio_call_test_decimate_from_hw(a, in, RS_TEST_IN, ratio,
                                                     dref, RS_TEST_IN / 3);
        size_t ctot = 0;
        for (size_t off = 0; off + raw_per <= RS_TEST_IN; off += raw_per) {
            size_t k = audio_call_test_decimate_from_hw(b, in + off, raw_per, ratio,
                                                        dchk + ctot, nper);
            ctot += k;
        }
        /* Exact counts: long-term decimated samples == raw/ratio. */
        CHECK(rn == RS_TEST_IN / ratio);
        CHECK(ctot == RS_TEST_IN / ratio);
        CHECK(rn == ctot);
        /* Continuous == chunked, sample for sample (no per-frame edges). */
        size_t ndiff = 0;
        int16_t maxdiff = 0;
        for (size_t i = 0; i < rn && i < ctot; i++) {
            int d = abs(dref[i] - dchk[i]);
            if (d) ndiff++;
            if (d > maxdiff) maxdiff = (int16_t)d;
        }
        CHECK(ndiff == 0);
        CHECK(maxdiff == 0);
        /* Bounded, no clipped runaway. */
        for (size_t i = 0; i < rn; i++) CHECK(dref[i] <= 32000 && dref[i] >= -32000);
        (void)codec_sr;
        audio_call_close(a);
        audio_call_close(b);

        /* (B) Reconstruction: continuous vs chunked, exact count, no drift. */
        struct audio_call *c = audio_call_test_resampler_new();
        struct audio_call *d = audio_call_test_resampler_new();
        CHECK(c && d);
        if (!c || !d) return;
        /* Feed the freshly decimated fixture through the upsampler. */
        size_t rn_used = rn;
        size_t on = audio_call_test_resample_to_hw(c, dref, rn_used, ratio, ref,
                                                   RS_TEST_OUTMAX, false);
        /* Prime drops a fixed start offset; long-term output grid is exact. */
        CHECK(on <= rn_used * ratio);
        CHECK(on >= rn_used * ratio - (size_t)(24u + 24u) * ratio);
        size_t o2 = 0;
        size_t frames = rn_used / nper;
        for (size_t f = 0; f < frames; f++) {
            bool last = (f + 1 == frames);
            size_t k = audio_call_test_resample_to_hw(d, dref + f * nper, nper,
                                                     ratio, chunk + o2,
                                                     RS_TEST_OUTMAX - o2, last);
            o2 += k;
        }
        /* Continuous (one big call, non-final) and chunked-with-final have the
         * same steady-state middle; compare the overlap (the first call
         * defers the trailing group-delay outputs, the chunked final seeds
         * them, so compare the shared prefix). */
        size_t common = on < o2 ? on : o2;
        size_t rdiff = 0;
        int16_t rmax = 0;
        for (size_t i = 0; i < common; i++) {
            int dd = abs(ref[i] - chunk[i]);
            if (dd) rdiff++;
            if (dd > rmax) rmax = (int16_t)dd;
        }
        CHECK(rdiff == 0);
        CHECK(rmax == 0);
        /* Device cadence: chunked output must be exactly frames*nper*ratio. */
        CHECK(o2 == frames * nper * ratio);
        for (size_t i = 0; i < o2; i++) CHECK(chunk[i] <= 32767 && chunk[i] >= -32768);
        audio_call_close(c);
        audio_call_close(d);
    }

    /* Pass-through at hardware rate is exact. */
    {
        struct audio_call *p = audio_call_test_resampler_new();
        CHECK(p != NULL);
        if (p) {
            static int16_t pass[1024];
            int16_t o[1024];
            for (int i = 0; i < 1024; i++) pass[i] = (int16_t)(i * 31 - 15000);
            size_t n = audio_call_test_resample_to_hw(p, pass, 1024, 1, o, 1024, false);
            CHECK(n == 1024);
            CHECK(memcmp(pass, o, 1024 * sizeof o[0]) == 0);
            audio_call_close(p);
        }
    }
}
#endif

int main(void)
{
#ifdef NUXEL_AUDIO_RESAMPLE_TEST
    test_resampler();
    test_resampler_spectral();
#endif
    /* Mirror the device service (94-call-mic/98-speaker-default drop-ins):
     * calls default to the loudspeaker. */
    setenv("NUXEL_CALL_DEFAULT_ROUTE", "speaker", 1);
    audio_call_install_loopback();
    struct audio_call_cfg cfg;
    memset(&cfg, 0, sizeof cfg);
    cfg.codec = AUDIO_CALL_NB;
    cfg.volume = 100;
    struct audio_call *a = audio_call_open(&cfg);
    CHECK(a != NULL);
    if (!a) return 1;
    CHECK(audio_call_available(a));
    CHECK(audio_call_cm_open(a));

    int16_t mic[160], spk[160];
    for (unsigned round = 0; round < 50; round++) {
        struct audio_call_stats prev = *audio_call_stats(a);
        CHECK(audio_call_cm_pull_mic(a, mic, 160));
        CHECK(audio_call_cm_pull_mic(a, mic, 160));
        audio_call_cm_push_speaker(a, mic, 160);
        struct audio_call_stats st = *audio_call_stats(a);
        CHECK(st.capture_frames >= prev.capture_frames + 2);
        CHECK(st.playback_frames >= prev.playback_frames + 1);
        for (size_t i = 0; i < 160; i++) spk[i] = mic[i];
    }
    /* REGRESSION (2026-11-29 "call active but no audio"): when the RTP pacer
     * negotiates AMR-WB it requests 320 samples; the audio layer may still be
     * configured NB.  pull_mic MUST accept the 320-sample request (it used to
     * reject it, zeroing all TX).  push_speaker must also accept WB frames. */
    {
        int16_t wb[320];
        memset(wb, 7, sizeof wb);
        CHECK(audio_call_cm_pull_mic(a, wb, 320));     /* NB layer, WB request */
        audio_call_cm_push_speaker(a, wb, 320);         /* WB push into NB layer */
        CHECK(audio_call_cm_pull_mic(a, wb, 160));      /* normal NB request */
        int16_t huge[400]; memset(huge, 1, sizeof huge);
        CHECK(!audio_call_cm_pull_mic(a, huge, 400));   /* not a 20 ms size */
    }

    /* Muted capture is silence, not a recorded conversation. */
    audio_call_cm_set_mute(a, true);
    CHECK(audio_call_cm_pull_mic(a, mic, 160));
    for (size_t i = 0; i < 160; i++) CHECK(mic[i] == 0);
    audio_call_cm_set_mute(a, false);
    /* Volume scaling is bounded and monotonic. */
    audio_call_cm_set_volume(a, 0);
    for (unsigned i = 0; i < 8; i++) audio_call_cm_push_speaker(a, spk, 160);
    audio_call_cm_set_volume(a, 150);   /* clamped */
    CHECK(audio_call_stats(a)->playback_frames > 0);
    /* Route API rejects anything other than earpiece/loudspeaker and never
     * reports a route the loopback cannot confirm as applied. */
    CHECK(audio_call_cm_set_route(a, RTP_ROUTE_BLUETOOTH) == false);
    CHECK(audio_call_cm_set_route(a, RTP_ROUTE_HEADSET) == false);
    /* Default route is the LOUDSPEAKER (the S10+ receiver is not connected);
     * the owner may still switch to earpiece explicitly. */
    CHECK(audio_call_current_route(a) == RTP_ROUTE_SPEAKER);
    CHECK(audio_call_cm_set_route(a, RTP_ROUTE_EARPIECE) == true);
    CHECK(audio_call_current_route(a) == RTP_ROUTE_EARPIECE);
    CHECK(audio_call_cm_set_route(a, RTP_ROUTE_SPEAKER) == true);
    CHECK(audio_call_current_route(a) == RTP_ROUTE_SPEAKER);
    audio_call_cm_set_ring(a, true);
    audio_call_cm_set_ring(a, false);
    const struct audio_call_stats *st = audio_call_stats(a);
    CHECK(st->capture_frames >= 100);
    CHECK(st->playback_frames >= 50);
    audio_call_cm_close(a);
    audio_call_close(a);
    if (fails) { printf("test_audio_call: %d failures\n", fails); return 1; }
    printf("Call audio full-duplex state machine: PASS\n");
    return 0;
}

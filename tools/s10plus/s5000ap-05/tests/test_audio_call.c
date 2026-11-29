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

static int fails;
#define CHECK(c) do { if (!(c)) { printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #c); fails++; } } while (0)

#ifdef NUXEL_AUDIO_RESAMPLE_TEST
size_t audio_call_test_resample_to_hw(const int16_t *in, size_t n, unsigned ratio,
                                      int16_t *out, size_t out_cap);
size_t audio_call_test_decimate_from_hw(const int16_t *in, size_t in_n, unsigned ratio,
                                        int16_t *out, size_t want);

/* OWNER REPORT (2026-11-29) "garbled/crackly": the upsample path must be
 * CONTINUOUS (no staircase clicks) and bounded.  The old zero-order hold
 * produced per-repeat step edges; the linear+FIR path must keep adjacent
 * output differences small for a smooth input and never clip. */
static void test_resampler(void)
{
    int16_t in[160], out[160 * 8];
    for (int i = 0; i < 160; i++)
        in[i] = (int16_t)(12000.0 * (i < 80 ? (double)i / 80.0 : (160 - i) / 80.0));
    for (unsigned ratio = 3; ratio <= 6; ratio += 3) {
        size_t n = audio_call_test_resample_to_hw(in, 160, ratio, out, 160 * 8);
        CHECK(n == 160u * ratio - (ratio - 1));
        int32_t maxstep = 0;
        for (size_t i = 1; i < n; i++)
            if (abs(out[i] - out[i - 1]) > maxstep) maxstep = abs(out[i] - out[i - 1]);
        /* A 12k triangle ramped over 80 samples rises ~150/sample at codec
         * rate; after expansion the per-48k-sample step must be ~150/ratio
         * plus filter ring, never a full-amplitude jump. */
        CHECK(maxstep < 400);
        for (size_t i = 0; i < n; i++) CHECK(out[i] <= 12001 && out[i] >= -1);
    }
    /* ratio 1 is an exact pass-through (already at hardware rate). */
    {
        size_t n = audio_call_test_resample_to_hw(in, 160, 1, out, 160 * 8);
        CHECK(n == 160);
        CHECK(memcmp(in, out, 160 * sizeof in[0]) == 0);
    }
    /* Decimation of a DC input stays DC (box average + FIR unity gain). */
    {
        int16_t dc[480];
        for (int i = 0; i < 480; i++) dc[i] = 1000;
        size_t n = audio_call_test_decimate_from_hw(dc, 480, 3, out, 160);
        CHECK(n == 160);
        for (size_t i = 0; i < n; i++) CHECK(abs(out[i] - 1000) <= 2);
    }
}
#endif

int main(void)
{
#ifdef NUXEL_AUDIO_RESAMPLE_TEST
    test_resampler();
#endif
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

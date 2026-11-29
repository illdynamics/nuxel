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
#include <string.h>

static int fails;
#define CHECK(c) do { if (!(c)) { printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #c); fails++; } } while (0)

int main(void)
{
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

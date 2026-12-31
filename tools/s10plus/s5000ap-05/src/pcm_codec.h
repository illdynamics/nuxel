/* SPDX-License-Identifier: GPL-2.0-only
 *
 * pcm_codec.h — G.711 PCMA (A-law) and PCMU (mu-law) companding for MTSI.
 *
 * The carrier (KPN/Lucent MGW) offers PCMA (static PT 8, 8 kHz) FIRST in its
 * inbound INVITE.  G.711 A-law is one 8-bit sample per byte at 8 kHz with no
 * octet-align/framing/bit-reordering semantics, so answering PCMA sidesteps the
 * RFC 4867 bandwidth-efficient AMR mismatch that made the MGW drop our 200 OK.
 *
 * All functions are pure and host-testable.  Linear PCM is int16 little-endian
 * host order (16-bit signed), the same representation audio_call.c uses.
 */
#ifndef NUXEL_PCM_CODEC_H
#define NUXEL_PCM_CODEC_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* One 20 ms frame at 8 kHz = 160 samples / 160 A-law bytes. */
#define PCM_G711_SAMPLE_RATE 8000u
#define PCM_G711_FRAME_SAMPLES 160u
#define PCM_G711_FRAME_BYTES 160u

/* Linear 16-bit signed sample -> G.711 A-law byte (ITU-T G.711). */
uint8_t pcm_linear_to_alaw(int16_t sample);

/* G.711 A-law byte -> linear 16-bit signed sample. */
int16_t pcm_alaw_to_linear(uint8_t alaw);

/* Full-frame linear<->A-law conversions (bounded, non-allocating). */
bool pcm_linear_to_alaw_frame(const int16_t *pcm, size_t samples,
                              uint8_t *alaw, size_t cap, size_t *out_len);
bool pcm_alaw_to_linear_frame(const uint8_t *alaw, size_t len,
                              int16_t *pcm, size_t samples_cap, size_t *out_samples);

/* G.711 mu-law (PCMU) companding, included for completeness / future interop;
 * the current fix only requires PCMA but a sibling is ~10 lines. */
uint8_t pcm_linear_to_ulaw(int16_t sample);
int16_t pcm_ulaw_to_linear(uint8_t ulaw);

#endif

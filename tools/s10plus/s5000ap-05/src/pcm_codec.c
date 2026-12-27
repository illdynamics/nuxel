/* SPDX-License-Identifier: GPL-2.0-only
 *
 * pcm_codec.c — G.711 PCMA (A-law) and PCMU (mu-law) companding. See pcm_codec.h.
 *
 * The linear<->A-law conversion is the standard ITU-T G.711 segment encoding
 * (13-bit sign-magnitude -> 8-bit A-law sign/segment/step and inverse), with the
 * mandated even-bit inversion (0x55 XOR) applied on the wire form.
 */
#include "pcm_codec.h"

/* Canonical G.711 A-law segment end thresholds (Sun Microsystems g711.c). */
static const int32_t seg_end[8] = {0xFF, 0x1FF, 0x3FF, 0x7FF, 0xFFF, 0x1FFF, 0x3FFF, 0x7FFF};

#define G711_QUANT_MASK 0x0F
#define G711_SEG_SHIFT  4
#define G711_SEG_MASK   0x70
#define G711_SIGN_BIT   0x80

uint8_t pcm_linear_to_alaw(int16_t sample)
{
    int32_t pcm = sample;
    int mask;
    if (pcm >= 0) mask = 0xD5;              /* sign bit = 1 for non-negative */
    else { mask = 0x55; pcm = -pcm - 8; }   /* negative: sign bit = 0, subtract max error */

    int seg;
    for (seg = 0; seg < 8; seg++)
        if (pcm <= seg_end[seg]) break;
    if (seg >= 8) return (uint8_t)(0x7F ^ mask);

    int aval = seg << G711_SEG_SHIFT;
    if (seg < 2)
        aval |= (pcm >> 4) & G711_QUANT_MASK;
    else
        aval |= (pcm >> (seg + 3)) & G711_QUANT_MASK;
    return (uint8_t)(aval ^ mask);
}

int16_t pcm_alaw_to_linear(uint8_t a_val)
{
    /* Undo the even-bit inversion FIRST (the wire form), then extract the
     * segment/step from the resulting A-law value, matching g711.c exactly. */
    a_val = (uint8_t)(a_val ^ 0x55);
    int t = (a_val & G711_QUANT_MASK) << 4;
    int seg = (a_val & G711_SEG_MASK) >> G711_SEG_SHIFT;
    switch (seg) {
    case 0: t += 8; break;
    case 1: t += 0x108; break;
    default: t += 0x108; t <<= (seg - 1); break;
    }
    return (a_val & G711_SIGN_BIT) ? (int16_t)t : (int16_t)(-t);
}

bool pcm_linear_to_alaw_frame(const int16_t *pcm, size_t samples,
                              uint8_t *alaw, size_t cap, size_t *out_len)
{
    if (!pcm || !alaw || !out_len || samples == 0 || cap < samples)
        return false;
    for (size_t i = 0; i < samples; i++)
        alaw[i] = pcm_linear_to_alaw(pcm[i]);
    *out_len = samples;
    return true;
}

bool pcm_alaw_to_linear_frame(const uint8_t *alaw, size_t len,
                              int16_t *pcm, size_t samples_cap, size_t *out_samples)
{
    if (!alaw || !pcm || !out_samples || len == 0 || samples_cap < len)
        return false;
    for (size_t i = 0; i < len; i++)
        pcm[i] = pcm_alaw_to_linear(alaw[i]);
    *out_samples = len;
    return true;
}

uint8_t pcm_linear_to_ulaw(int16_t sample)
{
    int sign = (sample < 0) ? 0 : 0x80;
    int32_t mag = (sample < 0) ? -(int32_t)sample : (int32_t)sample;
    if (mag > 32635) mag = 32635;   /* mu-law 14-bit clip minus bias */
    mag += 0x84;                    /* G.711 mu-law bias (132) */
    int seg = 7;
    if (mag < 0x100) seg = 0;
    else if (mag < 0x200) seg = 1;
    else if (mag < 0x400) seg = 2;
    else if (mag < 0x800) seg = 3;
    else if (mag < 0x1000) seg = 4;
    else if (mag < 0x2000) seg = 5;
    else if (mag < 0x4000) seg = 6;
    int32_t mant = (mag >> (seg + 3)) & 0x0F;
    uint8_t code = (uint8_t)(sign | (seg << 4) | mant);
    return (uint8_t)(code ^ 0x7F);   /* mu-law bit inversion */
}

int16_t pcm_ulaw_to_linear(uint8_t ulaw)
{
    uint8_t c = (uint8_t)(ulaw ^ 0x7F);
    int seg = (c & 0x70) >> 4;
    int32_t mant = c & 0x0F;
    int32_t mag = ((mant << 3) | 0x84) << seg;
    mag -= 0x84;
    if (c & 0x80) return (int16_t)mag;
    return (int16_t)(-mag);
}

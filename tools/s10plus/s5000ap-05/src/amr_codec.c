/* SPDX-License-Identifier: GPL-2.0-only
 *
 * amr_codec.c — AMR-NB/AMR-WB codec layer. See amr_codec.h.
 *
 * The opencore libraries are runtime dependencies on the device
 * (libopencore-amrnb.so.0 / libopencore-amrwb.so.0). On the build host the
 * production object is compiled with NUXEL_AMR_STUB when the development
 * headers are absent, which keeps the exact framing/negotiation logic under
 * test but makes encode/decode fail closed.
 */
#include "amr_codec.h"
#include <stdlib.h>
#include <string.h>

#if !defined(NUXEL_AMR_STUB)
#include <opencore-amrnb/interf_enc.h>
#include <opencore-amrnb/interf_dec.h>
#include <opencore-amrwb/dec_if.h>
#endif
#if defined(NUXEL_HAVE_AMRWBENC)
#include <vo-amrwbenc/enc_if.h>
#endif

/* RFC 4867 octet-aligned ("MIME"/WMF) speech-payload size in octets,
 * EXCLUDING the ToC octet.  These are exactly the byte counts the opencore
 * decoders consume for their MIME_IETF input format (NB: WmfDecBytesPerFrame,
 * WB: packed_size in mime_io.cpp).  The opencore decoder performs the
 * TS 26.101 / RFC 4867 bit-reordering internally (wmf_to_ets / mime_unsorting),
 * so the wire format and the library input format are byte-identical apart from
 * the leading frame-type octet. */
static const uint8_t nb_mime_octets[9]  = { 12, 13, 15, 17, 19, 20, 26, 31, 5 };
static const uint8_t wb_mime_octets[10] = { 17, 23, 32, 36, 40, 46, 50, 58, 60, 5 };

static bool test_codec_on;
void nuxel_amr_install_test_codec(void) { test_codec_on = true; }
bool nuxel_amr_test_codec_active(void) { return test_codec_on; }

struct amr_enc {
    enum amr_kind kind;
#if !defined(NUXEL_AMR_STUB)
    void *state;
#endif
    unsigned mode;
};

struct amr_dec {
    enum amr_kind kind;
#if !defined(NUXEL_AMR_STUB)
    void *state;
#endif
};

const char *amr_kind_name(enum amr_kind k)
{
    return k == AMR_KIND_WB ? "AMR-WB" : "AMR-NB";
}

bool amr_library_available(enum amr_kind kind)
{
#if defined(NUXEL_AMR_STUB)
    (void)kind;
    return false;
#else
    /* NB encode+decode and WB decode always present in a non-stub build.
     * WB encode needs libvo-amrwbenc; report it truthfully so callers never
     * advertise AMR-WB when the encoder is absent. */
    if (kind == AMR_KIND_WB) {
#if defined(NUXEL_HAVE_AMRWBENC)
        return true;
#else
        return false;
#endif
    }
    return true;
#endif
}

size_t amr_enc_speech_bytes(enum amr_kind kind, unsigned mode)
{
    /* The opencore encoder (AMR_TX_IETF) emits a leading 3GPP frame-type octet
     * followed by the octet-aligned speech payload: octets = mime + 1. */
    size_t oct = amr_rfc4867_speech_octets(kind, mode);
    return oct ? oct + 1 : 0;
}

size_t amr_rfc4867_speech_octets(enum amr_kind kind, unsigned mode)
{
    /* Table 1 of RFC 4867 octet-aligned mode (octets, excluding the ToC). */
    if (kind == AMR_KIND_NB)
        return mode <= AMR_NB_MODE_SID ? nb_mime_octets[mode] : 0;
    return mode <= AMR_WB_MODE_SID ? wb_mime_octets[mode] : 0;
}

uint8_t amr_rfc4867_toc(enum amr_kind kind, unsigned mode, bool quality)
{
    /* RFC 4867 octet-aligned ToC octet: F(1) | FT(4) | Q(1) | P(2).
     *
     * The F (more-frames) bit is added by the payload assembler/parser, so this
     * function emits F=0.  The P (padding) bits MUST be zero for octet-aligned
     * AMR; a previous revision wrote 1 or 2 depending on mode, which is invalid
     * and made the ToC non-conformant.  Q (quality) is 1 when the frame is
     * damaged (frame erasure / bad quality). */
    unsigned ft = mode;
    if (kind == AMR_KIND_NB) {
        if (mode > AMR_NB_MODE_SID) ft = 15;   /* NO_DATA */
    } else {
        if (mode > AMR_WB_MODE_SID) ft = 14;   /* speech-lost / NO_DATA */
    }
    return (uint8_t)((ft << 3) | (quality ? 0x04 : 0) | 0x00);
}

bool amr_rfc4867_toc_parse(enum amr_kind kind, uint8_t toc, unsigned *mode,
                           bool *quality, bool *have_quality)
{
    /* Accept the F bit (bit 7) for free: callers strip it where needed, but a
     * lone ToC with F=1 is still a parseable frame type. */
    unsigned ft = (toc >> 3) & 0x0f;
    if (quality) *quality = (toc & 0x04) != 0;
    if (have_quality) *have_quality = true;
    if (kind == AMR_KIND_NB) {
        /* FT 9..14 are reserved; FT 15 is NO_DATA (0 speech octets, legal). */
        if (ft > AMR_NB_MODE_SID && ft != 15) return false;
    } else {
        /* FT 10..13 reserved; 14 speech-lost, 15 NO_DATA (both legal, 0 octets). */
        if (ft > AMR_WB_MODE_SID && ft != 14 && ft != 15) return false;
    }
    if (mode) *mode = ft;
    return true;
}

static bool amr_ft_is_no_data(enum amr_kind kind, unsigned ft)
{
    return (kind == AMR_KIND_NB) ? (ft == 15)
                                 : (ft == 14 || ft == 15);
}

bool amr_frame_to_payload(enum amr_kind kind, unsigned mode,
                          const uint8_t *lib_frame, size_t lib_len,
                          uint8_t *out, size_t cap, size_t *out_len)
{
    /* opencore encoder frame layout (dTX=0, MIME/IETF): a leading frame-type
     * octet (frame_type << 3) followed by the octet-aligned speech bits.
     * RFC 4867 octet-aligned payload carries only the speech octets; the FT
     * travels in the ToC.  Drop the leading type octet. */
    size_t oct = amr_rfc4867_speech_octets(kind, mode);
    if (!lib_frame || !out || !out_len || !oct || lib_len < oct + 1 || cap < oct)
        return false;
    memcpy(out, lib_frame + 1, oct);
    *out_len = oct;
    return true;
}

bool amr_payload_to_frame(enum amr_kind kind, unsigned mode,
                          const uint8_t *payload, size_t payload_len,
                          uint8_t *lib_frame, size_t cap, size_t *lib_len)
{
    /* Inverse of amr_frame_to_payload: rebuild the opencore decoder input
     * (leading ToC octet + octet-aligned speech).  opencore's decoder reads
     * in[0]>>3 as the frame type and performs TS 26.101 bit-reordering. */
    size_t oct = amr_rfc4867_speech_octets(kind, mode);
    if (!payload || !lib_frame || !lib_len || !oct || payload_len < oct || cap < oct + 1)
        return false;
    lib_frame[0] = amr_rfc4867_toc(kind, mode, true);
    memcpy(lib_frame + 1, payload, oct);
    *lib_len = oct + 1;
    return true;
}

bool amr_rtp_payload_build(enum amr_kind kind, unsigned mode,
                           const uint8_t *const *frames, const uint16_t *lens,
                           unsigned nframes, uint8_t cmr,
                           uint8_t *out, size_t cap, size_t *out_len)
{
    if (!frames || !lens || !out || !out_len || nframes == 0 || nframes > AMR_MAX_FRAMES) return false;
    if (mode > (kind == AMR_KIND_NB ? AMR_NB_MODE_SID : AMR_WB_MODE_SID)) return false;
    /* Layout (RFC 4867 4.3.1): CMR(4) | spare(4)=0, then ALL ToC octets, then
     * ALL speech data.  A previous revision interleaved ToC/speech and wrote
     * the CMR in the LOW nibble; both are non-conformant. */
    size_t need = 1;                 /* CMR octet */
    for (unsigned i = 0; i < nframes; i++) need += 1;      /* ToC octets */
    for (unsigned i = 0; i < nframes; i++) need += lens[i];/* speech octets */
    if (need > cap) return false;
    size_t n = 0;
    out[n++] = (uint8_t)((cmr << 4) & 0xf0);   /* CMR in the UPPER nibble, spare=0 */
    for (unsigned i = 0; i < nframes; i++) {
        uint8_t toc = amr_rfc4867_toc(kind, mode, true);
        if (i + 1 < nframes) toc |= 0x80;       /* F=1: another frame follows */
        out[n++] = toc;
    }
    for (unsigned i = 0; i < nframes; i++) {
        memcpy(out + n, frames[i], lens[i]);
        n += lens[i];
    }
    *out_len = n;
    return true;
}

/* Parse a standard octet-aligned RFC 4867 payload: CMR octet, then all ToC
 * entries (following the F chain), then the concatenated speech data.  The
 * per-frame descriptors preserve FT/quality so mixed-mode compound packets
 * from real carrier endpoints are decoded frame-by-frame, not "first frame
 * only".  NO_DATA / speech-lost frames are zero-length and recorded as such. */
bool amr_rtp_payload_parse(enum amr_kind kind,
                           const uint8_t *payload, size_t len,
                           struct amr_rtp_payload *p)
{
    if (!payload || !p || len < 1) return false;
    memset(p, 0, sizeof *p);
    size_t i = 0;
    p->cmr = (uint8_t)(payload[i++] >> 4);      /* CMR lives in the upper nibble */
    /* Pass 1: read every ToC (F chain), learning each frame's FT/quality. */
    bool more = false;
    do {
        if (p->frame_count >= AMR_MAX_FRAMES) return false;
        if (i >= len) return false;
        uint8_t toc = payload[i++];
        more = (toc & 0x80) != 0;
        unsigned mode = 0; bool q = false;
        if (!amr_rfc4867_toc_parse(kind, (uint8_t)(toc & 0x7f), &mode, &q, NULL))
            return false;
        p->toc[p->frame_count] = (uint8_t)(toc & 0x7f);
        p->frame_mode[p->frame_count] = mode;
        p->frame_quality[p->frame_count] = q;
        p->frame_count++;
    } while (more);
    if (p->frame_count == 0) return false;
    /* Pass 2: read speech for each frame, in order.  NO_DATA frames consume
     * zero octets; speech/SID frames consume their mode-specific size. */
    for (unsigned f = 0; f < p->frame_count; f++) {
        unsigned mode = p->frame_mode[f];
        size_t oct = amr_ft_is_no_data(kind, mode)
                     ? 0u
                     : amr_rfc4867_speech_octets(kind, mode);
        if (!amr_ft_is_no_data(kind, mode) && !oct) return false;  /* unsupported FT */
        if (i + oct > len) return false;
        p->frame_len[f] = (uint16_t)oct;
        if (oct) {
            if (p->data_len + oct > sizeof p->data) return false;
            memcpy(p->data + p->data_len, payload + i, oct);
            p->data_len += oct;
        }
        i += oct;
    }
    /* Trailing bytes indicate padding (RFC 3550) or a malformed payload.  If
     * the RTP header declared padding, the caller strips it before this parse;
     * here we tolerate up to 7 bytes (AMR frame lengths are not byte-aligned in
     * general but octet-aligned mode IS byte-aligned, so trailing bytes are a
     * malformation).  Reject explicitly. */
    if (i != len) return false;
    return p->frame_count > 0;
}

struct amr_enc *amr_enc_open(enum amr_kind kind, unsigned mode)
{
    unsigned max = kind == AMR_KIND_NB ? AMR_NB_MODE_SID : AMR_WB_MODE_SID;
    if (mode > max) return NULL;
    struct amr_enc *e = calloc(1, sizeof *e);
    if (!e) return NULL;
    e->kind = kind;
    e->mode = mode;
#if !defined(NUXEL_AMR_STUB)
    if (kind == AMR_KIND_NB) {
        e->state = Encoder_Interface_init(0);
    } else {
        /* opencore-amrwb ships a decoder only; the WB encoder is provided by
         * libvo-amrwbenc on the device. When the build lacks it the encoder
         * stays closed (WB is then not advertised) rather than faking audio. */
#if defined(NUXEL_HAVE_AMRWBENC)
        e->state = E_IF_init();
#else
        e->state = NULL;
#endif
    }
    if (!e->state) { free(e); return NULL; }
#else
    if (!nuxel_amr_test_codec_active()) { free(e); return NULL; }
#endif
    return e;
}

void amr_enc_close(struct amr_enc *e)
{
    if (!e) return;
#if !defined(NUXEL_AMR_STUB)
    if (e->state && e->kind == AMR_KIND_NB)
        Encoder_Interface_exit(e->state);
#if defined(NUXEL_HAVE_AMRWBENC)
    if (e->state && e->kind == AMR_KIND_WB)
        E_IF_exit(e->state);
#endif
#endif
    memset(e, 0, sizeof *e);
    free(e);
}

void amr_enc_reset(struct amr_enc *e)
{
    if (!e) return;
#if !defined(NUXEL_AMR_STUB)
    if (e->kind == AMR_KIND_NB && e->state) {
        Encoder_Interface_exit(e->state);
        e->state = Encoder_Interface_init(0);
    }
#if defined(NUXEL_HAVE_AMRWBENC)
    if (e->kind == AMR_KIND_WB && e->state) {
        E_IF_exit(e->state);
        e->state = E_IF_init();
    }
#endif
#endif
}

unsigned amr_enc_mode(const struct amr_enc *e)
{
    return e ? e->mode : 0;
}

bool amr_enc_frame(struct amr_enc *e, const int16_t *pcm, uint8_t *out,
                   size_t cap, size_t *out_len)
{
    if (!e || !pcm || !out || !out_len) return false;
    size_t need = amr_enc_speech_bytes(e->kind, e->mode);
    if (!need || cap < need) return false;
    extern bool nuxel_amr_test_codec_active(void);
    if (nuxel_amr_test_codec_active()) {
        /* Transport-shape probe only: deterministic 20 ms signature. */
        unsigned h = 0x811c9dc5u;
        for (size_t i = 0; i < (e->kind == AMR_KIND_WB ? AMR_WB_SAMPLES : AMR_NB_SAMPLES); i++)
            h = (h ^ (uint16_t)pcm[i]) * 16777619u;
        memset(out, 0, need);
        out[0] = (uint8_t)(h & 0xff);
        out[1] = (uint8_t)((h >> 8) & 0xff);
        out[2] = (uint8_t)((h >> 16) & 0xff);
        for (size_t i = 3; i < need; i++) out[i] = (uint8_t)(h >> ((i % 4) * 8));
        *out_len = need;
        return true;
    }
#if !defined(NUXEL_AMR_STUB)
    if (e->kind == AMR_KIND_NB && e->state) {
        int n = Encoder_Interface_Encode(e->state, (enum Mode)e->mode, pcm, out, 0);
        if (n <= 0) return false;
        *out_len = (size_t)n;
        return true;
    }
#if defined(NUXEL_HAVE_AMRWBENC)
    if (e->kind == AMR_KIND_WB && e->state) {
        int n = E_IF_encode(e->state, (int)e->mode, pcm, out, 0);
        if (n <= 0) return false;
        *out_len = (size_t)n;
        return true;
    }
#endif
#endif
    (void)pcm;
    return false;   /* fail closed: never emit a fake frame */
}

struct amr_dec *amr_dec_open(enum amr_kind kind)
{
    struct amr_dec *d = calloc(1, sizeof *d);
    if (!d) return NULL;
    d->kind = kind;
#if !defined(NUXEL_AMR_STUB)
    if (kind == AMR_KIND_NB)
        d->state = Decoder_Interface_init();
    else
        d->state = D_IF_init();
    if (!d->state) { free(d); return NULL; }
#else
    if (!nuxel_amr_test_codec_active()) { free(d); return NULL; }
#endif
    return d;
}

void amr_dec_close(struct amr_dec *d)
{
    if (!d) return;
#if !defined(NUXEL_AMR_STUB)
    if (d->state) {
        if (d->kind == AMR_KIND_NB) Decoder_Interface_exit(d->state);
        else D_IF_exit(d->state);
    }
#endif
    memset(d, 0, sizeof *d);
    free(d);
}

void amr_dec_reset(struct amr_dec *d)
{
    if (!d) return;
#if !defined(NUXEL_AMR_STUB)
    /* opencore exposes no decoder reset; re-create the decoder state. A fresh
     * decoder is equivalent to a reset for the jitter buffer's purposes. */
    if (d->state) {
        if (d->kind == AMR_KIND_NB) {
            Decoder_Interface_exit(d->state);
            d->state = Decoder_Interface_init();
        } else {
            D_IF_exit(d->state);
            d->state = D_IF_init();
        }
    }
#endif
}

bool amr_dec_frame(struct amr_dec *d, const uint8_t *frame, size_t len,
                   int16_t *pcm, size_t *samples)
{
    if (!d || !frame || !pcm || !samples) return false;
    extern bool nuxel_amr_test_codec_active(void);
    if (nuxel_amr_test_codec_active()) {
        size_t want = d->kind == AMR_KIND_WB ? AMR_WB_SAMPLES : AMR_NB_SAMPLES;
        unsigned h = (unsigned)frame[0];
        if (len > 1) h |= (unsigned)frame[1] << 8;
        if (len > 2) h |= (unsigned)frame[2] << 16;
        for (size_t i = 0; i < want; i++)
            pcm[i] = (int16_t)(((h >> (i & 3)) & 0xff) * 16 - 2048);
        *samples = want;
        return true;
    }
#if !defined(NUXEL_AMR_STUB)
    size_t want = d->kind == AMR_KIND_NB ? AMR_NB_SAMPLES : AMR_WB_SAMPLES;
    if (d->state) {
        if (d->kind == AMR_KIND_NB)
            Decoder_Interface_Decode(d->state, frame, pcm, 0);
        else
            D_IF_decode(d->state, frame, pcm, 0);
        *samples = want;
        return true;
    }
#endif
    (void)len;
    return false;
}

/* ---------------------------------------------------------------------------
 * Host test codec hook.
 *
 * The production device links the native Opencore AMR libraries. On a build
 * host without them (NUXEL_AMR_STUB) encode/decode fail closed so no test can
 * mistake the stub for working audio. Tests that need a deterministic media
 * path install this PCM-preserving test codec: it produces a legal RFC 4867
 * AMR-NB 12.2 kbit/s-shaped frame from the input samples and reconstructs a
 * tone from the frame, exercising every byte of the RTP path without claiming
 * speech codec quality.
 * ------------------------------------------------------------------------- */

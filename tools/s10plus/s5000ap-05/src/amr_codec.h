/* SPDX-License-Identifier: GPL-2.0-only
 *
 * amr_codec.h — AMR-NB/AMR-WB codec layer for MTSI voice.
 *
 * Wraps the native opencore AMR codecs (libopencore-amrnb,
 * libopencore-amrwb) behind a small, testable, library-independent interface:
 *
 *   - mode control (4.75..12.2 kbit/s NB, 6.6..23.85 kbit/s WB),
 *   - RFC 4867 octet-aligned frame packing,
 *   - a bounded multi-frame RTP payload assembler and parser (incl. the CMR
 *     octet, F bit / frame count, ToC headers and padding bits),
 *   - VAD-DTX SID frame recognition.
 *
 * When the codec libraries are unavailable at build time (NUCEL_AMR_STUB), the
 * functions still run their exact bookkeeping and return an error from
 * encode/decode so no caller can mistake the stub for working audio.
 *
 * None of these functions performs I/O. Encoders/decoders are heap objects
 * created per call and destroyed on teardown.
 */
#ifndef NUXEL_AMR_CODEC_H
#define NUXEL_AMR_CODEC_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define AMR_NB_FRAME_BYTES   32u     /* 12.2 kbit/s at 20 ms */
#define AMR_WB_FRAME_BYTES   61u
#define AMR_NB_SAMPLES       160u    /* 20 ms @ 8 kHz */
#define AMR_WB_SAMPLES       320u    /* 20 ms @ 16 kHz */
#define AMR_MAX_FRAMES       8u
#define AMR_MAX_PAYLOAD      (1u + AMR_MAX_FRAMES * (1u + AMR_WB_FRAME_BYTES) + 1u)

enum amr_kind { AMR_KIND_NB = 0, AMR_KIND_WB = 1 };

struct amr_enc;
struct amr_dec;

/* Codec mode: NB 0..7 = 4.75..12.2 kbit/s, 8 = SID/DTX;
 * WB 0..8 = 6.6..23.85 kbit/s, 9 = SID. */
#define AMR_NB_MODE_SID 8u
#define AMR_WB_MODE_SID 9u

struct amr_enc *amr_enc_open(enum amr_kind kind, unsigned mode);
void amr_enc_close(struct amr_enc *e);
void amr_enc_reset(struct amr_enc *e);
unsigned amr_enc_mode(const struct amr_enc *e);
size_t amr_enc_speech_bytes(enum amr_kind kind, unsigned mode);
/* Encode one 20 ms frame. `pcm` is int16 little-endian in host order. */
bool amr_enc_frame(struct amr_enc *e, const int16_t *pcm, uint8_t *out,
                   size_t cap, size_t *out_len);

struct amr_dec *amr_dec_open(enum amr_kind kind);
void amr_dec_close(struct amr_dec *d);
void amr_dec_reset(struct amr_dec *d);
/* Decode one frame of `len` bytes into 160/320 int16 samples. SID frames are
 * decoded by the library's comfort-noise path where available. */
bool amr_dec_frame(struct amr_dec *d, const uint8_t *frame, size_t len,
                   int16_t *pcm, size_t *samples);

/* RFC 4867 Table 1 storage size in octets for a speech frame (without ToC). */
size_t amr_rfc4867_speech_octets(enum amr_kind kind, unsigned mode);
/* ToC octet: F(0) | FT(4) | Q(1) | P(2). */
uint8_t amr_rfc4867_toc(enum amr_kind kind, unsigned mode, bool quality);
/* Frame type from a ToC octet; returns codec mode or SID marker; false on
 * invalid/forbidden FT for the kind. */
bool amr_rfc4867_toc_parse(enum amr_kind kind, uint8_t toc, unsigned *mode,
                           bool *quality, bool *have_quality);
/* Convert between the opencore library frame and an RFC 4867 octet-aligned
 * payload.  The library consumes/produces a leading frame-type octet plus the
 * octet-aligned speech bits (the TS 26.101 bit-reordering is done internally by
 * opencore's wmf_to_ets / mime_unsorting), so the conversion is a verbatim copy
 * of the speech octets with the frame-type octet added (on decode) or dropped
 * (on encode). */
bool amr_frame_to_payload(enum amr_kind kind, unsigned mode,
                          const uint8_t *lib_frame, size_t lib_len,
                          uint8_t *out, size_t cap, size_t *out_len);
bool amr_payload_to_frame(enum amr_kind kind, unsigned mode,
                          const uint8_t *payload, size_t payload_len,
                          uint8_t *lib_frame, size_t cap, size_t *lib_len);

/* RTP payload (RFC 4867 octet-aligned) assembler: one CMR octet, then N
 * frames each preceded by a ToC where F=1 except the last. */
struct amr_rtp_payload {
    uint8_t cmr;
    uint8_t frame_count;               /* number of speech/SID frames */
    uint8_t data[AMR_MAX_PAYLOAD];
    size_t  data_len;
    /* Per-frame descriptors are kept so the receiver can split without a
     * second pass. */
    uint8_t toc[AMR_MAX_FRAMES];
    uint16_t frame_len[AMR_MAX_FRAMES];
    unsigned frame_mode[AMR_MAX_FRAMES];
    bool     frame_quality[AMR_MAX_FRAMES];
};
/* Assemble frames: `toc[i]`/`frame_quality[i]` are per-frame ToC/quality and
 * `frames[i]`/`lens[i]` are the raw speech octets (already in RFC 4867
 * octet-aligned order). All ToC entries precede all speech data. */
bool amr_rtp_payload_build(enum amr_kind kind, unsigned mode,
                           const uint8_t *const *frames, const uint16_t *lens,
                           unsigned nframes, uint8_t cmr,
                           uint8_t *out, size_t cap, size_t *out_len);
bool amr_rtp_payload_parse(enum amr_kind kind,
                           const uint8_t *payload, size_t len,
                           struct amr_rtp_payload *p);
const char *amr_kind_name(enum amr_kind k);
bool amr_library_available(enum amr_kind kind);
/* Host-test only: install a deterministic PCM-preserving transport probe so
 * the RTP/SDP path can be exercised when the real codec libraries are absent
 * (NUXEL_AMR_STUB builds). Production never calls this. */
void nuxel_amr_install_test_codec(void);
bool nuxel_amr_test_codec_active(void);
#endif

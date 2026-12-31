/* SPDX-License-Identifier: GPL-2.0-only
 *
 * sdp.h — bounded SDP offer/answer engine for MTSI voice (TS 26.114 / IR.92).
 *
 * Supports exactly what Nuxel implements: one audio media section carrying
 * AMR-NB (payload 98, octet-aligned) and AMR-WB (payload 99, octet-aligned),
 * with mode-set, ptime, direction (sendrecv/sendonly/recvonly/inactive) and
 * hold. telephone-event (RFC 4733) is negotiated for DTMF; unsupported
 * codecs (EVS, etc.) are parsed and ignored, never advertised. Malformed
 * input is rejected (never guessed).
 *
 * No allocation; all outputs are fixed arrays. Pure functions: host-testable.
 */
#ifndef NUXEL_SDP_H
#define NUXEL_SDP_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define SDP_MAX_CODECS  8
#define SDP_MAX_FMTP    160
#define SDP_MAX_ADDR    64

enum sdp_dir { SDP_SENDRECV = 0, SDP_SENDONLY, SDP_RECVONLY, SDP_INACTIVE };

enum sdp_codec_id { SDP_CODEC_NONE = 0, SDP_CODEC_AMR_NB = 1, SDP_CODEC_AMR_WB = 2,
    SDP_CODEC_TELEPHONE_EVENT = 3, SDP_CODEC_PCMA = 4 };

struct sdp_codec {
    enum sdp_codec_id id;
    uint8_t  pt;            /* dynamic payload type as offered/answered */
    bool     octet_align;   /* AMR: fmtp octet-align honoured by the media engine */
    uint16_t clock;         /* 8000 or 16000 */
    char     fmtp[SDP_MAX_FMTP];
};

struct sdp_session {
    uint8_t  media_pts[32]; /* payload types listed in the first m= line */
    unsigned n_media_pts;
    char     origin_user[48];
    uint32_t session_id;
    uint32_t session_version;
    char     conn_addr[SDP_MAX_ADDR];
    char     conn_type[8];      /* "IP4" / "IP6" */
    bool     have_media;
    char     media_type[8];     /* "audio" */
    uint16_t media_port;
    char     media_proto[32];   /* "RTP/AVP" */
    uint16_t rtcp_port;         /* a=rtcp:<port> (0 when absent) */
    enum sdp_dir dir;
    unsigned ptime;             /* 0 when absent */
    unsigned maxptime;
    unsigned session_expires;   /* a=session-expires? (not standard) -> 0 */
    struct sdp_codec codecs[SDP_MAX_CODECS];
    unsigned ncodecs;
    /* RFC 4733 telephone-event for DTMF. 0 when the peer did not offer it.
     * dtmf_pt is the dynamic payload type; dtmf_clock is 8000 (or 16000). */
    uint8_t  dtmf_pt;
    uint16_t dtmf_clock;
    unsigned n_amr_nb_frames;   /* 0/1/2/4/8 derived from max-red */
    unsigned amr_nb_red;        /* max-red value (0 when absent) */
};

struct sdp_offer_cfg {
    const char *addr;           /* local media IPv4/IPv6 literal */
    uint16_t port;              /* local RTP port */
    bool     ipv6;
    bool     amr_nb;            /* include AMR-NB/8000 p=98 */
    bool     amr_wb;            /* include AMR-WB/16000 p=99 */
    unsigned ptime;             /* prefer 20 */
    uint8_t  dtmf_pt;           /* telephone-event PT to advertise (0=none) */
    enum sdp_dir dir;
    bool     hold;              /* force sendonly/inactive hold form */
    uint32_t session_id;
    const char *origin_user;
};

/* Answer config: the negotiated subset. */
struct sdp_answer_cfg {
    const char *addr;
    uint16_t port;
    bool     ipv6;
    /* Up to two accepted codecs. */
    struct sdp_codec accept[SDP_MAX_CODECS];
    unsigned naccept;
    /* telephone-event to accept in the answer (0 = none). */
    uint8_t  dtmf_pt;
    uint16_t dtmf_clock;
    unsigned ptime;
    enum sdp_dir dir;
    bool     hold;
    uint32_t session_id;
    const char *origin_user;
};

struct sdp_neg_result {
    bool     accepted;
    struct sdp_codec chosen[SDP_MAX_CODECS];
    unsigned nchosen;
    enum sdp_codec_id chosen_codec;  /* the single codec actually selected */
    enum sdp_dir local_dir;
    enum sdp_dir remote_dir;
    unsigned ptime;
    unsigned amr_nb_frames;     /* negotiated redundancy (0 = none) */
    bool     media_mismatch;    /* no jointly decodable codec in the offer */
    bool     remote_bandwidth_efficient; /* offer AMR lacked octet-align=1 (RFC 4867 default)
                                           * so it is bandwidth-efficient; we answer octet-align=1 */
    unsigned remote_amr_nb_red;
    uint16_t remote_port;
    /* Negotiated RFC 4733 telephone-event transport (0 = none). */
    uint8_t  dtmf_pt;
    uint16_t dtmf_clock;
};

bool sdp_parse(const char *buf, size_t len, struct sdp_session *out);
size_t sdp_build_offer(const struct sdp_offer_cfg *cfg, char *out, size_t cap);
size_t sdp_build_answer(const struct sdp_answer_cfg *cfg, char *out, size_t cap);
/* Normalise an SDP m=audio payload ordinal to the dynamic PT the media
 * engine should use for TX. AMR-NB p=98, AMR-WB p=99 by Nuxel convention; the
 * answerer must echo the offerer's PT for TX?  RTP PTs are per-direction, so
 * the answerer may pick its own for its stream; Nuxel always sends with the
 * PT it advertised. */
void sdp_neg_result_free(struct sdp_neg_result *r);

/* Offer/answer for a UE-originated INVITE (we offered, remote answered). */
bool sdp_negotiate_outgoing(const struct sdp_session *answer,
                            struct sdp_answer_cfg *answer_cfg,
                            struct sdp_neg_result *res);
/* Offer/answer for a UE-terminated INVITE (remote offered, we answer). */
bool sdp_negotiate_incoming(const struct sdp_session *offer,
                            const struct sdp_offer_cfg *local_caps,
                            struct sdp_answer_cfg *answer_cfg,
                            struct sdp_neg_result *res);
/* Build a hold/resume re-offer body from an already negotiated session. */
size_t sdp_build_reoffer(const struct sdp_answer_cfg *cfg, char *out, size_t cap);
const char *sdp_dir_name(enum sdp_dir d);
uint8_t sdp_codec_default_pt(enum sdp_codec_id id);
const char *sdp_codec_name(enum sdp_codec_id id);
#endif

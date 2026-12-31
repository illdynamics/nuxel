/* SPDX-License-Identifier: GPL-2.0-only
 *
 * sdp.c — bounded SDP offer/answer for MTSI AMR-NB/WB voice. See sdp.h.
 */
#include "sdp.h"
#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define SDP_AMR_NB_PT 98u
#define SDP_AMR_WB_PT 99u
#define SDP_AMR_NB_CLOCK 8000u
#define SDP_AMR_WB_CLOCK 16000u
#define SDP_DTMF_PT 101u
#define SDP_DTMF_CLOCK 8000u
#define SDP_PCMA_PT 8u
#define SDP_PCMA_CLOCK 8000u

const char *sdp_dir_name(enum sdp_dir d)
{
    switch (d) {
    case SDP_SENDONLY: return "sendonly";
    case SDP_RECVONLY: return "recvonly";
    case SDP_INACTIVE: return "inactive";
    case SDP_SENDRECV:
    default: return "sendrecv";
    }
}

uint8_t sdp_codec_default_pt(enum sdp_codec_id id)
{
    if (id == SDP_CODEC_AMR_WB) return (uint8_t)SDP_AMR_WB_PT;
    if (id == SDP_CODEC_TELEPHONE_EVENT) return (uint8_t)SDP_DTMF_PT;
    if (id == SDP_CODEC_PCMA) return (uint8_t)SDP_PCMA_PT;
    return (uint8_t)SDP_AMR_NB_PT;
}

const char *sdp_codec_name(enum sdp_codec_id id)
{
    if (id == SDP_CODEC_AMR_WB) return "AMR-WB";
    if (id == SDP_CODEC_TELEPHONE_EVENT) return "telephone-event";
    if (id == SDP_CODEC_PCMA) return "PCMA";
    return "AMR-NB";
}

static enum sdp_dir parse_dir(const char *v)
{
    if (!strcmp(v, "sendonly")) return SDP_SENDONLY;
    if (!strcmp(v, "recvonly")) return SDP_RECVONLY;
    if (!strcmp(v, "inactive")) return SDP_INACTIVE;
    return SDP_SENDRECV;
}

static bool copy_str(char *dst, size_t cap, const char *src, size_t len)
{
    if (len == 0 || len >= cap) return false;
    memcpy(dst, src, len);
    dst[len] = 0;
    return true;
}

/* Split "a=fmtp:98 mode-set=0,1,2;octet-align=1" -> pt + params. */
static bool parse_fmtp_pt(const char *v, unsigned *pt, const char **params)
{
    char *end = NULL;
    unsigned long p = strtoul(v, &end, 10);
    if (end == v || p > 127) return false;
    *pt = (unsigned)p;
    while (*end == ' ' || *end == '\t') end++;
    *params = end;
    return true;
}

static bool fmtp_has_octet_align(const char *params)
{
    const char *p = params;
    while (p && *p) {
        const char *eq = strchr(p, '=');
        const char *semi = strchr(p, ';');
        if (!eq) break;
        size_t kl = (size_t)(eq - p);
        const char *ve = semi ? semi : eq + strlen(eq);
        size_t vl = (size_t)(ve - eq - 1);
        if (kl == 11 && !strncasecmp(p, "octet-align", 11)) {
            return vl == 1 && eq[1] == '1';
        }
        p = semi ? semi + 1 : NULL;
    }
    return false;
}

static unsigned fmtp_max_red(const char *params)
{
    if (!params) return 0;
    const char *p = params;
    while (*p) {
        const char *semi = strchr(p, ';');
        if (!strncmp(p, "max-red=", 8)) {
            unsigned long v = strtoul(p + 8, NULL, 10);
            return v > 16 ? 16u : (unsigned)v;
        }
        p = semi ? semi + 1 : p + strlen(p);
    }
    return 0;
}

bool sdp_parse(const char *buf, size_t len, struct sdp_session *out)
{
    if (!buf || !out || len == 0) return false;
    memset(out, 0, sizeof *out);
    out->dir = SDP_SENDRECV;
    size_t i = 0;
    bool line1 = false;
    int amr_nb_idx = -1, amr_wb_idx = -1;
    int dtmf_idx = -1;
    while (i < len) {
        size_t e = i;
        while (e < len && buf[e] != '\n' && buf[e] != '\r') e++;
        size_t llen = e - i;
        if (e < len && buf[e] == '\r' && e + 1 < len && buf[e + 1] == '\n') e++;
        const char *l = buf + i;
        i = e + 1;
        if (llen < 2 || l[1] != '=') {
            if (llen == 0) continue;
            return false;
        }
        char type = l[0];
        const char *v = l + 2;
        size_t vl = llen - 2;
        if (!line1) {
            if (type != 'v' || vl < 1 || v[0] != '0') return false;
            line1 = true;
            continue;
        }
        switch (type) {
        case 'o': {
            char tmp[256];
            if (!copy_str(tmp, sizeof tmp, v, vl)) return false;
            char *sp = strchr(tmp, ' ');
            if (!sp) return false;
            if (!copy_str(out->origin_user, sizeof out->origin_user, tmp, (size_t)(sp - tmp))) return false;
            char *p = sp + 1; /* sess-id */
            out->session_id = (uint32_t)strtoul(p, NULL, 10);
            p = strchr(p, ' ');
            if (!p) return false;
            out->session_version = (uint32_t)strtoul(p + 1, NULL, 10);
            break;
        }
        case 's':
            break;
        case 'c': {
            char tmp[128];
            if (!copy_str(tmp, sizeof tmp, v, vl)) return false;
            /* RFC 4566: c=<nettype> <addrtype> <connection-address>
             * Be permissive about nettype/addrtype order: the address is the
             * token that is not IP4/IP6/IN. */
            char *tok = strtok(tmp, " ");
            char *addr = NULL;
            while (tok) {
                if (strcmp(tok, "IN") && strcmp(tok, "IP4") && strcmp(tok, "IP6")) {
                    addr = tok;
                    break;
                }
                if (!strncmp(tok, "IP4", 3) || !strncmp(tok, "IP6", 3)) {
                    if (!copy_str(out->conn_type, sizeof out->conn_type, tok, 3)) return false;
                }
                tok = strtok(NULL, " ");
            }
            if (!addr || !addr[0]) return false;
            /* Drop a /ttl suffix on multicast addresses. */
            char *slash = strchr(addr, '/');
            if (slash) *slash = 0;
            if (!copy_str(out->conn_addr, sizeof out->conn_addr, addr, strlen(addr))) return false;
            /* The RFC 4566 address type can appear after the address too
             * ("IN 1.2.3.4 IP4"); take it from the address's own suffix. */
            if (!out->conn_type[0]) return false;
            break;
        }
        case 'm': {
            if (out->have_media) break;   /* only the first media section matters */
            char tmp[256];
            if (!copy_str(tmp, sizeof tmp, v, vl)) return false;
            char *sp = strchr(tmp, ' ');
            if (!sp) return false;
            if (!copy_str(out->media_type, sizeof out->media_type, tmp, (size_t)(sp - tmp))) return false;
            char *port = sp + 1;
            char *pe = strchr(port, ' ');
            if (!pe) return false;
            *pe = 0;
            char *slash = strchr(port, '/');
            if (slash) *slash = 0;
            out->media_port = (uint16_t)strtoul(port, NULL, 10);
            char *proto = pe + 1;
            char *pv = strchr(proto, ' ');
            if (!pv) return false;
            *pv = 0;
            if (!copy_str(out->media_proto, sizeof out->media_proto, proto, strlen(proto))) return false;
            if (strcmp(out->media_type, "audio") != 0) return false;
            if (strcmp(out->media_proto, "RTP/AVP") != 0) return false;
            out->have_media = true;
            /* payload types list: dynamic ones are configured by rtpmap/fmtp */
            /* IANA/3GPP MTSI: the dynamic payload types in m=audio are
             * arbitrary (KPN offers AMR-NB as 100, not 98). Only rtpmap can
             * identify a codec; placeholders are resolved there and entries
             * whose rtpmap/fmtp never validate are dropped below. */
            char *pt = pv + 1;
            out->n_media_pts = 0;
            while (*pt) {
                while (*pt == ' ') pt++;
                if (!*pt) break;
                unsigned p = (unsigned)strtoul(pt, &pt, 10);
                if (p > 127) continue;
                if (out->n_media_pts < (unsigned)(sizeof out->media_pts / sizeof out->media_pts[0]))
                    out->media_pts[out->n_media_pts++] = (uint8_t)p;
                if (out->ncodecs >= SDP_MAX_CODECS) continue;
                /* Static payload types have a fixed IANA codec mapping and no
                 * a=rtpmap.  Only PCMA (PT 8, G.711 A-law) is supported by the
                 * media engine; other static PTs are ignored.  PCMA is the
                 * FIRST codec KPN offers and has no octet-align/framing
                 * semantics, so answering it sidesteps the bandwidth-efficient
                 * AMR mismatch that made the MGW drop our 200 OK. */
                if (p <= 95 && p != SDP_PCMA_PT) continue;
                struct sdp_codec *c = &out->codecs[out->ncodecs];
                memset(c, 0, sizeof *c);
                c->id = SDP_CODEC_NONE;
                c->pt = (uint8_t)p;
                if (p == SDP_PCMA_PT) {
                    /* Static PT 8 is already a known A-law codec.  An
                     * explicit rtpmap/8 below may still confirm it. */
                    c->id = SDP_CODEC_PCMA;
                    c->clock = SDP_PCMA_CLOCK;
                }
                out->ncodecs++;
            }
            break;
        }
        case 'a': {
            char tmp[320];
            if (!copy_str(tmp, sizeof tmp, v, vl)) return false;
            if (!strcmp(tmp, "sendrecv") || !strcmp(tmp, "sendonly") ||
                !strcmp(tmp, "recvonly") || !strcmp(tmp, "inactive")) {
                out->dir = parse_dir(tmp);
            } else if (!strncmp(tmp, "rtpmap:", 7)) {
                /* "pt name/clock[/params]" */
                char *p = tmp + 7;
                char *end = NULL;
                unsigned long pt = strtoul(p, &end, 10);
                if (end && (*end == ' ' || *end == '\t') && pt <= 127) {
                    p = end;
                    while (*p == ' ' || *p == '\t') p++;
                    char *slash = strchr(p, '/');
                    if (slash) {
                        *slash = 0;
                        unsigned long clk = strtoul(slash + 1, NULL, 10);
                        /* Locate the placeholder this m= line created. */
                        int idx = -1;
                        for (unsigned i = 0; i < out->ncodecs; i++)
                            if (out->codecs[i].pt == (uint8_t)pt && out->codecs[i].id == SDP_CODEC_NONE)
                                { idx = (int)i; break; }
                        bool listed = false;
                        for (unsigned i = 0; i < out->n_media_pts; i++)
                            if (out->media_pts[i] == (uint8_t)pt) { listed = true; break; }
                        /* PT 8 is already resolved from m=; an explicit
                         * a=rtpmap:8 must validate rather than be dropped
                         * because there is no SDP_CODEC_NONE placeholder. */
                        if (idx < 0 && pt == SDP_PCMA_PT) {
                            for (unsigned i = 0; i < out->ncodecs; i++)
                                if (out->codecs[i].pt == SDP_PCMA_PT &&
                                    out->codecs[i].id == SDP_CODEC_PCMA)
                                    { idx = (int)i; break; }
                        }
                        if (idx >= 0 && listed) {
                            struct sdp_codec *c = &out->codecs[idx];
                            if (!strcasecmp(p, "AMR") && clk == SDP_AMR_NB_CLOCK && pt > 95) {
                                c->id = SDP_CODEC_AMR_NB;
                                c->clock = SDP_AMR_NB_CLOCK;
                                if (amr_nb_idx < 0) amr_nb_idx = idx;
                            } else if (!strcasecmp(p, "AMR-WB") && clk == SDP_AMR_WB_CLOCK && pt > 95) {
                                c->id = SDP_CODEC_AMR_WB;
                                c->clock = SDP_AMR_WB_CLOCK;
                                if (amr_wb_idx < 0) amr_wb_idx = idx;
                            } else if (!strcasecmp(p, "PCMA") && clk == SDP_PCMA_CLOCK &&
                                       (pt == SDP_PCMA_PT || pt > 95)) {
                                /* G.711 A-law.  Normally static PT 8 (already
                                 * resolved in the m= line), but tolerate an
                                 * explicit rtpmap.  No fmtp semantics. */
                                c->id = SDP_CODEC_PCMA;
                                c->clock = SDP_PCMA_CLOCK;
                            } else if (!strcasecmp(p, "telephone-event") && pt > 95 &&
                                       (clk == SDP_DTMF_CLOCK || clk == 16000)) {
                                /* RFC 4733 DTMF; 16 kHz is downclocked by media. */
                                c->id = SDP_CODEC_TELEPHONE_EVENT;
                                c->clock = (uint16_t)clk;
                                if (dtmf_idx < 0) dtmf_idx = idx;
                            }
                            /* Unknown/mismatched rtpmap stays SDP_CODEC_NONE and
                             * is dropped; it can never be selected. */
                        } else if (idx >= 0) {
                            /* Re-definition of a PT not listed in m=audio. */
                            out->codecs[idx].id = SDP_CODEC_NONE;
                        }
                    }
                }
            } else if (!strncmp(tmp, "fmtp:", 5)) {
                unsigned pt = 0; const char *params = NULL;
                char tmp2[320];
                snprintf(tmp2, sizeof tmp2, "%s", tmp + 5);
                if (!parse_fmtp_pt(tmp2, &pt, &params)) return false;
                int idx = -1;
                for (unsigned i = 0; i < out->ncodecs; i++)
                    if (out->codecs[i].pt == (uint8_t)pt)
                        { idx = (int)i; break; }
                /* fmtp for a codec not present in m=audio is not an offer;
                 * do not let it create or alter a codec. */
                if (idx < 0) {
                    /* Preserve unknown fmtp for later entries but do not fail
                     * or invent a codec. */
                } else if (out->codecs[idx].id == SDP_CODEC_PCMA ||
                           out->codecs[idx].id == SDP_CODEC_TELEPHONE_EVENT) {
                    /* PCMA/G.711 and telephone-event have no fmtp semantics
                     * in Nuxel's MTSI profile. */
                } else {
                    if (!copy_str(out->codecs[idx].fmtp, sizeof out->codecs[idx].fmtp,
                                  params, strlen(params))) return false;
                    /* AMR defaults to bandwidth-efficient when octet-align is
                     * absent; fmtp_has_octet_align records an explicit
                     * octet-aligned framing. */
                    out->codecs[idx].octet_align = fmtp_has_octet_align(params);
                    unsigned red = fmtp_max_red(params);
                    if (out->codecs[idx].id == SDP_CODEC_AMR_NB) {
                        out->amr_nb_red = red;
                        out->n_amr_nb_frames = red ? red : 0;
                    }
                }
            } else if (!strncmp(tmp, "ptime:", 6)) {
                out->ptime = (unsigned)strtoul(tmp + 6, NULL, 10);
            } else if (!strncmp(tmp, "maxptime:", 9)) {
                out->maxptime = (unsigned)strtoul(tmp + 9, NULL, 10);
            } else if (!strncmp(tmp, "rtcp:", 5)) {
                /* a=rtcp:<port> [IN IP4 addr] — peer RTCP (RR) endpoint. */
                out->rtcp_port = (uint16_t)strtoul(tmp + 5, NULL, 10);
            }
            break;
        }
        default:
            /* Unknown types are ignored (RFC 4566 requires tolerance). */
            break;
        }
    }
    if (!line1 || !out->have_media || !out->conn_addr[0]) return false;
    /* m=audio 0 means the stream is disabled (hold/disabled media, RFC 3264
     * 8.4). That is legal on an offer/answer and must not be rejected here. */
    /* Extract the negotiated telephone-event PT before filtering voice codecs. */
    if (dtmf_idx >= 0 && out->codecs[dtmf_idx].pt != 0 &&
        out->codecs[dtmf_idx].id == SDP_CODEC_TELEPHONE_EVENT) {
        out->dtmf_pt = out->codecs[dtmf_idx].pt;
        out->dtmf_clock = out->codecs[dtmf_idx].clock;
    }
    /* Drop telephone-event entries from the voice codec list (separate field).
     * Keep every AMR-NB/WB codec whose PT and clock are coherent, regardless of
     * whether the offer declared octet-align. RFC 4867 defaults a missing
     * octet-align to bandwidth-efficient mode (octet-align=0); we still answer
     * that codec, but the answer declares octet-align=1 (the framing our media
     * engine actually implements). pick_codecs() flags the remote mode so the
     * media layer can log/diagnose a genuine bit-packed downlink if one appears.
     * Dropping the codec here is what turned every KPN inbound offer into a 488. */
    unsigned w = 0;
    for (unsigned r = 0; r < out->ncodecs; r++) {
        enum sdp_codec_id id = out->codecs[r].id;
        if (id != SDP_CODEC_AMR_NB && id != SDP_CODEC_AMR_WB &&
            id != SDP_CODEC_PCMA)
            continue;   /* telephone-event and unresolved/unknown entries */
        if (out->codecs[r].pt == 0) continue;
        if (id == SDP_CODEC_PCMA) {
            if (out->codecs[r].clock != SDP_PCMA_CLOCK) continue;
        } else if (out->codecs[r].clock != (id == SDP_CODEC_AMR_WB ? SDP_AMR_WB_CLOCK : SDP_AMR_NB_CLOCK)) {
            continue;
        }
        out->codecs[w++] = out->codecs[r];
    }
    out->ncodecs = w;
    if (!out->ncodecs) return false;
    if (out->ptime == 0) out->ptime = 20;
    return true;
}

static uint32_t session_counter = 1;

static bool append_fmtp(char *out, size_t cap, size_t *n, const struct sdp_codec *c,
                        unsigned ptime)
{
    char fm[512];
    char tmp[SDP_MAX_FMTP + 64];
    /* PCMA has no fmtp; only AMR carries an octet-aligned fmtp line. */
    if (c->id != SDP_CODEC_AMR_NB && c->id != SDP_CODEC_AMR_WB) return true;
    /* The answer SDP always declares the octet-aligned framing our media engine
     * actually implements. Echo the offer's own fmtp verbatim (parameter order
     * is insignificant to SDP, but preserving it is the safest interop choice),
     * then make octet-align unambiguously 1:
     *   - octet-align=1 already present  -> leave as-is
     *   - octet-align=0 present          -> rewrite the value to 1 in place
     *   - absent (RFC 4867 defaults to bandwidth-efficient) -> append ;octet-align=1
     * We never add mode-set/mode-change-capability/max-red here: those are the
     * offerer's own constraints and inventing our own would make the answer
     * disagree with the offer (the classic "answer a codec the caller never
     * offered" failure). */
    snprintf(tmp, sizeof tmp, "%s", c->fmtp[0] ? c->fmtp :
             "mode-set=0,1,2,3,4,5,6,7;max-red=0");
    char *oa = strstr(tmp, "octet-align=");
    if (oa) {
        if (oa[12] == '0') oa[12] = '1';   /* octet-align=0 -> octet-align=1 */
        /* octet-align=1 is already correct */
    } else {
        size_t L = strlen(tmp);
        while (L && (tmp[L-1] == ';' || tmp[L-1] == ' ')) tmp[--L] = '\0';
        snprintf(tmp + L, sizeof tmp - L, "%soctet-align=1", L ? ";" : "");
    }
    int k = snprintf(fm, sizeof fm, "a=fmtp:%u %s\r\n", (unsigned)c->pt, tmp);
    if (k < 0 || (size_t)k >= sizeof fm) return false;
    if (!strstr(fm, "octet-align=1")) return false;
    (void)ptime;
    k = snprintf(out + *n, cap - *n, "%s", fm);
    if (k < 0 || (size_t)k >= cap - *n) return false;
    *n += (size_t)k;
    return true;
}

static bool append_rtpmap(char *out, size_t cap, size_t *n, const struct sdp_codec *c)
{
    const char *name;
    if (c->id == SDP_CODEC_AMR_WB) name = "AMR-WB";
    else if (c->id == SDP_CODEC_PCMA) name = "PCMA";
    else name = "AMR";
    /* Static IANA payload types (PT 8 = PCMA/8000) use the 2-field form;
     * the /1 channel-count suffix is optional but some MGWs are stricter
     * than RFC 4566 and expect the canonical PCMA/8000 spelling. */
    int k = snprintf(out + *n, cap - *n, "a=rtpmap:%u %s/%u%s\r\n", (unsigned)c->pt,
                     name, (unsigned)c->clock,
                     c->id == SDP_CODEC_PCMA ? "" : "/1");
    if (k < 0 || (size_t)k >= cap - *n) return false;
    *n += (size_t)k;
    return true;
}

static size_t build_common(const char *addr, uint16_t port, bool ipv6,
                           uint32_t session_id, const char *user,
                           enum sdp_dir dir, bool hold,
                           const struct sdp_codec *codecs, unsigned ncodecs,
                           unsigned ptime, uint8_t dtmf_pt,
                           char *out, size_t cap)
{
    if (!addr || !addr[0] || !out || !cap) return 0;
    size_t n = 0;
    enum sdp_dir d = dir;
    if (hold) {
        if (dir == SDP_SENDRECV) d = SDP_SENDONLY;
        else if (dir == SDP_SENDONLY || dir == SDP_RECVONLY) d = SDP_INACTIVE;
    }
    int k = snprintf(out, cap,
        "v=0\r\n"
        "o=%s %u %u IN %s %s\r\n"
        "s=-\r\n"
        "t=0 0\r\n"
        "c=IN %s %s\r\n",
        user ? user : "nuxel", (unsigned)session_id,
        (unsigned)(session_counter++ & 0x7fffffff),
        ipv6 ? "IP6" : "IP4", addr, ipv6 ? "IP6" : "IP4", addr);
    if (k < 0 || (size_t)k >= cap) return 0;
    n = (size_t)k;
    n += (size_t)snprintf(out + n, cap - n, "m=audio %u RTP/AVP", (unsigned)port);
    for (unsigned i = 0; i < ncodecs; i++)
        n += (size_t)snprintf(out + n, cap - n, " %u", (unsigned)codecs[i].pt);
    if (dtmf_pt)
        n += (size_t)snprintf(out + n, cap - n, " %u", (unsigned)dtmf_pt);
    n += (size_t)snprintf(out + n, cap - n, "\r\na=%s\r\n", sdp_dir_name(d));
    for (unsigned i = 0; i < ncodecs; i++) {
        if (!append_rtpmap(out, cap, &n, &codecs[i])) return 0;
        if (!append_fmtp(out, cap, &n, &codecs[i], ptime)) return 0;
    }
    if (dtmf_pt) {
        int k = snprintf(out + n, cap - n, "a=rtpmap:%u telephone-event/8000\r\n",
                         (unsigned)dtmf_pt);
        if (k < 0 || (size_t)k >= cap - n) return 0;
        n += (size_t)k;
        k = snprintf(out + n, cap - n, "a=fmtp:%u 0-15\r\n", (unsigned)dtmf_pt);
        if (k < 0 || (size_t)k >= cap - n) return 0;
        n += (size_t)k;
    }
    n += (size_t)snprintf(out + n, cap - n, "a=ptime:%u\r\n", ptime ? ptime : 20);
    return n < cap ? n : 0;
}

size_t sdp_build_offer(const struct sdp_offer_cfg *cfg, char *out, size_t cap)
{
    if (!cfg) return 0;
    struct sdp_codec c[2];
    unsigned n = 0;
    if (cfg->amr_nb) {
        memset(&c[n], 0, sizeof c[n]);
        c[n].id = SDP_CODEC_AMR_NB; c[n].pt = (uint8_t)SDP_AMR_NB_PT; c[n].clock = SDP_AMR_NB_CLOCK;
        n++;
    }
    if (cfg->amr_wb) {
        memset(&c[n], 0, sizeof c[n]);
        c[n].id = SDP_CODEC_AMR_WB; c[n].pt = (uint8_t)SDP_AMR_WB_PT; c[n].clock = SDP_AMR_WB_CLOCK;
        n++;
    }
    if (!n) return 0;
    return build_common(cfg->addr, cfg->port, cfg->ipv6,
                        cfg->session_id ? cfg->session_id : 0x4e55584cu,
                        cfg->origin_user, cfg->dir, cfg->hold, c, n,
                        cfg->ptime ? cfg->ptime : 20,
                        cfg->dtmf_pt ? cfg->dtmf_pt : (uint8_t)SDP_DTMF_PT,
                        out, cap);
}

size_t sdp_build_answer(const struct sdp_answer_cfg *cfg, char *out, size_t cap)
{
    if (!cfg || !cfg->naccept) return 0;
    unsigned n = cfg->naccept > SDP_MAX_CODECS ? SDP_MAX_CODECS : cfg->naccept;
    return build_common(cfg->addr, cfg->port, cfg->ipv6,
                        cfg->session_id ? cfg->session_id : 0x4e55584du,
                        cfg->origin_user, cfg->dir, cfg->hold, cfg->accept, n,
                        cfg->ptime ? cfg->ptime : 20,
                        cfg->dtmf_pt, out, cap);
}

size_t sdp_build_reoffer(const struct sdp_answer_cfg *cfg, char *out, size_t cap)
{
    return sdp_build_answer(cfg, out, cap);
}

void sdp_neg_result_free(struct sdp_neg_result *r)
{
    if (r) memset(r, 0, sizeof *r);
}

/* Copy the offerer's accepted AMR codec into the answer verbatim (PT, clock,
 * fmtp), so m=audio and a=rtpmap point at what the peer actually offered. */
static void accept_offered_codec(struct sdp_answer_cfg *acfg,
                                 const struct sdp_codec *c)
{
    acfg->accept[acfg->naccept] = *c;
    acfg->accept[acfg->naccept].octet_align = true;
    acfg->naccept++;
}

static bool pick_codecs(const struct sdp_session *s,
                        bool want_nb, bool want_wb,
                        struct sdp_answer_cfg *acfg,
                        struct sdp_neg_result *res)
{
    /* Prefer G.711 PCMA when the offer carries it (it is the FIRST codec KPN
     * offers and has NO octet-align/framing semantics).  Answering PCMA avoids
     * the RFC 4867 bandwidth-efficient AMR mismatch that made the carrier MGW
     * drop our previous 200 OK and never ACK.  When PCMA is unavailable, fall
     * back to the pre-existing octet-aligned AMR negotiation. */
    for (unsigned i = 0; i < s->ncodecs; i++)
        if (s->codecs[i].id == SDP_CODEC_PCMA) {
            accept_offered_codec(acfg, &s->codecs[i]);
            res->chosen[res->nchosen++] = s->codecs[i];
            res->chosen_codec = SDP_CODEC_PCMA;
            return true;
        }
    bool have_nb = false, have_wb = false;
    for (unsigned i = 0; i < s->ncodecs; i++) {
        /* Answering must mirror one of the offerer's codecs exactly: its PT,
         * its clock rate, and an octet-aligned framing we actually implement.
         * Never invent a local PT the offerer did not list (that 200 OK is
         * unanswerable and the caller simply never sends the ACK). A missing
         * octet-align in the offer means bandwidth-efficient (RFC 4867); we
         * still select the codec and declare octet-align=1 in our answer. */
        if (s->codecs[i].id == SDP_CODEC_AMR_NB && want_nb && !have_nb) {
            accept_offered_codec(acfg, &s->codecs[i]);
            res->chosen[res->nchosen++] = s->codecs[i];
            res->chosen_codec = SDP_CODEC_AMR_NB;
            res->amr_nb_frames = s->n_amr_nb_frames;
            res->remote_amr_nb_red = s->amr_nb_red;
            if (!s->codecs[i].octet_align) res->remote_bandwidth_efficient = true;
            have_nb = true;
        } else if (s->codecs[i].id == SDP_CODEC_AMR_WB && want_wb && !have_wb) {
            accept_offered_codec(acfg, &s->codecs[i]);
            res->chosen[res->nchosen++] = s->codecs[i];
            res->chosen_codec = SDP_CODEC_AMR_WB;
            if (!s->codecs[i].octet_align) res->remote_bandwidth_efficient = true;
            have_wb = true;
        }
        if (acfg->naccept >= SDP_MAX_CODECS) break;
    }
    return have_nb || have_wb;
}

static void dirs_from_session(const struct sdp_session *s, enum sdp_dir local_pref,
                              struct sdp_neg_result *res)
{
    res->remote_dir = s->dir;
    /* For an answerer: remote sendonly -> we recvonly (etc.), then intersect
     * with our own preference (always sendrecv in normal calls). */
    enum sdp_dir mirror = SDP_SENDRECV;
    switch (s->dir) {
    case SDP_SENDONLY: mirror = SDP_RECVONLY; break;
    case SDP_RECVONLY: mirror = SDP_SENDONLY; break;
    case SDP_INACTIVE: mirror = SDP_INACTIVE; break;
    default: mirror = SDP_SENDRECV; break;
    }
    if (local_pref == SDP_SENDRECV) res->local_dir = mirror;
    else if (local_pref == SDP_INACTIVE || mirror == SDP_INACTIVE) res->local_dir = SDP_INACTIVE;
    else if (local_pref == mirror) res->local_dir = mirror;
    else res->local_dir = SDP_SENDONLY; /* conservative: still can send */
}

bool sdp_negotiate_incoming(const struct sdp_session *offer,
                            const struct sdp_offer_cfg *caps,
                            struct sdp_answer_cfg *acfg,
                            struct sdp_neg_result *res)
{
    if (!offer || !caps || !acfg || !res) return false;
    memset(acfg, 0, sizeof *acfg);
    memset(res, 0, sizeof *res);
    if (!pick_codecs(offer, caps->amr_nb, caps->amr_wb, acfg, res)) {
        /* A structurally valid offer with no codec both sides speak is an
         * SDP answer failure, not a broken INVITE: the UAS must answer 488. */
        res->media_mismatch = true;
        return false;
    }
    /* Accept the offer's telephone-event transport. We can only send DTMF if
     * we have a media direction that sends (sendrecv/sendonly). */
    if (offer->dtmf_pt) {
        acfg->dtmf_pt = offer->dtmf_pt;
        acfg->dtmf_clock = offer->dtmf_clock ? offer->dtmf_clock : SDP_DTMF_CLOCK;
        res->dtmf_pt = acfg->dtmf_pt;
        res->dtmf_clock = acfg->dtmf_clock;
    }
    acfg->addr = caps->addr;
    acfg->port = caps->port;
    acfg->ipv6 = caps->ipv6;
    acfg->ptime = offer->ptime ? offer->ptime : (caps->ptime ? caps->ptime : 20);
    if (acfg->ptime < 10 || acfg->ptime > 120) acfg->ptime = 20;
    res->ptime = acfg->ptime;
    dirs_from_session(offer, caps->dir, res);
    acfg->dir = res->local_dir;
    acfg->hold = caps->hold;
    acfg->session_id = caps->session_id;
    acfg->origin_user = caps->origin_user;
    res->accepted = true;
    res->remote_port = offer->media_port;
    return true;
}

bool sdp_negotiate_outgoing(const struct sdp_session *answer,
                            struct sdp_answer_cfg *acfg,
                            struct sdp_neg_result *res)
{
    if (!answer || !acfg || !res) return false;
    memset(acfg, 0, sizeof *acfg);
    memset(res, 0, sizeof *res);
    /* The answer must select one codec we offered.  PCMA is accepted and
     * selected alone; legacy AMR remains the fallback for older peers. */
    for (unsigned i = 0; i < answer->ncodecs; i++) {
        if (answer->codecs[i].id != SDP_CODEC_AMR_NB &&
            answer->codecs[i].id != SDP_CODEC_AMR_WB &&
            answer->codecs[i].id != SDP_CODEC_PCMA)
            continue;
        /* PCMA must be the single selected codec when the peer chose it;
         * never keep advertising AMR as a second selected codec. */
        if (acfg->naccept >= SDP_MAX_CODECS) break;
        acfg->accept[acfg->naccept++] = answer->codecs[i];
        res->chosen[res->nchosen++] = answer->codecs[i];
        res->chosen_codec = answer->codecs[i].id;
        if (answer->codecs[i].id == SDP_CODEC_PCMA) break;
    }
    if (!acfg->naccept) return false;
    acfg->ptime = answer->ptime ? answer->ptime : 20;
    res->ptime = acfg->ptime;
    /* Accept the answer's telephone-event transport (0 when the peer did not
     * echo one). We advertised SDP_DTMF_PT; the answer should echo the same
     * PT, but accept any >95 dynamic PT the peer signalled for DTMF. */
    if (answer->dtmf_pt) {
        acfg->dtmf_pt = answer->dtmf_pt;
        acfg->dtmf_clock = answer->dtmf_clock ? answer->dtmf_clock : SDP_DTMF_CLOCK;
        res->dtmf_pt = acfg->dtmf_pt;
        res->dtmf_clock = acfg->dtmf_clock;
    }
    dirs_from_session(answer, SDP_SENDRECV, res);
    if (answer->n_amr_nb_frames) {
        res->amr_nb_frames = answer->n_amr_nb_frames;
        res->remote_amr_nb_red = answer->amr_nb_red;
    }
    acfg->dir = res->local_dir;
    acfg->hold = false;
    res->accepted = true;
    res->remote_port = answer->media_port;
    return true;
}

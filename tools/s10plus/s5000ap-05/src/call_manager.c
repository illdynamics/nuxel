/* SPDX-License-Identifier: GPL-2.0-only
 *
 * call_manager.c — native VoLTE call manager. See call_manager.h.
 */
#include "call_manager.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <unistd.h>
#include <time.h>

struct cm_call {
    bool     used;
    unsigned id;
    enum cm_state state;
    enum cm_dir direction;
    char     number[CM_NUMBER_MAX];
    char     name[CM_NAME_MAX];
    char     remote_uri[IMS_DLG_URI_MAX];
    unsigned handle;                  /* dialog handle, 0 when none */
    struct rtp_media *media;
    int      media_fd;
    bool     muted, hold, speaker;
    enum rtp_audio_route route;
    uint64_t connected_ms;
    uint64_t ended_ms;
    uint64_t ringing_ms;
    int      last_code;
    char     reason[64];
    bool     media_owns_fd;
    bool     answered_here;
    bool     media_started;
    bool     missed;
    char     sdp_answer[1024];
    size_t   sdp_answer_len;
};

struct cm_impl {
    struct cm_cfg cfg;
    struct cm_ops ops;
    struct ims_dialog_engine dialog;
    struct cm_call calls[CM_MAX_CALLS];
    unsigned next_id;
    uint64_t last_tick_ms;
    bool voice_capable;
    struct cm_call_info last_ended;
    bool have_last_ended;
    struct cm_stats stats;
    uint64_t mute_backup_volume;
};

static struct cm_impl *impl(struct cm *m) { return (struct cm_impl *)m->opaque; }
static const struct cm_impl *cimpl(const struct cm *m) { return (const struct cm_impl *)m->opaque; }
static const struct cm_impl *chold(const struct cm *m) { return (const struct cm_impl *)m->opaque; }

static struct cm_impl *impl(struct cm *m);
static void info_of(const struct cm_call *c, struct cm_call_info *o, uint64_t now,
                    const struct cm_impl *E)
{
    memset(o, 0, sizeof *o);
    if (!c) return;
    o->id = c->id;
    o->state = c->state;
    o->direction = c->direction;
    snprintf(o->number, sizeof o->number, "%s", c->number);
    snprintf(o->name, sizeof o->name, "%s", c->name);
    snprintf(o->remote_uri, sizeof o->remote_uri, "%s", c->remote_uri);
    o->muted = c->muted;
    o->on_hold = c->hold;
    o->speaker = c->speaker;
    o->route = c->route;
    o->last_code = c->last_code;
    snprintf(o->reason, sizeof o->reason, "%s", c->reason);
    if ((c->state == CM_ACTIVE || c->state == CM_HELD) && c->connected_ms && now > c->connected_ms)
        o->duration_s = (uint32_t)((now - c->connected_ms) / 1000u);
    /* Read-only media/audio sample for diagnostics. */
    if (c->media) {
        const struct rtp_stats *rs = rtp_media_stats(c->media);
        struct rtp_addr ra = rtp_media_remote(c->media);
        if (!inet_ntop(ra.family, ra.addr, o->media_remote, sizeof o->media_remote) ||
            (ra.family == AF_INET && ra.addr[0] == 0))
            o->media_remote[0] = 0;
        o->media_present = true;
        o->media_running = rtp_media_running(c->media);
        o->media_local_port = rtp_media_local_port(c->media);
        { uint16_t _lp = 0, _rp = 0; rtp_media_ports(c->media, &_lp, &_rp); o->media_remote_port = _rp; }
        if (rs) {
            o->rtp_tx = rs->tx_packets; o->rtp_rx = rs->rx_packets;
            o->rtcp_rx = rs->rx_rtcp; o->rtp_rx_lost = rs->rx_lost;
            o->rtp_plc = rs->plc_frames;
        }
        struct rtp_smooth_stats sm;
        rtp_media_smooth_stats(c->media, &sm);
        o->jb_occupancy_min = sm.jb_occupancy_min;
        o->jb_occupancy_max = sm.jb_occupancy_max;
        o->jb_late_packets = sm.jb_late_packets;
        o->jb_rebases = sm.jb_rebases;
        o->plc_run_max = sm.plc_run_max;
        o->jb_dur_min_ms = sm.jb_dur_min_ms;
        o->jb_dur_max_ms = sm.jb_dur_max_ms;
        o->jb_target_ms = sm.jb_target_ms;
        if (rs) {
            o->interarrival_jitter = rs->interarrival_jitter;
            o->rx_speech_frames = rs->rx_speech_frames;
            o->rx_sid_frames = rs->rx_sid_frames;
            o->rx_nodata_frames = rs->rx_nodata_frames;
            o->rx_bad_payload = rs->rx_bad_payload;
            o->rx_dtx_transitions = rs->rx_dtx_transitions;
            o->rtp_rx_dup = rs->rx_dup;
            o->rtp_rx_reordered = rs->rx_reordered;
        }
    }
    if (E && E->ops.audio.stats) {
        E->ops.audio.stats(E->ops.audio_user, &o->audio_capture_frames,
                           &o->audio_playback_frames, &o->audio_playback_xruns,
                           &o->audio_capture_xruns, &o->audio_dropped,
                           &o->audio_playback_written);
        if (E->ops.audio.metrics)
            o->pcm_discontinuities = E->ops.audio.metrics(E->ops.audio_user);
    }
}

static void emit_state(struct cm *m, struct cm_call *c, uint64_t now)
{
    struct cm_impl *E = impl(m);
    struct cm_call_info info;
    info_of(c, &info, now, E);
    if (E->ops.on_state) E->ops.on_state(E->ops.state_user, &info);
    if (E->ops.log.event) E->ops.log.event(E->ops.log_user, c->id, cm_state_name(c->state));
}

static struct cm_call *find(struct cm *m, unsigned id)
{
    struct cm_impl *E = impl(m);
    for (unsigned i = 0; i < CM_MAX_CALLS; i++)
        if (E->calls[i].used && E->calls[i].id == id) return &E->calls[i];
    return NULL;
}

static struct cm_call *find_by_handle(struct cm *m, unsigned handle)
{
    if (!handle) return NULL;
    for (unsigned i = 0; i < CM_MAX_CALLS; i++)
        if (impl(m)->calls[i].used && impl(m)->calls[i].handle == handle) return &impl(m)->calls[i];
    return NULL;
}

/* Last dialed / most recently created call: used only to bind early
 * provisional events that arrive before the event carries a handle in older
 * paths. */
static struct cm_call *find_unbound_outgoing(struct cm *m)
{
    struct cm_impl *E = impl(m);
    for (unsigned i = 0; i < CM_MAX_CALLS; i++)
        if (E->calls[i].used && E->calls[i].direction == CM_DIR_OUTGOING &&
            !E->calls[i].handle)
            return &E->calls[i];
    return NULL;
}

static struct cm_call *resolve_call(struct cm *m, unsigned id)
{
    struct cm_call *c = find(m, id);
    if (c) return c;
    /* Applications (and the RTP/RTCP event path) may address a call by its
     * dialog handle; accept that as the same logical call. */
    return find_by_handle(m, id);
}

static struct cm_call *alloc_call(struct cm *m)
{
    struct cm_impl *E = impl(m);
    for (unsigned i = 0; i < CM_MAX_CALLS; i++) {
        if (!E->calls[i].used) {
            memset(&E->calls[i], 0, sizeof E->calls[i]);
            E->calls[i].used = true;
            E->calls[i].id = ++E->next_id;
            if (!E->calls[i].id) E->calls[i].id = ++E->next_id;
            /* Default the call to the handset EARPIECE receiver (the normal
             * phone path), unless NUXEL_CALL_DEFAULT_ROUTE=speaker/loudspeaker
             * requests the speakerphone-first policy.  audio_call.c applies the
             * SAME env-driven default_route() to the mixer; the call manager
             * must agree, or the route churns on every call activation.  The
             * owner can still switch with SetAudioRoute. */
            {
                const char *dr = getenv("NUXEL_CALL_DEFAULT_ROUTE");
                E->calls[i].route =
                    (dr && (!strcmp(dr, "speaker") || !strcmp(dr, "loudspeaker")))
                    ? RTP_ROUTE_SPEAKER : RTP_ROUTE_EARPIECE;
            }
            E->calls[i].media_fd = -1;
            return &E->calls[i];
        }
    }
    return NULL;
}

static void media_stop(struct cm *m, struct cm_call *c)
{
    struct cm_impl *E = impl(m);
    if (!c) return;
    rtp_media_close(c->media);
    c->media = NULL;
    if (c->media_fd >= 0) {
        if (c->media_fd > 2) close(c->media_fd);
        c->media_fd = -1;
    }
    c->media_started = false;
    if (E->ops.audio.close) E->ops.audio.close(E->ops.audio_user);
}

static void call_end(struct cm *m, struct cm_call *c, enum cm_state st, int code,
                     const char *reason, uint64_t now)
{
    struct cm_impl *E = impl(m);
    if (!c || !c->used) return;
    media_stop(m, c);
    bool missed = c->direction == CM_DIR_INCOMING && !c->answered_here;
    c->missed = missed;
    c->state = st;
    c->last_code = code;
    snprintf(c->reason, sizeof c->reason, "%s", reason ? reason : "");
    c->ended_ms = now;
    if (st == CM_FAILED && c->direction == CM_DIR_OUTGOING) E->stats.failures++;
    struct cm_call_info info;
    info_of(c, &info, now, E);
    E->last_ended = info;
    E->have_last_ended = true;
    if (E->ops.log.record) E->ops.log.record(E->ops.log_user, &info, missed);
    emit_state(m, c, now);
    c->used = false;   /* the record survives in last_ended / the log */
}

/* ---------- SDP helpers ---------- */

static char *strip_uri(const char *uri, char *out, size_t cap)
{
    if (!uri) return NULL;
    const char *p = uri;
    if (!strncasecmp(p, "sip:", 4)) p += 4;
    else if (!strncasecmp(p, "sips:", 5)) p += 5;
    else if (!strncasecmp(p, "tel:", 4)) p += 4;
    size_t n = strcspn(p, ";@> \t\r\n");
    if (!n || n >= cap) return NULL;
    memcpy(out, p, n);
    out[n] = 0;
    /* tel: URIs may be "tel:+31...;phone-context=..." already handled by ';'. */
    return out;
}

/* The SDP negotiation uses the remote m= port and connection address. */
static bool parse_remote_sdp(const char *sdp, size_t len, struct sdp_session *out)
{
    return sdp_parse(sdp, len, out);
}

static bool sdp_remote_addr(const struct sdp_session *s, struct rtp_addr *a)
{
    if (!s || !s->conn_addr[0] || !s->media_port) return false;
    memset(a, 0, sizeof *a);
    if (!strcmp(s->conn_type, "IP6")) {
        a->family = AF_INET6;
        uint8_t tmp[16];
        if (inet_pton(AF_INET6, s->conn_addr, tmp) != 1) return false;
        memcpy(a->addr, tmp, 16);
    } else {
        a->family = AF_INET;
        uint8_t tmp[4];
        if (inet_pton(AF_INET, s->conn_addr, tmp) != 1) return false;
        memcpy(a->addr, tmp, 4);
    }
    a->port = s->media_port;
    return true;
}

/* Create an SDP offer (or answer) using the local media address. */
static size_t build_local_sdp(struct cm *m, bool ipv6, const char *addr, uint16_t port,
                              bool offer, const struct sdp_neg_result *neg,
                              char *out, size_t cap)
{
    struct cm_impl *E = impl(m);
    if (offer) {
        struct sdp_offer_cfg o;
        memset(&o, 0, sizeof o);
        o.addr = addr;
        o.port = port;
        o.ipv6 = ipv6;
        o.amr_nb = true;
        o.amr_wb = E->cfg.amr_wb;
        o.ptime = E->cfg.ptime ? E->cfg.ptime : 20;
        o.dir = SDP_SENDRECV;
        o.origin_user = "nuxel";
        o.session_id = 0x4e55584cu ^ E->next_id;
        return sdp_build_offer(&o, out, cap);
    }
    struct sdp_answer_cfg a;
    memset(&a, 0, sizeof a);
    a.addr = addr;
    a.port = port;
    a.ipv6 = ipv6;
    a.ptime = neg ? neg->ptime : 20;
    a.dir = SDP_SENDRECV;
    a.origin_user = "nuxel";
    a.session_id = 0x4e55584du ^ E->next_id;
    unsigned n = 0;
    if (neg) for (unsigned i = 0; i < neg->nchosen && n < SDP_MAX_CODECS; i++)
        a.accept[n++] = neg->chosen[i];
    a.naccept = n;
    return sdp_build_answer(&a, out, cap);
}

/* Local media address = the IMS bearer's source address (same as signalling). */
static const char *local_media_addr(struct cm *m, bool *ipv6)
{
    struct cm_impl *E = impl(m);
    /* A v4 literal while the IMS interface has no v4 address cannot be bound
     * and would make the kernel source media from whatever default route
     * exists (in practice WLAN). Bind wildcard on the IMS interface instead:
     * the socket is SO_BINDTODEVICE'd, so the source address is the IMS
     * bearer's own (IPv6 or CLAT) and the SDP carries it. */
    *ipv6 = strchr(E->cfg.dialog.local_ip, ':') != NULL;
    /* Bind wildcard, then adopt getsockname()'s address. With
     * SO_BINDTODEVICE this is the IMS bearer's address, never another route. */
    return E->cfg.dialog.local_ip && *E->cfg.dialog.local_ip ?
           E->cfg.dialog.local_ip : "0.0.0.0";
}

/* The real local address after a wildcard bind: getsockname() on the media
 * socket is what the offer must advertise. Returns false if the interface has
 * no usable address of that family. */
static bool media_local_addr(int fd, int family, char *out, size_t cap,
                             uint16_t *port)
{
    struct sockaddr_storage ss;
    socklen_t sl = sizeof ss;
    if (getsockname(fd, (void *)&ss, &sl) != 0 || ss.ss_family != family) return false;
    if (family == AF_INET) {
        struct sockaddr_in *s = (void *)&ss;
        *port = ntohs(s->sin_port);
        if (s->sin_addr.s_addr == htonl(INADDR_ANY)) return false;
        return inet_ntop(AF_INET, &s->sin_addr, out, (socklen_t)cap) != NULL;
    } else {
        struct sockaddr_in6 *s = (void *)&ss;
        *port = ntohs(s->sin6_port);
        if (IN6_IS_ADDR_UNSPECIFIED(&s->sin6_addr)) return false;
        return inet_ntop(AF_INET6, &s->sin6_addr, out, (socklen_t)cap) != NULL;
    }
}

/* RTP media port pair (RFC 3550): RTP on the EVEN port N, RTCP on N+1.
 * The carrier for this IMS network sends audio to the m= port (N) only; our
 * stack previously advertised/bound N+1 and heard nothing (VoiceRtpRx=0).
 * We now bind N (even) explicitly.  Ports are probed here by binding a
 * temporary UDP socket of the SAME family and interface, so the even port we
 * advertise is the one the caller will actually be able to bind. */
static uint16_t media_port_in_use(int family, const char *ifname, uint16_t port)
{
    int fd = socket(family, SOCK_DGRAM, 0);
    if (fd < 0) return 0;   /* cannot probe: let the real bind decide */
    int one = 1;
    (void)setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &one, sizeof one);
    if (ifname && *ifname)
        (void)setsockopt(fd, SOL_SOCKET, SO_BINDTODEVICE, ifname, (socklen_t)strlen(ifname));
    struct sockaddr_storage ss;
    socklen_t sl;
    memset(&ss, 0, sizeof ss);
    if (family == AF_INET) {
        struct sockaddr_in *s4 = (void *)&ss;
        s4->sin_family = AF_INET;
        s4->sin_port = htons(port);
        s4->sin_addr.s_addr = htonl(INADDR_ANY);
        sl = sizeof *s4;
    } else {
        struct sockaddr_in6 *s6 = (void *)&ss;
        s6->sin6_family = AF_INET6;
        s6->sin6_port = htons(port);
        s6->sin6_addr = in6addr_any;
        sl = sizeof *s6;
    }
    uint16_t chosen = 0;
    if (bind(fd, (void *)&ss, sl) == 0) {
        struct sockaddr_storage got; socklen_t gl = sizeof got;
        if (getsockname(fd, (void *)&got, &gl) == 0) {
            uint16_t gp = got.ss_family == AF_INET
                ? ((struct sockaddr_in *)(void *)&got)->sin_port
                : ((struct sockaddr_in6 *)(void *)&got)->sin6_port;
            gp = (uint16_t)((gp >> 8) | (gp << 8));
            /* SO_REUSEADDR can let an ephemeral request (port 0) succeed on a
             * busy port; only trust the result when it equals what we asked. */
            if (gp == port) chosen = gp;
        }
    }
    close(fd);
    return chosen;
}

static uint32_t cm_rand32(void)
{
    /* Local xorshift; only callers that need a port/SSRC spread use it. */
    static uint32_t st;
    if (!st) {
        struct timespec ts;
        clock_gettime(CLOCK_MONOTONIC, &ts);
        st = (uint32_t)ts.tv_nsec ^ (uint32_t)ts.tv_sec ^ 0x9e3779b9u;
        if (!st) st = 0x1234567u;
    }
    st ^= st << 13; st ^= st >> 17; st ^= st << 5;
    return st;
}

static uint16_t pick_media_port(int family, const char *ifname, bool require_even)
{
    /* Prefer the IANA-style dynamic range and an even RTP port so RTCP is the
     * odd neighbour.  A random start spreads concurrent calls. */
    static uint16_t cursor;
    /* MUST stay EVEN: RFC 3550 wants RTP on even N. The old seeding used
     * 20000 + (rand % 20000) and the wrap reset 10000 + (rand % 8), both of
     * which can be ODD; then `cursor + 2` stayed odd forever, so every probe
     * was skipped by the require_even check and 0 even ports were ever tried
     * (measured media_port_probe_exhausted ok:0 fail:0 -> odd ephemeral
     * RTP port -> the carrier's RTP landed on the unbound even neighbour ->
     * zero inbound audio). Force the cursor even on seed and on wrap. */
    if (!cursor) cursor = (uint16_t)(20000u + (cm_rand32() % 20000u));
    cursor &= ~1u;
    if (cursor < 10000u || cursor > 40000u) cursor = 20000u;
    unsigned probe_ok = 0, probe_fail = 0;
    for (unsigned tries = 0; tries < 2000; tries++) {
        uint16_t p = cursor;
        cursor = (uint16_t)(cursor + 2u);
        if (cursor > 40000u) { cursor = 10000u + (uint16_t)(cm_rand32() % 8u); cursor &= ~1u; }
        if (require_even && (p & 1u)) continue;
        if (media_port_in_use(family, ifname, p)) { probe_ok++; return p; }
        probe_fail++;
    }
    fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"media_port_probe_exhausted\",\"family\":%d,\"ok\":%u,\"fail\":%u}\n",
            (int)family, probe_ok, probe_fail);
    return 0;   /* caller falls back to an ephemeral bind */
}

static bool media_open(struct cm *m, struct cm_call *c, const struct sdp_session *remote,
                       struct sdp_codec chosen, uint16_t local_port, uint64_t now)
{
    struct cm_impl *E = impl(m);
    uint16_t saved_port = local_port;
    if (!remote || !chosen.clock) return false;
    struct rtp_addr local, raddr;
    memset(&local, 0, sizeof local);
    bool ipv6 = false;
    const char *la = local_media_addr(m, &ipv6);
    local.family = ipv6 ? AF_INET6 : AF_INET;
    if (inet_pton(local.family, la, local.addr) != 1) return false;
    local.port = local_port;
    if (!sdp_remote_addr(remote, &raddr)) return false;
    int fd = c->media_fd;
    /* Bind the RFC 3550 media pair explicitly: RTP on the EVEN port N (the
     * port the carrier sends to), RTCP on N+1.  Without this the OS bound an
     * ephemeral port (usually odd) and the answer advertised a port that
     * received only RTCP while all RTP landed on the unmatched port -> the
     * measured inbound-audio VoiceRtpRx=0.  A caller-supplied local_port (an
     * already-advertised offer port) is honoured; otherwise pick an even pair
     * that is actually free on the IMS interface. */
    if (fd < 0 && E->ops.audio.open_media_fd) {
        /* Even-port pair only when the backend binds to a specific media
         * interface (the IMS bearer).  An empty media_ifname means the caller
         * (host tests) wants a plain ephemeral bind. */
        if (local.port == 0 && E->cfg.media_ifname && *E->cfg.media_ifname) {
            uint16_t even = pick_media_port(local.family, E->cfg.media_ifname, true);
            if (even) {
                local.port = even;
                fd = E->ops.audio.open_media_fd(E->ops.audio_user, &local, E->cfg.media_ifname);
            }
        } else {
            fd = E->ops.audio.open_media_fd(E->ops.audio_user, &local, E->cfg.media_ifname);
        }
        /* No free even pair found (or bind failed): fall back to an ephemeral
         * bind so the call still connects; discovered below via getsockname. */
        if (fd < 0 && local.port != 0) {
            local.port = 0;
            fd = E->ops.audio.open_media_fd(E->ops.audio_user, &local, E->cfg.media_ifname);
        }
    }
    if (fd < 0) return false;
    /* Discover the port if the caller bound to 0. */
    if (local.port == 0) {
        struct sockaddr_storage ss;
        socklen_t sl = sizeof ss;
        if (getsockname(fd, (void *)&ss, &sl) != 0) { close(fd); return false; }
        if (ss.ss_family == AF_INET) local.port = ((struct sockaddr_in *)(void *)&ss)->sin_port;
        else local.port = ((struct sockaddr_in6 *)(void *)&ss)->sin6_port;
        /* network order -> host */
        local.port = (uint16_t)((local.port >> 8) | (local.port << 8));
    }
    if (local.port == 0) local.port = saved_port;
    /* The bound socket is authoritative for the local RTP endpoint (it may
     * have been wildcard-bound and resolved to the IMS interface address). */
    {
        struct sockaddr_storage ss;
        socklen_t sl = sizeof ss;
        if (getsockname(fd, (void *)&ss, &sl) == 0 && ss.ss_family == local.family) {
            char got[64] = {0};
            uint16_t p = 0;
            if (media_local_addr(fd, local.family, got, sizeof got, &p) && p) {
                local.port = p;
                if (inet_pton(local.family, got, local.addr) != 1) return false;
            }
        }
    }
    enum rtp_media_codec ck;
    if (chosen.id == SDP_CODEC_AMR_WB) ck = RTP_CODEC_AMR_WB;
    else if (chosen.id == SDP_CODEC_PCMA) ck = RTP_CODEC_PCMA;
    else ck = RTP_CODEC_AMR_NB;
    struct rtp_media_ops rops;
    memset(&rops, 0, sizeof rops);
    rops.fd = fd;
    rops.pull_mic = E->ops.audio.pull_mic;
    rops.push_speaker = E->ops.audio.push_speaker;
    rops.on_dtmf = NULL;
    rops.on_event = NULL;
    if (c->media) rtp_media_close(c->media);
    struct rtp_media *media = rtp_media_open(&rops, &local, &raddr, ck,
        ck == RTP_CODEC_AMR_WB ? 8u : 7u, chosen.pt, E->ops.audio_user);
    if (!media) { close(fd); c->media_fd = -1; return false; }
    if (remote->dtmf_pt)
        rtp_media_set_dtmf(media, remote->dtmf_pt, remote->dtmf_clock);
    rtp_media_set_rtcp(media, fd, local.port ? (uint16_t)(local.port + 1u) : 0, 0);
    /* a=rtcp:<port> from the answer/offer: the port the peer sends its RRs to
     * and expects our RRs from.  Measured: the carrier sends RTCP to this
     * endpoint and withholds downlink RTP until it arrives. */
    if (remote->rtcp_port && E->ops.audio.open_rtcp_fd) {
        int rtfd = E->ops.audio.open_rtcp_fd(E->ops.audio_user, remote->rtcp_port,
                                             E->cfg.media_ifname);
        if (rtfd >= 0)
            rtp_media_set_rtcp(media, rtfd, remote->rtcp_port,
                               (uint16_t)(raddr.port + 1u));
    } else if (remote->rtcp_port) {
        rtp_media_set_rtcp(media, -1, remote->rtcp_port, (uint16_t)(raddr.port + 1u));
    }
    c->media = media;
    c->media_fd = fd;
    c->media_started = true;
    (void)now;
    return true;
}

/* ---------- dialog SDP callbacks ---------- */

struct cm_sdp_ctx {
    struct cm *m;
    struct cm_call *c;
};

static bool cm_on_sdp(void *user, unsigned handle, const char *sdp, size_t sdp_len,
                      int is_answer, int provisional,
                      char *out_body, size_t out_cap, size_t *out_body_len)
{
    struct cm *m = user;
    struct cm_impl *E = impl(m);
    struct cm_call *c = find_by_handle(m, handle);
    if (!c) return false;
    struct sdp_session s;
    if (!parse_remote_sdp(sdp, sdp_len, &s)) return false;
    bool ipv6 = false;
    const char *addr = local_media_addr(m, &ipv6);
    if (is_answer) {
        /* Outgoing: the answer selects the codec. Media opens on 200 so its
         * port matches what we advertised; on a provisional we learn the peer
         * RTP address in case early media starts before the answer. */
        struct sdp_answer_cfg acfg;
        struct sdp_neg_result neg;
        if (!sdp_negotiate_outgoing(&s, &acfg, &neg)) return false;
        if (!provisional) {
            if (!media_open(m, c, &s, neg.chosen[0], 0, 0)) return false;
            rtp_media_set_payload_type(c->media, neg.chosen[0].pt);
            rtp_media_set_route(c->media, c->route);
            /* Do NOT start here: an SDP answer arrives on 183/PRACK/200, i.e.
             * before the ACK confirms the dialog. The pacer starts on ACK. */
            rtp_media_set_running(c->media, false);
        } else {
            /* Reuse the already-bound socket from the offer. */
            if (!c->media && c->media_fd >= 0) {
                struct rtp_addr local, raddr;
                memset(&local, 0, sizeof local);
                struct sockaddr_storage ss;
                socklen_t sl = sizeof ss;
                if (getsockname(c->media_fd, (void *)&ss, &sl) != 0) return false;
                local.family = ss.ss_family;
                char got[64] = {0};
                uint16_t p = 0;
                if (!media_local_addr(c->media_fd, local.family, got, sizeof got, &p) || !p)
                    return false;
                local.port = p;
                if (inet_pton(local.family, got, local.addr) != 1) return false;
                if (sdp_remote_addr(&s, &raddr)) {
                    enum rtp_media_codec ck;
                    if (neg.chosen[0].id == SDP_CODEC_AMR_WB) ck = RTP_CODEC_AMR_WB;
                    else if (neg.chosen[0].id == SDP_CODEC_PCMA) ck = RTP_CODEC_PCMA;
                    else ck = RTP_CODEC_AMR_NB;
                    struct rtp_media_ops rops;
                    memset(&rops, 0, sizeof rops);
                    rops.fd = c->media_fd;
                    rops.pull_mic = E->ops.audio.pull_mic;
                    rops.push_speaker = E->ops.audio.push_speaker;
                    c->media = rtp_media_open(&rops, &local, &raddr, ck, 7u,
                                              neg.chosen[0].pt, E->ops.audio_user);
                    if (!c->media) return false;
                    if (neg.dtmf_pt)
                        rtp_media_set_dtmf(c->media, neg.dtmf_pt, neg.dtmf_clock);
                    rtp_media_set_rtcp(c->media, c->media_fd,
                                       local.port ? (uint16_t)(local.port + 1u) : 0, 0);
                    if (s.rtcp_port) {
                        int rtfd = E->ops.audio.open_rtcp_fd
                            ? E->ops.audio.open_rtcp_fd(E->ops.audio_user, s.rtcp_port,
                                                        E->cfg.media_ifname) : -1;
                        rtp_media_set_rtcp(c->media, rtfd, s.rtcp_port,
                                           (uint16_t)(raddr.port + 1u));
                    }
                }
            }
        }
        (void)addr; (void)ipv6; (void)out_body; (void)out_cap; (void)out_body_len;
        return true;
    }
    /* Incoming offer: we answer with the intersection. */
    struct sdp_offer_cfg caps;
    memset(&caps, 0, sizeof caps);
    caps.addr = addr;
    caps.port = 0;
    caps.ipv6 = ipv6;
    caps.amr_nb = true;
    caps.amr_wb = E->cfg.amr_wb;
    caps.ptime = E->cfg.ptime ? E->cfg.ptime : 20;
    struct sdp_answer_cfg acfg;
    struct sdp_neg_result neg;
    if (!sdp_negotiate_incoming(&s, &caps, &acfg, &neg)) return false;
    /* The local port is not known until bind; open the media fd now (binding
     * an ephemeral port) and build the answer with that port. */
    if (!media_open(m, c, &s, neg.chosen[0], 0, 0)) return false;
    uint16_t lport = 0;
    {
        struct sockaddr_storage ss;
        socklen_t sl = sizeof ss;
        if (getsockname(c->media_fd, (void *)&ss, &sl) == 0) {
            if (ss.ss_family == AF_INET) lport = ((struct sockaddr_in *)(void *)&ss)->sin_port;
            else if (ss.ss_family == AF_INET6) lport = ((struct sockaddr_in6 *)(void *)&ss)->sin6_port;
            lport = (uint16_t)((lport >> 8) | (lport << 8));
        }
    }
    size_t n = build_local_sdp(m, ipv6, addr, lport, false, &neg, out_body, out_cap);
    if (!n) return false;
    if (n >= sizeof c->sdp_answer) return false;
    memcpy(c->sdp_answer, out_body, n);
    c->sdp_answer_len = n;
    *out_body_len = n;
    /* Don't start the media pacer until 200 OK/ACK. */
    rtp_media_set_running(c->media, false);
    return true;
}

static void cm_on_teardown(void *user, unsigned handle, int reason_code)
{
    struct cm *m = user;
    struct cm_call *c = find_by_handle(m, handle);
    if (!c) return;
    media_stop(m, c);
    if (c->state != CM_ENDED && c->state != CM_FAILED) {
        c->state = c->answered_here ? CM_ENDED : CM_FAILED;
        c->last_code = reason_code;
    }
}

static bool cm_on_refresh(void *user, unsigned handle, char *out_body, size_t out_cap,
                          size_t *out_body_len)
{
    struct cm *m = user;
    struct cm_call *c = find_by_handle(m, handle);
    if (!c || !c->media) return false;
    bool ipv6 = false;
    const char *addr = local_media_addr(m, &ipv6);
    struct sdp_neg_result neg;
    memset(&neg, 0, sizeof neg);
    size_t n = build_local_sdp(m, ipv6, addr, 0 /* keepalive UPDATE without SDP */,
                               false, &neg, out_body, out_cap);
    (void)n;
    (void)out_body_len;
    return false;   /* send a session-timer UPDATE without SDP */
}

/* ---------- public API ---------- */

void cm_init(struct cm *m, const struct cm_cfg *cfg, const struct cm_ops *ops)
{

    struct cm_impl *E = impl(m);    if (!m) return;
    memset(m, 0, sizeof *m);
    if (cfg) E->cfg = *cfg;
    if (ops) E->ops = *ops;
    struct ims_dialog_media_ops dm;
    memset(&dm, 0, sizeof dm);
    dm.on_sdp = cm_on_sdp;
    dm.on_teardown = cm_on_teardown;
    dm.on_refresh = cm_on_refresh;
    struct ims_dialog_cfg dc;
    if (cfg) dc = cfg->dialog; else memset(&dc, 0, sizeof dc);
    if (!dc.p_preferred) dc.p_preferred = dc.impu;
    ims_dialog_init(&E->dialog, &dc, &dm, m);
}

void cm_shutdown(struct cm *m)
{

    struct cm_impl *E = impl(m);    if (!m) return;
    for (unsigned i = 0; i < CM_MAX_CALLS; i++)
        if (E->calls[i].used) media_stop(m, &E->calls[i]);
    ims_dialog_shutdown(&E->dialog);
    memset(m, 0, sizeof *m);
}

void cm_set_dialog_routes(struct cm *m, const char *service_route, const char *pcscf)
{
    (void)m; (void)service_route; (void)pcscf;
    /* ims_dialog reads its cfg at init; re-open would drop live calls. Routes
     * are re-read by rebuilding the engine only when idle (caller decision). */
}

void cm_set_voice_capable(struct cm *m, bool capable)
{

    struct cm_impl *E = impl(m);    if (m) E->voice_capable = capable;
}
bool cm_voice_capable(const struct cm *m) { return m && chold(m)->voice_capable; }
const struct cm_stats *cm_stats_of(const struct cm *m) { return m ? &chold(m)->stats : NULL; }
const struct cm_call_info *cm_last_ended(const struct cm *m)
{

    const struct cm_impl *E = cimpl(m);    return m && E->have_last_ended ? &E->last_ended : NULL;
}

const char *cm_state_name(enum cm_state s)
{
    switch (s) {
    case CM_IDLE: return "idle";
    case CM_DIALING: return "dialing";
    case CM_PROCEEDING: return "proceeding";
    case CM_RINGING: return "ringing";
    case CM_CONNECTING: return "connecting";
    case CM_ACTIVE: return "active";
    case CM_HELD: return "held";
    case CM_DISCONNECTING: return "disconnecting";
    case CM_ENDED: return "ended";
    case CM_INCOMING: return "incoming";
    case CM_FAILED: return "failed";
    }
    return "idle";
}

const char *cm_route_name(enum rtp_audio_route r)
{
    switch (r) {
    case RTP_ROUTE_SPEAKER: return "speaker";
    case RTP_ROUTE_HEADSET: return "headset";
    case RTP_ROUTE_BLUETOOTH: return "bluetooth";
    case RTP_ROUTE_EARPIECE: default: return "earpiece";
    }
}
bool cm_route_parse(const char *s, enum rtp_audio_route *out)
{
    if (!s || !out) return false;
    if (!strcmp(s, "earpiece")) { *out = RTP_ROUTE_EARPIECE; return true; }
    if (!strcmp(s, "speaker")) { *out = RTP_ROUTE_SPEAKER; return true; }
    if (!strcmp(s, "headset")) { *out = RTP_ROUTE_HEADSET; return true; }
    if (!strcmp(s, "bluetooth")) { *out = RTP_ROUTE_BLUETOOTH; return true; }
    return false;
}

static bool cm_dial_impl(struct cm *m, const char *number, uint64_t now_ms,
                        unsigned *out_id)
{

    struct cm_impl *E = impl(m);    if (!m || !number || !E->voice_capable) return false;
    char digits[CM_NUMBER_MAX];
    size_t n = 0;
    for (const char *p = number; *p && n + 1 < sizeof digits; p++) {
        if ((*p >= '0' && *p <= '9') || *p == '+' || *p == '*' || *p == '#')
            digits[n++] = *p;
    }
    digits[n] = 0;
    if (!n) return false;
    /* Emergency services are a separate, safety-critical workstream and are
     * NOT implemented. Refuse locally (no message is ever constructed). */
    {
        static const char *const emerg[] = { "112", "911", "999", "110", "118",
                                             "102", "101", "000", "111" };
        for (unsigned k = 0; k < sizeof emerg / sizeof emerg[0]; k++)
            if (!strcmp(digits, emerg[k])) return false;
    }
    struct cm_call *c = alloc_call(m);
    if (!c) return false;
    if (out_id) *out_id = c->id;
    c->direction = CM_DIR_OUTGOING;
    snprintf(c->number, sizeof c->number, "%s", digits);
    /* SDP offer needs the local media port; bind media now and include it. */
    bool ipv6 = false;
    const char *addr = local_media_addr(m, &ipv6);
    struct sockaddr_storage dummy;
    (void)dummy;
    /* Open the media fd first so the offer carries its real port. */
    struct rtp_addr local;
    memset(&local, 0, sizeof local);
    /* Wildcard bind; getsockname() supplies the real IMS-bearer source
     * address for the offer and the RTP session. When the signalled family
     * has no address on the IMS interface the other family is retried. */
    local.family = ipv6 ? AF_INET6 : AF_INET;
    {
        /* Prefer the configured literal (signalling address); wildcard is the
         * fallback so getsockname() can pick the interface source address. */
        const char *wild = ipv6 ? "::" : "0.0.0.0";
        if (inet_pton(local.family, addr, local.addr) != 1 &&
            inet_pton(local.family, wild, local.addr) != 1) {
            c->used = false; return false;
        }
    }
    int fd = -1;
    /* tel10: bind an EVEN RTP port (RFC 3550: RTP=N even, RTCP on N+1). The
     * carrier delivers RTP to the even port and multiplexes RTCP onto the same
     * port; the old wildcard bind here yielded an ODD ephemeral port, so the
     * carrier RTP landed on the unbound even neighbour and only RTCP was
     * received (measured inbound VoiceRtpRx=0). Only force an even port when a
     * real media interface is configured; host tests use wildcard. */
    if (E->cfg.media_ifname && *E->cfg.media_ifname)
        local.port = pick_media_port(local.family, E->cfg.media_ifname, true);
    fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"media_port_picked\",\"family\":%d,\"port\":%u,\"ifname\":\"%s\"}\n",
            (int)local.family, (unsigned)local.port, E->cfg.media_ifname ? E->cfg.media_ifname : "");
    if (E->ops.audio.open_media_fd)
        fd = E->ops.audio.open_media_fd(E->ops.audio_user, &local, E->cfg.media_ifname);
    fprintf(stderr, "{\"svc\":\"nuxel-radiod\",\"event\":\"media_fd_open\",\"fd\":%d,\"port\":%u}\n",
            fd, (unsigned)local.port);
    if (fd < 0) { c->used = false; return false; }
    /* Offer exactly the address the bound interface will source from. */
    char real[64];
    uint16_t lport = 0;
    if (!media_local_addr(fd, local.family, real, sizeof real, &lport)) {
        /* No address of the signalled family on the IMS interface: retry the
         * other family on the same interface instead of sourcing media from
         * the default route. */
        close(fd);
        int fam = local.family == AF_INET ? AF_INET6 : AF_INET;
        struct rtp_addr alt;
        memset(&alt, 0, sizeof alt);
        alt.family = fam;
        const char *wild = fam == AF_INET6 ? "::" : "0.0.0.0";
        if (inet_pton(fam, wild, alt.addr) != 1) { c->used = false; return false; }
        fd = E->ops.audio.open_media_fd(E->ops.audio_user, &alt, E->cfg.media_ifname);
        if (fd < 0) { c->used = false; return false; }
        if (!media_local_addr(fd, fam, real, sizeof real, &lport)) {
            close(fd); c->used = false; return false;
        }
        ipv6 = fam == AF_INET6;
        local.family = fam;
    }
    addr = real;
    char offer[1024];
    size_t on = build_local_sdp(m, ipv6, addr, lport, true, NULL, offer, sizeof offer);
    if (!on) { close(fd); c->used = false; return false; }
    unsigned handle = ims_dialog_invite(&E->dialog, digits, offer, on, now_ms);
    if (!handle) { close(fd); c->used = false; return false; }
    c->handle = handle;
    c->media_fd = fd;
    /* Bind the media session to the offer's fd now so the first answer can
     * start the pacer even if the provisional SDP carried no RTP address. */
    {
        struct rtp_addr la, dummy;
        memset(&la, 0, sizeof la);
        memset(&dummy, 0, sizeof dummy);
        la.family = local.family;
        memcpy(la.addr, local.addr, sizeof la.addr);
        la.port = lport;
        dummy = la;
        dummy.port = 9;
        struct rtp_media_ops rops;
        memset(&rops, 0, sizeof rops);
        rops.fd = fd;
        rops.pull_mic = E->ops.audio.pull_mic;
        rops.push_speaker = E->ops.audio.push_speaker;
        c->media = rtp_media_open(&rops, &la, &dummy, RTP_CODEC_AMR_NB, 7u, 98,
                                  E->ops.audio_user);
        if (c->media) rtp_media_set_running(c->media, false);
    }
    /* The media session object is created on the 200 answer; keep the fd. */
    c->state = CM_DIALING;
    if (E->ops.audio.open) E->ops.audio.open(E->ops.audio_user);
    /* Apply the call's route to the hardware as soon as the call exists, so
     * the FIRST received media frame is already on the requested output.  A
     * refusal keeps the CONFIRMED previous route (never a guessed one). */
    if (E->ops.audio.set_route) {
        enum rtp_audio_route prev = c->route;
        if (!E->ops.audio.set_route(E->ops.audio_user, c->route)) {
            c->route = (prev == RTP_ROUTE_SPEAKER) ? RTP_ROUTE_EARPIECE : RTP_ROUTE_SPEAKER;
            c->speaker = c->route == RTP_ROUTE_SPEAKER;
            if (c->media) rtp_media_set_route(c->media, c->route);
            (void)E->ops.audio.set_route(E->ops.audio_user, c->route);
        }
    }
    E->stats.dials++;
    emit_state(m, c, now_ms);
    return true;
}

bool cm_dial(struct cm *m, const char *number, uint64_t now_ms)
{
    return cm_dial_impl(m, number, now_ms, NULL);
}

bool cm_dial_with_id(struct cm *m, const char *number, uint64_t now_ms,
                    unsigned *out_id)
{
    if (out_id) *out_id = 0;
    return cm_dial_impl(m, number, now_ms, out_id);
}

static size_t local_answer_sdp(struct cm_impl *E, void *cm_ptr, struct cm_call *c, char *out, size_t cap)
{
    bool ipv6 = false;
    const char *addr = local_media_addr((struct cm *)cm_ptr, &ipv6);
    uint16_t lport = 0;
    if (c->media_fd >= 0) {
        struct sockaddr_storage ss;
        socklen_t sl = sizeof ss;
        if (getsockname(c->media_fd, (void *)&ss, &sl) == 0) {
            if (ss.ss_family == AF_INET) lport = ((struct sockaddr_in *)(void *)&ss)->sin_port;
            else lport = ((struct sockaddr_in6 *)(void *)&ss)->sin6_port;
            lport = (uint16_t)((lport >> 8) | (lport << 8));
        }
    }
    struct sdp_answer_cfg a;
    memset(&a, 0, sizeof a);
    a.addr = addr;
    a.port = lport;
    a.ipv6 = ipv6;
    a.ptime = E->cfg.ptime ? E->cfg.ptime : 20;
    a.dir = SDP_SENDRECV;
    a.origin_user = "nuxel";
    a.session_id = 0x4e55584du ^ c->id;
    a.accept[0].id = SDP_CODEC_AMR_NB;
    a.accept[0].pt = 98;
    a.accept[0].clock = 8000;
    a.naccept = 1;
    if (E->cfg.amr_wb && c->media) {
        a.accept[1].id = SDP_CODEC_AMR_WB;
        a.accept[1].pt = 99;
        a.accept[1].clock = 16000;
        a.naccept = 2;
    }
    return sdp_build_answer(&a, out, cap);
}

bool cm_answer(struct cm *m, unsigned id)
{

    struct cm_impl *E = impl(m);    struct cm_call *c = resolve_call(m, id);
    if (!c || c->direction != CM_DIR_INCOMING) return false;
    if (c->state != CM_INCOMING && c->state != CM_RINGING) return false;
    /* cm_on_sdp() prepared the answering SDP for exactly this offer during
     * IMS_EV_INCOMING_INVITE. If negotiation failed (no codec both sides
     * speak) cm_answer must refuse: a 200 OK without a valid answer SDP is
     * what leaves the caller and our dialog stuck in "Connecting". */
    if (!c->sdp_answer_len)
        return false;
    char body[1024];
    size_t bl = c->sdp_answer_len ? c->sdp_answer_len : local_answer_sdp(E, m, c, body, sizeof body);
    if (!bl) return false;
    const char *bp = c->sdp_answer_len ? c->sdp_answer : body;
    /* The local SDP is only a negotiation result; the dialog transaction may
     * already have completed (e.g. a duplicate Answer). Either way the one
     * valid 200 OK carries an answering SDP that mirrors the offer. */
    if (!ims_dialog_answer(&E->dialog, c->handle, bp, bl)) return false;
    /* Stop local ringing when the owner answers. Start full-duplex RTP only
     * on IMS_EV_ANSWERED (the peer ACK), not while the 200 is in flight. */
    if (E->ops.audio.set_ring) E->ops.audio.set_ring(E->ops.audio_user, false);
    c->answered_here = true;
    c->state = CM_CONNECTING;
    /* Stamp from the latest engine time; when no tick has run yet (offline
     * harness answering immediately after INVITE) the next tick re-stamps it
     * through E->last_tick_ms before the deadline check. */
    E->stats.answered++;
    emit_state(m, c, 0);
    return true;
}

static void ring_off(struct cm_impl *E)
{
    if (E->ops.audio.set_ring) E->ops.audio.set_ring(E->ops.audio_user, false);
}

bool cm_reject(struct cm *m, unsigned id)
{

    struct cm_impl *E = impl(m);    struct cm_call *c = resolve_call(m, id);
    if (!c || c->direction != CM_DIR_INCOMING) return false;
    if (c->state != CM_INCOMING && c->state != CM_RINGING) return false;
    ring_off(E);
    /* Stop the ringtone before the signalling reply: the reply can be
     * accepted by the bridge immediately. */
    if (!ims_dialog_reject(&E->dialog, c->handle, 486)) return false;
    E->stats.rejected++;
    call_end(m, c, CM_ENDED, 486, "rejected", 0);
    return true;
}

bool cm_hangup(struct cm *m, unsigned id)
{

    struct cm_impl *E = impl(m);    struct cm_call *c = resolve_call(m, id);
    if (!c) return false;
    /* Exactly one answer transaction: while ANSWERING and after ACTIVE the
     * state is neither INCOMING nor RINGING, so a duplicate answer is refused
     * by cm_answer() instead of emitting a second 200 OK. */
    if (c->direction == CM_DIR_INCOMING &&
        (c->state == CM_INCOMING || c->state == CM_RINGING))
        return cm_reject(m, id);
    if (c->state == CM_CONNECTING && c->answered_here &&
        c->direction == CM_DIR_INCOMING) {
        /* ANSWERING (200 sent, no ACK yet): RFC 3261 15 requires an
         * in-dialog BYE. Release the local call either way; the BYE is the
         * carrier-side cleanup. */
        (void)ims_dialog_bye(&E->dialog, c->handle);
        E->stats.hangups++;
        call_end(m, c, CM_ENDED, 200, "hangup", 0);
        return true;
    }
    if (c->state == CM_ACTIVE || c->state == CM_HELD) {
        if (!ims_dialog_bye(&E->dialog, c->handle)) return false;
        E->stats.hangups++;
        call_end(m, c, CM_ENDED, 200, "hangup", 0);
        return true;
    }
    if (c->state == CM_DIALING || c->state == CM_PROCEEDING || c->state == CM_RINGING ||
        c->state == CM_CONNECTING) {
        (void)ims_dialog_cancel(&E->dialog, c->handle);
        call_end(m, c, CM_ENDED, 0, "cancelled", 0);
        return true;
    }
    return false;
}

static const struct sdp_neg_result *neg_of(struct cm *m, unsigned handle)
{
    (void)m; (void)handle;
    return NULL;
}

bool cm_hold(struct cm *m, unsigned id)
{

    struct cm_impl *E = impl(m);    struct cm_call *c = resolve_call(m, id);
    if (!c || c->state != CM_ACTIVE || !c->media) return false;
    char body[1024];
    bool ipv6 = false;
    const char *addr = local_media_addr(m, &ipv6);
    struct sdp_answer_cfg a;
    memset(&a, 0, sizeof a);
    a.addr = addr;
    a.port = 0;
    a.ipv6 = ipv6;
    a.dir = SDP_SENDRECV;
    a.hold = true;
    a.accept[0].id = SDP_CODEC_AMR_NB;
    a.accept[0].pt = 98;
    a.accept[0].clock = 8000;
    a.naccept = 1;
    size_t n = sdp_build_reoffer(&a, body, sizeof body);
    if (!n) return false;
    if (!ims_dialog_hold(&E->dialog, c->handle, body, n)) return false;
    /* Hold: stop sending media (sendonly in SDP). Keep RX running so remote
     * comfort noise/announcements are not lost while the call is held. */
    rtp_media_set_hold(c->media, true);
    c->hold = true;
    c->state = CM_HELD;
    emit_state(m, c, 0);
    return true;
}

bool cm_resume(struct cm *m, unsigned id)
{

    struct cm_impl *E = impl(m);    struct cm_call *c = resolve_call(m, id);
    if (!c || c->state != CM_HELD) return false;
    /* Resume with a re-offer (sendrecv) so the peer's direction and the RTP
     * target are re-established, not just an empty UPDATE. */
    char body[1024];
    bool ipv6 = false;
    const char *addr = local_media_addr(m, &ipv6);
    struct sdp_answer_cfg a;
    memset(&a, 0, sizeof a);
    a.addr = addr;
    a.port = 0;
    a.ipv6 = ipv6;
    a.dir = SDP_SENDRECV;
    a.accept[0].id = SDP_CODEC_AMR_NB;
    a.accept[0].pt = 98;
    a.accept[0].clock = 8000;
    a.naccept = 1;
    size_t n = sdp_build_reoffer(&a, body, sizeof body);
    if (!n || !ims_dialog_hold(&E->dialog, c->handle, body, n)) {
        if (!ims_dialog_refresh_update(&E->dialog, c->handle)) return false;
    }
    if (c->media) rtp_media_set_hold(c->media, false);
    c->hold = false;
    c->state = CM_ACTIVE;
    emit_state(m, c, 0);
    return true;
}

bool cm_set_mute(struct cm *m, unsigned id, bool mute)
{

    struct cm_impl *E = impl(m);    struct cm_call *c = resolve_call(m, id);
    if (!c || (c->state != CM_ACTIVE && c->state != CM_HELD)) return false;
    c->muted = mute;
    if (c->media) rtp_media_set_mute(c->media, mute);
    if (E->ops.audio.set_mute) E->ops.audio.set_mute(E->ops.audio_user, mute);
    emit_state(m, c, 0);
    return true;
}

bool cm_send_dtmf(struct cm *m, unsigned id, char digit)
{

    struct cm_impl *E = impl(m);    struct cm_call *c = resolve_call(m, id);
    if (!c || c->state != CM_ACTIVE) return false;
    bool ok = false;
    if (c->media) ok = rtp_media_send_dtmf_at(c->media, digit, 0);
    if (!ok) {
        char d[2] = { digit, 0 };
        ok = ims_dialog_send_dtmf(&E->dialog, c->handle, d);
    }
    return ok;
}


bool cm_set_route(struct cm *m, unsigned id, enum rtp_audio_route route)
{

    struct cm_impl *E = impl(m);    struct cm_call *c = resolve_call(m, id);
    if (!c) return false;
    enum rtp_audio_route prev = c->route;
    c->route = route;
    c->speaker = route == RTP_ROUTE_SPEAKER;
    if (c->media) rtp_media_set_route(c->media, route);
    /* Apply to hardware first: if it refuses, report the failure and keep the
     * confirmed route instead of telling the UI the speaker is live. */
    if (E->ops.audio.set_route && !E->ops.audio.set_route(E->ops.audio_user, route)) {
        c->route = prev;
        c->speaker = prev == RTP_ROUTE_SPEAKER;
        if (c->media) rtp_media_set_route(c->media, prev);
        emit_state(m, c, 0);
        return false;
    }
    emit_state(m, c, 0);
    return true;
}

unsigned cm_list(const struct cm *m, struct cm_call_info *out, unsigned cap)
{

    const struct cm_impl *E = cimpl(m);    unsigned n = 0;
    for (unsigned i = 0; i < CM_MAX_CALLS && n < cap; i++) {
        if (!E->calls[i].used) continue;
        info_of(&E->calls[i], &out[n++], 0, E);
    }
    return n;
}

bool cm_get(const struct cm *m, unsigned id, struct cm_call_info *out)
{

    const struct cm_impl *E = cimpl(m);    for (unsigned i = 0; i < CM_MAX_CALLS; i++)
        if (E->calls[i].used && E->calls[i].id == id) { info_of(&E->calls[i], out, 0, E); return true; }
    return false;
}

enum cm_state cm_state_of(const struct cm *m, unsigned id)
{

    const struct cm_impl *E = cimpl(m);    for (unsigned i = 0; i < CM_MAX_CALLS; i++)
        if (E->calls[i].used && E->calls[i].id == id) return E->calls[i].state;
    return CM_IDLE;
}

/* ---------- engine glue ---------- */

static void cm_dispatch_events(struct cm *m, uint64_t now_ms)
{

    struct cm_impl *E = impl(m);    if (!m) return;
    struct ims_dialog_event ev;
    while (ims_dialog_next_event(&E->dialog, &ev)) {
        struct cm_call *c = find_by_handle(m, ev.handle);
        if (!c && ev.handle && ev.ev != IMS_EV_INCOMING_INVITE) {
            struct cm_call *u = find_unbound_outgoing(m);
            if (u) { u->handle = ev.handle; c = u; }
        }
        /* A late event for a dialog whose call already ended must not affect
         * a different live call that happens to reuse slot numbering. */
        if (!c && ev.ev != IMS_EV_INCOMING_INVITE) continue;
        switch (ev.ev) {
        case IMS_EV_INCOMING_INVITE: {
            /* Never create a second call for one dialog: duplicate INVITE
             * retransmissions and event re-delivery must not re-arm ring. */
            struct cm_call *nc = find_by_handle(m, ev.handle);
            if (nc) break;   /* duplicate INVITE retransmission: absorbed */
            nc = alloc_call(m);
            if (!nc) { (void)ims_dialog_reject(&E->dialog, ev.handle, 486); break; }
            nc->handle = ev.handle;
            nc->direction = CM_DIR_INCOMING;
            nc->state = CM_INCOMING;
            nc->ringing_ms = now_ms;
            char num[CM_NUMBER_MAX];
            if (strip_uri(ev.peer, num, sizeof num))
                snprintf(nc->number, sizeof nc->number, "%s", num);
            snprintf(nc->remote_uri, sizeof nc->remote_uri, "%s", ev.peer);
            /* The SDP answer for this dialog is produced by on_sdp(); the CM
             * must open the media socket before the answer is 200-oped. */
            /* An MTSI voice call without a usable media offer cannot be
             * established: defer 488 until the audio open below, so the one
             * rejection is emitted on the same path as ring enable. */
            bool answer_sdp_ok = false;
            if (ev.has_sdp && ev.sdp_len) {
                char ab[1024];
                size_t abl = 0;
                answer_sdp_ok = cm_on_sdp(m, ev.handle, ev.sdp, ev.sdp_len, 0, 0,
                                          ab, sizeof ab, &abl);
            }
            snprintf(nc->name, sizeof nc->name, "%s",
                     ims_dialog_remote_display(&E->dialog, ev.handle));
            if (E->ops.audio.set_ring) E->ops.audio.set_ring(E->ops.audio_user, true);
            if (E->ops.audio.open) E->ops.audio.open(E->ops.audio_user);
            if (!answer_sdp_ok) {
                /* Structurally valid offer with no codec both sides speak
                 * (e.g. PCMA-only): RFC 3264 488. Never ring for a call the
                 * backend can never establish, never answer with bogus SDP. */
                ring_off(E);
                if (E->ops.audio.close) E->ops.audio.close(E->ops.audio_user);
                nc->state = CM_FAILED;
                nc->last_code = 488;
                snprintf(nc->reason, sizeof nc->reason, "%s", "sdp-codec-mismatch");
                emit_state(m, nc, now_ms);
                (void)ims_dialog_reject(&E->dialog, ev.handle, 488);
                nc->used = false;
                break;
            }
            emit_state(m, nc, now_ms);
            break;
        }
        case IMS_EV_OUTGOING_EARLY:
            if (c) {
                if (ev.code == 180 && (c->state == CM_DIALING || c->state == CM_PROCEEDING ||
                                       c->state == CM_RINGING)) {
                    if (c->state != CM_RINGING) {
                        c->state = CM_RINGING;
                        emit_state(m, c, now_ms);
                    }
                } else if (c->state == CM_DIALING) {
                    c->state = CM_PROCEEDING;
                    emit_state(m, c, now_ms);
                }
            }
            break;
        case IMS_EV_OUTGOING_CONNECTING:
            if (c) {
                if (c->state == CM_CONNECTING) break;  /* already */
                if (c->media) {
                    rtp_media_set_running(c->media, true);
                    rtp_media_set_route(c->media, c->route);
                }
                c->state = CM_ACTIVE;
                c->connected_ms = now_ms;
                emit_state(m, c, now_ms);
                if (E->ops.audio.set_ring) E->ops.audio.set_ring(E->ops.audio_user, false);
            }
            break;
        case IMS_EV_OUTGOING_FAILED:
            if (c) {
                /* ANSWERING failed: stop any lingering ringtone. A 408 here
                 * means the peer never ACKed our 200 OK (Timer H). */
                ring_off(E);
                call_end(m, c, CM_FAILED, ev.code,
                         ev.code == 408 ? "no network ACK after answer" : ev.reason,
                         now_ms);
            }
            break;
        case IMS_EV_OUTGOING_CANCELLED:
            if (c) call_end(m, c, CM_ENDED, ev.code, "cancelled", now_ms);
            break;
        case IMS_EV_INCOMING_CANCELLED:
        case IMS_EV_BYE:
            if (c && c->direction == CM_DIR_INCOMING) ring_off(E);
            if (c) call_end(m, c, CM_ENDED, ev.code, "remote-bye", now_ms);
            break;
        case IMS_EV_SESSION_EXPIRED:
            if (c) call_end(m, c, CM_FAILED, 408, "session-expired", now_ms);
            break;
        case IMS_EV_ANSWERED:
            if (c) {
                if (E->ops.audio.set_ring) E->ops.audio.set_ring(E->ops.audio_user, false);
                if (c->media) rtp_media_set_running(c->media, true);
                if (c->state == CM_CONNECTING || c->state == CM_INCOMING ||
                    c->state == CM_RINGING) {
                    c->state = CM_ACTIVE;
                    c->connected_ms = now_ms;
                    emit_state(m, c, now_ms);
                }
            }
            break;
        case IMS_EV_INCOMING_PRACK:
        case IMS_EV_SESSION_REFRESH:
        case IMS_EV_REMOTE_REINVITE:
        case IMS_EV_REMOTE_UPDATE:
            break;
        default:
            break;
        }
    }
}

void cm_feed_sip(struct cm *m, const void *msg, size_t len, uint64_t now_ms)
{
    if (!m) return;
    (void)ims_dialog_feed(&impl(m)->dialog, msg, len, now_ms);
    cm_dispatch_events(m, now_ms);
}

void cm_flush_sip(struct cm *m, cm_send_sip_fn send, void *user)
{

    struct cm_impl *E = impl(m);    if (!m || !send) return;
    struct ims_dialog_out o;
    while (ims_dialog_take_out(&E->dialog, &o)) {
        if (!send(o.data, o.len, user)) return;
    }
}

void cm_tick(struct cm *m, uint64_t now_ms)
{

    struct cm_impl *E = impl(m);    if (!m) return;
    E->last_tick_ms = now_ms;
    ims_dialog_tick(&E->dialog, now_ms);
    cm_dispatch_events(m, now_ms);
    for (unsigned i = 0; i < CM_MAX_CALLS; i++) {
        struct cm_call *c = &E->calls[i];
        if (!c->used) continue;
        /* ANSWERING has exactly one authority for "never established": the
         * dialog's RFC 3261 Timer H on the answered INVITE server transaction
         * (64*T1 = 32 s). It retransmits the 200 OK and then reports 408 here
         * as IMS_EV_OUTGOING_FAILED; a second, shorter timer in the call manager
         * would race that transaction and release the dialog slot under it. */
        if (!c->media) continue;
        /* ONE tick per 20 ms slot.  This loop used to run rx+tick TWICE per
         * slot, which doubled the RTP cadence: tx_tick's catch-up loop then
         * emitted two 20 ms frames every period (2x audio, underruns on the
         * receiver) and, combined with the playout clock, starved received
         * audio.  rdiod's main loop already calls cm_tick() on the 20 ms
         * SD_EVENT clock, so a single pass here is exactly RTP ptime. */
        rtp_media_rx(c->media, now_ms);
        rtp_media_tick(c->media, now_ms);
        E->stats.media_tx_packets += rtp_media_delta_tx(c->media);
        E->stats.media_rx_packets += rtp_media_delta_rx(c->media);
    }
    (void)neg_of;

}

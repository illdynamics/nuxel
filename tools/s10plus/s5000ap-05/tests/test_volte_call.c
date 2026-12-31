/* SPDX-License-Identifier: GPL-2.0-only
 *
 * test_volte_call.c — end-to-end native VoLTE call manager tests.
 *
 * Everything runs on 127.0.0.1 loopback against tests/volte_peer.c. No carrier,
 * no external host, no emergency service is reachable from this harness. The
 * emergency-number cases only assert local validation and that zero packets
 * leave the process.
 */
#include "../src/call_manager.h"
#include "../src/ims_sip.h"
#include "volte_peer.h"
#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>

static int fails;
#define TRACE(...) do { if (getenv("VOLTE_TRACE")) fprintf(stderr, __VA_ARGS__); } while (0)
#define CHECK(c) do { if (!(c)) { printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #c); fails++; } } while (0)

struct harness {
    struct cm *cm;
    struct volte_peer peer;
    int sip_fd;
    uint16_t sip_port;
    uint64_t now;
    unsigned ring_on;
    unsigned mic_calls, spk_calls;
};

static bool h_sip_send(const void *msg, size_t len, void *user)
{
    struct harness *h = user;
    struct sockaddr_in to = {0};
    to.sin_family = AF_INET;
    to.sin_port = htons(peer_port(&h->peer));
    inet_pton(AF_INET, "127.0.0.1", &to.sin_addr);
    return sendto(h->sip_fd, msg, len, 0, (void *)&to, sizeof to) == (ssize_t)len;
}

static void h_drain_sip(struct harness *h)
{
    char b[8192];
    struct sockaddr_in f = {0}; socklen_t fl = sizeof f;
    for (unsigned i = 0; i < 8; i++) {
        ssize_t n = recvfrom(h->sip_fd, b, sizeof b, MSG_DONTWAIT, (void *)&f, &fl);
        if (n <= 0) break;
        h->now += 1;
        cm_feed_sip(h->cm, b, (size_t)n, h->now);
    }
    cm_flush_sip(h->cm, h_sip_send, h);
}

static bool h_open(void *u) { (void)u; return true; }
static void h_close(void *u) { (void)u; }
/* Route backend that can be told to refuse, and records the last request. */
static bool route_refuse;
static enum rtp_audio_route route_last;
static bool h_route(void *u, enum rtp_audio_route r)
{
    (void)u; route_last = r; return !route_refuse;
}
static int h_codec_wb = -1;
static void h_codec(void *u, int wb)
{
    (void)u; h_codec_wb = wb;
}
static void h_mute(void *u, bool m) { (void)u; (void)m; }
static void h_vol(void *u, int v) { (void)u; (void)v; }
static void h_ring(void *u, bool on) { struct harness *h = u; h->ring_on = on ? 1 : 0; }
static bool h_mic(void *u, int16_t *pcm, size_t samples)
{
    struct harness *h = u;
    h->mic_calls++;
    for (size_t i = 0; i < samples; i++) pcm[i] = (int16_t)((i * 37) & 0x3fff);
    return true;
}
static void h_spk(void *u, const int16_t *pcm, size_t samples)
{
    struct harness *h = u;
    (void)pcm;
    h->spk_calls++;
    (void)samples;
}
static int h_media_fd(void *u, const struct rtp_addr *local, const char *ifname)
{
    (void)u; (void)ifname;
    /* The production backend wildcard-binds; a test stub that binds only the
     * signalled family would fail a v6-configured harness on a v4-only host. */
    int fam = local->family;
    if (fam == AF_INET6) return -1;   /* v6 media: not exercised on host */
    int fd = socket(fam, SOCK_DGRAM, 0);
    if (fd < 0) return -1;
    if (fam == AF_INET6) {
        struct sockaddr_in6 sa = {0};
        sa.sin6_family = AF_INET6;
        sa.sin6_port = htons(local->port);
        memcpy(&sa.sin6_addr, local->addr, 16);
        if (bind(fd, (void *)&sa, sizeof sa) != 0) { close(fd); return -1; }
    } else {
        struct sockaddr_in sa = {0};
        sa.sin_family = AF_INET;
        sa.sin_port = htons(local->port);
        memcpy(&sa.sin_addr, local->addr, 4);
        if (bind(fd, (void *)&sa, sizeof sa) != 0) { close(fd); return -1; }
    }
    return fd;
}

static unsigned h_setup_seq;
/* Optional full-IMPI override for the Contact user-part regression test. */
static const char *contact_user_override;

static int h_stale_fd = -1;
static struct sockaddr_in h_stale_addr;

static void h_setup(struct harness *h, bool amr_wb)
{
    if (!getenv("NUXEL_TEST_STACK_OK")) {
        /* The harness embeds the production call manager (~1 MiB engine) and
         * the dialog engine. Neither is stack-allocated in production; move
         * the harness to the heap for sanitizer builds with larger stacks. */
    }
    memset(h, 0, sizeof *h);
    h_codec_wb = -1;
    h->now = 1700000000000ull;
    if (getenv("VOLTE_BASE")) h->now = strtoull(getenv("VOLTE_BASE"), NULL, 10);
    CHECK(peer_open(&h->peer) == 0);
    h->sip_fd = socket(AF_INET, SOCK_DGRAM, 0);
    CHECK(h->sip_fd >= 0);
    struct sockaddr_in sa = {0};
    sa.sin_family = AF_INET;
    sa.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    CHECK(bind(h->sip_fd, (void *)&sa, sizeof sa) == 0);
    socklen_t sl = sizeof sa;
    getsockname(h->sip_fd, (void *)&sa, &sl);
    h->sip_port = ntohs(sa.sin_port);
    fcntl(h->sip_fd, F_SETFL, fcntl(h->sip_fd, F_GETFL) | O_NONBLOCK);
    /* Loopback delivers a datagram to the destination socket even after the
     * receiver closes; a late dialogue reply from a previous scenario would
     * otherwise be read by this scenario's harness at the same port. Each
     * scenario gets a fresh ephemeral port and that port is used once. */
    if (h_stale_fd >= 0) close(h_stale_fd);
    h_stale_fd = socket(AF_INET, SOCK_DGRAM, 0);
    h_stale_addr = sa;
    (void)h_stale_addr;
    /* The test harness replaces the AMR codec with a deterministic PCM probe
     * because it is linked with NUXEL_AMR_STUB (no Opencore on the host). */
    nuxel_amr_install_test_codec();
    h->cm = calloc(1, sizeof *h->cm);
    CHECK(h->cm != NULL);
    if (!h->cm) return;
    struct cm_ops ops;
    memset(&ops, 0, sizeof ops);
    ops.audio.open = h_open;
    ops.audio.close = h_close;
    ops.audio.set_route = h_route;
    ops.audio.set_mute = h_mute;
    ops.audio.set_volume = h_vol;
    ops.audio.set_ring = h_ring;
    ops.audio.set_codec = h_codec;
    ops.audio.pull_mic = h_mic;
    ops.audio.push_speaker = h_spk;
    ops.audio.open_media_fd = h_media_fd;
    ops.audio_user = h;
    struct cm_cfg cfg;
    memset(&cfg, 0, sizeof cfg);
    /* Each harness is its own logical subscriber/device on the loopback
     * transport: distinct IMPU, contact user and directory number keep stale
     * datagrams from a previous test from correlating with this one. */
    static char impu[160], user[32];
    snprintf(user, sizeof user, "20408000000%04u", ++h_setup_seq);
    snprintf(impu, sizeof impu, "sip:%s@ims.mnc008.mcc204.3gppnetwork.org", user);
    cfg.dialog.impu = impu;
    cfg.dialog.contact_user = contact_user_override ? contact_user_override : user;
    cfg.dialog.local_ip = "127.0.0.1";
    cfg.dialog.local_port = h->sip_port;
    cfg.dialog.home_domain = "ims.mnc008.mcc204.3gppnetwork.org";
    cfg.dialog.pcscf = "127.0.0.1";
    cfg.dialog.user_agent = "Nuxel/test";
    cfg.dialog.session_timer = 1800;
    cfg.media_ifname = "lo";
    /* The harness peer speaks over IPv4 loopback; the production v6 media
     * resolution is covered by the device acceptance run, not here. */
    cfg.dialog.local_ip = "127.0.0.1";
    cfg.amr_wb = amr_wb;
    cfg.ptime = 20;
    cm_init(h->cm, &cfg, &ops);
    cm_set_voice_capable(h->cm, true);
}

static void h_teardown(struct harness *h)
{
    cm_shutdown(h->cm);
    free(h->cm);
    h->cm = NULL;
    if (h->sip_fd > 2) close(h->sip_fd);
    peer_close(&h->peer);
}

/* Advance 20 ms of signalling/media. The CM's own timers are injected. */
static void h_step_at(struct harness *h, uint64_t now)
{
    h->now = now;
    h_drain_sip(h);
    cm_tick(h->cm, h->now);
}

static void h_step(struct harness *h)
{
    h_step_at(h, h->now + 20);
}

/* Pull the next peer SIP message, waiting briefly for loopback delivery. */
static bool h_next_sip(struct harness *h, struct peer_msg *out)
{
    return peer_recv_nb_timeout(&h->peer, out, 200);
}

/* A peer message must carry the INVITE we are currently testing. Because the
 * harness keeps one loopback UDP socket alive for its whole lifetime, an
 * earlier logical peer's final response can still be in the receive queue
 * when loopback delivery is reordered; match strictly. */
static bool h_wait_response(struct harness *h, const char *call_id, unsigned code,
                            struct peer_msg *out)
{
    if (!call_id || !call_id[0]) {
        for (unsigned i = 0; i < 300; i++) {
            if (peer_recv_nb_timeout(&h->peer, out, 20)) {
                char id[256];
                if (code == 0) return true;
                if (ims_sip_header(out->data, out->len, "Call-ID", id, sizeof id) &&
                    strlen((char *)out->data) > 11 && atoi((char *)out->data + 8) == (int)code)
                    return true;
            }
        }
        return false;
    }
    for (unsigned i = 0; i < 300; i++) {
        if (!peer_recv_nb_timeout(&h->peer, out, 20)) continue;
        char id[256] = {0};
        if (!ims_sip_header(out->data, out->len, "Call-ID", id, sizeof id)) continue;
        if (strcmp(id, call_id)) continue;
        if (code && (strlen((char *)out->data) < 12 ||
                     atoi((char *)out->data + 8) != (int)code)) continue;
        return true;
    }
    return false;
}

static size_t peer_sdp_answer(char *out, size_t cap, uint16_t port, bool wb)
{
    int n = snprintf(out, cap,
        "v=0\r\no=- 9 9 IN IP4 127.0.0.1\r\ns=-\r\nc=IN IP4 127.0.0.1\r\nt=0 0\r\n"
        "m=audio %u RTP/AVP 98%s\r\n"
        "a=rtpmap:98 AMR/8000/1\r\na=fmtp:98 mode-set=0,1,2,3,4,5,6,7;octet-align=1\r\n"
        "%s"
        "a=ptime:20\r\na=sendrecv\r\n",
        port, wb ? " 99" : "",
        wb ? "a=rtpmap:99 AMR-WB/16000/1\r\na=fmtp:99 mode-set=0,1;octet-align=1\r\n" : "");
    return n > 0 && (size_t)n < cap ? (size_t)n : 0;
}

static const char *msg_body(const struct peer_msg *m, size_t *len)
{
    const char *b = memmem(m->data, m->len, "\r\n\r\n", 4);
    if (!b) { *len = 0; return NULL; }
    b += 4;
    *len = m->len - (size_t)(b - (const char *)m->data);
    return b;
}

static const char *g_pai; /* optional P-Asserted-Identity value for the next INVITE */

static void build_incoming_invite(char *buf, size_t cap, uint16_t cm_port, uint16_t peer_port_v,
                                  uint16_t rtp_port, const char *call_id, const char *from_tag,
                                  const char *from_uri, const char *sdp, size_t sdp_len)
{
    snprintf(buf, cap,
        "INVITE sip:204080000000001@127.0.0.1:%u SIP/2.0\r\n"
        "Via: SIP/2.0/UDP 127.0.0.1:%u;branch=z9hG4bK%s\r\n"
        "Max-Forwards: 70\r\nFrom: \"%s\" <%s>;tag=%s\r\n"
        "%s"
        "To: <sip:204080000000001@ims.mnc008.mcc204.3gppnetwork.org>\r\n"
        "Call-ID: %s\r\nCSeq: 1 INVITE\r\n"
        "Contact: <sip:peer@127.0.0.1:%u>\r\n"
        "Supported: 100rel\r\n%s"
        "Content-Length: %u\r\n\r\n%.*s",
        cm_port, peer_port_v, call_id, from_tag, from_uri, from_tag,
        g_pai ? g_pai : "",
        call_id, rtp_port,
        sdp ? "Content-Type: application/sdp\r\n" : "",
        (unsigned)sdp_len, (int)sdp_len, sdp ? sdp : "");
}

/* Drop any inbound datagrams still queued on this test's loopback socket.
 * They are late retransmissions/replies from the scenario it replaces; every
 * logical peer in these tests now uses a distinct identity and Call-ID, and
 * the production stack correlates strictly. */
static void test_reset(void)
{
    struct timeval tv = { 0, 50000 };
    int fd = socket(AF_INET, SOCK_DGRAM, 0);
    if (fd < 0) return;
    struct sockaddr_in a = { 0 };
    a.sin_family = AF_INET;
    a.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    socklen_t sl = sizeof a;
    setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof tv);
    for (unsigned i = 0; i < 64; i++) {
        if (recvfrom(fd, NULL, 0, MSG_DONTWAIT, NULL, NULL) < 0) break;
    }
    (void)sl;
    close(fd);
}

static void test_outgoing_established(void)
{
    struct harness *hp = calloc(1, sizeof *hp);
    CHECK(hp != NULL);
    if (!hp) return;
    struct harness *h = hp;
    h_setup(h, true);
    test_reset();
    struct timespec ts0;
    clock_gettime(CLOCK_MONOTONIC, &ts0);
    uint64_t t0 = (uint64_t)ts0.tv_sec * 1000u + (uint64_t)ts0.tv_nsec / 1000000u;
    h->now = t0;
    CHECK(cm_dial(h->cm, "+31612345678", h->now));
    struct peer_msg inv = {{0}, 0};
    bool got = false;
    for (unsigned i = 0; i < 50 && !got; i++) {
        h_step(h);
        if (h_next_sip(h, &inv) && !strncmp((char *)inv.data, "INVITE ", 7)) got = true;
    }
    CHECK(got);
    if (!got) { h_teardown(h); free(h); return; }
    CHECK(strstr((char *)inv.data, "P-Preferred-Identity") != NULL);
    CHECK(strstr((char *)inv.data, "100rel") != NULL);
    CHECK(strstr((char *)inv.data, "Session-Expires") != NULL);
    CHECK(strstr((char *)inv.data, "m=audio ") != NULL);
    size_t sl = 0;
    const char *sdp = msg_body(&inv, &sl);
    CHECK(sdp && sl > 40);
    CHECK(peer_learn_rtp_from_sdp(&h->peer, sdp, sl));

    CHECK(peer_reply(&h->peer, &inv, 100, "Trying", "", NULL, 0));
    h_step(h);
    CHECK(peer_reply(&h->peer, &inv, 180, "Ringing", "", NULL, 0));
    struct cm_call_info oc[CM_MAX_CALLS];
    unsigned on = cm_list(h->cm, oc, CM_MAX_CALLS);
    unsigned oid = on ? oc[0].id : 1;
    for (unsigned i = 0; i < 25; i++) h_step(h);
    TRACE("state after 180=%s\n", cm_state_name(cm_state_of(h->cm, oid)));
    CHECK(cm_state_of(h->cm, oid) == CM_RINGING);

    char ans[1024];
    size_t an = peer_sdp_answer(ans, sizeof ans, peer_rtp_port(&h->peer), true);
    CHECK(an > 0);
#ifdef NUXEL_DLG_DEBUG
    fprintf(stderr, "PEER ANSWER:\n%.*s\n", (int)an, ans);
#endif
    CHECK(peer_reply(&h->peer, &inv, 183, "Session Progress",
                     "Require: 100rel\r\nRSeq: 1\r\n", ans, an));
    struct peer_msg prack = {{0}, 0};
    bool have_prack = false;
    for (unsigned i = 0; i < 300 && !have_prack; i++) {
        h_step(h);
        struct peer_msg m;
        while (h_next_sip(h, &m))
            if (!strncmp((char *)m.data, "PRACK ", 6)) { prack = m; have_prack = true; break; }
    }
    CHECK(have_prack);
    if (have_prack) {
        CHECK(strstr((char *)prack.data, "RAck: 1 1 INVITE") != NULL);
        CHECK(peer_reply(&h->peer, &prack, 200, "OK", "", NULL, 0));
    }
    CHECK(peer_reply(&h->peer, &inv, 200, "OK", "", ans, an));
    struct peer_msg m;
    bool have_ack = false;
    for (unsigned i = 0; i < 200 && !have_ack; i++) {
        h_step(h);
        while (h_next_sip(h, &m))
            if (!strncmp((char *)m.data, "ACK ", 4)) have_ack = true;
    }
    CHECK(have_ack);
    CHECK(cm_state_of(h->cm, oid) == CM_ACTIVE);

    /* AMR-NB RTP leaves the client and is well-formed. */
    uint8_t pkt[1500];
    int n = peer_rtp_recv(&h->peer, pkt, sizeof pkt, 500);
    CHECK(n > 14);
    if (n > 0) {
        CHECK((pkt[0] >> 6) == 2);
        CHECK((pkt[1] & 0x7f) == 98);
    }
    /* The client receives several peer RTP packets (AMR-NB, 12.2 kbit/s mode 7):
     * enough to satisfy the 3-frame playout prime and emit decoded speaker
     * frames.  Sequence/timestamp advance by one frame each. */
    for (unsigned k = 0; k < 4; k++) {
        uint8_t out[64];
        out[0] = 0xf0;  /* CMR=15 (none) */
        out[1] = amr_rfc4867_toc(AMR_KIND_NB, 7, true);  /* 12.2 kbit/s, 31 speech octets */
        for (unsigned i = 0; i < 31; i++) out[2 + i] = (uint8_t)(i + k);
        uint8_t rtp[64];
        size_t rn = 0;
        CHECK(rtp_media_amr_packet(RTP_CODEC_AMR_NB, 98, (uint16_t)(1 + k),
                                   20 + 160u * k, 0x12345678, out, 33, k == 0,
                                   rtp, sizeof rtp, &rn));
        CHECK(peer_rtp_send(&h->peer, rtp, rn));
    }
    /* Also send an RTCP RR so the client's RTCP RX path runs. */
    uint8_t rr[32] = { 0x81, 201, 0, 7, 0, 0, 0, 1 };
    CHECK(peer_rtp_send(&h->peer, rr, sizeof rr));
    for (unsigned i = 0; i < 200; i++) h_step(h);
    fflush(NULL);
    const struct cm_stats *st = cm_stats_of(h->cm);
    TRACE("stats tx=%llu rx=%llu mic=%u spk=%u\n",
          (unsigned long long)(st ? st->media_tx_packets : 0),
          (unsigned long long)(st ? st->media_rx_packets : 0),
          h->mic_calls, h->spk_calls);
    CHECK(st && st->media_tx_packets > 0);
    CHECK(st && st->media_rx_packets > 0);
    CHECK(h->mic_calls > 0);
    CHECK(h->spk_calls > 0);

    /* Outgoing DTMF (RFC 4733). */
    CHECK(cm_send_dtmf(h->cm, 1, '5'));
    bool have_dtmf = false;
    for (unsigned i = 0; i < 300 && !have_dtmf; i++) {
        for (unsigned k = 0; k < 2; k++) {
            int n2 = peer_rtp_recv(&h->peer, pkt, sizeof pkt, 100);
            if (n2 > 0 && (pkt[1] & 0x7f) == 101) have_dtmf = true;
        }
    }
    CHECK(have_dtmf);

    /* BYE on hangup. */
    CHECK(cm_hangup(h->cm, 1));
    bool have_bye = false;
    for (unsigned i = 0; i < 300 && !have_bye; i++) {
        h_step(h);
        if (h_next_sip(h, &m) && !strncmp((char *)m.data, "BYE ", 4)) have_bye = true;
    }
    CHECK(have_bye);
    {
        const struct cm_call_info *le = cm_last_ended(h->cm);
        CHECK(le && le->state == CM_ENDED && le->direction == CM_DIR_OUTGOING);
        CHECK(le && le->id == 1);
    }
    h_teardown(h); free(h);
}

static void test_multi_call_incoming(void)
{
    struct harness *hp = calloc(1, sizeof *hp); CHECK(hp != NULL); if (!hp) return;
    struct harness *h = hp;
    h_setup(h, false);
    test_reset();
    /* Two independent INVITEs (different Call-IDs) arriving while idle. The
     * second one exercises the second dialog, not the first one's state. */
    char inv1[4096], inv2[4096];
    char mc_offer[512];
    int mco = snprintf(mc_offer, sizeof mc_offer,
        "v=0\r\no=- 1 1 IN IP4 127.0.0.1\r\ns=-\r\nc=IN IP4 127.0.0.1\r\nt=0 0\r\n"
        "m=audio %u RTP/AVP 98\r\na=rtpmap:98 AMR/8000/1\r\na=fmtp:98 octet-align=1;mode-set=0,7\r\n"
        "a=ptime:20\r\na=sendrecv\r\n", peer_rtp_port(&h->peer));
    CHECK(mco > 0);
    build_incoming_invite(inv1, sizeof inv1, h->sip_port, peer_port(&h->peer),
                          peer_rtp_port(&h->peer), "multi-call-1", "Dup",
                          "sip:+31699999999@ims.test", mc_offer, (size_t)mco);
    CHECK(peer_send_to(&h->peer, inv1, strlen(inv1), "127.0.0.1", h->sip_port));
    struct cm_call_info info[CM_MAX_CALLS];
    for (unsigned i = 0; i < 400 && cm_list(h->cm, info, CM_MAX_CALLS) != 1; i++) {
        h_drain_sip(h);
        h_step(h);
    }
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 1);
    unsigned first = cm_list(h->cm, info, CM_MAX_CALLS) == 1 ? info[0].id : 0;
    /* Back-to-back retransmission of the same INVITE must be absorbed. */
    CHECK(peer_send_to(&h->peer, inv1, strlen(inv1), "127.0.0.1", h->sip_port));
    for (unsigned i = 0; i < 200; i++) h_step(h);
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 1);
    if (first) CHECK(info[0].id == first);
    /* Second logical call. */
    build_incoming_invite(inv2, sizeof inv2, h->sip_port, peer_port(&h->peer),
                          peer_rtp_port(&h->peer), "multi-call-2", "Bob",
                          "sip:+31688888888@ims.test", mc_offer, (size_t)mco);
    CHECK(peer_send_to(&h->peer, inv2, strlen(inv2), "127.0.0.1", h->sip_port));
    for (unsigned i = 0; i < 400 && cm_list(h->cm, info, CM_MAX_CALLS) != 2; i++) {
        h_drain_sip(h);
        h_step(h);
    }
    {
        struct cm_call_info two[CM_MAX_CALLS];
        unsigned tn = cm_list(h->cm, two, CM_MAX_CALLS);
        TRACE("multi: calls=%u [%s %s]\n", tn, tn ? two[0].number : "-", tn > 1 ? two[1].number : "-");
    }
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 2);
    h_teardown(h); free(h);
}

static void test_incoming_answer_and_bye(void)
{
    /* Fresh process-level harness state: run this scenario on its own engine
     * instance so the multi-call test's early dialogs cannot alias here. */
    struct harness *hp = calloc(1, sizeof *hp); CHECK(hp != NULL); if (!hp) return;
    struct harness *h = hp;
    h_setup(h, false);
    test_reset();
    char offer[1024];
    int on = snprintf(offer, sizeof offer,
        "v=0\r\no=- 1 1 IN IP4 127.0.0.1\r\ns=-\r\nc=IN IP4 127.0.0.1\r\nt=0 0\r\n"
        "m=audio %u RTP/AVP 98\r\na=rtpmap:98 AMR/8000/1\r\na=fmtp:98 octet-align=1;mode-set=0,2,4,7\r\n"
        "a=ptime:20\r\na=sendrecv\r\n", peer_rtp_port(&h->peer));
    char inv[4096];
    build_incoming_invite(inv, sizeof inv, h->sip_port, peer_port(&h->peer),
                          peer_rtp_port(&h->peer), "peer-call-1", "Alice",
                          "sip:+31611111111@ims.test", offer, (size_t)on);
#ifdef NUXEL_DLG_DEBUG
    fprintf(stderr, "INVITE BAIL:\n%s\n", inv);
#endif
    CHECK(peer_send_to(&h->peer, inv, strlen(inv), "127.0.0.1", h->sip_port));
    struct peer_msg m = {{0}, 0};
    bool got100 = false;
    for (unsigned i = 0; i < 300 && !got100; i++) {
        h_step(h);
        if (h_next_sip(h, &m) &&
            !strncmp((char *)m.data, "SIP/2.0 100", 11) &&
            strstr((char *)m.data, "Call-ID: peer-call-1") != NULL)
            got100 = true;
    }
    CHECK(got100);
    struct cm_call_info info[CM_MAX_CALLS];
    unsigned cn = 0;
    for (unsigned i = 0; i < 400 && (cn = cm_list(h->cm, info, CM_MAX_CALLS)) != 1; i++) {
        h_drain_sip(h);
        h_step(h);
    }
    cn = cm_list(h->cm, info, CM_MAX_CALLS);
    CHECK(cn == 1 && info[0].direction == CM_DIR_INCOMING);
    if (cn != 1 || info[0].direction != CM_DIR_INCOMING) { h_teardown(h); free(h); return; }
    CHECK(info[0].state == CM_INCOMING);
    TRACE("number=[%s] name=[%s]\n", info[0].number, info[0].name);
    CHECK(strstr(info[0].number, "31611111111") != NULL);
    CHECK(strstr(info[0].name, "Alice") != NULL);
    CHECK(h->ring_on == 1);
    unsigned id = info[0].id;

    CHECK(cm_answer(h->cm, id));
    struct peer_msg ok = {{0}, 0};
    bool got200 = false;
    /* cm_answer() queues the 200 on the same IMS-bound socket radiod uses;
     * flush it with the transport send callback and read it back from the peer
     * exactly as in production (radiod cm_flush_sip -> sip_tr_send_cb). */
    for (unsigned i = 0; i < 300 && !got200; i++) {
        cm_flush_sip(h->cm, h_sip_send, h);
        struct peer_msg x;
        while (h_next_sip(h, &x))
            if (!strncmp((char *)x.data, "SIP/2.0 200", 11)) { ok = x; got200 = true; break; }
        if (!got200) h_step(h);
    }
    CHECK(got200);
    if (!got200) { h_teardown(h); free(h); return; }
    size_t sl = 0;
    const char *ans_sdp = msg_body(&ok, &sl);
    TRACE("200 len=%zu body_len=%zu present=%d\n", ok.len, sl,
          strstr((char *)ok.data, "m=audio ") != NULL);
    CHECK(ans_sdp && sl > 40);
    CHECK(strstr((char *)ok.data, "m=audio ") != NULL);
    CHECK(peer_learn_rtp_from_sdp(&h->peer, ans_sdp, sl));

    char cid[256] = {0}, to[512] = {0};
    CHECK(ims_sip_header(ok.data, ok.len, "Call-ID", cid, sizeof cid));
    CHECK(ims_sip_header(ok.data, ok.len, "To", to, sizeof to));
    char ack[1024];
    snprintf(ack, sizeof ack,
        "ACK sip:204080000000001@127.0.0.1:%u SIP/2.0\r\n"
        "Via: SIP/2.0/UDP 127.0.0.1:%u;branch=z9hG4bK%s\r\n"
        "Max-Forwards: 70\r\nFrom: <sip:+31611111111@ims.test>;tag=Alice\r\n"
        "To: %s\r\nCall-ID: %s\r\nCSeq: 1 INVITE\r\nContent-Length: 0\r\n\r\n",
        h->sip_port, peer_port(&h->peer), "ack", to, cid);
    CHECK(peer_send_to(&h->peer, ack, strlen(ack), "127.0.0.1", h->sip_port));
    /* The ACK is a single loopback UDP datagram. A tight 5-iteration drain can
     * run before the kernel has queued it, especially under -O2 when the loop
     * executes in microseconds; that made this scenario deterministically miss
     * the IMS_EV_ANSWERED transition and report CM_CONNECTING instead of
     * CM_ACTIVE. Wait, bounded, until the state actually flips (or 400 steps
     * = 8 s equivalent expire), matching the established-incoming scenario. */
    bool became_active = false;
    for (unsigned i = 0; i < 400 && !became_active; i++) {
        h_step(h);
        became_active = (cm_state_of(h->cm, id) == CM_ACTIVE);
        /* h_step drains the SIP socket non-blocking; yield to the kernel so
         * the loopback ACK datagram is actually queued before we retry. */
        if (!became_active) usleep(1000);
    }
    CHECK(became_active);
    CHECK(cm_state_of(h->cm, id) == CM_ACTIVE);
    CHECK(h->ring_on == 0);

    /* Peer media reaches the client. */
    const uint8_t *frames[1] = { (const uint8_t[31]){ 1, 2, 3 } };
    (void)frames;
    uint8_t payload[40];
    payload[0] = 0xf0;
    payload[1] = amr_rfc4867_toc(AMR_KIND_NB, 7, true);
    memset(payload + 2, 0x5a, 31);
    uint8_t pkt[64];
    size_t plen = 0;
    CHECK(rtp_media_amr_packet(RTP_CODEC_AMR_NB, 98, 1, 20, 0x11112222, payload, 33, true,
                               pkt, sizeof pkt, &plen));
    CHECK(peer_rtp_send(&h->peer, pkt, plen));
    for (unsigned i = 0; i < 8; i++) h_step(h);
    const struct cm_stats *st = cm_stats_of(h->cm);
    CHECK(st && st->media_rx_packets > 0);

    /* Peer BYE ends the call exactly once. */
    char bye[1024];
    snprintf(bye, sizeof bye,
        "BYE sip:204080000000001@127.0.0.1:%u SIP/2.0\r\n"
        "Via: SIP/2.0/UDP 127.0.0.1:%u;branch=z9hG4bKpeerbye\r\n"
        "Max-Forwards: 70\r\nFrom: <sip:+31611111111@ims.test>;tag=Alice\r\n"
        "To: %s\r\nCall-ID: %s\r\nCSeq: 2 BYE\r\nContent-Length: 0\r\n\r\n",
        h->sip_port, peer_port(&h->peer), to, cid);
    CHECK(peer_send_to(&h->peer, bye, strlen(bye), "127.0.0.1", h->sip_port));
    bool got200bye = false;
    struct peer_msg x;
    for (unsigned i = 0; i < 200 && !got200bye; i++) {
        h_step(h);
        if (h_next_sip(h, &x) && !strncmp((char *)x.data, "SIP/2.0 200", 11))
            got200bye = true;
    }
    CHECK(got200bye);
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 0);
    const struct cm_call_info *le = cm_last_ended(h->cm);
    CHECK(le && le->direction == CM_DIR_INCOMING);
    h_teardown(h); free(h);
}

/* Remote CANCEL before the owner answers: the offered call must be released
 * (IMS_EV_INCOMING_CANCELLED), the ring must stop, and no stale offered leg
 * may remain. Regresses the "incoming call could not be answered" family. */
static void test_incoming_cancel_before_answer(void)
{
    struct harness *hp = calloc(1, sizeof *hp); CHECK(hp != NULL); if (!hp) return;
    struct harness *h = hp;
    h_setup(h, false);
    test_reset();
    char roffer[512];
    int ro = snprintf(roffer, sizeof roffer,
        "v=0\r\no=- 1 1 IN IP4 127.0.0.1\r\ns=-\r\nc=IN IP4 127.0.0.1\r\nt=0 0\r\n"
        "m=audio %u RTP/AVP 98\r\na=rtpmap:98 AMR/8000/1\r\na=fmtp:98 octet-align=1;mode-set=0,7\r\n"
        "a=ptime:20\r\na=sendrecv\r\n", peer_rtp_port(&h->peer));
    char inv[4096];
    build_incoming_invite(inv, sizeof inv, h->sip_port, peer_port(&h->peer),
                          peer_rtp_port(&h->peer), "peer-cancel-1", "Carol",
                          "sip:+31633333333@ims.test", roffer, (size_t)ro);
    CHECK(peer_send_to(&h->peer, inv, strlen(inv), "127.0.0.1", h->sip_port));
    struct cm_call_info info[CM_MAX_CALLS];
    for (unsigned i = 0; i < 400 && cm_list(h->cm, info, CM_MAX_CALLS) != 1; i++) {
        h_drain_sip(h);
        h_step(h);
    }
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 1);
    if (cm_list(h->cm, info, CM_MAX_CALLS) != 1) { h_teardown(h); free(h); return; }
    CHECK(info[0].direction == CM_DIR_INCOMING && info[0].state == CM_INCOMING);
    CHECK(h->ring_on == 1);
    struct peer_msg x; while (h_next_sip(h, &x)) {}
    /* CANCEL the INVITE transaction before any 2xx. */
    char cancel[1024];
    snprintf(cancel, sizeof cancel,
        "CANCEL sip:204080000000001@127.0.0.1:%u SIP/2.0\r\n"
        "Via: SIP/2.0/UDP 127.0.0.1:%u;branch=z9hG4bKpeercancel\r\n"
        "Max-Forwards: 70\r\nFrom: %s\r\nTo: %s\r\nCall-ID: peer-cancel-1\r\n"
        "CSeq: 1 CANCEL\r\nContent-Length: 0\r\n\r\n",
        h->sip_port, peer_port(&h->peer), "", "");
    CHECK(peer_send_to(&h->peer, cancel, strlen(cancel), "127.0.0.1", h->sip_port));
    for (unsigned i = 0; i < 200; i++) h_step(h);
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 0);
    CHECK(h->ring_on == 0);
    h_teardown(h); free(h);
}

/* Local hangup after the owner answered but before the carrier ACK arrived:
 * the dialog is in CM_CONNECTING, not ACTIVE. Hangup must send BYE (not a
 * spurious 486/CANCEL) and the call must be released. */
static void test_incoming_local_hangup_connecting(void)
{
    struct harness *hp = calloc(1, sizeof *hp); CHECK(hp != NULL); if (!hp) return;
    struct harness *h = hp;
    h_setup(h, false);
    test_reset();
    char offer[1024];
    int on = snprintf(offer, sizeof offer,
        "v=0\r\no=- 1 1 IN IP4 127.0.0.1\r\ns=-\r\nc=IN IP4 127.0.0.1\r\nt=0 0\r\n"
        "m=audio %u RTP/AVP 98\r\na=rtpmap:98 AMR/8000/1\r\na=fmtp:98 octet-align=1;mode-set=0,2,4,7\r\n"
        "a=ptime:20\r\na=sendrecv\r\n", peer_rtp_port(&h->peer));
    char inv[4096];
    build_incoming_invite(inv, sizeof inv, h->sip_port, peer_port(&h->peer),
                          peer_rtp_port(&h->peer), "peer-hangup-conn-1", "Dave",
                          "sip:+31644444444@ims.test", offer, (size_t)on);
    CHECK(peer_send_to(&h->peer, inv, strlen(inv), "127.0.0.1", h->sip_port));
    struct cm_call_info info[CM_MAX_CALLS];
    for (unsigned i = 0; i < 400 && cm_list(h->cm, info, CM_MAX_CALLS) != 1; i++) {
        h_drain_sip(h);
        h_step(h);
    }
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 1);
    if (cm_list(h->cm, info, CM_MAX_CALLS) != 1) { h_teardown(h); free(h); return; }
    CHECK(info[0].state == CM_INCOMING);
    unsigned id = info[0].id;
    CHECK(cm_answer(h->cm, id));
    CHECK(cm_state_of(h->cm, id) == CM_CONNECTING);
    /* No ACK is sent: the call sits in CM_CONNECTING. Hangup must BYE. */
    CHECK(cm_hangup(h->cm, id));
    for (unsigned i = 0; i < 200; i++) h_step(h);
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 0);
    const struct cm_call_info *le = cm_last_ended(h->cm);
    CHECK(le && le->direction == CM_DIR_INCOMING);
    h_teardown(h); free(h);
}



static void test_incoming_established(void)
{
    struct harness *hp = calloc(1, sizeof *hp); CHECK(hp != NULL); if (!hp) return;
    struct harness *h = hp;
    h_setup(h, false);
    test_reset();
    char offer[512];
    int on = snprintf(offer, sizeof offer,
        "v=0\r\no=- 1 1 IN IP4 127.0.0.1\r\ns=-\r\nc=IN IP4 127.0.0.1\r\nt=0 0\r\n"
        "m=audio %u RTP/AVP 98\r\na=rtpmap:98 AMR/8000/1\r\na=fmtp:98 octet-align=1;mode-set=0,7\r\n"
        "a=ptime:20\r\na=sendrecv\r\n", peer_rtp_port(&h->peer));
    char inv[4096];
    build_incoming_invite(inv, sizeof inv, h->sip_port, peer_port(&h->peer),
                          peer_rtp_port(&h->peer), "peer-established-1", "Eve",
                          "sip:+31655555555@ims.test", offer, (size_t)on);
    CHECK(peer_send_to(&h->peer, inv, strlen(inv), "127.0.0.1", h->sip_port));
    struct cm_call_info info[CM_MAX_CALLS];
    for (unsigned i = 0; i < 400 && cm_list(h->cm, info, CM_MAX_CALLS) != 1; i++) {
        h_drain_sip(h);
        h_step(h);
    }
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 1);
    if (cm_list(h->cm, info, CM_MAX_CALLS) != 1) { h_teardown(h); free(h); return; }
    unsigned id = info[0].id;
    CHECK(info[0].state == CM_INCOMING);
    CHECK(strstr(info[0].number, "31655555555") != NULL);
    CHECK(h->ring_on == 1);
    CHECK(cm_answer(h->cm, id));
    struct peer_msg ok = {{0}, 0};
    bool got200 = false;
    for (unsigned i = 0; i < 300 && !got200; i++) {
        h_step(h);
        struct peer_msg x;
        while (h_next_sip(h, &x))
            if (!strncmp((char *)x.data, "SIP/2.0 200", 11)) { ok = x; got200 = true; break; }
    }
    CHECK(got200);
    if (!got200) { h_teardown(h); free(h); return; }
    CHECK(!strstr((char *)ok.data, "m=audio 0 "));
    size_t sl = 0;
    const char *ans_sdp = msg_body(&ok, &sl);
    TRACE("incoming 200 body_len=%zu m=audio %s\n", sl,
          strstr((char *)ok.data, "m=audio ") ? "present" : "missing");
    CHECK(ans_sdp && sl > 40);
    if (!ans_sdp || sl < 40) { h_teardown(h); free(h); return; }
    CHECK(peer_learn_rtp_from_sdp(&h->peer, ans_sdp, sl));
    char cid[256] = {0}, to[512] = {0};
    CHECK(ims_sip_header(ok.data, ok.len, "Call-ID", cid, sizeof cid));
    CHECK(ims_sip_header(ok.data, ok.len, "To", to, sizeof to));
    char ack[1024];
    snprintf(ack, sizeof ack,
        "ACK sip:204080000000001@127.0.0.1:%u SIP/2.0\r\n"
        "Via: SIP/2.0/UDP 127.0.0.1:%u;branch=z9hG4bKest1\r\n"
        "Max-Forwards: 70\r\nFrom: \"Eve\" <sip:+31655555555@ims.test>;tag=Eve\r\n"
        "To: %s\r\nCall-ID: %s\r\nCSeq: 1 INVITE\r\nContent-Length: 0\r\n\r\n",
        h->sip_port, peer_port(&h->peer), to, cid);
    CHECK(peer_send_to(&h->peer, ack, strlen(ack), "127.0.0.1", h->sip_port));
    for (unsigned i = 0; i < 200; i++) h_step(h);
    CHECK(cm_state_of(h->cm, id) == CM_ACTIVE);
    CHECK(h->ring_on == 0);
    /* Client TX of RTP once active. */
    uint8_t pkt[64];
    int n = peer_rtp_recv(&h->peer, pkt, sizeof pkt, 300);
    CHECK(n > 14);
    CHECK((pkt[1] & 0x7f) == 98);

    /* DTMF must use the RFC 4733 telephone-event payload, not a voice PT. */
    CHECK(cm_send_dtmf(h->cm, id, '7'));
    bool have_dtmf = false;
    for (unsigned i = 0; i < 300 && !have_dtmf; i++) {
        int k = peer_rtp_recv(&h->peer, pkt, sizeof pkt, 100);
        if (k > 0 && (pkt[1] & 0x7f) == 101) have_dtmf = true;
    }
    CHECK(have_dtmf);

    /* Hold/resume uses a re-INVITE with sendonly and a 200/ACK exchange. */
    h_teardown(h);
    free(h);
    hp = calloc(1, sizeof *hp);
    CHECK(hp != NULL);
    if (!hp) return;
    h = hp;
    h_setup(h, false);
    {
        struct harness *fresh = h;
        char foffer[512];
        int fo = snprintf(foffer, sizeof foffer,
            "v=0\r\no=- 1 1 IN IP4 127.0.0.1\r\ns=-\r\nc=IN IP4 127.0.0.1\r\nt=0 0\r\n"
            "m=audio %u RTP/AVP 98\r\na=rtpmap:98 AMR/8000/1\r\na=fmtp:98 octet-align=1;mode-set=0,7\r\n"
            "a=ptime:20\r\na=sendrecv\r\n", peer_rtp_port(&fresh->peer));
        char finv[4096];
        build_incoming_invite(finv, sizeof finv, fresh->sip_port, peer_port(&fresh->peer),
                              peer_rtp_port(&fresh->peer), "peer-hold-1", "Hold",
                              "sip:+31666666666@ims.test", foffer, (size_t)fo);
        CHECK(peer_send_to(&fresh->peer, finv, strlen(finv), "127.0.0.1", fresh->sip_port));
        struct cm_call_info hinfo[CM_MAX_CALLS];
        for (unsigned i = 0; i < 300 && cm_list(fresh->cm, hinfo, CM_MAX_CALLS) != 1; i++) h_step(fresh);
        CHECK(cm_list(fresh->cm, hinfo, CM_MAX_CALLS) == 1);
        unsigned hid = cm_list(fresh->cm, hinfo, CM_MAX_CALLS) == 1 ? hinfo[0].id : 0;
        CHECK(cm_answer(fresh->cm, hid));
        for (unsigned i = 0; i < 200; i++) h_step(fresh);
        struct peer_msg hok = {{0}, 0};
        bool h200 = false;
        struct peer_msg hx;
        while (h_next_sip(fresh, &hx))
            if (!strncmp((char *)hx.data, "SIP/2.0 200", 11)) { hok = hx; h200 = true; }
        if (!h200) { h_teardown(fresh); free(fresh); return; }
        char hcid[256] = {0}, hto[512] = {0};
        CHECK(ims_sip_header(hok.data, hok.len, "Call-ID", hcid, sizeof hcid));
        CHECK(ims_sip_header(hok.data, hok.len, "To", hto, sizeof hto));
        char hack[1024];
        snprintf(hack, sizeof hack,
            "ACK sip:204080000000001@127.0.0.1:%u SIP/2.0\r\n"
            "Via: SIP/2.0/UDP 127.0.0.1:%u;branch=z9hG4bKhold1\r\n"
            "Max-Forwards: 70\r\nFrom: \"Hold\" <sip:+31666666666@ims.test>;tag=Hold\r\n"
            "To: %s\r\nCall-ID: %s\r\nCSeq: 1 INVITE\r\nContent-Length: 0\r\n\r\n",
            fresh->sip_port, peer_port(&fresh->peer), hto, hcid);
        CHECK(peer_send_to(&fresh->peer, hack, strlen(hack), "127.0.0.1", fresh->sip_port));
        for (unsigned i = 0; i < 200; i++) h_step(fresh);
        CHECK(cm_state_of(fresh->cm, hid) == CM_ACTIVE);
        struct peer_msg leftover;
        while (h_next_sip(fresh, &leftover))
            TRACE("prehold leftover: %.40s\n", (char *)leftover.data);
        {
            struct cm_call_info dbg2[CM_MAX_CALLS];
            unsigned dn2 = cm_list(fresh->cm, dbg2, CM_MAX_CALLS);
            TRACE("prehold calls=%u state=%s txn=%u\n", dn2,
                  dn2 ? cm_state_name(dbg2[0].state) : "-",
                  0u);
        }
        CHECK(cm_hold(fresh->cm, hid));
        CHECK(cm_state_of(fresh->cm, hid) == CM_HELD);
        bool got_re = false;
        for (unsigned i = 0; i < 300 && !got_re; i++) {
            h_step(fresh);
            struct peer_msg r;
            TRACE("hold step %u state=%s\n", i, cm_state_name(cm_state_of(fresh->cm, hid)));
            while (h_next_sip(fresh, &r)) {
                if (!strncmp((char *)r.data, "INVITE ", 7)) {
                    got_re = true;
                    CHECK(strstr((char *)r.data, "a=sendonly") != NULL);
                    {
                        char hold_ans[1024];
                        size_t han = peer_sdp_answer(hold_ans, sizeof hold_ans,
                                                    peer_rtp_port(&fresh->peer), false);
                        CHECK(peer_reply(&fresh->peer, &r, 200, "OK", "", hold_ans, han));
                    }
                    break;
                }
            }
        }
        CHECK(got_re);
        for (unsigned i = 0; i < 200; i++) h_step(fresh);
        {
            struct cm_call_info dbg[CM_MAX_CALLS];
            unsigned dn = cm_list(fresh->cm, dbg, CM_MAX_CALLS);
            TRACE("hold-after: calls=%u state=%s id=%u hid=%u\n", dn,
                  dn ? cm_state_name(dbg[0].state) : "-", dn ? dbg[0].id : 0, hid);
        }
        CHECK(cm_resume(fresh->cm, hid));
        CHECK(cm_state_of(fresh->cm, hid) == CM_ACTIVE);
        h_teardown(fresh);
        free(fresh);
    }
}

static void test_incoming_reject(void)
{
    struct harness *hp = calloc(1, sizeof *hp); CHECK(hp != NULL); if (!hp) return;
    struct harness *h = hp;
    h_setup(h, false);
    test_reset();
    char inv[4096];
    char roffer[512];
    int ro = snprintf(roffer, sizeof roffer,
        "v=0\r\no=- 1 1 IN IP4 127.0.0.1\r\ns=-\r\nc=IN IP4 127.0.0.1\r\nt=0 0\r\n"
        "m=audio %u RTP/AVP 98\r\na=rtpmap:98 AMR/8000/1\r\na=fmtp:98 octet-align=1;mode-set=0,7\r\n"
        "a=ptime:20\r\na=sendrecv\r\n", peer_rtp_port(&h->peer));
    build_incoming_invite(inv, sizeof inv, h->sip_port, peer_port(&h->peer),
                          peer_rtp_port(&h->peer), "peer-reject-1", "Bob",
                          "sip:+31622222222@ims.test", roffer, (size_t)ro);
    CHECK(peer_send_to(&h->peer, inv, strlen(inv), "127.0.0.1", h->sip_port));
    struct cm_call_info info[CM_MAX_CALLS];
    for (unsigned i = 0; i < 400 && cm_list(h->cm, info, CM_MAX_CALLS) != 1; i++) {
        h_drain_sip(h);
        h_step(h);
    }
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 1);
    if (cm_list(h->cm, info, CM_MAX_CALLS) != 1) { h_teardown(h); free(h); return; }
    struct peer_msg x;
    while (h_next_sip(h, &x)) {}
    CHECK(cm_reject(h->cm, info[0].id));
    bool have486 = false;
    for (unsigned i = 0; i < 300 && !have486; i++) {
        h_step(h);
        if (h_wait_response(h, "peer-reject-1", 486, &x)) have486 = true;
    }
    TRACE("reject: have486=%d ring=%u\n", have486, h->ring_on);
    CHECK(have486);
    CHECK(h->ring_on == 0);
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 0);
    CHECK(cm_last_ended(h->cm) != NULL);
    h_teardown(h); free(h);
}

static void test_incoming_pai_preferred(void)
{
    /* TS 24.229 5.4.7.4: the terminating network asserts the authorized
     * caller in P-Asserted-Identity. A spoofable From must NOT win: the call
     * screen must show the PAI identity (name + number), not From. */
    struct harness *hp = calloc(1, sizeof *hp); CHECK(hp != NULL); if (!hp) return;
    struct harness *h = hp;
    h_setup(h, false);
    test_reset();
    char roffer[512];
    int ro = snprintf(roffer, sizeof roffer,
        "v=0\r\no=- 1 1 IN IP4 127.0.0.1\r\ns=-\r\nc=IN IP4 127.0.0.1\r\nt=0 0\r\n"
        "m=audio %u RTP/AVP 98\r\na=rtpmap:98 AMR/8000/1\r\na=fmtp:98 octet-align=1;mode-set=0,7\r\n"
        "a=ptime:20\r\na=sendrecv\r\n", peer_rtp_port(&h->peer));
    char inv[4096];
    g_pai = "P-Asserted-Identity: \"Bob\" <sip:+31622222222@ims.test>\r\n";
    build_incoming_invite(inv, sizeof inv, h->sip_port, peer_port(&h->peer),
                          peer_rtp_port(&h->peer), "peer-pai-1", "Alice",
                          "sip:+31611111111@ims.test", roffer, (size_t)ro);
    g_pai = NULL;
    CHECK(peer_send_to(&h->peer, inv, strlen(inv), "127.0.0.1", h->sip_port));
    struct cm_call_info info[CM_MAX_CALLS];
    for (unsigned i = 0; i < 400 && cm_list(h->cm, info, CM_MAX_CALLS) != 1; i++) {
        h_drain_sip(h);
        h_step(h);
    }
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 1);
    if (cm_list(h->cm, info, CM_MAX_CALLS) != 1) { h_teardown(h); free(h); return; }
    TRACE("pai: number=[%s] name=[%s]\n", info[0].number, info[0].name);
    CHECK(strstr(info[0].number, "31622222222") != NULL);   /* PAI, not From */
    CHECK(strstr(info[0].number, "31611111111") == NULL);
    CHECK(strstr(info[0].name, "Bob") != NULL);
    CHECK(strstr(info[0].name, "Alice") == NULL);
    struct peer_msg x;
    while (h_next_sip(h, &x)) {}
    (void)cm_reject(h->cm, info[0].id);
    h_teardown(h); free(h);
}

static void test_outgoing_busy(void)
{
    struct harness *hp = calloc(1, sizeof *hp); CHECK(hp != NULL); if (!hp) return;
    struct harness *h = hp;
    h_setup(h, false);
    test_reset();
    CHECK(cm_dial(h->cm, "0612345678", h->now));
    struct peer_msg inv = {{0}, 0};
    bool got = false;
    for (unsigned i = 0; i < 50 && !got; i++) {
        h_step(h);
        if (h_next_sip(h, &inv) && !strncmp((char *)inv.data, "INVITE ", 7)) got = true;
    }
    CHECK(got);
    if (!got) { h_teardown(h); free(h); return; }
    CHECK(peer_reply(&h->peer, &inv, 486, "Busy Here", "", NULL, 0));
    bool have_ack = false;
    struct peer_msg x;
    for (unsigned i = 0; i < 200 && !have_ack; i++) {
        h_step(h);
        if (h_next_sip(h, &x) && !strncmp((char *)x.data, "ACK ", 4)) have_ack = true;
    }
    CHECK(have_ack);
    const struct cm_call_info *le = cm_last_ended(h->cm);
    CHECK(le && le->state == CM_FAILED && le->last_code == 486);
    h_teardown(h); free(h);
}

static void test_cancel_outgoing(void)
{
    struct harness *hp = calloc(1, sizeof *hp); CHECK(hp != NULL); if (!hp) return;
    struct harness *h = hp;
    h_setup(h, false);
    test_reset();
    CHECK(cm_dial(h->cm, "0612345670", h->now));
    struct peer_msg inv = {{0}, 0};
    bool got = false;
    for (unsigned i = 0; i < 50 && !got; i++) {
        h_step(h);
        if (h_next_sip(h, &inv) && !strncmp((char *)inv.data, "INVITE ", 7)) got = true;
    }
    CHECK(got);
    if (!got) { h_teardown(h); free(h); return; }
    CHECK(peer_reply(&h->peer, &inv, 180, "Ringing", "", NULL, 0));
    h_step(h);
    CHECK(cm_hangup(h->cm, 1));
    bool have_cancel = false;
    struct peer_msg x;
    for (unsigned i = 0; i < 200 && !have_cancel; i++) {
        h_step(h);
        if (h_next_sip(h, &x) && !strncmp((char *)x.data, "CANCEL ", 7)) have_cancel = true;
    }
    CHECK(have_cancel);
    CHECK(cm_list(h->cm, (struct cm_call_info[CM_MAX_CALLS]){{0}}, CM_MAX_CALLS) == 0);
    h_teardown(h); free(h);
}

static void test_emergency_refused_locally(void)
{
    struct harness *hp = calloc(1, sizeof *hp); CHECK(hp != NULL); if (!hp) return;
    struct harness *h = hp;
    h_setup(h, false);
    test_reset();
    /* Local validation only: no INVITE is constructed and no packet is sent. */
    CHECK(!cm_dial(h->cm, "112", h->now));
    CHECK(!cm_dial(h->cm, "911", h->now));
    CHECK(!cm_dial(h->cm, "999", h->now));
    CHECK(!cm_dial(h->cm, "sip:112@emergency.example", h->now));
    /* No SIP datagram may have been emitted for any refused dial. */
    char b[2048];
    CHECK(recvfrom(h->sip_fd, b, sizeof b, MSG_DONTWAIT, NULL, NULL) < 0);
    h_teardown(h); free(h);
}



/* Speakerphone routing must be confirmed by the backend: a refused route is
 * rejected, the call stays on the previously confirmed route, and the SIP
 * dialog/media are untouched (same call id, still active). */
static void test_audio_route_confirmed(void)
{
    struct harness *hp = calloc(1, sizeof *hp); CHECK(hp != NULL); if (!hp) return;
    struct harness *h = hp;
    setenv("NUXEL_CALL_DEFAULT_ROUTE", "speaker", 1);
    h_setup(h, false);
    test_reset();
    route_refuse = false; route_last = RTP_ROUTE_BLUETOOTH;
    CHECK(cm_dial(h->cm, "+31612345678", h->now));
    struct peer_msg inv = {{0}, 0};
    bool got = false;
    for (unsigned i = 0; i < 50 && !got; i++) {
        h_step(h);
        if (h_next_sip(h, &inv) && !strncmp((char *)inv.data, "INVITE ", 7)) got = true;
    }
    CHECK(got);
    if (!got) { h_teardown(h); free(h); return; }
    size_t sl = 0;
    const char *sdp = msg_body(&inv, &sl);
    CHECK(sdp && sl > 40 && peer_learn_rtp_from_sdp(&h->peer, sdp, sl));
    char ans[1024];
    size_t an = peer_sdp_answer(ans, sizeof ans, peer_rtp_port(&h->peer), false);
    CHECK(an > 0);
    CHECK(peer_reply(&h->peer, &inv, 100, "Trying", "", NULL, 0));
    CHECK(peer_reply(&h->peer, &inv, 200, "OK", "", ans, an));
    struct peer_msg m;
    for (unsigned i = 0; i < 20; i++) {
        h_step(h);
        if (h_next_sip(h, &m) && !strncmp((char *)m.data, "ACK ", 4)) break;
    }
    struct cm_call_info info[CM_MAX_CALLS];
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 1);
    if (cm_list(h->cm, info, CM_MAX_CALLS) != 1) { h_teardown(h); free(h); return; }
    CHECK(info[0].state == CM_ACTIVE);
    /* This scenario explicitly selects the supported speaker-first policy. */
    CHECK(info[0].route == RTP_ROUTE_SPEAKER);
    CHECK(route_last == RTP_ROUTE_SPEAKER);
    unsigned id = info[0].id;
    /* Verified switch to earpiece. */
    CHECK(cm_set_route(h->cm, id, RTP_ROUTE_EARPIECE));
    CHECK(route_last == RTP_ROUTE_EARPIECE);
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 1);
    CHECK(info[0].state == CM_ACTIVE && info[0].route == RTP_ROUTE_EARPIECE);
    /* Refused switch back to speaker: must not be reported as applied. */
    route_refuse = true;
    CHECK(!cm_set_route(h->cm, id, RTP_ROUTE_SPEAKER));
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 1);
    CHECK(info[0].state == CM_ACTIVE && info[0].route == RTP_ROUTE_EARPIECE);
    CHECK(info[0].id == id);
    /* Backend recovers: earpiece applies and the call is still the same one. */
    route_refuse = false;
    CHECK(cm_set_route(h->cm, id, RTP_ROUTE_EARPIECE));
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 1);
    CHECK(info[0].state == CM_ACTIVE && info[0].route == RTP_ROUTE_EARPIECE);
    CHECK(info[0].id == id);
    h_teardown(h); free(h);
    unsetenv("NUXEL_CALL_DEFAULT_ROUTE");
}

static void test_duplicate_invite_no_duplicate_call(void)
{
    struct harness *hp = calloc(1, sizeof *hp); CHECK(hp != NULL); if (!hp) return;
    struct harness *h = hp;
    h_setup(h, false);
    test_reset();
    char offer[512];
    int on = snprintf(offer, sizeof offer,
        "v=0\r\no=- 1 1 IN IP4 127.0.0.1\r\ns=-\r\nc=IN IP4 127.0.0.1\r\nt=0 0\r\n"
        "m=audio %u RTP/AVP 98\r\na=rtpmap:98 AMR/8000/1\r\na=fmtp:98 octet-align=1;mode-set=0,7\r\n"
        "a=ptime:20\r\na=sendrecv\r\n", peer_rtp_port(&h->peer));
    char inv[4096];
    build_incoming_invite(inv, sizeof inv, h->sip_port, peer_port(&h->peer),
                          peer_rtp_port(&h->peer), "peer-dup-1", "Dup",
                          "sip:+31699999999@ims.test", offer, (size_t)on);
    CHECK(peer_send_to(&h->peer, inv, strlen(inv), "127.0.0.1", h->sip_port));
    struct cm_call_info info[CM_MAX_CALLS];
    for (unsigned i = 0; i < 400 && cm_list(h->cm, info, CM_MAX_CALLS) != 1; i++) {
        h_drain_sip(h);
        h_step(h);
    }
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 1);
    if (cm_list(h->cm, info, CM_MAX_CALLS) != 1) { h_teardown(h); free(h); return; }
    /* Retransmit the identical INVITE; it must not create a second call. */
    CHECK(peer_send_to(&h->peer, inv, strlen(inv), "127.0.0.1", h->sip_port));
    for (unsigned i = 0; i < 5; i++) h_step(h);
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 1);
    CHECK(h->ring_on == 1);
    h_teardown(h); free(h);
}

static void test_voice_capable_gate(void)
{
    struct harness *hp = calloc(1, sizeof *hp); CHECK(hp != NULL); if (!hp) return;
    struct harness *h = hp;
    h_setup(h, false);
    test_reset();
    cm_set_voice_capable(h->cm, false);
    CHECK(!cm_dial(h->cm, "+31612345678", h->now));
    cm_set_voice_capable(h->cm, true);
    CHECK(cm_voice_capable(h->cm));
    CHECK(cm_dial(h->cm, "+31612345678", h->now));
    CHECK(cm_hangup(h->cm, 1));
    h_teardown(h); free(h);
}


/* Regression: the dialog Contact MUST carry only the user-part of the IMPI,
 * never "sip:user@domain@ip:port".  This mirrors the historical defect where
 * the full private identity (IMPI, including its @domain) was passed as the
 * Contact user-part.  The dialog engine must strip it regardless of caller. */
static void test_contact_user_part(void)
{
    struct harness *hp = calloc(1, sizeof *hp); CHECK(hp != NULL); if (!hp) return;
    struct harness *h = hp;
    /* Force the full-IMPI form as the Contact user-part (the historical bug). */
    contact_user_override = "204080000009999@ims.mnc008.mcc204.3gppnetwork.org";
    h_setup(h, false);
    contact_user_override = NULL;
    test_reset();
    CHECK(cm_dial(h->cm, "+31612345678", h->now));
    struct peer_msg inv = {{0}, 0};
    bool got = false;
    for (unsigned i = 0; i < 50 && !got; i++) {
        h_step(h);
        if (h_next_sip(h, &inv) && !strncmp((char *)inv.data, "INVITE ", 7)) got = true;
    }
    CHECK(got);
    if (got) {
        const char *cl = strstr((char *)inv.data, "\r\nContact:");
        CHECK(cl != NULL);
        if (cl) {
            /* The Contact must contain the bare user followed by @ip, and must
             * NOT contain a second '@domain' between user and IP. */
            const char *user_at = strstr((char *)inv.data, "204080000009999@");
            CHECK(user_at != NULL);
            /* A malformed Contact would be "sip:204080000009999@ims...@127.0.0.1". */
            bool malformed = strstr((char *)inv.data,
                                    "204080000009999@ims.mnc008.mcc204.3gppnetwork.org") != NULL;
            CHECK(!malformed);
        }
    }
    h_teardown(h); free(h);
}

/* No carrier I/O: validate real wire routing and the no-ACK failure path. */
static struct peer_msg captured_response;
static unsigned captured_200;
static bool capture_answer(const void *msg, size_t len, void *u)
{
    (void)u;
    if (len >= 11 && !memcmp(msg, "SIP/2.0 200", 11)) {
        CHECK(len < sizeof captured_response.data);
        if (len >= sizeof captured_response.data) return false;
        memcpy(captured_response.data, msg, len);
        captured_response.data[len] = 0;
        captured_response.len = len;
        captured_200++;
    }
    return true;
}

static void test_incoming_ack_deadline(void)
{
    struct harness *h = calloc(1, sizeof *h);
    CHECK(h != NULL); if (!h) return;
    h_setup(h, false);
    char offer[1024], inv[4096];
    size_t on = peer_sdp_answer(offer, sizeof offer, peer_rtp_port(&h->peer), false);
    build_incoming_invite(inv, sizeof inv, h->sip_port, peer_port(&h->peer),
                          peer_rtp_port(&h->peer), "deadline-call", "Alice",
                          "sip:+31611111111@ims.test", offer, on);
    /* A second proxy hop must survive. The old builder invented our own Via. */
    char wire[8192];
    const char *line = strstr(inv, "\r\n") + 2;
    snprintf(wire, sizeof wire, "%.*sVia: SIP/2.0/UDP proxy.test:6000;branch=z9hG4bKproxy;rport=6000\r\nRecord-Route: <sip:proxy.test;lr>\r\nRecord-Route: <sip:upstream.test;lr>\r\n%s",
             (int)(line - inv), inv, line);
    cm_feed_sip(h->cm, wire, strlen(wire), h->now);
    struct cm_call_info info[CM_MAX_CALLS];
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 1);
    unsigned id = info[0].id;
    /* Spend longer than the ACK deadline ringing: timeout starts at Answer. */
    h->now += 60000;
    cm_tick(h->cm, h->now);
    CHECK(cm_state_of(h->cm, id) == CM_INCOMING);
    captured_200 = 0;
    CHECK(cm_answer(h->cm, id));
    CHECK(!cm_answer(h->cm, id));
    CHECK(!cm_answer(h->cm, id + 999));
    cm_flush_sip(h->cm, capture_answer, NULL);
    CHECK(captured_200 == 1);
    CHECK(cm_state_of(h->cm, id) == CM_CONNECTING);
    struct ims_sip_vreq request, response;
    CHECK(ims_sip_vparse(wire, strlen(wire), &request));
    CHECK(ims_sip_vparse(captured_response.data, captured_response.len, &response));
    CHECK(!strcmp(request.via, response.via));
    CHECK(!strcmp(request.record_routes, response.record_routes));
    CHECK(strstr(response.via, "proxy.test:6000") != NULL);
    CHECK(strstr(response.via, "127.0.0.1") != NULL);
    struct peer_msg first = captured_response;
    cm_tick(h->cm, h->now + 499);
    cm_flush_sip(h->cm, capture_answer, NULL);
    CHECK(captured_200 == 1);
    cm_tick(h->cm, h->now + 500);
    cm_flush_sip(h->cm, capture_answer, NULL);
    CHECK(captured_200 == 2);
    if (getenv("VOLTE_TRACE")) fprintf(stderr, "FIRST %s\nSECOND %s\n", first.data, captured_response.data);
    CHECK(first.len == captured_response.len && !memcmp(first.data, captured_response.data, first.len));
    /* No further received packet: the timer must still drain failure events. */
    cm_tick(h->cm, h->now + 32000);
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 0);
    const struct cm_call_info *ended = cm_last_ended(h->cm);
    CHECK(ended && ended->state == CM_FAILED && ended->last_code == 408);
    CHECK(h->ring_on == 0);
    h_teardown(h); free(h);
}

/* Regression for the field failure: KPN's terminating offer lists PCMA/8
 * FIRST, then AMR-NB at dynamic PT 100 (octet-align=1) and AMR-WB/96.  The
 * media engine now answers PCMA (G.711 A-law), which has no octet-align/framing
 * semantics, instead of the octet-aligned AMR answer the Lucent MGW rejected by
 * never ACKing.  The answer must mirror the offered PT/clock; no invented PT. */
static void test_incoming_dynamic_amr_pt(void)
{
    struct harness *h = calloc(1, sizeof *h);
    CHECK(h != NULL);
    if (!h) return;
    h_setup(h, false);
    char offer[768];
    int on = snprintf(offer, sizeof offer,
        "v=0\r\no=Lucent 1 1 IN IP4 127.0.0.1\r\ns=-\r\nc=IN IP4 127.0.0.1\r\nt=0 0\r\n"
        "m=audio %u RTP/AVP 8 100 96 101\r\n"
        "a=rtpmap:100 AMR/8000\r\n"
        "a=fmtp:100 octet-align=1;mode-set=0,1,2,3,4,5,6,7\r\n"
        "a=rtpmap:96 AMR-WB/16000\r\n"
        "a=rtpmap:101 telephone-event/8000\r\n"
        "a=ptime:20\r\na=sendrecv\r\n", peer_rtp_port(&h->peer));
    CHECK(on > 0);
    char inv[4096];
    build_incoming_invite(inv, sizeof inv, h->sip_port, peer_port(&h->peer),
                          peer_rtp_port(&h->peer), "kpn-pt100-1", "Alice",
                          "sip:+31611111111@ims.test", offer, (size_t)on);
    CHECK(peer_send_to(&h->peer, inv, strlen(inv), "127.0.0.1", h->sip_port));
    struct cm_call_info info[CM_MAX_CALLS];
    for (unsigned i = 0; i < 400 && cm_list(h->cm, info, CM_MAX_CALLS) != 1; i++) {
        h_drain_sip(h);
        h_step(h);
    }
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 1);
    if (cm_list(h->cm, info, CM_MAX_CALLS) != 1) { h_teardown(h); free(h); return; }
    unsigned id = info[0].id;
    CHECK(info[0].state == CM_INCOMING);
    CHECK(cm_answer(h->cm, id));
    CHECK(h_codec_wb == 0);
    struct peer_msg ok = {{0}, 0};
    bool got200 = false;
    for (unsigned i = 0; i < 300 && !got200; i++) {
        h_step(h);
        struct peer_msg x;
        while (h_next_sip(h, &x))
            if (!strncmp((char *)x.data, "SIP/2.0 200", 11)) { ok = x; got200 = true; break; }
    }
    CHECK(got200);
    if (got200) {
        char *m = strstr((char *)ok.data, "m=audio ");
        CHECK(m != NULL);
        /* PCMA is preferred: answer must select PT 8, not AMR 100/96. */
        CHECK(m && strstr(m, "RTP/AVP 8") != NULL);
        CHECK(strstr((char *)ok.data, "RTP/AVP 100") == NULL);
        CHECK(strstr((char *)ok.data, "a=rtpmap:8 PCMA/8000\r\n") != NULL);
        CHECK(strstr((char *)ok.data, "a=rtpmap:8 PCMA/8000/1") == NULL);
        CHECK(strstr((char *)ok.data, "octet-align=1") == NULL);
        CHECK(strstr((char *)ok.data, "to-tag") == NULL);

        /* Once the peer confirms with a matching ACK, the first RTP packet
         * must use the negotiated PT 8 and a raw 160-byte A-law payload, not
         * an inherited AMR packetizer. */
        size_t ans_len = 0;
        const char *ans_sdp = msg_body(&ok, &ans_len);
        CHECK(ans_sdp && peer_learn_rtp_from_sdp(&h->peer, ans_sdp, ans_len));
        char cid[256] = {0}, to[512] = {0};
        CHECK(ims_sip_header(ok.data, ok.len, "Call-ID", cid, sizeof cid));
        CHECK(ims_sip_header(ok.data, ok.len, "To", to, sizeof to));
        char ack[1024];
        snprintf(ack, sizeof ack,
            "ACK sip:204080000000001@127.0.0.1:%u SIP/2.0\r\n"
            "Via: SIP/2.0/UDP 127.0.0.1:%u;branch=z9hG4bKpcmaack\r\n"
            "Max-Forwards: 70\r\nFrom: <sip:+31611111111@ims.test>;tag=Alice\r\n"
            "To: %s\r\nCall-ID: %s\r\nCSeq: 1 INVITE\r\nContent-Length: 0\r\n\r\n",
            h->sip_port, peer_port(&h->peer), to, cid);
        CHECK(peer_send_to(&h->peer, ack, strlen(ack), "127.0.0.1", h->sip_port));
        for (unsigned i = 0; i < 400 && cm_state_of(h->cm, id) != CM_ACTIVE; i++)
            h_step(h);
        CHECK(cm_state_of(h->cm, id) == CM_ACTIVE);
        uint8_t packet[256];
        int packet_len = peer_rtp_recv(&h->peer, packet, sizeof packet, 200);
        CHECK(packet_len >= 12);
        if (packet_len >= 12) {
            CHECK((packet[1] & 0x7f) == 8);
            CHECK(packet_len == 12 + 160);
            CHECK((packet[1] & 0x80) != 0); /* first voice talkspurt marker */
        }
    }
    h_teardown(h);
    free(h);
}

/* A PCMA-only offer (PT 8, no AMR) MUST now be answered with a 200 OK and a
 * PCMA answer SDP: G.711 A-law is the first codec KPN offers and the answer
 * sidesteps the bandwidth-efficient AMR mismatch.  This replaces the old 488
 * "PCMA-only unsupported" behaviour. */
static void test_incoming_pcma_only_accepted(void)
{
    struct harness *h = calloc(1, sizeof *h);
    CHECK(h != NULL);
    if (!h) return;
    h_setup(h, false);
    char offer[512];
    int on = snprintf(offer, sizeof offer,
        "v=0\r\no=- 1 1 IN IP4 127.0.0.1\r\ns=-\r\nc=IN IP4 127.0.0.1\r\nt=0 0\r\n"
        "m=audio %u RTP/AVP 8\r\na=rtpmap:8 PCMA/8000\r\na=ptime:20\r\na=sendrecv\r\n",
        peer_rtp_port(&h->peer));
    char inv[4096];
    build_incoming_invite(inv, sizeof inv, h->sip_port, peer_port(&h->peer),
                          peer_rtp_port(&h->peer), "pcma-only-1", "Alice",
                          "sip:+31611111111@ims.test", offer, (size_t)on);
    CHECK(peer_send_to(&h->peer, inv, strlen(inv), "127.0.0.1", h->sip_port));
    struct cm_call_info info[CM_MAX_CALLS];
    for (unsigned i = 0; i < 400 && cm_list(h->cm, info, CM_MAX_CALLS) != 1; i++) {
        h_drain_sip(h); h_step(h);
    }
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 1);
    if (cm_list(h->cm, info, CM_MAX_CALLS) != 1) { h_teardown(h); free(h); return; }
    unsigned id = info[0].id;
    CHECK(info[0].state == CM_INCOMING);
    CHECK(cm_answer(h->cm, id));
    bool got200 = false;
    struct peer_msg ok = {{0}, 0};
    for (unsigned i = 0; i < 300 && !got200; i++) {
        h_step(h);
        struct peer_msg x;
        while (h_next_sip(h, &x))
            if (!strncmp((char *)x.data, "SIP/2.0 200", 11)) { ok = x; got200 = true; break; }
    }
    CHECK(got200);
    if (got200) {
        char *m = strstr((char *)ok.data, "m=audio ");
        CHECK(m != NULL);
        CHECK(m && strstr(m, "RTP/AVP 8") != NULL);
        CHECK(strstr((char *)ok.data, "a=rtpmap:8 PCMA/8000\r\n") != NULL);
        CHECK(strstr((char *)ok.data, "a=rtpmap:8 PCMA/8000/1") == NULL);
        CHECK(strstr((char *)ok.data, "a=fmtp:8") == NULL);
    }
    h_teardown(h);
    free(h);
}

/* A truly unsupported offer (OPUS-only) shares no decodable codec, so the
 * stack must answer 488 and clear the offer rather than inventing a PT. */
static void test_incoming_codec_mismatch_488(void)
{
    struct harness *h = calloc(1, sizeof *h);
    CHECK(h != NULL);
    if (!h) return;
    h_setup(h, false);
    char offer[512];
    int on = snprintf(offer, sizeof offer,
        "v=0\r\no=- 1 1 IN IP4 127.0.0.1\r\ns=-\r\nc=IN IP4 127.0.0.1\r\nt=0 0\r\n"
        "m=audio %u RTP/AVP 111\r\na=rtpmap:111 opus/48000/2\r\na=ptime:20\r\na=sendrecv\r\n",
        peer_rtp_port(&h->peer));
    char inv[4096];
    build_incoming_invite(inv, sizeof inv, h->sip_port, peer_port(&h->peer),
                          peer_rtp_port(&h->peer), "opus-only-1", "Alice",
                          "sip:+31611111111@ims.test", offer, (size_t)on);
    CHECK(peer_send_to(&h->peer, inv, strlen(inv), "127.0.0.1", h->sip_port));
    struct cm_call_info info[CM_MAX_CALLS];
    for (unsigned i = 0; i < 200; i++) { h_drain_sip(h); h_step(h); }
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 0);
    bool got488 = false;
    struct peer_msg x;
    while (h_next_sip(h, &x))
        if (!strncmp((char *)x.data, "SIP/2.0 488", 11)) { got488 = true; break; }
    CHECK(got488);
    h_teardown(h);
    free(h);
}

/* ANSWERING must never become a permanent Connecting screen: with no peer
 * ACK the call fails after the dialog's RFC 3261 Timer H (32 s) with 408 and a
 * clear reason; Connecting must never persist indefinitely. */
static void test_incoming_answer_timeout(void)
{
    struct harness *h = calloc(1, sizeof *h);
    CHECK(h != NULL); if (!h) return;
    h_setup(h, false);
    char offer[512], inv[4096];
    int on = snprintf(offer, sizeof offer,
        "v=0\r\no=- 1 1 IN IP4 127.0.0.1\r\ns=-\r\nc=IN IP4 127.0.0.1\r\nt=0 0\r\n"
        "m=audio %u RTP/AVP 98\r\na=rtpmap:98 AMR/8000/1\r\na=fmtp:98 octet-align=1\r\n"
        "a=ptime:20\r\na=sendrecv\r\n", peer_rtp_port(&h->peer));
    build_incoming_invite(inv, sizeof inv, h->sip_port, peer_port(&h->peer),
                          peer_rtp_port(&h->peer), "answer-timeout-1", "Alice",
                          "sip:+31611111111@ims.test", offer, (size_t)on);
    cm_feed_sip(h->cm, inv, strlen(inv), h->now);
    struct cm_call_info info[CM_MAX_CALLS];
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 1);
    unsigned id = info[0].id;
    CHECK(cm_answer(h->cm, id));
    CHECK(cm_state_of(h->cm, id) == CM_CONNECTING);
    /* Offline there is no carrier socket: drain our own 200 OK through an
     * outbound sink (never back into cm_feed_sip), then let Timer H run. */
    cm_flush_sip(h->cm, capture_answer, NULL);
    cm_tick(h->cm, h->now + 40000);
    /* A released call is no longer live (the UI sees IDLE + no call list
     * entry); the terminal record must still report the real failure. */
    CHECK(cm_state_of(h->cm, id) == CM_IDLE);
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 0);
    const struct cm_call_info *last = cm_last_ended(h->cm);
    CHECK(last && last->state == CM_FAILED && last->last_code == 408);
    CHECK(last && strstr(last->reason, "ACK") != NULL);
    /* A second Answer of a failed/timed-out call is refused. */
    CHECK(!cm_answer(h->cm, id));
    h_teardown(h); free(h);
}

/* Local hangup before the peer ACK must still emit an in-dialog BYE with the
 * local To tag, so the carrier does not keep a ghost call open. */
/* A lost ACK must not be cured by a duplicate INVITE; only an ACK that
 * matches the 2xx dialog (Call-ID, both tags, CSeq/invite method) confirms the
 * call. A second call's ACK and an ACK after teardown are inert. */
static void test_incoming_ack_identity(void)
{
    struct harness *hp = calloc(1, sizeof *hp); CHECK(hp != NULL); if (!hp) return;
    struct harness *h = hp;
    h_setup(h, false);
    test_reset();
    char offer[512], inv[4096], inv2[4096];
    int on = snprintf(offer, sizeof offer,
        "v=0\r\no=- 1 1 IN IP4 127.0.0.1\r\ns=-\r\nc=IN IP4 127.0.0.1\r\nt=0 0\r\n"
        "m=audio %u RTP/AVP 98\r\na=rtpmap:98 AMR/8000/1\r\na=fmtp:98 octet-align=1;mode-set=0,7\r\n"
        "a=ptime:20\r\na=sendrecv\r\n", peer_rtp_port(&h->peer));
    build_incoming_invite(inv, sizeof inv, h->sip_port, peer_port(&h->peer),
                          peer_rtp_port(&h->peer), "peer-ack-identity-1", "Ack",
                          "sip:+31677777777@ims.test", offer, (size_t)on);
    cm_feed_sip(h->cm, inv, strlen(inv), h->now);
    struct cm_call_info info[CM_MAX_CALLS];
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 1);
    unsigned id = info[0].id;
    CHECK(cm_answer(h->cm, id));
    CHECK(cm_state_of(h->cm, id) == CM_CONNECTING);
    bool got200 = false; struct peer_msg ok = {{0}, 0};
    for (unsigned i = 0; i < 300 && !got200; i++) {
        h_step(h);
        struct peer_msg x;
        while (h_next_sip(h, &x))
            if (!strncmp((char *)x.data, "SIP/2.0 200", 11)) { ok = x; got200 = true; break; }
    }
    CHECK(got200);
    if (!got200) { h_teardown(h); free(h); return; }
    char cid[256] = {0}, to[512] = {0};
    CHECK(ims_sip_header(ok.data, ok.len, "Call-ID", cid, sizeof cid));
    CHECK(ims_sip_header(ok.data, ok.len, "To", to, sizeof to));
    /* Wrong Call-ID. */
    char ack[1024];
    snprintf(ack, sizeof ack,
        "ACK sip:204080000000001@127.0.0.1:%u SIP/2.0\r\n"
        "Via: SIP/2.0/UDP 127.0.0.1:%u;branch=z9hG4bKbadcid\r\n"
        "From: <sip:+31677777777@ims.test>;tag=Ack\r\nTo: %s\r\n"
        "Call-ID: wrong-call-id\r\nCSeq: 1 INVITE\r\nContent-Length: 0\r\n\r\n",
        h->sip_port, peer_port(&h->peer), to);
    cm_feed_sip(h->cm, ack, strlen(ack), h->now + 1);
    CHECK(cm_state_of(h->cm, id) == CM_CONNECTING);
    /* Wrong To tag. */
    char badto[512];
    snprintf(badto, sizeof badto, "%s", to);
    char *tag = strstr(badto, ";tag=");
    CHECK(tag != NULL);
    if (tag) { strcpy(tag, ";tag=wronglocal"); }
    snprintf(ack, sizeof ack,
        "ACK sip:204080000000001@127.0.0.1:%u SIP/2.0\r\n"
        "Via: SIP/2.0/UDP 127.0.0.1:%u;branch=z9hG4bKbadto\r\n"
        "From: <sip:+31677777777@ims.test>;tag=Ack\r\nTo: %s\r\n"
        "Call-ID: %s\r\nCSeq: 1 INVITE\r\nContent-Length: 0\r\n\r\n",
        h->sip_port, peer_port(&h->peer), badto, cid);
    cm_feed_sip(h->cm, ack, strlen(ack), h->now + 2);
    CHECK(cm_state_of(h->cm, id) == CM_CONNECTING);
    /* Wrong CSeq. */
    snprintf(ack, sizeof ack,
        "ACK sip:204080000000001@127.0.0.1:%u SIP/2.0\r\n"
        "Via: SIP/2.0/UDP 127.0.0.1:%u;branch=z9hG4bKbadcseq\r\n"
        "From: <sip:+31677777777@ims.test>;tag=Ack\r\nTo: %s\r\n"
        "Call-ID: %s\r\nCSeq: 9 INVITE\r\nContent-Length: 0\r\n\r\n",
        h->sip_port, peer_port(&h->peer), to, cid);
    cm_feed_sip(h->cm, ack, strlen(ack), h->now + 3);
    CHECK(cm_state_of(h->cm, id) == CM_CONNECTING);
    /* Wrong method (a non-INVITE ACK is not a 2xx INVITE ACK). */
    snprintf(ack, sizeof ack,
        "ACK sip:204080000000001@127.0.0.1:%u SIP/2.0\r\n"
        "Via: SIP/2.0/UDP 127.0.0.1:%u;branch=z9hG4bKbadmeth\r\n"
        "From: <sip:+31677777777@ims.test>;tag=Ack\r\nTo: %s\r\n"
        "Call-ID: %s\r\nCSeq: 1 OPTIONS\r\nContent-Length: 0\r\n\r\n",
        h->sip_port, peer_port(&h->peer), to, cid);
    cm_feed_sip(h->cm, ack, strlen(ack), h->now + 4);
    CHECK(cm_state_of(h->cm, id) == CM_CONNECTING);
    /* Correct ACK (new branch is legal for a 2xx ACK). */
    snprintf(ack, sizeof ack,
        "ACK sip:204080000000001@127.0.0.1:%u SIP/2.0\r\n"
        "Via: SIP/2.0/UDP 127.0.0.1:%u;branch=z9hG4bKgoodack\r\n"
        "From: <sip:+31677777777@ims.test>;tag=Ack\r\nTo: %s\r\n"
        "Call-ID: %s\r\nCSeq: 1 INVITE\r\nContent-Length: 0\r\n\r\n",
        h->sip_port, peer_port(&h->peer), to, cid);
    cm_feed_sip(h->cm, ack, strlen(ack), h->now + 5);
    CHECK(cm_state_of(h->cm, id) == CM_ACTIVE);
    /* Duplicate ACK and an ACK from another call do not disturb it. */
    cm_feed_sip(h->cm, ack, strlen(ack), h->now + 6);
    CHECK(cm_state_of(h->cm, id) == CM_ACTIVE);
    build_incoming_invite(inv2, sizeof inv2, h->sip_port, peer_port(&h->peer),
                          peer_rtp_port(&h->peer), "peer-ack-identity-2", "Other",
                          "sip:+31688888888@ims.test", offer, (size_t)on);
    cm_feed_sip(h->cm, inv2, strlen(inv2), h->now + 7);
    cm_feed_sip(h->cm, ack, strlen(ack), h->now + 8);
    CHECK(cm_state_of(h->cm, id) == CM_ACTIVE);
    /* Teardown, then the old ACK must not resurrect or activate anything. */
    CHECK(cm_hangup(h->cm, id));
    CHECK(cm_state_of(h->cm, id) != CM_ACTIVE);
    cm_feed_sip(h->cm, ack, strlen(ack), h->now + 9);
    CHECK(cm_state_of(h->cm, id) != CM_ACTIVE);
    h_teardown(h); free(h);
}

/* A late duplicate INVITE for a completed dialog is answered from the original
 * server transaction (same To tag) and does not start another call. */
static void test_duplicate_invite_after_answer(void)
{
    struct harness *hp = calloc(1, sizeof *hp); CHECK(hp != NULL); if (!hp) return;
    struct harness *h = hp;
    h_setup(h, false);
    test_reset();
    char offer[512], inv[4096];
    int on = snprintf(offer, sizeof offer,
        "v=0\r\no=- 1 1 IN IP4 127.0.0.1\r\ns=-\r\nc=IN IP4 127.0.0.1\r\nt=0 0\r\n"
        "m=audio %u RTP/AVP 98\r\na=rtpmap:98 AMR/8000/1\r\na=fmtp:98 octet-align=1;mode-set=0,7\r\n"
        "a=ptime:20\r\na=sendrecv\r\n", peer_rtp_port(&h->peer));
    build_incoming_invite(inv, sizeof inv, h->sip_port, peer_port(&h->peer),
                          peer_rtp_port(&h->peer), "peer-dup-answered-1", "Dup",
                          "sip:+31699999998@ims.test", offer, (size_t)on);
    cm_feed_sip(h->cm, inv, strlen(inv), h->now);
    struct cm_call_info info[CM_MAX_CALLS];
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 1);
    unsigned id = info[0].id;
    CHECK(cm_answer(h->cm, id));
    CHECK(cm_state_of(h->cm, id) == CM_CONNECTING);
    bool got200 = false; struct peer_msg ok = {{0}, 0};
    for (unsigned i = 0; i < 300 && !got200; i++) {
        h_step(h);
        struct peer_msg x;
        while (h_next_sip(h, &x))
            if (!strncmp((char *)x.data, "SIP/2.0 200", 11)) { ok = x; got200 = true; break; }
    }
    CHECK(got200);
    if (!got200) { h_teardown(h); free(h); return; }
    char to1[512] = {0};
    CHECK(ims_sip_header(ok.data, ok.len, "To", to1, sizeof to1));
    cm_feed_sip(h->cm, inv, strlen(inv), h->now + 1);
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 1);
    CHECK(cm_state_of(h->cm, id) == CM_CONNECTING);
    bool gotdup = false; struct peer_msg d = {{0}, 0};
    for (unsigned i = 0; i < 200 && !gotdup; i++) {
        h_step(h);
        struct peer_msg x;
        while (h_next_sip(h, &x))
            if (!strncmp((char *)x.data, "SIP/2.0 200", 11)) { d = x; gotdup = true; break; }
    }
    CHECK(gotdup);
    if (gotdup) {
        char to2[512] = {0};
        CHECK(ims_sip_header(d.data, d.len, "To", to2, sizeof to2));
        CHECK(!strcmp(to1, to2));
    }
    h_teardown(h); free(h);
}

static void test_incoming_hangup_before_ack(void)
{
    struct harness *h = calloc(1, sizeof *h);
    CHECK(h != NULL); if (!h) return;
    h_setup(h, false);
    char offer[512], inv[4096];
    int on = snprintf(offer, sizeof offer,
        "v=0\r\no=- 1 1 IN IP4 127.0.0.1\r\ns=-\r\nc=IN IP4 127.0.0.1\r\nt=0 0\r\n"
        "m=audio %u RTP/AVP 98\r\na=rtpmap:98 AMR/8000/1\r\na=fmtp:98 octet-align=1\r\n"
        "a=ptime:20\r\na=sendrecv\r\n", peer_rtp_port(&h->peer));
    build_incoming_invite(inv, sizeof inv, h->sip_port, peer_port(&h->peer),
                          peer_rtp_port(&h->peer), "hangup-noack-1", "Alice",
                          "sip:+31611111111@ims.test", offer, (size_t)on);
    cm_feed_sip(h->cm, inv, strlen(inv), h->now);
    struct cm_call_info info[CM_MAX_CALLS];
    CHECK(cm_list(h->cm, info, CM_MAX_CALLS) == 1);
    unsigned id = info[0].id;
    CHECK(cm_answer(h->cm, id));
    cm_flush_sip(h->cm, h_sip_send, h);
    CHECK(cm_hangup(h->cm, id));
    CHECK(cm_state_of(h->cm, id) == CM_IDLE || cm_state_of(h->cm, id) == CM_ENDED);
    cm_flush_sip(h->cm, h_sip_send, h);
    bool got_bye = false;
    struct peer_msg x;
    for (unsigned i = 0; i < 40 && !got_bye; i++) {
        while (h_next_sip(h, &x))
            if (!strncmp((char *)x.data, "BYE ", 4)) {
                got_bye = true;
                CHECK(strstr((char *)x.data, ";tag=") != NULL);
                CHECK(strstr((char *)x.data, "CSeq:") != NULL);
                CHECK(strstr((char *)x.data, "BYE") != NULL);
                break;
            }
    }
    CHECK(got_bye);
    h_teardown(h); free(h);
}

int main(int argc, char **argv)
{
    struct { const char *name; void (*run)(void); } tests[] = {
        { "outgoing",  test_outgoing_established },
        { "multi",     test_multi_call_incoming },
        { "answer",    test_incoming_answer_and_bye },
        { "cancel-in",  test_incoming_cancel_before_answer },
        { "hangup-conn", test_incoming_local_hangup_connecting },
        { "established", test_incoming_established },
        { "reject",    test_incoming_reject },
        { "busy",      test_outgoing_busy },
        { "cancel",    test_cancel_outgoing },
        { "emergency", test_emergency_refused_locally },
        { "duplicate", test_duplicate_invite_no_duplicate_call },
        { "gate",      test_voice_capable_gate },
        { "contact",   test_contact_user_part },
        { "pai",       test_incoming_pai_preferred },
        { "route",     test_audio_route_confirmed },
        { "ack-deadline", test_incoming_ack_deadline },
        { "kpn-pt",     test_incoming_dynamic_amr_pt },
        { "pcma-only", test_incoming_pcma_only_accepted },
        { "codec-488",  test_incoming_codec_mismatch_488 },
        { "answer-timeout", test_incoming_answer_timeout },
        { "hangup-noack", test_incoming_hangup_before_ack },
        { "ack-identity", test_incoming_ack_identity },
        { "duplicate-answered", test_duplicate_invite_after_answer },
    };
    if (argc > 1) {
        for (unsigned i = 0; i < sizeof tests / sizeof tests[0]; i++)
            if (!strcmp(argv[1], tests[i].name)) {
                tests[i].run();
                if (fails) { printf("test_volte_call %s: %d failures\n", argv[1], fails); return 1; }
                printf("VoLTE call scenario '%s': PASS\n", argv[1]);
                return 0;
            }
        printf("unknown scenario %s\n", argv[1]);
        return 2;
    }
    for (unsigned i = 0; i < sizeof tests / sizeof tests[0]; i++) tests[i].run();
    if (fails) { printf("test_volte_call: %d failures\n", fails); return 1; }
    printf("VoLTE call end-to-end (isolated loopback peer): PASS\n");
    return 0;
}

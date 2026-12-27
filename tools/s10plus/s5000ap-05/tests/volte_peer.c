/* SPDX-License-Identifier: GPL-2.0-only
 *
 * volte_peer.c — isolated loopback SIP+RTP peer. See volte_peer.h.
 *
 * TEST-ONLY. Binds only on 127.0.0.1 and can never reach a carrier, emergency
 * service or any external host.
 */
#include "volte_peer.h"
#include "../src/ims_sip.h"
#include <arpa/inet.h>
#include <errno.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <time.h>
#include <unistd.h>

int peer_open(struct volte_peer *p)
{
    memset(p, 0, sizeof *p);
    p->fd = socket(AF_INET, SOCK_DGRAM, 0);
    p->rtp_fd = socket(AF_INET, SOCK_DGRAM, 0);
    if (p->fd < 0 || p->rtp_fd < 0) { peer_close(p); return -1; }
    struct sockaddr_in s = {0};
    s.sin_family = AF_INET;
    s.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    s.sin_port = 0;
    if (bind(p->fd, (void *)&s, sizeof s) != 0) { peer_close(p); return -1; }
    socklen_t sl = sizeof s;
    if (getsockname(p->fd, (void *)&s, &sl) != 0) { peer_close(p); return -1; }
    p->port = ntohs(s.sin_port);
    struct sockaddr_in r = {0};
    r.sin_family = AF_INET;
    r.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    if (bind(p->rtp_fd, (void *)&r, sizeof r) != 0) { peer_close(p); return -1; }
    sl = sizeof r;
    if (getsockname(p->rtp_fd, (void *)&r, &sl) != 0) { peer_close(p); return -1; }
    p->rtp_port = ntohs(r.sin_port);
    snprintf(p->remote_addr, sizeof p->remote_addr, "127.0.0.1");
    snprintf(p->remote_rtp_addr, sizeof p->remote_rtp_addr, "127.0.0.1");
    p->remote_rtp_port = 0;
    return 0;
}

void peer_close(struct volte_peer *p)
{
    if (!p) return;
    if (p->fd > 2) close(p->fd);
    if (p->rtp_fd > 2) close(p->rtp_fd);
    p->fd = p->rtp_fd = -1;
}

uint16_t peer_port(const struct volte_peer *p) { return p->port; }
uint16_t peer_rtp_port(const struct volte_peer *p) { return p->rtp_port; }

static bool peer_recv_mode(struct volte_peer *p, struct peer_msg *out, bool block)
{
    if (out) out->len = 0;
    if (!block) {
        struct pollfd pfd = { .fd = p->fd, .events = POLLIN };
        if (poll(&pfd, 1, 0) <= 0) return false;
    }
    uint8_t buf[PEER_MSG_MAX];
    struct sockaddr_in from;
    socklen_t fl = sizeof from;
    ssize_t n = recvfrom(p->fd, buf, sizeof buf, 0, (void *)&from, &fl);
    if (n <= 0) return false;
    snprintf(p->remote_addr, sizeof p->remote_addr, "%s", inet_ntoa(from.sin_addr));
    p->remote_sip_port = ntohs(from.sin_port);
    if ((size_t)n >= sizeof out->data) return false;
    memcpy(out->data, buf, (size_t)n);
    out->len = (size_t)n;
    out->data[out->len] = 0;
    return true;
}

bool peer_recv(struct volte_peer *p, struct peer_msg *out)
{
    return peer_recv_mode(p, out, true);
}

bool peer_recv_nb(struct volte_peer *p, struct peer_msg *out)
{
    return peer_recv_mode(p, out, false);
}

bool peer_recv_nb_timeout(struct volte_peer *p, struct peer_msg *out, int ms)
{
    struct pollfd pfd = { .fd = p->fd, .events = POLLIN };
    if (poll(&pfd, 1, ms) <= 0) return false;
    return peer_recv_mode(p, out, false);
}

bool peer_send_to(struct volte_peer *p, const void *data, size_t len,
                  const char *addr, uint16_t port)
{
    struct sockaddr_in s = {0};
    s.sin_family = AF_INET;
    s.sin_port = htons(port);
    if (inet_pton(AF_INET, addr, &s.sin_addr) != 1) return false;
    return sendto(p->fd, data, len, 0, (void *)&s, sizeof s) == (ssize_t)len;
}

bool peer_send(struct volte_peer *p, const void *data, size_t len)
{
    if (!p->remote_sip_port) return false;
    return peer_send_to(p, data, len, p->remote_addr, p->remote_sip_port);
}

static bool hdr_copy(const struct peer_msg *m, const char *name, char *out, size_t cap)
{
    out[0] = 0;
    return ims_sip_header(m->data, m->len, name, out, cap);
}

bool peer_reply(struct volte_peer *p, const struct peer_msg *req, unsigned code,
                const char *reason, const char *extra_headers,
                const char *sdp, size_t sdp_len)
{
    return peer_reply_tagged(p, req, code, reason, "peer", extra_headers, sdp, sdp_len);
}

bool peer_reply_tagged(struct volte_peer *p, const struct peer_msg *req, unsigned code,
                       const char *reason, const char *to_tag,
                       const char *extra_headers, const char *sdp, size_t sdp_len)
{
    char via[512], from[512], to[512], cid[256], cseq[128];
    if (!hdr_copy(req, "Via", via, sizeof via) ||
        !hdr_copy(req, "From", from, sizeof from) ||
        !hdr_copy(req, "To", to, sizeof to) ||
        !hdr_copy(req, "Call-ID", cid, sizeof cid) ||
        !hdr_copy(req, "CSeq", cseq, sizeof cseq))
        return false;
    if (to_tag && !strstr(to, ";tag=")) {
        size_t l = strlen(to);
        snprintf(to + l, sizeof to - l, ";tag=%s", to_tag);
    }
    char msg[PEER_MSG_MAX];
    int n = snprintf(msg, sizeof msg,
        "SIP/2.0 %u %s\r\nVia: %s\r\nFrom: %s\r\nTo: %s\r\nCall-ID: %s\r\n"
        "CSeq: %s\r\n%s%sContent-Length: %u\r\n\r\n",
        code, reason, via, from, to, cid, cseq,
        extra_headers ? extra_headers : "",
        sdp ? "Content-Type: application/sdp\r\n" : "",
        (unsigned)sdp_len);
    if (n < 0 || (size_t)n >= sizeof msg) return false;
    if (sdp_len) {
        if ((size_t)n + sdp_len >= sizeof msg) return false;
        memcpy(msg + n, sdp, sdp_len);
    }
    return peer_send(p, msg, (size_t)n + sdp_len);
}

bool peer_send_request(struct volte_peer *p, const char *method, const char *ruri,
                       const char *to_tag, uint32_t cseq, const char *extra,
                       const char *sdp, size_t sdp_len)
{
    char req[PEER_MSG_MAX];
    char branch[64];
    snprintf(branch, sizeof branch, "z9hG4bK-peer-%u-%u", (unsigned)time(NULL), cseq);
    int n = snprintf(req, sizeof req,
        "%s %s SIP/2.0\r\n"
        "Via: SIP/2.0/UDP %s:%u;branch=%s\r\n"
        "Max-Forwards: 70\r\n"
        "From: <%s>;tag=%s\r\n"
        "To: <%s>%s%s\r\n"
        "Call-ID: %s\r\n"
        "CSeq: %u %s\r\n"
        "%s"
        "%s"
        "Content-Length: %u\r\n\r\n",
        method, ruri,
        p->remote_addr[0] ? p->remote_addr : "127.0.0.1", p->port, branch,
        "sip:peer@127.0.0.1", p->local_tag,
        "sip:ue@ims.test", to_tag ? ";tag=" : "", to_tag ? to_tag : "",
        p->call_id, cseq, method, extra ? extra : "",
        sdp ? "Content-Type: application/sdp\r\n" : "",
        (unsigned)sdp_len);
    if (n < 0 || (size_t)n >= sizeof req) return false;
    if (sdp && sdp_len) {
        if ((size_t)n + sdp_len >= sizeof req) return false;
        memcpy(req + n, sdp, sdp_len);
    }
    if (!peer_send(p, req, (size_t)n + sdp_len)) return false;
    p->local_cseq = cseq;
    return true;
}

int peer_rtp_recv(struct volte_peer *p, uint8_t *buf, size_t cap, int timeout_ms)
{
    struct timeval tv = { timeout_ms / 1000, (timeout_ms % 1000) * 1000 };
    setsockopt(p->rtp_fd, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof tv);
    ssize_t n = recvfrom(p->rtp_fd, buf, cap, 0, NULL, NULL);
    return n > 0 ? (int)n : -1;
}

bool peer_rtp_send(struct volte_peer *p, const uint8_t *pkt, size_t len)
{
    if (!p->remote_rtp_port) return false;
    struct sockaddr_in s = {0};
    s.sin_family = AF_INET;
    s.sin_port = htons(p->remote_rtp_port);
    if (inet_pton(AF_INET, p->remote_rtp_addr, &s.sin_addr) != 1) return false;
    return sendto(p->rtp_fd, pkt, len, 0, (void *)&s, sizeof s) == (ssize_t)len;
}

bool peer_learn_rtp_from_sdp(struct volte_peer *p, const char *sdp, size_t len)
{
    char addr[64] = {0};
    unsigned port = 0;
    char line[256];
    size_t i = 0;
    while (i < len) {
        size_t e = i;
        while (e < len && sdp[e] != '\n') e++;
        size_t l = e - i;
        if (l && sdp[i + l - 1] == '\r') l--;
        if (l < 256) {
            memcpy(line, sdp + i, l);
            line[l] = 0;
            if (!strncmp(line, "c=IN IP4 ", 9) || !strncmp(line, "c=IN IP6 ", 9)) {
                size_t alen = strlen(line + 9);
                if (!alen || alen >= sizeof addr || alen >= sizeof p->remote_rtp_addr)
                    return false;
                memcpy(addr, line + 9, alen + 1);
            } else if (!strncmp(line, "m=audio ", 8))
                port = (unsigned)strtoul(line + 8, NULL, 10);
        }
        i = e + 1;
    }
    if (!addr[0] || !port) return false;
    snprintf(p->remote_rtp_addr, sizeof p->remote_rtp_addr, "%s", addr);
    p->remote_rtp_port = (uint16_t)port;
    return true;
}

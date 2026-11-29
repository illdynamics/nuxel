/* SPDX-License-Identifier: GPL-2.0-only
 *
 * volte_peer.h — isolated SIP + RTP peer for native VoLTE tests.
 *
 * A deliberately small, allocation-bounded SIP UAS/UAC used ONLY by tests and
 * the isolated loopback harness. It communicates over AF_INET loopback UDP and
 * can never reach a carrier, an emergency number or any external network: the
 * harness binds only 127.0.0.1.
 */
#ifndef NUXEL_VOLTE_PEER_H
#define NUXEL_VOLTE_PEER_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include <netinet/in.h>
#include <sys/socket.h>
#include <netinet/in.h>

#define PEER_MSG_MAX 8192
#define PEER_MSGQ 32

struct peer_msg {
    uint8_t data[PEER_MSG_MAX];
    size_t  len;
};

struct volte_peer {
    int      fd;
    uint16_t port;
    struct peer_msg q[PEER_MSGQ];
    unsigned qn;
    int      rtp_fd;
    uint16_t rtp_port;
    /* state for automatic behaviours */
    unsigned rseq;
    char     call_id[160];
    char     local_tag[64];
    char     remote_tag[64];
    uint32_t local_cseq;
    uint32_t remote_cseq;
    char     remote_addr[64];
    uint16_t remote_sip_port;
    char     remote_rtp_addr[64];
    uint16_t remote_rtp_port;
};

int  peer_open(struct volte_peer *p);                /* bind 127.0.0.1 ephemeral */
void peer_close(struct volte_peer *p);
uint16_t peer_port(const struct volte_peer *p);
uint16_t peer_rtp_port(const struct volte_peer *p);
/* Drain and return the next received SIP message. */
bool peer_recv(struct volte_peer *p, struct peer_msg *out);
bool peer_recv_nb(struct volte_peer *p, struct peer_msg *out);
/* Wait up to `ms` for one SIP message (used to bound FSM tests). */
bool peer_recv_nb_timeout(struct volte_peer *p, struct peer_msg *out, int ms);
/* Send raw bytes to the last known remote SIP address. */
bool peer_send_to(struct volte_peer *p, const void *data, size_t len,
                  const char *addr, uint16_t port);
bool peer_send(struct volte_peer *p, const void *data, size_t len);
/* Helpers that build standards-shaped peer messages from the last request. */
bool peer_reply(struct volte_peer *p, const struct peer_msg *req, unsigned code,
                const char *reason, const char *extra_headers,
                const char *sdp, size_t sdp_len);
bool peer_reply_tagged(struct volte_peer *p, const struct peer_msg *req, unsigned code,
                       const char *reason, const char *to_tag,
                       const char *extra_headers, const char *sdp, size_t sdp_len);
bool peer_send_request(struct volte_peer *p, const char *method, const char *ruri,
                       const char *to_tag, uint32_t cseq, const char *extra,
                       const char *sdp, size_t sdp_len);
/* Read current RTP packets (from the client) with timeout; returns count. */
int  peer_rtp_recv(struct volte_peer *p, uint8_t *buf, size_t cap, int timeout_ms);
/* Send one RTP packet to the client's advertised media address. */
bool peer_rtp_send(struct volte_peer *p, const uint8_t *pkt, size_t len);
/* Remember the remote RTP endpoint from an SDP body the client sent. */
bool peer_learn_rtp_from_sdp(struct volte_peer *p, const char *sdp, size_t len);
#endif

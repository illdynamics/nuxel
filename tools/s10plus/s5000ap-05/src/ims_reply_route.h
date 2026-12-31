/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef NUXEL_IMS_REPLY_ROUTE_H
#define NUXEL_IMS_REPLY_ROUTE_H
#include "ims_sip.h"
#include <sys/socket.h>
#include <string.h>

/* Return responses on the socket and protected peer endpoint that delivered
 * the transaction. Outbound requests continue using the registration path.
 * IDs stay in memory only; callers validate the trusted P-CSCF before adding. */
#define IMS_REPLY_ROUTES 32
struct ims_reply_route {
    char call_id[IMS_SIP_CALLID_MAX], branch[IMS_SIP_BRANCH_MAX], method[16];
    uint32_t cseq;
    int fd;
    struct sockaddr_storage peer;
    socklen_t peerlen;
};
struct ims_reply_routes { struct ims_reply_route entries[IMS_REPLY_ROUTES]; unsigned next; };
static inline const struct ims_reply_route *ims_reply_find(
    const struct ims_reply_routes *routes, const struct ims_sip_vreq *msg, const char *method)
{
    for (unsigned i = 0; i < IMS_REPLY_ROUTES; i++) {
        const struct ims_reply_route *r = &routes->entries[i];
        if (r->peerlen && r->cseq == msg->cseq && !strcmp(r->call_id, msg->call_id) &&
            !strcmp(r->branch, msg->branch) && !strcmp(r->method, method)) return r;
    }
    return NULL;
}
static inline void ims_reply_remember(struct ims_reply_routes *routes,
    const struct ims_sip_vreq *msg, int fd, const struct sockaddr_storage *peer, socklen_t peerlen)
{
    if (msg->is_response || !msg->method[0] || !msg->call_id[0] ||
        !msg->branch[0] || peerlen > sizeof *peer) return;
    const struct ims_reply_route *found = ims_reply_find(routes, msg, msg->method);
    unsigned slot = found ? (unsigned)(found - routes->entries) : routes->next++ % IMS_REPLY_ROUTES;
    struct ims_reply_route *r = &routes->entries[slot];
    memcpy(r->call_id, msg->call_id, sizeof r->call_id);
    memcpy(r->branch, msg->branch, sizeof r->branch);
    memcpy(r->method, msg->method, sizeof r->method);
    r->cseq = msg->cseq; r->fd = fd; r->peer = *peer; r->peerlen = peerlen;
}
#endif

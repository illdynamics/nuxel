/* SPDX-License-Identifier: GPL-2.0-only */
#include "ims_reply_route.h"
#include <assert.h>
#include <netinet/in.h>
#include <stdio.h>
int main(void)
{
    struct ims_reply_routes routes = {0};
    struct ims_sip_vreq a = {.method="INVITE", .call_id="first", .branch="branch-1", .cseq=1};
    struct sockaddr_storage peer = {0};
    struct sockaddr_in *v4 = (void *)&peer;
    v4->sin_family = AF_INET; v4->sin_port = htons(33230);
    ims_reply_remember(&routes, &a, 11, &peer, sizeof *v4);
    const struct ims_reply_route *r = ims_reply_find(&routes, &a, "INVITE");
    assert(r && r->fd == 11 && ((const struct sockaddr_in *)&r->peer)->sin_port == htons(33230));
    struct ims_sip_vreq b = a;
    b.cseq++;
    assert(!ims_reply_find(&routes, &b, "INVITE"));
    assert(!ims_reply_find(&routes, &a, "BYE"));
    b = a; strcpy(b.call_id, "second"); strcpy(b.branch, "branch-2");
    ims_reply_remember(&routes, &b, 12, &peer, sizeof *v4);
    assert(ims_reply_find(&routes, &a, "INVITE")->fd == 11);
    assert(ims_reply_find(&routes, &b, "INVITE")->fd == 12);
    unsigned next = routes.next;
    ims_reply_remember(&routes, &a, 11, &peer, sizeof *v4);
    assert(routes.next == next); /* retransmissions reuse the same slot */
    memset(&routes, 0, sizeof routes); /* transport teardown invalidates FDs */
    assert(!ims_reply_find(&routes, &a, "INVITE"));
    puts("IMS reply transaction endpoint: PASS");
}

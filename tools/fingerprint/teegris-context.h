/* SPDX-License-Identifier: GPL-2.0-only
 * Native context lifecycle only; source ABI as documented in the probe README.
 * No storage, TA command, enrollment, or authentication implementation.
 */
#ifndef NUXEL_TEEGRIS_CONTEXT_H
#define NUXEL_TEEGRIS_CONTEXT_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

struct request { uint32_t cmd, serial; };
struct reply { uint32_t cmd, serial, result, origin, context, group; };
_Static_assert(sizeof(struct request) == 8, "context request ABI");
_Static_assert(sizeof(struct reply) == 24, "context reply ABI");

static inline bool valid_reply(const struct reply *rep, int bytes,
                               size_t expected_size, uint32_t expected_cmd,
                               uint32_t serial)
{
    return bytes == (int)expected_size && rep->cmd == expected_cmd &&
           rep->serial == serial && rep->origin >= 1 && rep->origin <= 4;
}

enum tee_context_state { TEE_CONTEXT_NEW, TEE_CONTEXT_ACTIVE,
                         TEE_CONTEXT_FINALIZED, TEE_CONTEXT_UNCERTAIN };
struct tee_context {
    enum tee_context_state state;
    uint32_t id, result, origin;
    bool reply_valid;
};
/* Transport returns the actual reply length or a negative error. A caller
 * owns the socket and its lifetime; no implicit reconnect or retry. */
typedef int (*tee_context_exchange)(void *, const struct request *, struct reply *);

static inline int tee_context_step(struct tee_context *ctx, bool finalize,
                                  tee_context_exchange exchange, void *transport)
{
    if (!ctx || !exchange) return 1;
    if (ctx->state != (finalize ? TEE_CONTEXT_ACTIVE : TEE_CONTEXT_NEW)) return 1;
    const struct request req = {finalize ? 2u : 1u, finalize ? 1u : 0u};
    struct reply rep = {0};
    /* A failed or malformed exchange cannot prove the secure-world state.
     * Discard the local handle and never retry on this context. */
    ctx->state = TEE_CONTEXT_UNCERTAIN;
    ctx->id = 0;
    ctx->reply_valid = false;
    ctx->result = ctx->origin = 0;
    int n = exchange(transport, &req, &rep);
    if (!valid_reply(&rep, n, finalize ? 16u : 24u, req.cmd + 11u, req.serial))
        return 1;
    ctx->reply_valid = true;
    ctx->result = rep.result;
    ctx->origin = rep.origin;
    if (rep.result != 0) return 1;
    if (finalize) ctx->state = TEE_CONTEXT_FINALIZED;
    else {
        ctx->id = rep.context;
        ctx->state = TEE_CONTEXT_ACTIVE;
    }
    return 0;
}
#endif

/* Offline transport fixtures; no device access or biometric authority. */
#include "teegris-context.h"
#include <assert.h>

struct fixture { unsigned calls; int bytes; struct reply reply; struct request request; };
static int exchange(void *arg, const struct request *req, struct reply *rep)
{
    struct fixture *f = arg;
    ++f->calls;
    f->request = *req;
    *rep = f->reply;
    return f->bytes;
}
int main(void)
{
    struct tee_context a = {0}, b = {0};
    struct fixture f = {0, 24, {12, 0, 0, 3, 42, 0}, {0}};
    assert(tee_context_step(&a, true, exchange, &f) != 0 && f.calls == 0);
    assert(tee_context_step(&a, false, exchange, &f) == 0);
    assert(a.state == TEE_CONTEXT_ACTIVE && a.id == 42 && a.reply_valid);
    assert(f.request.cmd == 1 && f.request.serial == 0);
    assert(tee_context_step(&a, false, exchange, &f) != 0 && f.calls == 1);
    f.reply.context = 17;
    assert(tee_context_step(&b, false, exchange, &f) == 0);
    assert(b.id == 17 && a.id == 42);
    f.bytes = 16;
    f.reply = (struct reply){13, 1, 0, 3, 0, 0};
    assert(tee_context_step(&a, true, exchange, &f) == 0);
    assert(a.state == TEE_CONTEXT_FINALIZED && a.id == 0);
    assert(f.request.cmd == 2 && f.request.serial == 1);
    assert(tee_context_step(&a, true, exchange, &f) != 0 && f.calls == 3);
    f.bytes = -1;
    assert(tee_context_step(&b, true, exchange, &f) != 0);
    assert(b.state == TEE_CONTEXT_UNCERTAIN && b.id == 0 && !b.reply_valid);
    assert(tee_context_step(&b, true, exchange, &f) != 0 && f.calls == 4);
    for (unsigned i = 0; i < 5; ++i) {
        struct tee_context c = {0};
        f.bytes = 24;
        f.reply = (struct reply){12, 0, 0, 3, 42, 0};
        if (i == 0) f.bytes = 16;
        if (i == 1) f.reply.serial = 1;
        if (i == 2) f.reply.cmd = 13;
        if (i == 3) f.reply.origin = 5;
        if (i == 4) f.reply.result = 0xffff000d;
        assert(tee_context_step(&c, false, exchange, &f) != 0);
        assert(c.state == TEE_CONTEXT_UNCERTAIN && c.id == 0);
        assert(c.reply_valid == (i == 4));
        unsigned before = f.calls;
        assert(tee_context_step(&c, false, exchange, &f) != 0 && f.calls == before);
    }
    return 0;
}

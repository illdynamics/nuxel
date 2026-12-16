/* SPDX-License-Identifier: GPL-2.0-only
 * Native, synthetic-only transaction fixture. This is NOT a Samsung ABI,
 * persistent store, TEE responder, authentication service or live adapter.
 * Single-threaded: the test harness owns serialization and object lifetime.
 */
#ifndef NUXEL_STORAGE_RELAY_FIXTURE_H
#define NUXEL_STORAGE_RELAY_FIXTURE_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#define RELAY_FIXTURE_SLOTS 8u
#define RELAY_FIXTURE_LIMIT 4096u

enum relay_rc { RELAY_OK, RELAY_INVALID, RELAY_STATE, RELAY_RANGE, RELAY_CONFLICT, RELAY_ABSENT };
struct relay_object { bool present; size_t length; uint8_t bytes[RELAY_FIXTURE_LIMIT]; };
struct relay_store { struct relay_object slots[RELAY_FIXTURE_SLOTS]; uint64_t generation; };
struct relay_tx {
    struct relay_store *owner;
    struct relay_object staged;
    uint64_t generation;
    unsigned slot;
    bool active;
};

static inline void relay_abort(struct relay_tx *tx)
{
    if (tx) memset(tx, 0, sizeof(*tx));
}
static inline enum relay_rc relay_begin(struct relay_store *s, struct relay_tx *tx, unsigned slot)
{
    if (!s || !tx || slot >= RELAY_FIXTURE_SLOTS) return RELAY_INVALID;
    if (tx->active) return RELAY_STATE;
    tx->owner = s;
    tx->staged = s->slots[slot];
    tx->generation = s->generation;
    tx->slot = slot;
    tx->active = true;
    return RELAY_OK;
}
static inline enum relay_rc relay_write(struct relay_tx *tx, size_t offset, const void *data, size_t length)
{
    if (!tx || !tx->active) return RELAY_STATE;
    if (!data && length) return RELAY_INVALID;
    if (offset > RELAY_FIXTURE_LIMIT || length > RELAY_FIXTURE_LIMIT - offset) return RELAY_RANGE;
    if (!length) return RELAY_OK;
    if (offset > tx->staged.length)
        memset(tx->staged.bytes + tx->staged.length, 0, offset - tx->staged.length);
    memmove(tx->staged.bytes + offset, data, length);
    if (offset + length > tx->staged.length) tx->staged.length = offset + length;
    tx->staged.present = true;
    return RELAY_OK;
}
static inline enum relay_rc relay_truncate(struct relay_tx *tx, size_t length)
{
    if (!tx || !tx->active) return RELAY_STATE;
    if (!tx->staged.present) return RELAY_ABSENT;
    if (length > RELAY_FIXTURE_LIMIT) return RELAY_RANGE;
    if (length > tx->staged.length)
        memset(tx->staged.bytes + tx->staged.length, 0, length - tx->staged.length);
    else
        memset(tx->staged.bytes + length, 0, tx->staged.length - length);
    tx->staged.length = length;
    return RELAY_OK;
}
static inline enum relay_rc relay_remove(struct relay_tx *tx)
{
    if (!tx || !tx->active) return RELAY_STATE;
    if (!tx->staged.present) return RELAY_ABSENT;
    memset(&tx->staged, 0, sizeof(tx->staged));
    return RELAY_OK;
}
static inline enum relay_rc relay_commit(struct relay_tx *tx)
{
    if (!tx || !tx->active || !tx->owner) return RELAY_STATE;
    struct relay_store *s = tx->owner;
    if (s->generation != tx->generation || s->generation == UINT64_MAX) {
        relay_abort(tx);
        return RELAY_CONFLICT;
    }
    s->slots[tx->slot] = tx->staged;
    ++s->generation;
    relay_abort(tx);
    return RELAY_OK;
}
static inline enum relay_rc relay_read(const struct relay_store *s, unsigned slot, size_t offset, void *out, size_t length)
{
    if (!s || slot >= RELAY_FIXTURE_SLOTS || (!out && length)) return RELAY_INVALID;
    const struct relay_object *o = &s->slots[slot];
    if (!o->present) return RELAY_ABSENT;
    if (offset > o->length || length > o->length - offset) return RELAY_RANGE;
    if (length) memmove(out, o->bytes + offset, length);
    return RELAY_OK;
}
#endif

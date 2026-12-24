/* SPDX-License-Identifier: GPL-2.0-only */
#include "storage-relay-fixture.h"
#include <assert.h>

int main(void)
{
    struct relay_store store = {0};
    struct relay_tx a = {0}, b = {0};
    uint8_t out[8] = {0};
    const uint8_t sample[] = {7, 8, 9};
    assert(relay_read(&store, 0, 0, out, 1) == RELAY_ABSENT);
    assert(relay_begin(&store, &a, RELAY_FIXTURE_SLOTS) == RELAY_INVALID);
    assert(relay_commit(&a) == RELAY_STATE);
    assert(relay_begin(&store, &a, 0) == RELAY_OK);
    assert(relay_begin(&store, &a, 1) == RELAY_STATE);
    assert(relay_write(&a, SIZE_MAX, sample, 1) == RELAY_RANGE);
    assert(relay_write(&a, 1, sample, SIZE_MAX) == RELAY_RANGE);
    assert(relay_write(&a, 0, NULL, 1) == RELAY_INVALID);
    assert(relay_write(&a, 2, sample, sizeof(sample)) == RELAY_OK);
    assert(relay_read(&store, 0, 0, out, 1) == RELAY_ABSENT);
    assert(relay_begin(&store, &b, 0) == RELAY_OK);
    assert(relay_write(&b, 0, sample, 1) == RELAY_OK);
    assert(relay_commit(&a) == RELAY_OK);
    assert(relay_commit(&b) == RELAY_CONFLICT && !b.active);
    assert(relay_read(&store, 0, 0, out, 5) == RELAY_OK);
    assert(out[0] == 0 && out[1] == 0 && memcmp(out + 2, sample, 3) == 0);
    assert(relay_read(&store, 0, SIZE_MAX, out, 1) == RELAY_RANGE);
    assert(relay_begin(&store, &a, 0) == RELAY_OK);
    assert(relay_truncate(&a, 2) == RELAY_OK);
    assert(relay_truncate(&a, 5) == RELAY_OK);
    relay_abort(&a);
    assert(relay_read(&store, 0, 2, out, 3) == RELAY_OK && memcmp(out, sample, 3) == 0);
    assert(relay_begin(&store, &a, 0) == RELAY_OK);
    assert(relay_truncate(&a, 2) == RELAY_OK);
    assert(relay_truncate(&a, 5) == RELAY_OK);
    assert(relay_commit(&a) == RELAY_OK);
    assert(relay_read(&store, 0, 2, out, 3) == RELAY_OK);
    assert(out[0] == 0 && out[1] == 0 && out[2] == 0);
    assert(relay_begin(&store, &a, 0) == RELAY_OK);
    assert(relay_remove(&a) == RELAY_OK);
    relay_abort(&a);
    assert(relay_read(&store, 0, 0, out, 1) == RELAY_OK);
    assert(relay_begin(&store, &a, 0) == RELAY_OK);
    assert(relay_remove(&a) == RELAY_OK);
    assert(relay_commit(&a) == RELAY_OK);
    assert(relay_read(&store, 0, 0, out, 1) == RELAY_ABSENT);
    store.generation = UINT64_MAX;
    assert(relay_begin(&store, &a, 0) == RELAY_OK);
    assert(relay_write(&a, 0, sample, 1) == RELAY_OK);
    assert(relay_commit(&a) == RELAY_CONFLICT);
    assert(relay_read(&store, 0, 0, out, 1) == RELAY_ABSENT);
    return 0;
}

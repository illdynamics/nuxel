/* SPDX-License-Identifier: GPL-2.0-only
 * Calls the actual client implementation only on paths that must reject
 * before dereferencing a handle or opening a device. No valid TA request.
 */
#include "teegris-client.h"
#include <assert.h>
int main(void)
{
    int sentinel = 0;
    tg_context ctx = { .imp = &sentinel };
    tg_session sess = { .imp = &sentinel };
    tg_uuid uuid = {0};
    tg_operation op = {0};
    uint32_t origin = 0;
    assert(tg_open_session(&ctx, &sess, &uuid, TG_LOGIN_PUBLIC, NULL, &op, &origin) == TG_ERROR_NOT_SUPPORTED);
    assert(origin == TG_ORIGIN_API);
    assert(tg_open_session_image(&ctx, &sess, &uuid, NULL, 1, TG_LOGIN_PUBLIC, NULL, NULL, &origin) == TG_ERROR_BAD_PARAMETERS);
    assert(tg_open_session_image(&ctx, &sess, &uuid, &sentinel, 0, TG_LOGIN_PUBLIC, NULL, NULL, &origin) == TG_ERROR_BAD_PARAMETERS);
    /* Raw temp memrefs (unregistered buffer ptr+size) are not serializable at
     * this layer; they must use a registered parent (tg_regmemref). */
    op.param_types = TG_PARAM_TYPES(TG_MEMREF_TEMP_INPUT, 0, 0, 0);
    assert(tg_invoke_command(&sess, 0, &op, &origin) == TG_ERROR_NOT_SUPPORTED);
    op.param_types = TG_PARAM_TYPES(TG_MEMREF_TEMP_OUTPUT, 0, 0, 0);
    assert(tg_invoke_command(&sess, 0, &op, &origin) == TG_ERROR_NOT_SUPPORTED);
    /* A PARTIAL reference with no registered parent is malformed input, not an
     * unsupported operation. */
    op.param_types = TG_PARAM_TYPES(0, 0, 0, TG_MEMREF_PARTIAL_OUTPUT);
    assert(tg_invoke_command(&sess, 0, &op, &origin) == TG_ERROR_BAD_PARAMETERS);
    op.param_types = TG_PARAM_TYPES(TG_MEMREF_PARTIAL_INOUT, 0, 0, 0);
    assert(tg_invoke_command(&sess, 0, &op, &origin) == TG_ERROR_BAD_PARAMETERS);
    /* PARTIAL_* normalize to the corresponding TEMP type on the wire. */
    assert(tg_memref_normalize(TG_MEMREF_PARTIAL_INPUT) == TG_MEMREF_TEMP_INPUT);
    assert(tg_memref_normalize(TG_MEMREF_PARTIAL_OUTPUT) == TG_MEMREF_TEMP_OUTPUT);
    assert(tg_memref_normalize(TG_MEMREF_PARTIAL_INOUT) == TG_MEMREF_TEMP_INOUT);
    assert(tg_memref_normalize(TG_MEMREF_TEMP_INPUT) == TG_MEMREF_TEMP_INPUT);
    op.param_types = 0x10000u;
    assert(tg_invoke_command(&sess, 0, &op, &origin) == TG_ERROR_BAD_PARAMETERS);
    assert(sess.imp == &sentinel);

    /* Double (re)registration of an already-imp'd shared-memory region must
     * reject with BAD_STATE before opening /dev/tzdev or touching the region. */
    {
        /* imp is only read for non-NULL-ness before the device open; never
         * dereferenced on this rejection path. */
        tg_shmem sh = { .buffer = &sentinel, .size = 1, .imp = &sentinel };
        assert(tg_register_shared_memory(&ctx, &sh) == TG_ERROR_BAD_STATE);
        assert(sh.imp == &sentinel); /* unchanged */
    }
    /* Size-before-page-rounding overflow must reject with BAD_PARAMETERS,
     * not wrap into a smaller registration. */
    {
        tg_shmem sh = { .buffer = &sentinel, .size = SIZE_MAX, .imp = NULL };
        assert(tg_register_shared_memory(&ctx, &sh) == TG_ERROR_BAD_PARAMETERS);
        assert(sh.imp == NULL);
    }
    return 0;
}

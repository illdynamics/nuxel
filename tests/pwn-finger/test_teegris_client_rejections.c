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
    op.param_types = TG_PARAM_TYPES(TG_MEMREF_TEMP_INPUT, 0, 0, 0);
    assert(tg_invoke_command(&sess, 0, &op, &origin) == TG_ERROR_NOT_SUPPORTED);
    op.param_types = TG_PARAM_TYPES(0, 0, 0, TG_MEMREF_PARTIAL_OUTPUT);
    assert(tg_invoke_command(&sess, 0, &op, &origin) == TG_ERROR_NOT_SUPPORTED);
    op.param_types = 0x10000u;
    assert(tg_invoke_command(&sess, 0, &op, &origin) == TG_ERROR_BAD_PARAMETERS);
    assert(sess.imp == &sentinel);
    return 0;
}

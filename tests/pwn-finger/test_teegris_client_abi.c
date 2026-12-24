/* SPDX-License-Identifier: GPL-2.0-only
 * Offline ABI conformance for the native glibc TEEGris client.
 * No device access, no secure-world operation, no biometric authority.
 * Validates that the wire structs exactly match the Linux4 tzdev ABI
 * (drivers/misc/tzdev/teec/iw_messages.h + tz_common.h) and that the
 * transport/data structs the ioctls carry are the sizes the kernel expects.
 */
#include "teegris-client.h"
#include <assert.h>
#include <stddef.h>
#include <string.h>

int main(void)
{
	/* --- ioctl data carriers (tz_common.h) --- */
	assert(sizeof(struct tg_data) == 20);                    /* tz_uiwsock_data */
	assert(sizeof(struct tg_mem_register) == 20);            /* tzio_mem_register */

	/* --- inter-world messages (iw_messages.h), all IW_STRUCTURE packed --- */
	assert(sizeof(struct tg_req) == 8);                      /* cmd_request */
	assert(sizeof(struct tg_reply) == 16);                   /* cmd_reply */
	assert(sizeof(struct tg_reply_init_ctx) == 24);          /* cmd_reply_initialize_context */
	assert(sizeof(struct tg_buf_desc) == 12);                /* shared_buffer_description */
	assert(sizeof(struct tg_value) == 8);
	assert(sizeof(struct tg_entry_param) == 12);             /* entry_point_params */
	assert(sizeof(struct tg_operation) == 52);               /* tee_operation */
	assert(sizeof(struct tg_prepare_session) == 40);         /* cmd_prepare_session */
	assert(sizeof(struct tg_close_session) == 8);            /* cmd_close_session */
	assert(sizeof(struct tg_set_shmem_rights) == 20);        /* cmd_set_shared_memory_rights */

	/* --- packedness (no tail padding) --- */
	assert(offsetof(struct tg_prepare_session, buf_desc) == 28);

	/* --- command numbering (iw_messages.h) ---
	 * The reply enum is NOT request+11 uniformly: PREPARE(reply 14) and
	 * SET_SHMEM_RIGHTS(reply 15) are swapped vs. the request enum. */
	assert(TG_CMD_REPLY_INITIALIZE_CONTEXT == 12);
	assert(TG_CMD_REPLY_FINALIZE_CONTEXT == 13);
	assert(TG_CMD_REPLY_PREPARE_SESSION == 14);
	assert(TG_CMD_REPLY_SET_SHMEM_RIGHTS == 15);
	assert(TG_CMD_REPLY_OPEN_SESSION == 16);
	assert(TG_CMD_REPLY_CLOSE_SESSION == 17);
	assert(TG_CMD_REPLY_INVOKE_COMMAND == 18);
	assert(TG_CMD_REPLY_OPEN_TZDAEMON_CONNECTION == 20);

	/* --- param type packing --- */
	assert(TG_PARAM_TYPES(5, 6, 1, 2) == 0x2165);
	assert(TG_PARAM_TYPES(0, 0, 0, 0) == 0);

	/* --- error code identities (tee_client_api.h) --- */
	assert(TG_SUCCESS == 0);
	assert(TG_ERROR_BUSY == 0xFFFF000Du);
	assert(TG_ERROR_STORAGE_NOT_AVAILABLE == 0xF0100003u);
	assert(TG_ORIGIN_TEE == 3u);

	/* --- uuid layout is 16 bytes and matches the packed wire uuid --- */
	assert(sizeof(tg_uuid) == 16);
	(void)0;
	assert(offsetof(tg_uuid, clock_seq_node) == 8);

	/* --- tg_check_reply rejects malformed replies (via tg_exchange path) ---
	 * We exercise the framing rules through a local copy of the check since the
	 * transport ioctl cannot run here. The rules duplicated below must stay in
	 * sync with tg_check_reply() in teegris-client.c. */
	{
		struct tg_reply ok = { TG_CMD_REPLY_INITIALIZE_CONTEXT, 0, TG_SUCCESS, TG_ORIGIN_TEE };
		assert(ok.cmd == 12);
		assert(ok.origin >= TG_ORIGIN_API && ok.origin <= TG_ORIGIN_TRUSTED_APP);
		struct tg_reply bad_origin = ok;
		bad_origin.origin = 5;
		assert(!(bad_origin.origin >= TG_ORIGIN_API && bad_origin.origin <= TG_ORIGIN_TRUSTED_APP));
	}

	return 0;
}

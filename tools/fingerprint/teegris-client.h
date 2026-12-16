/* SPDX-License-Identifier: GPL-2.0-only
 * Native glibc GP TEE Client + Samsung TEECS client for TEEGris on Exynos9820.
 *
 * This header consolidates the userspace-facing wire ABI from the GPL-2.0
 * Samsung Linux4 kernel (drivers/misc/tzdev) so the client can be built
 * against glibc with no kernel or Bionic headers:
 *   - drivers/misc/tzdev/teec/iw_messages.h  (inter-world message structs)
 *   - drivers/misc/tzdev/tz_common.h         (ioctl numbers + data structs)
 *   - drivers/misc/tzdev/include/tzdev/tee_client_api.h (GP client API)
 * ABI provenance: Linux4/android_kernel_samsung_exynos9820 commit
 * f7194c1d15eded1c2a1a4dc63825b26103435cc0.
 *
 * Diagnostic/client-only. No storage/TA command/enrollment/authentication is
 * enabled by this header alone; callers remain responsible for policy and for
 * never forging or relaxing authorization.
 */
#ifndef NUXEL_TEEGRIS_CLIENT_H
#define NUXEL_TEEGRIS_CLIENT_H

#include <stddef.h>
#include <stdint.h>


/* ------------------------------------------------------------------ ioctl */
#define TZ_IOC_MAGIC 'c'

/* tz_uiwsock_data (buffer/size/flags), packed 20 bytes. */
struct tg_data {
	uint64_t buffer;
	uint64_t size;
	uint32_t flags;
} __attribute__((packed));
_Static_assert(sizeof(struct tg_data) == 20, "tg_data ABI");

/* tzio_mem_register for shared memory registration. */
struct tg_mem_register {
	uint64_t ptr;
	uint64_t size;
	uint32_t write;
} __attribute__((packed));
_Static_assert(sizeof(struct tg_mem_register) == 20, "tg_mem_register ABI");

#define TG_IOC_CONNECT   _IOW(TZ_IOC_MAGIC, 130, int)
#define TG_IOC_SEND      _IOW(TZ_IOC_MAGIC, 132, int)
#define TG_IOC_RECV      _IOWR(TZ_IOC_MAGIC, 133, int)
#define TG_IOC_MEM_REGISTER   _IOW(TZ_IOC_MAGIC, 120, struct tg_mem_register)
#define TG_IOC_MEM_RELEASE    _IOW(TZ_IOC_MAGIC, 121, int)
#define TG_IOC_CRYPTO_CLOCK   _IOW(TZ_IOC_MAGIC, 123, int)
#define TG_IOC_GET_SYSCONF    _IOW(TZ_IOC_MAGIC, 124, int)
#define TG_IOC_BOOST_CONTROL  _IOW(TZ_IOC_MAGIC, 125, int)

#define TG_UIWSOCK_MAX_NAME 256
#define TG_CRYPTO_CLOCK_ON 1
#define TG_CRYPTO_CLOCK_OFF 0

/* --------------------------------------------------------- wire messages */
enum tg_cmd {
	TG_CMD_INITIALIZE_CONTEXT = 1,
	TG_CMD_FINALIZE_CONTEXT = 2,
	TG_CMD_SET_SHMEM_RIGHTS = 3,
	TG_CMD_PREPARE_SESSION = 4,
	TG_CMD_OPEN_SESSION = 5,
	TG_CMD_CLOSE_SESSION = 6,
	TG_CMD_INVOKE_COMMAND = 7,
	TG_CMD_SET_CLUSTER = 8,
	TG_CMD_CANCELLATION = 9,
	TG_CMD_OPEN_TZDAEMON_CONNECTION = 10,

	/* Reply command ids. NOTE: the kernel reply enum is NOT a uniform
	 * request+11 mapping: PREPARE(reply 14) and SET_SHMEM_RIGHTS(reply 15)
	 * are swapped relative to the request enum. Use these explicit ids. */
	TG_CMD_REPLY = 11,
	TG_CMD_REPLY_INITIALIZE_CONTEXT = 12,
	TG_CMD_REPLY_FINALIZE_CONTEXT = 13,
	TG_CMD_REPLY_PREPARE_SESSION = 14,
	TG_CMD_REPLY_SET_SHMEM_RIGHTS = 15,
	TG_CMD_REPLY_OPEN_SESSION = 16,
	TG_CMD_REPLY_CLOSE_SESSION = 17,
	TG_CMD_REPLY_INVOKE_COMMAND = 18,
	TG_CMD_REPLY_SET_CLUSTER = 19,
	TG_CMD_REPLY_OPEN_TZDAEMON_CONNECTION = 20,
};

struct tg_req { uint32_t cmd, serial; } __attribute__((packed));
_Static_assert(sizeof(struct tg_req) == 8, "tg_req ABI");

struct tg_reply { uint32_t cmd, serial, result, origin; } __attribute__((packed));
_Static_assert(sizeof(struct tg_reply) == 16, "tg_reply ABI");

struct tg_reply_init_ctx { struct tg_reply base; uint32_t ctx_id, group_id; }
	__attribute__((packed));
_Static_assert(sizeof(struct tg_reply_init_ctx) == 24, "tg_reply_init_ctx ABI");

struct tg_buf_desc { uint32_t offset, size, id; } __attribute__((packed));
_Static_assert(sizeof(struct tg_buf_desc) == 12, "tg_buf_desc ABI");

struct tg_value { uint32_t a, b; } __attribute__((packed));

struct tg_entry_param {
	union { struct tg_buf_desc buf; struct tg_value val; };
} __attribute__((packed));
_Static_assert(sizeof(struct tg_entry_param) == 12, "tg_entry_param ABI");

typedef struct { uint32_t time_low; uint16_t time_mid; uint16_t time_hi_ver;
	uint8_t clock_seq_node[8]; } tg_uuid;

typedef struct { void *imp; } tg_context;
typedef struct { void *imp; } tg_session;
typedef struct tg_shmem { void *buffer; size_t size; uint32_t flags; void *imp; } tg_shmem;
typedef struct { void *buffer; size_t size; } tg_tmpref;
typedef struct { uint32_t a, b; } tg_value;
typedef struct {
	struct tg_shmem *parent;   /* already registered via tg_register_shared_memory */
	uint32_t offset;           /* byte offset within parent->buffer */
	uint32_t size;             /* length of this reference */
} tg_regmemref;
struct tg_operation {
	uint32_t param_types;
	struct tg_entry_param params[4];
} __attribute__((packed));
_Static_assert(sizeof(struct tg_operation) == 52, "tg_operation ABI");

typedef union {
	tg_tmpref tmpref;
	tg_value value;
	void *memref;              /* legacy whole-memref: tg_shmem* */
	tg_regmemref regmemref;    /* partial/whole registered reference */
} tg_param;

#define TG_LOGIN_PUBLIC 0u
#define TG_LOGIN_USER 1u
#define TG_LOGIN_GROUP 2u
#define TG_LOGIN_APPLICATION 4u
#define TG_LOGIN_USER_APPLICATION 5u
#define TG_LOGIN_GROUP_APPLICATION 6u

#define TG_NONE 0u
#define TG_VALUE_INPUT 1u
#define TG_VALUE_OUTPUT 2u
#define TG_VALUE_INOUT 3u
#define TG_MEMREF_TEMP_INPUT 5u
#define TG_MEMREF_TEMP_OUTPUT 6u
#define TG_MEMREF_TEMP_INOUT 7u
#define TG_MEMREF_PARTIAL_INPUT 0xDu
#define TG_MEMREF_PARTIAL_OUTPUT 0xEu
#define TG_MEMREF_PARTIAL_INOUT 0xFu


/* Re-encode a PARTIAL type into the equivalent TEMP type (as the kernel does
 * in tzdev_teec_operation_init when serializing a parent memref). */
static inline uint32_t tg_memref_normalize(uint32_t t)
{
	switch (t) {
	case TG_MEMREF_PARTIAL_INPUT:  return TG_MEMREF_TEMP_INPUT;
	case TG_MEMREF_PARTIAL_OUTPUT: return TG_MEMREF_TEMP_OUTPUT;
	case TG_MEMREF_PARTIAL_INOUT:  return TG_MEMREF_TEMP_INOUT;
	default: return t;
	}
}



typedef struct tg_op {
	uint32_t started;
	uint32_t param_types;
	tg_param params[4];
	void *imp;
} tg_operation;

struct tg_prepare_session {
	struct tg_req base;
	uint8_t uuid[16];
	uint32_t ctx_id;
	struct tg_buf_desc buf_desc;   /* optional TA image (offset/size/id) */
} __attribute__((packed));
_Static_assert(sizeof(struct tg_prepare_session) == 40, "tg_prepare_session ABI");

struct tg_open_session {
	struct tg_req base;
	uint32_t conn_meth;
	char conn_data[17];            /* PROFILE_STR_LEN (16 + NUL) */
	uint32_t fips_enabled;
	struct tg_operation op;
	uint64_t cancel_time;
} __attribute__((packed));

struct tg_reply_open_session {
	struct tg_reply base;
	uint8_t session_id[16];
	struct tg_operation op;
} __attribute__((packed));

struct tg_invoke_command {
	struct tg_req base;
	uint32_t tee_cmd_id;
	struct tg_operation op;
	uint64_t cancel_time;
} __attribute__((packed));

struct tg_reply_invoke_command {
	struct tg_reply base;
	struct tg_operation op;
} __attribute__((packed));

struct tg_close_session { struct tg_req base; } __attribute__((packed));

struct tg_set_shmem_rights {
	struct tg_req base;
	struct tg_buf_desc buf_desc;
} __attribute__((packed));

/* ------------------------------------------------- GP client error codes */
typedef uint32_t tg_result;
#define TG_SUCCESS               0x00000000u
#define TG_ERROR_GENERIC         0xFFFF0000u
#define TG_ERROR_ACCESS_DENIED   0xFFFF0001u
#define TG_ERROR_ACCESS_CONFLICT 0xFFFF0003u
#define TG_ERROR_BAD_FORMAT      0xFFFF0005u
#define TG_ERROR_BAD_PARAMETERS  0xFFFF0006u
#define TG_ERROR_BAD_STATE       0xFFFF0007u
#define TG_ERROR_ITEM_NOT_FOUND  0xFFFF0008u
#define TG_ERROR_NOT_SUPPORTED   0xFFFF000Au
#define TG_ERROR_OUT_OF_MEMORY   0xFFFF000Cu
#define TG_ERROR_BUSY            0xFFFF000Du
#define TG_ERROR_COMMUNICATION   0xFFFF000Eu
#define TG_ERROR_SECURITY        0xFFFF000Fu
#define TG_ERROR_SHORT_BUFFER    0xFFFF0010u
#define TG_ERROR_TARGET_DEAD     0xFFFF3024u
#define TG_ERROR_SIGNATURE_INVALID 0xFFFF3072u
#define TG_ERROR_BAD_FIPS_MODE   0x80000004u
#define TG_ERROR_TA_AUTHORITY_UNKNOWN 0x80000005u
#define TG_ERROR_DEVICE_ACCESS_DENIED 0x80000007u
#define TG_ERROR_CORRUPT_OBJECT  0xF0100001u
#define TG_ERROR_STORAGE_NOT_AVAILABLE 0xF0100003u

#define TG_ORIGIN_API 1u
#define TG_ORIGIN_COMMS 2u
#define TG_ORIGIN_TEE 3u
#define TG_ORIGIN_TRUSTED_APP 4u

/* login methods + param types (GP TEE Client spec) */
#define TG_PARAM_TYPES(a,b,c,d) (((a)&0xF)|(((b)&0xF)<<4)|(((c)&0xF)<<8)|(((d)&0xF)<<12))


/* ------------------------------------------------- listed client entrypoints */
tg_result tg_initialize_context(const char *name, tg_context *ctx);
void tg_finalize_context(tg_context *ctx);
tg_result tg_register_shared_memory(tg_context *ctx, tg_shmem *shmem);
tg_result tg_allocate_shared_memory(tg_context *ctx, tg_shmem *shmem);
void tg_release_shared_memory(tg_shmem *shmem);
/* Grant the Secure World access to an already-registered region by sending
 * CMD_SET_SHMEM_RIGHTS over the context socket (mirrors the kernel's
 * TEEC_RegisterSharedMemory). Required before a registered region is used as
 * a memory reference in an invoke/open. */
tg_result tg_grant_shared_memory_rights(tg_context *ctx, tg_shmem *shmem);
tg_result tg_open_session(tg_context *ctx, tg_session *sess, const tg_uuid *dst,
	uint32_t method, void *conn_data, tg_operation *op, uint32_t *origin);
tg_result tg_open_session_image(tg_context *ctx, tg_session *sess,
	const tg_uuid *dst, const void *image, size_t image_size,
	uint32_t method, void *conn_data, tg_operation *op, uint32_t *origin);
void tg_close_session(tg_session *sess);
tg_result tg_invoke_command(tg_session *sess, uint32_t cmd_id, tg_operation *op,
	uint32_t *origin);
void tg_request_cancellation(tg_operation *op);

/* Internal marshalling helper (exposed for offline regression testing only):
 * serialize one operation parameter into the wire entry_point_params and
 * accumulate the normalized wire param_types. Not part of the GP client API
 * contract; no TEE I/O is performed. */
tg_result tg_marshal_param(uint32_t *wire_types, struct tg_entry_param *dst,
	uint32_t type, const tg_param *src, uint32_t slot);


#endif /* NUXEL_TEEGRIS_CLIENT_H */

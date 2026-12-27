/* SPDX-License-Identifier: GPL-2.0-only
 * Native glibc GP TEE Client + Samsung TEECS client for TEEGris.
 *
 * Transport: /dev/tziwsock (TZIO_UIWSOCK_*) connected to socket://root_task_iwd_sock,
 * which is the same path the native context probe already validated on the
 * target device (root-only, direct transport, no tzdaemon fd relay required).
 * Wire ABI: drivers/misc/tzdev (GPL-2.0), consolidated in teegris-client.h.
 *
 * This is a client library: it carries a caller's operations over the wire.
 * It does not authenticate, enroll, or authorize anything by itself. Callers
 * remain responsible for policy and for never forging results or relaxing
 * authorization. Diagnostic/experimental only.
 */
#define _GNU_SOURCE
#include "teegris-client.h"

#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>

#define ROOT_TASK_SOCK "socket://root_task_iwd_sock"

/* Internal handles (opaque via .imp pointers). */
struct tg_ctx_imp {
	int fd;              /* /dev/tziwsock socket */
	uint32_t serial;     /* next request serial */
	uint32_t id;         /* context id from Secure World */
};
struct tg_sess_imp {
	int fd;              /* per-session /dev/tziwsock socket */
	uint32_t serial;
	uint32_t ctx_id;     /* owning context id */
};
struct tg_shmem_imp {
	int fd;              /* /dev/tzdev for TZIO_MEM_REGISTER */
	uint32_t id;         /* shared memory region id */
	uint32_t offset;
	size_t size;
	void *owned_mapping; /* NULL for caller-owned registered buffers */
};

static int tg_open_iwsock(void)
{
	int fd = open("/dev/tziwsock", O_RDWR | O_CLOEXEC | O_NOFOLLOW);
	if (fd < 0)
		return -1;
	char name[TG_UIWSOCK_MAX_NAME] = ROOT_TASK_SOCK;
	if (ioctl(fd, TG_IOC_CONNECT, name) < 0) {
		close(fd);
		return -1;
	}
	return fd;
}

/* Send request of `req_size`, receive reply of `rep_size`. Returns reply bytes
 * or negative errno. */
static ssize_t tg_exchange(int fd, const struct tg_req *req, size_t req_size,
	void *rep, size_t rep_size)
{
	struct tg_data tx = { (uintptr_t)req, req_size, 0 };
	if (ioctl(fd, TG_IOC_SEND, &tx) != (int)req_size)
		return -EIO;
	struct tg_data rx = { (uintptr_t)rep, rep_size, 0 };
	return ioctl(fd, TG_IOC_RECV, &rx); /* actual reply length or -1 */
}

/* Validate a reply's framing; returns 0 on success, -1 otherwise. */
static int tg_check_reply(const struct tg_reply *rep, ssize_t n,
	size_t expected_size, uint32_t expected_cmd, uint32_t serial)
{
	if (n != (ssize_t)expected_size)
		return -1;
	if (rep->cmd != expected_cmd || rep->serial != serial)
		return -1;
	/* origin is a valid API/Comms/TEE/TA value; anything else is malformed. */
	if (rep->origin < TG_ORIGIN_API || rep->origin > TG_ORIGIN_TRUSTED_APP)
		return -1;
	return 0;
}

/* ----------------------------------------------------------- context */
tg_result tg_initialize_context(const char *name, tg_context *ctx)
{
	if (!ctx || (name && strcmp(name, "TEE Samsung") != 0))
		return TG_ERROR_BAD_PARAMETERS;

	int fd = tg_open_iwsock();
	if (fd < 0)
		return TG_ERROR_COMMUNICATION;

	struct tg_ctx_imp *imp = calloc(1, sizeof(*imp));
	if (!imp) { close(fd); return TG_ERROR_OUT_OF_MEMORY; }
	imp->fd = fd;

	struct tg_req req = { TG_CMD_INITIALIZE_CONTEXT, imp->serial };
	struct tg_reply_init_ctx rep;
	memset(&rep, 0, sizeof(rep));
	ssize_t n = tg_exchange(fd, &req, sizeof(req), &rep, sizeof(rep));

	if (tg_check_reply((struct tg_reply *)&rep, n, sizeof(rep),
			TG_CMD_REPLY_INITIALIZE_CONTEXT, imp->serial) != 0) {
		free(imp); close(fd);
		return TG_ERROR_COMMUNICATION;
	}
	imp->serial++;
	if (rep.base.result != TG_SUCCESS) {
		free(imp); close(fd);
		return rep.base.result;
	}
	imp->id = rep.ctx_id;
	ctx->imp = imp;
	return TG_SUCCESS;
}

void tg_finalize_context(tg_context *ctx)
{
	if (!ctx || !ctx->imp)
		return;
	struct tg_ctx_imp *imp = ctx->imp;
	struct tg_req req = { TG_CMD_FINALIZE_CONTEXT, imp->serial };
	struct tg_reply rep;
	memset(&rep, 0, sizeof(rep));
	(void)tg_exchange(imp->fd, &req, sizeof(req), &rep, sizeof(rep));
	ctx->imp = NULL;
	close(imp->fd);
	free(imp);
}

/* ------------------------------------------------------- shared memory */
tg_result tg_register_shared_memory(tg_context *ctx, tg_shmem *shmem)
{
	(void)ctx;
	if (!shmem || !shmem->buffer || !shmem->size)
		return TG_ERROR_BAD_PARAMETERS;
	/* Reject double registration: the caller owns exactly one region handle. */
	if (shmem->imp)
		return TG_ERROR_BAD_STATE;

	/* Compute PAGE_ALIGN(size + offset) without overflow before opening a device.
	 * Reject invalid page sizes rather than guessing the system page size. */
	long page = sysconf(_SC_PAGESIZE);
	if (page <= 0 || (uint64_t)page > UINT32_MAX || (page & (page - 1)))
		return TG_ERROR_BAD_PARAMETERS;
	uintptr_t u = (uintptr_t)shmem->buffer;
	uint32_t offset = (uint32_t)(u & (page - 1));
	uintptr_t base = u & ~(uintptr_t)(page - 1);
	if (shmem->size > UINTPTR_MAX - u ||
	    (uint64_t)shmem->size > UINT64_MAX - offset)
		return TG_ERROR_BAD_PARAMETERS;
	uint64_t size = (uint64_t)shmem->size + offset;
	if (size > UINT64_MAX - (uint64_t)(page - 1))
		return TG_ERROR_BAD_PARAMETERS;
	size = (size + (uint64_t)(page - 1)) & ~(uint64_t)(page - 1);
	if (size > UINTPTR_MAX - base)
		return TG_ERROR_BAD_PARAMETERS;

	int fd = open("/dev/tzdev", O_RDWR | O_CLOEXEC | O_NOFOLLOW);
	if (fd < 0)
		return TG_ERROR_COMMUNICATION;

	struct tg_mem_register reg = {
		.ptr = base,
		.size = size,
		.write = (shmem->flags & 0x2) ? 1 : 0,  /* TEEC_MEM_OUTPUT -> write */
	};
	int id = ioctl(fd, TG_IOC_MEM_REGISTER, &reg);
	if (id < 0) {
		close(fd);
		return TG_ERROR_COMMUNICATION;
	}

	struct tg_shmem_imp *imp = calloc(1, sizeof(*imp));
	if (!imp) { ioctl(fd, TG_IOC_MEM_RELEASE, id); close(fd); return TG_ERROR_OUT_OF_MEMORY; }
	imp->fd = fd;
	imp->id = (uint32_t)id;
	imp->offset = offset;
	imp->size = shmem->size;
	shmem->imp = imp;
	return TG_SUCCESS;
}

tg_result tg_allocate_shared_memory(tg_context *ctx, tg_shmem *shmem)
{
	/* A fresh page-aligned anonymous mapping; sizes are small for parameters. */
	if (!shmem || !shmem->size)
		return TG_ERROR_BAD_PARAMETERS;
	if (shmem->imp)
		return TG_ERROR_BAD_STATE;
	if (shmem->buffer || shmem->size >= SIZE_MAX / 2)
		return TG_ERROR_BAD_PARAMETERS;
	void *p = mmap(NULL, shmem->size, PROT_READ | PROT_WRITE,
			MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
	if (p == MAP_FAILED)
		return TG_ERROR_OUT_OF_MEMORY;
	shmem->buffer = p;
	tg_result r = tg_register_shared_memory(ctx, shmem);
	if (r != TG_SUCCESS) {
		munmap(p, shmem->size);
		shmem->buffer = NULL;
	} else {
		((struct tg_shmem_imp *)shmem->imp)->owned_mapping = p;
	}
	return r;
}

void tg_release_shared_memory(tg_shmem *shmem)
{
	if (!shmem || !shmem->imp)
		return;
	struct tg_shmem_imp *imp = shmem->imp;
	(void)ioctl(imp->fd, TG_IOC_MEM_RELEASE, (int)imp->id);
	close(imp->fd);
	shmem->imp = NULL;
	if (imp->owned_mapping) {
		(void)munmap(imp->owned_mapping, imp->size);
		shmem->buffer = NULL;
	}
	free(imp);
}

tg_result tg_grant_shared_memory_rights(tg_context *ctx, tg_shmem *shmem)
{
	if (!ctx || !ctx->imp || !shmem || !shmem->imp)
		return TG_ERROR_BAD_PARAMETERS;
	struct tg_shmem_imp *imp = shmem->imp;
	struct tg_ctx_imp *cim = ctx->imp;

	struct tg_set_shmem_rights req;
	memset(&req, 0, sizeof(req));
	req.base.cmd = TG_CMD_SET_SHMEM_RIGHTS;
	req.base.serial = cim->serial;
	req.buf_desc.offset = imp->offset;
	req.buf_desc.size = (uint32_t)shmem->size;
	req.buf_desc.id = imp->id;

	struct tg_reply rep;
	memset(&rep, 0, sizeof(rep));
	ssize_t n = tg_exchange(cim->fd, &req.base, sizeof(req), &rep, sizeof(rep));
	if (tg_check_reply(&rep, n, sizeof(rep),
			TG_CMD_REPLY_SET_SHMEM_RIGHTS, cim->serial) != 0)
		return TG_ERROR_COMMUNICATION;
	cim->serial++;
	if (rep.result != TG_SUCCESS)
		return rep.result;
	return TG_SUCCESS;
}

/* ------------------------------------------------- session (open/invoke) */
tg_result tg_open_session_img(tg_context *ctx, tg_session *sess,
	const tg_uuid *dst, const void *image, size_t image_size,
	uint32_t method, void *conn_data, tg_operation *op, uint32_t *origin)
{
	if (origin) *origin = TG_ORIGIN_API;
	if (!ctx || !ctx->imp || !sess || !dst || (!!image != !!image_size)
		|| image_size > UINT32_MAX)
		return TG_ERROR_BAD_PARAMETERS;
	/* Session-open operation marshalling is not implemented. Reject rather
	 * than silently dropping the caller's parameters. */
	if (op)
		return TG_ERROR_NOT_SUPPORTED;

	int fd = tg_open_iwsock();
	if (fd < 0)
		return TG_ERROR_COMMUNICATION;

	struct tg_sess_imp *imp = calloc(1, sizeof(*imp));
	if (!imp) { close(fd); return TG_ERROR_OUT_OF_MEMORY; }
	imp->fd = fd;
	imp->ctx_id = ((struct tg_ctx_imp *)ctx->imp)->id;

	/* 1) optional TA image shared memory registration */
	tg_shmem imem = {0};
	tg_shmem *im = NULL;
	if (image && image_size) {
		imem.buffer = (void *)image;
		imem.size = image_size;
		imem.flags = 0x1; /* TEEC_MEM_INPUT */
		if (tg_register_shared_memory(ctx, &imem) != TG_SUCCESS) {
			free(imp); close(fd);
			return TG_ERROR_COMMUNICATION;
		}
		im = &imem;
	}

	/* 2) PREPARE_SESSION */
	struct tg_prepare_session prep;
	memset(&prep, 0, sizeof(prep));
	prep.base.cmd = TG_CMD_PREPARE_SESSION;
	prep.base.serial = imp->serial;
	prep.ctx_id = imp->ctx_id;
	memcpy(prep.uuid, &dst->time_low, 16);
	if (im) {
		prep.buf_desc.id = ((struct tg_shmem_imp *)im->imp)->id;
		prep.buf_desc.offset = 0;
		prep.buf_desc.size = (uint32_t)image_size;
	}

	struct tg_reply prep_rep;
	memset(&prep_rep, 0, sizeof(prep_rep));
	ssize_t n = tg_exchange(fd, &prep.base, sizeof(prep), &prep_rep, sizeof(prep_rep));
	tg_result rc = TG_ERROR_COMMUNICATION;
	if (tg_check_reply(&prep_rep, n, sizeof(prep_rep),
			TG_CMD_REPLY_PREPARE_SESSION, imp->serial) != 0)
		goto fail;
	imp->serial++;
	if (prep_rep.result != TG_SUCCESS) {
		rc = prep_rep.result;
		if (origin) *origin = prep_rep.origin;
		goto fail;
	}

	/* 3) OPEN_SESSION */
	struct tg_open_session open_req;
	memset(&open_req, 0, sizeof(open_req));
	open_req.base.cmd = TG_CMD_OPEN_SESSION;
	open_req.base.serial = imp->serial;
	open_req.conn_meth = method;
	open_req.fips_enabled = 0;
	open_req.cancel_time = (uint64_t)-1;
	if (conn_data && (method == TG_LOGIN_GROUP || method == TG_LOGIN_GROUP_APPLICATION))
		memcpy(open_req.conn_data, conn_data, 4);

	struct tg_reply_open_session open_rep;
	memset(&open_rep, 0, sizeof(open_rep));
	n = tg_exchange(fd, &open_req.base, sizeof(open_req), &open_rep, sizeof(open_rep));
	if (tg_check_reply(&open_rep.base, n, sizeof(open_rep),
			TG_CMD_REPLY_OPEN_SESSION, imp->serial) != 0) {
		rc = TG_ERROR_COMMUNICATION;
		goto fail;
	}
	imp->serial++;
	if (open_rep.base.result != TG_SUCCESS) {
		rc = open_rep.base.result;
		if (origin) *origin = open_rep.base.origin;
		goto fail;
	}

	sess->imp = imp;
	if (origin) *origin = open_rep.base.origin;
	if (im) tg_release_shared_memory(&imem);
	return TG_SUCCESS;

fail:
	if (im) tg_release_shared_memory(&imem);
	free(imp);
	close(fd);
	return rc;
}

tg_result tg_open_session(tg_context *ctx, tg_session *sess, const tg_uuid *dst,
	uint32_t method, void *conn_data, tg_operation *op, uint32_t *origin)
{
	return tg_open_session_img(ctx, sess, dst, NULL, 0, method, conn_data, op, origin);
}

/* Public alias matching the Samsung TEECS_OpenSession signature. */
tg_result tg_open_session_image(tg_context *ctx, tg_session *sess,
	const tg_uuid *dst, const void *image, size_t image_size,
	uint32_t method, void *conn_data, tg_operation *op, uint32_t *origin)
{
	return tg_open_session_img(ctx, sess, dst, image, image_size,
		method, conn_data, op, origin);
}

void tg_close_session(tg_session *sess)
{
	if (!sess || !sess->imp)
		return;
	struct tg_sess_imp *imp = sess->imp;
	struct tg_close_session req = {{ TG_CMD_CLOSE_SESSION, imp->serial }};
	struct tg_reply rep;
	memset(&rep, 0, sizeof(rep));
	if (imp->fd >= 0) {
		(void)tg_exchange(imp->fd, &req.base, sizeof(req), &rep, sizeof(rep));
		close(imp->fd);
	}
	sess->imp = NULL;
	free(imp);
}

/* Serialize one parameter into the wire entry_point_params. Handles NONE,
 * VALUE_* and registered/temp MEMREF_*. PARTIAL memrefs are normalized to the
 * equivalent TEMP type and encoded as a shared_buffer_description
 * {offset, size, id}, exactly as drivers/misc/tzdev/teec/session.c does. */
tg_result tg_marshal_param(uint32_t *wire_types, struct tg_entry_param *dst,
	uint32_t type, const tg_param *src, uint32_t slot)
{
	(void)slot;
	switch (type) {
	case TG_NONE:
	case TG_VALUE_OUTPUT:
		dst->buf.offset = dst->buf.size = dst->buf.id = 0;
		return TG_SUCCESS;
	case TG_VALUE_INPUT:
	case TG_VALUE_INOUT:
		dst->val.a = src->value.a;
		dst->val.b = src->value.b;
		return TG_SUCCESS;
	case TG_MEMREF_TEMP_INPUT:
	case TG_MEMREF_TEMP_OUTPUT:
	case TG_MEMREF_TEMP_INOUT:
		/* An explicitly empty temp memref (size 0) is a legitimate "no
		 * buffer" encoding needed by the GATEKE first-enrollment path: the
		 * TEE sees buffer==NULL && size==0, encoded as {offset,size,id} ==
		 * {0,0,0}. Any non-empty raw temp memref still requires a registered
		 * parent (tg_regmemref) and remains unsupported here. */
		if (src->tmpref.size == 0 && src->tmpref.buffer == NULL) {
			dst->buf.offset = 0;
			dst->buf.size = 0;
			dst->buf.id = 0;
			/* An empty temp memref still carries its wire param-type
			 * nibble (TEMP_INPUT/OUTPUT/INOUT); omit it and the TEE-side
			 * dispatcher w2 discriminator would no longer match 0x5557 /
			 * 0x0557. Recontribute the normalized nibble here so the
			 * resulting req.op.param_types stays canonical. */
			*wire_types |= ((uint32_t)tg_memref_normalize(type)) << (4 * slot);
			return TG_SUCCESS;
		}
		/* Raw temp memrefs carry an unregistered buffer ptr+size; the kernel
		 * registers them implicitly, but this client layer cannot map them to
		 * a region id without a pre-registered parent. Require the partial or
		 * whole form with a registered parent (tg_regmemref) instead. */
		return TG_ERROR_NOT_SUPPORTED;
	case TG_MEMREF_PARTIAL_INPUT:
	case TG_MEMREF_PARTIAL_OUTPUT:
	case TG_MEMREF_PARTIAL_INOUT: {
		/* tg_operation is packed for the wire ABI, so the union member may
		 * not be naturally aligned.  Copy the small reference descriptor out
		 * before dereferencing it; this preserves the exact ABI and avoids
		 * undefined misaligned access in strict/sanitized builds. */
		tg_regmemref mr;
		struct tg_shmem parent;
		memcpy(&mr, &src->regmemref, sizeof(mr));
		if (!mr.parent || !mr.size)
			return TG_ERROR_BAD_PARAMETERS;
		const struct tg_shmem_imp *shm;
		/* Copy the parent descriptor through a byte-aligned temporary;
		 * tg_operation is packed, so the union member may be misaligned. */
		memcpy(&parent, mr.parent, sizeof(parent));
		if (!parent.imp)
			return TG_ERROR_BAD_PARAMETERS;
		shm = parent.imp;
		/* Keep the range check and the serialized offset in 64-bit arithmetic. */
		uint64_t rel_end = (uint64_t)mr.offset + (uint64_t)mr.size;
		uint64_t wire_offset = (uint64_t)shm->offset + (uint64_t)mr.offset;
		if (rel_end > shm->size || wire_offset > UINT32_MAX)
			return TG_ERROR_BAD_PARAMETERS;
		*wire_types |= ((uint32_t)tg_memref_normalize(type)) << (4 * slot);
		dst->buf.offset = (uint32_t)wire_offset;
		dst->buf.size = mr.size;
		dst->buf.id = shm->id;
		return TG_SUCCESS;
	}
	default:
		return TG_ERROR_NOT_SUPPORTED;
	}
}

tg_result tg_invoke_command(tg_session *sess, uint32_t cmd_id, tg_operation *op,
	uint32_t *origin)
{
	if (origin) *origin = TG_ORIGIN_API;
	if (!sess || !sess->imp || !op)
		return TG_ERROR_BAD_PARAMETERS;
	if (op->param_types & 0xffff0000u)
		return TG_ERROR_BAD_PARAMETERS;
	struct tg_sess_imp *imp = sess->imp;
	if (imp->fd < 0)
		return TG_ERROR_BAD_STATE;

	struct tg_invoke_command req;
	memset(&req, 0, sizeof(req));
	req.base.cmd = TG_CMD_INVOKE_COMMAND;
	req.base.serial = imp->serial;
	req.tee_cmd_id = cmd_id;
	req.cancel_time = (uint64_t)-1;

	uint32_t wire_types = 0;
	for (unsigned i = 0; i < 4; ++i) {
		uint32_t t = (op->param_types >> (i * 4)) & 0xf;
		tg_result r = tg_marshal_param(&wire_types, &req.op.params[i], t,
			&op->params[i], i);
		/* A parameter marshalling error is a caller error, not a transport
		 * failure; the session/fd remains valid. */
		if (r != TG_SUCCESS)
			return r;
	}
	req.op.param_types = wire_types ? wire_types : op->param_types;

	struct tg_reply_invoke_command rep;
	memset(&rep, 0, sizeof(rep));
	ssize_t n = tg_exchange(imp->fd, &req.base, sizeof(req), &rep, sizeof(rep));
	if (tg_check_reply(&rep.base, n, sizeof(rep),
			TG_CMD_REPLY_INVOKE_COMMAND, imp->serial) != 0) {
		/* A malformed/failed exchange leaves session state uncertain. */
		close(imp->fd);
		imp->fd = -1;
		return TG_ERROR_COMMUNICATION;
	}
	imp->serial++;
	if (origin) *origin = rep.base.origin;
	/* No output from an unsuccessful operation is authenticated data. */
	if (rep.base.result != TG_SUCCESS)
		return rep.base.result;
	/* The reply echoes the normalized wire param types; the caller's original
	 * value/partial types are the contract, so only validate structural
	 * stability (same count of non-NONE slots). */
	for (unsigned i = 0; i < 4; i++) {
		uint32_t wt = (rep.op.param_types >> (i * 4)) & 0xF;
		uint32_t ct = (op->param_types >> (i * 4)) & 0xF;
		uint32_t wt_n = tg_memref_normalize(wt);
		uint32_t ct_n = tg_memref_normalize(ct);
		if ((wt_n == 0) != (ct_n == 0)) {
			close(imp->fd);
			imp->fd = -1;
			if (origin) *origin = TG_ORIGIN_COMMS;
			return TG_ERROR_COMMUNICATION;
		}
	}
	/* Copy back output values. */
	for (int i = 0; i < 4; i++) {
		uint32_t t = (op->param_types >> (i * 4)) & 0xF;
		if (t == TG_VALUE_OUTPUT || t == TG_VALUE_INOUT) {
			op->params[i].value.a = rep.op.params[i].val.a;
			op->params[i].value.b = rep.op.params[i].val.b;
		}
	}
	return rep.base.result;
}

void tg_request_cancellation(tg_operation *op)
{
	(void)op; /* wire cancellation via CMD_CANCELLATION requires session handle. */
}

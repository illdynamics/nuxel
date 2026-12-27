# Route B: TEEGris wire ABI from the authoritative GPL kernel source

2026-12-14. This supersedes the reverse-engineered constants in
native-protocol.md only where it confirms them; it is the authoritative source
for the normal-world<->secure-world wire format on this exact Exynos 9820 /
Linux 4.14.253 branch. Source: the project's pinned downstream kernel tree
`Linux4/android_kernel_samsung_exynos9820` @ f7194c1d15ed, directory
`drivers/misc/tzdev/`. GPL-2.0, already the project's own kernel reference.
Files read: `teec/iw_messages.h`, `teec/context.c`, `teec/session.c`,
`teec/shared_memory.c`, `tz_common.h`, `tz_mem.c`, `umem.c`, `tzdev.c`,
`tz_msm_platform.c`, `tz_cdev.c`. This closes the "complete per-opcode framing
and libteecl invocation/cancellation decoding" gap noted earlier.

## IOCTL space (authoritative, /dev/tzdev and /dev/tziwsock)

`TZ_IOC_MAGIC = 'c'` (0x63).

| Name | Definition | Numeric | Device | Purpose |
| --- | --- | --- | --- | --- |
| TZIO_MEM_REGISTER | _IOW('c',120,{u64 size;u32 write}) | 0x40146378 | /dev/tzdev (see live caveat) | register user buffer, return region ID |
| TZIO_CRYPTO_CLOCK_CONTROL | _IOW('c',123,int) | 0x4004637b | /dev/tzdev | crypto clock on/off |
| TZIO_GET_SYSCONF | _IOW('c',124,struct tzio_sysconf) | 0x4114637c | /dev/tzdev | SWd/NWd sysconf |
| TZIO_BOOST_CONTROL | _IOW('c',125,int) | 0x4004637d | /dev/tzdev | CPU boost on/off |
| TZIO_UIWSOCK_CONNECT | _IOW('c',130,int) | 0x40046382 | /dev/tziwsock | connect to SWd socket |
| TZIO_UIWSOCK_WAIT_CONNECTION | _IOW('c',131,int) | 0x40046383 | /dev/tziwsock | wait listener |
| TZIO_UIWSOCK_SEND | _IOW('c',132,int) | 0x40046384 | /dev/tziwsock | send message |
| TZIO_UIWSOCK_RECV | _IOWR('c',133,int) | 0xc0046385 | /dev/tziwsock | receive message |
| TZIO_UIWSOCK_LISTEN | _IOWR('c',134,int) | 0xc0046386 | /dev/tziwsock | listen |
| TZIO_UIWSOCK_ACCEPT | _IOWR('c',135,int) | 0xc0046387 | /dev/tziwsock | accept |

The UIWSOCK SEND/RECV payload is `struct tz_uiwsock_data { u64 buffer; u64 size;
u32 flags; }` (packed, 20 bytes) — a userspace VA + byte length + flags, not a
kernel copy. Context name must be the literal "TEE Samsung" (context.c
CONTEXT_NAME_SAMSUNG), matching the failed-check string already observed.

These match the probe's CONNECT/SEND/RECV constants (0x40046382/0x40046384/
0xc0046385) and the prior disassembly (0x40146378 register, 0x40046379 release,
0x4004637b crypto clk). This is independent confirmation of the REE transport.

## Inter-world message framing (iw_messages.h)

All structs packed (IW_STRUCTURE). Fixed 8-byte `cmd_request {u32 cmd; u32
serial;}` prefix. Reply is `cmd_reply {cmd_request base; u32 result; u32
origin;}` = 16 bytes.

Command enumeration (cmd values):
  0 CMD_INVALID_ID, 1 INITIALIZE_CONTEXT, 2 FINALIZE_CONTEXT,
  3 SET_SHMEM_RIGHTS, 4 PREPARE_SESSION, 5 OPEN_SESSION, 6 CLOSE_SESSION,
  7 INVOKE_COMMAND, 8 SET_CLUSTER, 9 CANCELLATION, 10 OPEN_TZDAEMON_CONNECTION,
  11 REPLY, 12 REPLY_INITIALIZE_CONTEXT, 13 REPLY_FINALIZE_CONTEXT,
  14 REPLY_PREPARE_SESSION, 15 REPLY_SET_SHMEM_RIGHTS, 16 REPLY_OPEN_SESSION,
  17 REPLY_CLOSE_SESSION, 18 REPLY_INVOKE_COMMAND, 19 REPLY_SET_CLUSTER,
  20 REPLY_OPEN_TZDAEMON_CONNECTION, 21-24 TUI_*, 25-27 REPLY_TUI_*.

Key request/reply structures (identity-critical, abbreviated to fields):
- cmd_initialize_context {} -> cmd_reply_initialize_context {base; u32 ctx_id;
  u32 group_id;} (24 bytes).
- cmd_finalize_context -> cmd_reply_finalize_context (16 bytes).
- cmd_set_shared_memory_rights {base; {u32 offset; u32 size; u32 id;}}
  -> cmd_reply_set_shared_memory_rights.
- cmd_prepare_session {base; tz_uuid ta_uuid; u32 ctx_id;
  {u32 offset;u32 size;u32 id;} buf_desc;} -> cmd_prepare_session_reply {base;}
  (16 bytes). This is how tzts_daemon uploads a driver/TA image: buf_desc points
  at a shared-memory region holding the TA image bytes.
- cmd_open_session {base; u32 conn_meth; char conn_data[17]; u32 fips_enabled;
  struct tee_operation op; u64 cancel_time;} -> cmd_reply_open_session {
  base; tz_uuid session_id; struct tee_operation op;}.
- cmd_invoke_command {base; u32 tee_cmd_id; struct tee_operation op;
  u64 cancel_time;} -> cmd_reply_invoke_command {base; struct tee_operation op;}.
- cmd_close_session -> cmd_reply_close_session.
- cmd_cancellation {base; u32 op_serial;} (no reply; sent with MSG_OOB).

`struct tee_operation { u32 tee_param_types; u32 padding(implicit); struct
entry_point_params tee_params[4]; }` — each entry_point_params is a union of
{shared_buffer_description {u32 offset; u32 size; u32 id;}} or {value {u32 a;
u32 b;}}. Exactly 4 params (MAX_PARAM_COUNT).

This is the exact frame the tzdaemon WAIT/RESPONSE loop uses:
  OpenSession(storage-owner UUID, login public) -> allocate+register 0x41000B
  shared buffer (memref in-out) -> InvokeCommand(cmd_id=0 WAIT) loops,
  dispatches on the shared buffer header (class==5, storage opcode 1..8), then
  InvokeCommand(cmd_id=1 SEND_RESPONSE).

## Session flow (session.c) — the part the context probe does NOT implement

- TEEC_InitializeContext: socket(1) seqpacket -> connect ROOT_TASK_SOCK
  ("socket://root_task_iwd_sock") -> CMD_INITIALIZE_CONTEXT -> ctx_id.
- TEECS_OpenSession(context, session, destination UUID, optional src_ta_image +
  size, conn_meth, conn_data, operation): NEW socket, connect ROOT_TASK_SOCK,
  if image: AllocateSharedMemory + RegisterSharedMemory for the image,
  CMD_PREPARE_SESSION (with bufdest referencing the image shm), release, then
  CMD_OPEN_SESSION. This image path is EXACTLY how tzts_daemon loads the
  driver TAs from /vendor/tee/driver (TEECS_OpenSession with image), and how a
  native client would load a TA by supplying its bytes.
- TEEC_InvokeCommand: CMD_INVOKE_COMMAND with tee_cmd_id and operation; the
  operation's params carry memref (offset/size/id) or value pairs.
- TEEC_RequestCancellation: CMD_CANCELLATION on MSG_OOB with the op serial.

Connection methods: LOGIN_PUBLIC/USER/APPLICATION/USER_APPLICATION carry no
conn_data; GROUP/GROUP_APPLICATION carry a 32-bit gid in conn_data.
`tzdaemon` observed using login method 0 (public) with null data.

## Shared-memory registration (shared_memory.c, tz_mem.c, umem.c)

Two distinct paths:
1. `TEEC_AllocateSharedMemory` / `TEEC_RegisterSharedMemory` (in the kernel
   driver's client API) use `tzdev_mem_register(ptr, size, write, ...)`, which
   pins the caller's pages and issues the SWd memory-register SMC via
   `_tzdev_mem_register`; the returned integer is the SWd "region id" (shm->id),
   and page-in-page offset becomes shm->offset.
2. A **userspace** path `/dev/tziwshmem` (`umem.c`, device name "tziwshmem")
   takes `TZIO_MEM_REGISTER {u64 size; u32 write}` and returns a region ID, then
   `mmap` maps pre-pinned SWd-shared pages. Its `.name = "tziwshmem"`.

`tz_iwsock`/`tz_iwservice`/`tz_cdev` register character devices with DYNAMIC
majors via alloc_chrdev_region (hence /dev/tzdev=247, /dev/tziwsock=246 vary).

## Live-device discrepancy (material for the supplicant)

Authoritative counter-evidence on the live Nuxel boot (b3993bbd): only
`/sys/devices/virtual/tzdev` (247:0) and `/sys/devices/virtual/tziwsock`
(246:0) exist. There is NO `/dev/tziwshmem` and NO "Iwshmem user interface
initialization" line in the journal, although "Startuploader complete" (the
step immediately preceding umem registration in tzdev.c) is present. Also,
this source tree's `tzdev.c`/`tz_msm_platform.c` do NOT handle `TZIO_MEM_REGISTER`
(command 120) on `/dev/tzdev` (only GET_SYSCONF/BOOST/CRYPTO_CLOCK; MEM_REGISTER
is only in umem.c). libteecl's `get_mem_region_id` (0x7718) issues ioctl
0x40146378 on an fd from `client_get_tzdev_fd` which opens "/dev/tzdev".

Consequences, stated as facts not recommendations:
- The deployed kernel and/or its tzdev init path on the live boot does not
  expose the userspace shared-memory device the stock client expects, and the
  reference source's /dev/tzdev ioctl table does not cover MEM_REGISTER either.
- A clean-room native supplicant cannot assume the `TEEC_AllocateSharedMemory`
  / InvokeCommand(WAIT) path is usable until it is established which register
  surface the live kernel actually provides (tziwshmem vs /dev/tzdev ioctl 120
  vs a deployed-tzar-specific surface). This is a new, concrete, testable
  question, not a re-derivation of the known BUSY result.
- This does NOT change the secure-world readiness/recovery gate. It adds a
  normal-world prerequisite the prior notes did not name.

No live TEE operation, no memory-register ioctl, and no shared-memory map was
attempted on the device to reach these boundaries. All device observations are
passive (journal, /sys, /dev listing). No storage object was opened.

## Milestones this session (wire ABI)

| Item | Result |
| --- | --- |
| Authoritative ioctl map | PASS (GPL source) |
| Authoritative message framing / opcodes | PASS (GPL source) |
| Authoritative session + shared-memory flow | PASS (GPL source) |
| Confirmation of REE transport constants | PASS (matches disasm + probe) |
| Live shared-memory device availability | FAIL/OPEN (no /dev/tziwshmem) |
| Secure-world readiness/recovery contract | BLOCKED (external) |
| Native supplicant build | BLOCKED on the above two |
| Live storage-affecting test | NOT REQUESTED |
| Fingerprint TA / enrollment / unlock | BLOCKED; zero demonstrated |

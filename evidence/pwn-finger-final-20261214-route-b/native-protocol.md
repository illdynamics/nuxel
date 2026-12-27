# Route B: owner-firmware static protocol evidence

2026-12-14. Research baseline fetched and fast-forwarded from 7f785a2e to
d4beb963 (includes requested 927d3494). Initial USB access failed; subsequent
read-only USB and ZeroTier observations are recorded in the continuation below.
No storage operation, daemon execution, deployment, reboot, flash, or biometric
attempt. Proprietary binaries and disassembly remain outside the repository at
`~/.cache/nuxel-route-b/`. This is a partial interoperability specification,
**not a qualified implementation or a complete readiness exchange**.

## Input and method

Read-only debugfs extraction from the owner's
`~/x/nuxel/packs/fp-extract/vendor.raw.img`; no image mounted or modified.
The existing `tools/fingerprint/compare-vendor-inputs.py` inventory function
was used on the extracted allowlisted files. No identical-directory comparison
was performed. Fingerprint TA was deliberately not extracted for this analysis.
See `artifact-inventory.json`. These daemon digests agree with prior recorded
vendor digests; this does not establish compatibility with the running secure OS.
LLVM readelf/objdump and local string references establish the facts below.

All instruction addresses are ELF virtual addresses. For tzdaemon's executable
LOAD segment they equal file offsets (LOAD file/VA zero, size 0xd54b).
Its RW segment has file offset 0xd900, VA 0x1d900; function-table targets must
be resolved using RELA addends, not zero-filled on-disk pointer slots.

## Candidates and stock startup contract

| Vendor path | Bytes | ELF / dependencies | Role supported by evidence |
| --- | ---: | --- | --- |
| bin/tzdaemon | 59152 | AArch64 DYN; libteecl, libuuid, liblog, libc, libdl | Backing-store request dispatcher; tzdev fd broker and additional services |
| bin/tzts_daemon | 22168 | AArch64 DYN; libteecl, libuuid, libiwt, liblog, libc, libdl | Driver TA loader/waiter, ACSD connection monitoring |
| bin/secure_storage_daemon | 47552 | AArch64 DYN; libteecl, libsqlite, Samsung securestorage@3.0, HIDL/Binder/C++ libraries and libc | Separate Android secure-storage service; not the located WAIT/RESPONSE loop |
| lib64/libteecl.so | 42456 | AArch64 DYN; liblog, libc, libdl | GP client and Samsung IW socket transport |
| lib64/libiwt.so | 25288 | AArch64 DYN; liblog, libc, libdl; SONAME libiwt.so | Additional normal-world transport library |

Names above abbreviate `.so` dependency suffixes. tzdaemon interpreter is
`/system/bin/linker64`; these are Bionic artifacts, not directly glibc-loadable.
The visible GP/POSIX boundaries are reimplementation surfaces, not proof that
all platform and authorization requirements have been met.

`etc/init/teegris_v3.rc` defines disabled, core-class services:
`tz_service /vendor/bin/tzdaemon`, user system, groups system/readproc;
`tzts_service /vendor/bin/tzts_daemon`, user/group system.
Neither definition specifies a socket, capability or explicit seclabel.
SELinux file contexts assign tzdaemon_exec and tztsd_exec; vendor CIL contains
init transitions to tzdaemon and tztsd and access to tz_user_device.
`/dev/tzdev`, `/dev/tziwsock`, `/dev/tziwshmem` have tz_user_device labels.
An Android uid or SELinux label must not be copied as a substitute for the
native process's genuine secure-world identity.

Post-fs creates `/mnt/vendor/efs/tee` (0700 system:system), `/dev/socket/iwt`
and `/dev/socket/iwt/ca` (0770 system:system), starts tz_service and debug
tz_msg_recv, waits for vendor.tzdaemon=Ready, sets vendor.TEEGRIS.loaded,
writes iccc_ready, then starts tzts_service and waits for its Ready property.
Post-fs-data creates `/data/vendor/tee` (0700 system:system).
This is the observed stock contract, not an instruction to reproduce it live.

The other candidate's rc starts secure_storage at boot after making
`/dev/.secure_storage` and `/data/vendor/secure_storage` (0711 system:system).
Its service also has no explicit socket/capability/seclabel declaration.
Direct TEE-node use by that candidate has not been traced; its libteecl
dependency alone is insufficient to claim it opens a specific node.

## Transport evidence

libteecl `iwd_socket` at 0x7584 opens the string at 0x9815,
`/dev/tziwsock`, with 0x80002 (O_RDWR|O_CLOEXEC).
The following constants are constructed immediately before ioctl calls:

| Wrapper | Instruction evidence | ioctl |
| --- | --- | --- |
| connect | 0x75bc–0x75cc | 0x40046382 |
| connect completion | 0x75dc–0x75ec | 0x40046383 |
| listen | 0x7628–0x7638 | 0xc0046386 |
| accept | 0x7648–0x7654 | 0xc0046387 |
| send | 0x7660–0x7678 | 0x40046384 |
| receive | 0x7690–0x76a8 | 0xc0046385 |

Send/receive descriptors carry a 64-bit user pointer, 64-bit size, then
32-bit flags. These transport constants are not storage opcodes. Existing
native context-probe.c already uses the connect/send/receive family; it does
not implement the shared-memory session invocation required below.
tzdaemon also contains `/dev/tzdev` at 0xb1f1. tzts_daemon has a direct
`/dev/tziwsock` string at 0x478d and connects to `socket://acsd` (0x4073).
No generic `/dev/teepriv` compatibility is inferred.

## Located storage exchange

1. tzdaemon 0x7eec–0x7f00 attempts both backing-root mkdir calls. Thus merely
   launching stock tzdaemon would already cross the no-storage-write boundary.
2. Context initialization is at 0x7f78. The session UUID comes from 0xc320:
   GP UUID `00000005-0005-0005-0505-050505050505`. This is distinct from the
   signed SST driver UUID in earlier notes; do not conflate the two.
3. 0x7fac–0x7fcc allocates 0x41000 bytes, flags 3 (input/output).
   Operation paramTypes is 0xf at 0x7fa4–0x7fa8; the first registered memref
   points at the allocated memory, size 0x41000, offset zero (0x80f4–0x8114).
4. TEEC_OpenSession at 0x8028 uses login argument zero and null connection
   data/operation. TEECS_GetSessionId follows at 0x8090. This observed login
   argument is not proof of unrestricted caller authorization.
5. 0x8118 calls the property-set wrapper 0xa188 to set vendor.tzdaemon=Ready.
   It precedes the first WAIT call. The string `Root TA notified ACSD Ready`
   at 0xc88f is logged here, but this straight-line region contains no separate
   secure-world notification call. Do not equate that log or property with
   independently observed trusted-storage readiness.
6. Invoke at 0x81b8 passes command **0**; its failure string at 0xc8e3 names
   CMD_WAIT_TEE_REQUEST. Successful receive is dispatched from shared memory.
7. Invoke at 0x8390 passes command **1**; its error string at 0xca1a names
   CMD_SEND_TEE_RESPONSE. The same operation is used. Crypto-clock requests
   surround invokes; cleanup closes session, releases memory and finalizes
   context at 0x8430–0x8444.

The observed shared buffer begins with four little-endian 32-bit words:

| Offset | Observed use |
| --- | --- |
| 0 | Request class; must equal 5 to enter storage dispatch (0x8284) |
| 4 | Storage opcode, accepted range 1–8 (0x82cc–0x82d8) |
| 8 | Payload length passed into bounds check (0x830c–0x8320) |
| 12 | Response status written by dispatch/handlers |
| 16 | Payload begins |

These are observed uses, not a fully validated schema. Status 1 denotes success
in the file helpers, 6 a rejected buffer, and 8 file-operation failure in the
reviewed paths. They are **not GP TEEC_Result values**. Other statuses and
unknown-class/opcode response semantics remain to be specified.

Opcode-name switch at 0x75e8 uses byte table 0xc300. Dispatch table at VA
0x1d9c0 uses these RELA targets:

| Opcode | Binary name | Handler VA |
| --- | --- | --- |
| 1 | TS_CMD_WRITE_DATA | 0x993c |
| 2 | TS_CMD_OVERWRITE_DATA | 0x8f68 |
| 3 | TS_CMD_READ_DATA | 0x92f0 |
| 4 | TS_CMD_TRUNCATE_DATA | 0x8d2c |
| 5 | TS_CMD_READ_OBJ_LIST | 0x884c |
| 6 | TS_CMD_DELETE_OBJECT | 0x90e4 |
| 7 | TS_CMD_DELETE_STORAGE | 0x9b40 |
| 8 | TS_CMD_WRITE_OBJ_LIST | 0x8778 |

## Backing layout and persistence observations

The path builder 0x8aec reads a 16-byte GP UUID, then storage ID at payload
+0x10, and four object-ID bytes at +0x14. It hex-encodes those four bytes
(0x8ba0–0x8bcc), not an established hash calculation. Path format at 0xcd0b
is `%s/%s/%02u/%s/`. Storage ID 0x80000000 selects `/mnt/vendor/efs/tee/srt`;
other values select `/data/vendor/tee/srt` (0x8c28–0x8c64).
The older note's generic `<hash>` label is not a proven algorithm.

Object files include `obj_info` (0xc5e4), `obj_attr` (0xc610), and `data_chunk`
(0xc653). The write helper at 0x7ba8 handles metadata, attributes and chunks;
the metadata parser at 0x78f0 reads lengths and chunk counts/start/size.
The chunk name is a single basename, not evidence of one separate file per chunk.
Complete length/offset rules for every handler remain unqualified.

Storage-list metadata is **separate**: 0x84fc builds `%s/%s-%02u` and the
temporary `%s/.%s-%02u` (strings 0xcabc/0xcac7). It writes the temporary file,
renames it at 0x85f0, and fsyncs the selected root at 0x8688. This matters for
restart/recovery; a flat object-only server would omit part of the protocol.
The common write helper at 0x7a68 checks the requested byte count against the
single write result and propagates failure. A native implementation must define
partial-write, EINTR, durability, and cross-file transaction behavior explicitly.
No protected objects were opened to derive any of these observations.

## What remains before Phase 4

The normal-world supplicant hypothesis now has instruction-level support.
It is not yet a proof of the sufficient readiness sequence. The following
prevent qualifying a live-capable implementation:

- Complete each handler's request and response lengths, statuses, offset units,
  metadata/list consistency, and interrupted-operation recovery semantics.
- Complete shared-memory registration/invoke/release and cancellation framing
  in libteecl; a context-only probe cannot stand in for this layer.
- Establish how ACSD availability, driver loading, and secure-world storage
  readiness relate. tzts uses TEECS_OpenSession and WaitTADeathExt, not merely
  a directory mount. Determine whether an empty backing root can alter global
  secure state before proposing a first live test.
- Qualify the recovered 2020 vendor contract against the reported 2021 secure
  OS build and genuine native service identity. Digests do not prove this.
- Establish a recovery procedure that preserves existing credentials. Deleting
  a fresh Linux directory cannot be assumed to undo secure-world side effects.

No supplicant, placeholder service, or fake Ready property was added. Phase 4
qualification cases (malformation, unknown opcode, truncation, interruption,
ENOSPC/EROFS, restart/recovery, cancellation/timeout) are **NOT RUN** because
there is no qualified implementation yet. No Phase 5 approval is requested.
A possible future backing location is `/var/lib/nuxel/teegris-lab/route-b-001`,
but it is neither created nor approved, and path separation alone is insufficient.

## Public architectural cross-check

[GP Client API](https://globalplatform.org/specs-library/tee-client-api-specification/)
defines communication between REE clients and trusted applications;
[GP Internal Core API](https://globalplatform.org/specs-library/tee-internal-core-api-specification/)
defines TA-facing APIs. The create/open/read/write/delete family must not be
mapped one-to-one onto this daemon's eight opcodes without secure-side evidence.
[OP-TEE](https://optee.readthedocs.io/en/latest/architecture/secure_storage.html)
illustrates encrypted backing I/O through a normal-world supplicant and the
atomicity requirement; its file layout and RPC format are different references.
[Linux's generic TEE interface](https://docs.kernel.org/userspace-api/tee.html)
describes client/supplicant roles, not this vendor's IW socket ABI.
No external upload or community contact occurred.

## Live access, network issue, and artwork

USB SSH using the owner's specified key/port timed out before authentication.
The Mac's USB interface was active with its expected subnet, route and ARP entry;
three ping requests received no replies. This does not distinguish a phone-side
network fault, firewall issue, suspended device, or stale neighbor entry.
No DUP packet was reproduced. Wi-Fi/ZeroTier repair remains **BLOCKED on access**;
no speculative routes, bridge settings, services, or firewall rules were changed.
Current boot ID/kernel/lock state and independent credential recovery could not
be verified. No credential was submitted or saved.

Source already references the requested image in pwa/nuxel-home/index.html:444
and pwa/nuxel-apps/settings/index.html:731. Local SHA-256 is
`1ab88d25fd56ef34c586e5dfed7f8ceb14d03d709c92b37202e2c7a88dc53ecd`.
Current live asset parity/visual acceptance remain pending access.

| Milestone | Status |
| --- | --- |
| Fetch and baseline review | PASS |
| Locate stock service and init contract | PASS for identified candidates |
| Partial storage wire/dispatch derivation | PASS, static evidence only |
| Complete sufficient readiness/recovery contract | PENDING |
| Native supplicant and synthetic qualification | BLOCKED on complete contract |
| Approved live storage test | PENDING; not requested |
| Authorized fingerprint session / enrollment issuer | BLOCKED |
| Genuine acquisition / enrollment / matching / unlock | BLOCKED; zero demonstrated |
| Requested artwork in source | PASS; current live verification PENDING |
| Wi-Fi/ZeroTier diagnosis and repair | BLOCKED on phone access |

## Continuation: transport registration and persistence boundary

Additional static evidence from the same binaries (no repeated extraction):

- libteecl 0x673c–0x6754 allocates page-rounded anonymous private memory using
  mmap with PROT_READ|PROT_WRITE and MAP_PRIVATE|MAP_ANONYMOUS. It does not
  obtain this allocation from a generic TEE_IOC_SHM_ALLOC.
- Registration helper 0x60c8 calls get_mem_region_id at 0x610c. The wrapper
  0x7718 builds ioctl **0x40146378**, with pointer/size/32-bit flag fields;
  its nonnegative return supplies the region ID. Release at 0x7760 uses
  **0x40046379**, passing the ID as the ioctl argument value.
- The registration transaction at 0x61c0–0x6200 is 20 bytes: command 3,
  serial, page offset, size, region ID (all 32-bit words). Expected response
  length is 16 bytes, validated against reply command 15 at 0x6248–0x6258.
  This is a separate protocol layer from storage WAIT=0 / RESPONSE=1.
- The chunk writer at 0x7d60–0x7d80 computes count*chunk_size as the write
  length and start_chunk*chunk_size as the file offset. The binary uses 32-bit
  multiplication; a new implementation must check overflow before arithmetic.
- WRITE_DATA 0x9af4 writes object files before updating an optional trailing
  storage-list record at 0x9b10. OVERWRITE_DATA unlinks obj_info, obj_attr and
  data_chunk at 0x900c, 0x9038, 0x9080 before rewriting and updating the list.
  TRUNCATE_DATA truncates data_chunk at 0x8e5c, rewrites obj_info, then writes
  the storage list at 0x8f24. These are multi-file changes, not a single
  rename transaction. Normal-world code alone does not establish how the
  secure service recovers after interruption between them.
- libiwt's exports and imports narrow its role: Create/Accept/Destroy IWT
  listener sockets with POSIX socket/bind/listen/accept/read/write, not a
  direct storage-driver loader. tzts_daemon's TEECS_OpenSession calls load
  drivers. Earlier descriptions of loading drivers "via libiwt" were too broad.

This is the concrete remaining preservation gate: the reviewed normal-world
artifacts cannot establish whether a missing/empty store triggers persistent
secure-world changes, nor the secure-side recovery rules for partially updated
object and list files. A qualified test environment or a version-matched
secure-side lifecycle/recovery contract is needed before a live test can be
represented as isolated. More decoding can complete the REE format; it cannot
by itself prove that an alternate Linux path isolates device-bound TEE state.

## Continuation: successful ZeroTier access and live artwork

The owner corrected the ZeroTier SSH port from 2022 (connection refused) to
22. Key-authenticated SSH to the supplied address succeeds on port 22.
Observed boot ID: b3993bbd-0911-431e-9763-2dd5c0f40992; kernel
4.14.253-g73727632c863-dirty. NetworkManager and ZeroTier are active;
ZeroTier reports ONLINE. Default IPv4 route is via nuxclat (metric 2100),
wlan0 is disconnected, wlan1 retains its hotspot subnet, and USB is linkdown.
This supersedes the earlier access-blocked entries, not the storage gates.
No connection profile, route, firewall, service, or credential was changed.

The earlier USB observation was on boot b5c7b7bb-b5ff-4861-abb6-10b4ad08ce1a.
It showed a Wi-Fi disconnect with ssid-not-found followed by reconnection to
the same SSID with a different DHCP subnet. That supports an underlay outage,
but does not establish its cause or explain the reported duplicate pings.
No reboot was requested or executed by this agent. Network repair remains
unresolved; an ONLINE overlay is not proof of long-term stability.

Live HTTP `/assets/nuxel-fingerprint.png` returns 200 with the exact source
SHA-256 recorded above. The served lockscreen references that asset. The
canonical `/pwa/nuxel-apps/settings/index.html` references it at line 732.
A separate older `/nuxel-apps/settings/index.html` also exists and lacks the
image; it must not be mistaken for canonical Settings. No wholesale page
replacement was performed. Foreground visual acceptance remains pending.

Current acceptance: SSH PASS; exact live artwork and canonical page references
PASS; storage readiness, TA execution, acquisition, enrollment, matching and
unlock remain unproven. No new TEE request was sent. Native supplicant and
fault qualification remain incomplete, and no Phase 5 approval is being sought.

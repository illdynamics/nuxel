# Native Normal World — live validation and storage command characterization

Date: 2026-12-14. This session: baseline reconciliation, ChatGPT context-refactor
validation on native aarch64, and precise characterization of the trusted-storage
normal-world command vocabulary. No live storage write, flash, reboot, or biometric
operation. No new software matcher; Route B (raw Normal World sensor data) is ruled
out by primary-source evidence, independently confirmed.

## 1. Baseline and CI

- Branch cs/pwn-finger-final at fc1c40e1 (ChatGPT implementation baseline), clean
  relative to origin. Latest release-preflight CI run 49358246563: success (2m18s).
- Live device reconciled over ZeroTier SSH root@10.11.12.99:
  boot_id cc2d508c-447a-4f7c-9395-f2318373fed5, kernel 4.14.253-g73727632c863-dirty
  #6 aarch64, glibc 2.42. QBT2000 sensor polling confirmed live
  (fps_qbt2000_work_func_debug tz:1). /dev/tzdev 247:0, /dev/tziwsock 246:0,
  /dev/qbt2000_fd 237:0, /dev/qbt2000_ipc 237:1, all root:root 0600.
- /tee directory not present in running namespace (vendor partition unmounted); the
  signed fingerprint trustlet remains at /dev/sda26:/tee/...46494e474502 per the
  established inventory. No secure-state mutation performed.

## 2. ChatGPT context refactor — validated (PASS)

### Build/lifecycle (Mac aarch64)
- tools/fingerprint/teegris-context-probe.c compiles clean with
  -std=c11 -O2 -Wall -Wextra -Werror.
- tests/pwn-finger/test_context_lifecycle.c and test_context_reply.c compile and
  pass against tools/fingerprint/teegris-context.h (the header must be on the
  include path via -Itools/fingerprint when compiling the tests).

### Build/lifecycle (native aarch64, the target)
- Copied probe source + header to the device, compiled with the same flags:
  ELF 64-bit LSB aarch64, dynamically linked, interpreter
  /lib/ld-linux-aarch64.so.1, NEEDED libc.so.6 ONLY (zero Bionic/Android deps).
- ./context-probe-new --context-only result (current boot):
  stage=initialize_context result=0x00000000 origin=3 fingerprint_ready=false
  stage=finalize_context   result=0x00000000 origin=3 fingerprint_ready=false
  EXIT=0. Identical to the source-defined prior behavior; no refactor regression.

### ABI correctness of valid_reply() size expectations (proven)
Pinned kernel source /root/usbc-kernel-candidate/drivers/misc/tzdev/teec/iw_messages.h:
- struct cmd_reply = cmd_request(8B) + result(4B) + origin(4B) = 16 bytes.
- struct cmd_reply_initialize_context = cmd_reply(16B) + ctx_id(4B) + group_id(4B)
  = 24 bytes.
- struct cmd_reply_finalize_context = cmd_reply(16B) = 16 bytes.
- Command ids: CMD_INITIALIZE_CONTEXT=1 -> CMD_REPLY_INITIALIZE_CONTEXT=12;
  CMD_FINALIZE_CONTEXT=2 -> CMD_REPLY_FINALIZE_CONTEXT=13;
  CMD_PREPARE_SESSION=4 -> CMD_REPLY_PREPARE_SESSION=14.
Therefore valid_reply(..., expected_size = finalize ? 16u : 24u, req.cmd + 11u, ...)
is exactly correct. The NEW/ACTIVE/FINALIZED/UNCERTAIN state machine, the
"no implicit retry after an uncertain exchange" rule, and the caller-owned
transport lifetime are all consistent with the documented ABI. No defect found.

## 3. Trusted-storage normal-world command vocabulary (characterized)

Static inspection of the byte-identical (DTK9==EFUL1) shipped tzdaemon normal-world
service (G975FXXSEFUL1-analysis/vendor-extracted/bin_tzdaemon, 59152 B). This is
reverse-documentation of the shipped normal-world service interface, NOT a recovered
secure-world wire contract.

### Storage backing command set (strings, complete)
- TS_CMD_WRITE_DATA
- TS_CMD_OVERWRITE_DATA
- TS_CMD_READ_DATA
- TS_CMD_TRUNCATE_DATA
- TS_CMD_READ_OBJ_LIST
- TS_CMD_DELETE_OBJECT
- TS_CMD_DELETE_STORAGE
- TS_CMD_WRITE_OBJ_LIST

### TUI requests
- CMD_TZDAEMON_REQUEST_TUI_START / GET_RESOLUTION / RESOURCE / STOP

### Two-sided loop and framing
- TEEC_InvokeCommand(CMD_WAIT_TEE_REQUEST) + TEEC_InvokeCommand(CMD_SEND_TEE_RESPONSE)
  over a GP session to the "Storage owner" UUID.
- init_fb / deinit_fb framing primitives ("Failed to init_fb/deinit_fb").
- Backing paths /data/vendor/tee/srt (runtime) and /mnt/vendor/efs/tee/srt (EFS).
- Metadata handling ("Storage metadata offset", "Metadata %s length: %u").

### Dynamic symbol surface
- GP TEEC_* (InitializeContext, OpenSession, InvokeCommand, CloseSession,
  FinalizeContext, Allocate/ReleaseSharedMemory) + TEECS_GetSessionId/TEECS_SetCryptoClk.
- Internal iwd_* socket helpers (iwd_socket/connect/listen/accept/send/recv/get/set-
  sockopt). libuuid (uuid_parse/unparse), liblog, libc/libdl. No TEECS_OpenSession
  TA-image loader; tzdaemon opens the storage owner via ordinary GP OpenSession.

## 4. What remains the exact external dependency (BLOCKED_STORAGE_ABI)

The normal-world command NAMES and the service structure are now fully characterized,
but the following are NOT recoverable from the shipped binaries alone and are the
version-specific contract the secure world enforces:

1. The binary framing wire format exchanged with the SST storage driver TA
   (init_fb/deinit_fb struct field offsets, sizes, endianness, header/payload layout).
2. The storage metadata layout (offsets, ownership, interleaving, sequence/version).
3. Rollback/anti-replay counter semantics and their update/durability ordering.
4. The authorized native service identity/provisioning the secure world requires
   (whether tzdaemon's real process identity, a credential, or a signed component).

Blindly inferring these and connecting the result to the live secure store is the
forbidden unsupported experiment (a fresh REE directory is NOT secure-world isolation,
and startup against an empty directory can mutate global TEE/provisioning state). The
integration-request.md prepared for Samsung remains the owner-submitted intake for the
exact contract. Until it is answered, no native trusted-storage service can be
legitimately connected, so the fingerprint TA cannot be reached and physical
enrollment/unlock remain BLOCKED.

## 5. Fail-closed broker / PIN fallback re-verified (PASS, offline + source)

- security_provider.unlock_biometric() hard-fails closed (never mutates lock state).
- api.py denies security/unlock-biometric unconditionally, denies
  fingerprint/biometrics with unlock=True, and re-checks allowlists independently.
- Independent scrypt PIN fallback path (verify_as=pin, fallback_pin_* verifiers)
  remains intact and distinct from any biometric result.
- Full offline suite green (see tests below).

## 6. Tests actually executed this session

- python3 -m pytest -q tests/pwn-finger/ : 15 passed
- python3 -m pytest -q tests/pwnage110000/test_security_provider_pin_fallback.py
  tests/v086/test_lock_security.py tests/perf02/test_lock_state.py : 18 passed
- python3 tests/pwnage_a80/test_a80_lockscreen.py : ALL PASS
- python3 tests/pwnage_a84/test_a84_security_presets.py : ALL PASS
- C compile (-Werror) + run: teegris-context-probe.c, test_context_lifecycle.c,
  test_context_reply.c : all PASS (Mac + native aarch64 compile; lifecycle/reply run)
- python3 -m py_compile on fingerprint_provider.py/security_provider.py/api.py : OK
- node --check on pwange45000-settings.js and lockscreen-auth.js : OK
- git diff --check : clean

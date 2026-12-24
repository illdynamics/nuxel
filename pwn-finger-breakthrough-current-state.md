# PWN FINGER BREAKTHROUGH — current state

Date: 2026-12-14. Branch: cs/pwn-finger-breakthrough (base 7d83af16,
= latest cs/pwn-finger-final). No merge into main, no version bump, no release.

## Headline

Prior "BLOCKED_STORAGE_ABI is an undocumented external Samsung contract" is
REVISED. The normal-world trusted-storage service (tzdaemon), secure-driver
loader (tzts_daemon), GP client (libteecl) and inter-world transport (libiwt)
are fully characterized and portable. The secure-world TAs remain Samsung-signed
and are loaded/authorized by Secure World itself. Both a minimal-Bionic reference
(Route B) and a full glibc reimplementation (Route A) are now technically open.
Zero biometric enroll/unlock still; no secure-state mutation performed.

## Device (as observed, read-only, this session)

- boot_id cc2d508c (same as last documented reconcilation), uptime ~44min at connect.
- kernel 4.14.253-g73727632c863-dirty #6 aarch64, glibc 2.42, gcc+clang present.
- /dev/tzdev 247:0, /dev/tziwsock 246:0, /dev/qbt2000_fd/ipc 237:0/1 (root:root 0600).
- /mnt/vendor/efs (part /dev/sda3) mounted ro at /mnt/vendor/efs/tee/srt.
- srt contains GATEKEEPER + VLTKDV storage owners with obj_info/obj_attr/data_chunk.
- Load avg high (14.4) — heavy build/runtime activity present; note for tests.
- No tzdaemon/tzts_daemon running (only qbt irq/kernel threads).

## Offline code/test state (unchanged from base, all still green by prior report)

- Native probe (tools/fingerprint/teegris-context-probe.c) proven: context
  init/finalize 0x00000000 origin 3; prepare returns TEEC_ERROR_BUSY 0xffff000d
  origin 3 "Trusted storage is not ready" (expected with no storage service).
- Fail-closed provider (services/nuxel-bridge/src/fingerprint_provider.py):
  ready/enrolled/match/delete/unlock all False; PIN fallback authoritative.
- Test suites (15 pwn-finger + 18 pin/v086/perf02 + A80 + A84 + C lifecycle +
  syntax/diff) green as of last run; scheduled re-run below.

## New evidence + implementation (this session)

- Full GP TEEC + TEECS wire ABI recovered from on-device GPL kernel headers.
- tzdaemon/tzts_daemon/libteecl/libiwt dependency closure enumerated (tiny).
- On-disk srt framing decoded: SO magic 0xd3bdfb02, length-prefixed journals,
  obj_info/obj_attr/data_chunk layout, version field 0x03.
- SO magic constant confirmed in tzdaemon disassembly (movz #0xfb02; movk #0xd3bd).
- tzts_daemon reverse-engineered: simple loop over /vendor/tee/driver/* loading
  each signed driver TA via TEECS_OpenSession + crypto-clock set. EFUL1 (Android 11)
  driver-TA UUID suffixes identified (SST=...00535453540b, VLTKDV=...564c544b4456,
  Sboxdv, MSTmst), which differ from DTK9 and are the correct cohort for the
  live EFUL1 bootloader.
- NEW native code (Route A): teegris-client.{c,h} (GP TEEC/TEECS over glibc,
  incl. signed-TA image loader path) + tzts-loader.c (tzts_daemon port).
- ABI conformance + TA-filename-UUID tests pass OFFLINE and NATIVELY on the
  target device (aarch64 glibc 2.42); loader NEEDED = libc.so.6 only.

## Next actions (in order)

1. DONE: Bionic dependency inventory (Route B) recorded.
2. DONE: native client + tzts_daemon port + ABI/UUID tests (offline + native build).
3. Remaining: native tzdaemon (trusted-storage relay) port OR original-Bionic
   runtime; either needs the exact SST TS_CMD command IDs (still reverse-eng
   territory) - prefer original tzdaemon to avoid reimplementing live-store framing.
4. Isolated owner-approved deploy: vendor mount + driver-load + storage-ready
   observation (G4). No live storage mutation without approval + snapshot.
5. Fingerprint TA session + enrollment issuer (G5), broker (G6), physical (G7).

## Operational constraints (preserved)

NetworkManager/ZeroTier/mobile/Wi-Fi/hotspot/default routes/SSH/lockscreen PIN all
preserved. No reboot, no flash, no storage-reset, no credential mutation, no
secrets in logs/Git. Owner PIN is fallback-only and is never hardcoded,
committed, or logged.

## Follow-up review — transport versus storage contract

The native client and loader are experimental. Native compilation and struct tests
do not establish live driver acceptance, invocation behavior, or a full storage ABI.
The remaining SST command IDs, framing/semantics, durable recovery and legitimate
service authorization are not established by the attached evidence. The stock
startup ordering also needs reconciliation; do not assume loading every driver
before storage startup is correct. The live vendor inventory previously identified
DTK9, not EFUL1; a matching bootloader name alone is not a matched vendor image.

## Initialization-order reconciliation (section 7) — RESOLVED

The original version-matched teegris_v3.rc (EFUL1 vendor image, byte-identical
across two independent recoveries) is authoritative: tzdaemon (trusted-storage
relay) starts FIRST and reports vendor.tzdaemon Ready, THEN tzts_daemon
(secure-driver loader) starts SECOND. The earlier "driver loader before
storage" note was an unsupported guess and is corrected. Storage readiness is
the gate (vendor.tzdaemon Ready) that unlocks vendor.TEEGRIS.loaded, the
/proc/iccc_ready SWd handshake, and only then the driver-loader stage and
fingerprint TA availability. See
evidence/pwn-finger-breakthrough/20261214-teegris-init-order-resolution.md.

The new synthetic-only storage transaction fixture exercises bounded staging,
commit/abort, zero-fill, stale-generation rejection and range checks in memory.
Its generation is NOT a secure rollback counter. It has no device, filesystem,
credential, authentication or Samsung wire interface. It cannot provide readiness.
Client guards now reject unsupported session-open operations and memory parameters,
preserve prepare failure origin, release temporary registration on prepare failure,
and invalidate a session on malformed invocation replies. Full client and loader
compilation and rejection tests have been added to CI; the loader is not run there.
See pwn-finger-breakthrough-relay-qualification.md for the precise remaining gates.

## UPDATE — 2026-12-14 (night, native BAuth invoke breakthrough)

### NEW verified milestone: native glibc client invokes the FINGERPRINT TA

The native glibc client (`teegris-client.c`) previously opened the fingerprint
TA session (origin 4) but its `tg_invoke_command` rejected every memory
reference, so the BAuth TCI (a shared-memory-backed control buffer) could not be
sent. Two gaps are now closed and verified LIVE against the running reference
runtime (tzdaemon + tzts_daemon loaded, fingerprint TA reachable, secure EFS
read-only):

1. **Memory-reference marshalling** — PARTIAL/WHOLE references serialize to the
   wire `shared_buffer_description {offset,size,id}` (PARTIAL_* normalized to
   TEMP_* per `drivers/misc/tzdev/teec/session.c`).
2. **`tg_grant_shared_memory_rights()`** — sends `CMD_SET_SHMEM_RIGHTS` over the
   context socket after registering the TCI region (mirrors kernel
   `TEEC_RegisterSharedMemory`). Before this, the Secure World rejected the
   invoke with `iwshmem_mmap ... errno 13` / "Failed to decode parameters".

Result (verbatim):
```
bauth_open result=0x00000000 origin=4          # TG_ORIGIN_TRUSTED_APP
bauth_prepare(opcode=1) result=0x00000000 origin=4
BAUTH TA status=0x00000000 out1=0x8 status2=0x00000000
```
Secure World: `FINGERPRINT commandId : 1`, `Returning 0`. Opcodes 0/3/4 return
TA status 0x33 (51). Therefore `BAUTH_OP_CODE_FIRST_CALL == 1` is verified.

### What this is NOT
Prepare (BAUTH_OP_CODE_FIRST_CALL) is a non-mutating control handshake. It is
NOT enrollment, identification, a match, or an unlock, and no biometric result
was produced. No protected storage was written (secure EFS stayed read-only).
The full BAUTH opcode enum (SEND_STOREPATH, GET_AUTH_ID, SAVE_SECAUTH_ID, ...)
and the enroll/identify parameter + Gatekeeper `hw_auth_token_t` contracts are
still being reverse-engineered and are NOT yet issued live.

### Regression/build status (new)
- 7/7 native C fingerprint tests PASS on-device (strict C11 -Werror; UBSan
  PASS). ASan is unavailable on this aarch64 device (fixed 0x040000000000
  shadow mmap fails; UBSan covers the suite).
- 33 Python + 26 JS/A80/A84 regression tests PASS on the Mac.
- 3 commits pushed to cs/pwn-finger-breakthrough (2bd850c6, 7ad64af4, 3d4d7f92).

### Next
- Reverse-engineer the Gatekeeper `hw_auth_token_t` issuance + `BAuth_Enroll_*`
  parameter layout (autonomous).
- Owner gate: legitimate PIN-derived enrollment authorization for physical
  enrollment; safe-deploy approval before any storage-affecting operation.

## UPDATE — 2026-12-14 (later night, Gatekeeper chain characterized)

### Priority-1 reference runtime qualification (this session, read-only)

The original tzdaemon + tzts_daemon + propcore remain running and healthy
(boot_id cc2d508c unchanged). Secure EFS (`/dev/sda3`) is bind-mounted READ-ONLY
at both `/mnt/vendor/efs` and inside the compatibility chroot. ZeroTier ONLINE,
SSH functional, RAM ~5.6 GiB available. Three observations recorded, matching
the already-documented concerns in physical-acceptance.md:

- All three compatibility processes run as `root` (the stock teegris_v3.rc
  specifies `user system group system`). Not a security weaken, but not stock
  process identity; remains unqualified as a production service.
- The chroot shares `/dev`, `/proc`, `/sys`, `/usr`, `/lib64`, `/lib`, `/etc`
  as bind-mounts — a convenience chroot, not a security sandbox (as already
  flagged). Read-only EFS does not by itself isolate all Secure-World state.
- `libteecl` / Bionic runtime remain the normal-world load path; the runtime is
  still a hybrid, not a fully native userspace implementation.

### Priority-2 Gatekeeper chain — now precisely characterized

Reverse-engineering (non-mutating, owner's own firmware + GPL headers) now
replaces the vague "Gatekeeper dependency" with concrete evidence, in
`evidence/pwn-finger-breakthrough/20261214-gatekeeper-auth-chain-live.md`:

- `BAuthService::enroll(hw_auth_token_t*)` copies a 69-byte AOSP
  `hw_auth_token_t` into the TCI (BAuth_Enroll_Init token buffer, <=256 B) and
  sends it verbatim to the fingerprint TA; no normal-world HMAC validation.
- `BAuth_Enroll_Init` TCI layout confirmed at instruction level (command=2,
  token@0x10, params@0x110/0x114, store_path@0x118).
- `update_sid` chain: GET_AUTH_ID -> send_hat_hmackey -> BAuth_Hat_OP ->
  BAuth_GetK_From_KM, i.e. the SID/auth-token key is brokered via KeyMaster.
- Stock normal-world Gatekeeper/KeyMaster on this image are SOFTWARE
  (gatekeeperd links no libteecl; libsoftkeymasterdevice/libsec_ode_keymaster
  are software), while the Secure World separately carries Samsung-signed
  GATEKE / KEYMST / SKM TAs. The exact binding of the fingerprint TA's token
  HMAC secret is the remaining RE target and must not be guessed.

Unchanged and authoritative: a genuine enrollment requires a genuine HMAC'd
token minted after the owner privately verifies their credential through a
legitimate owner-authentication interface. Nuxel's independent PIN (scrypt
verifier) does NOT automatically supply Samsung hardware-backed authorization.
No token was forged, no PIN collected, no secure state mutated.

### Offline preflight re-run (this session)

Full offline CI-parity regression re-run against current HEAD f9504b84:
7/7 native C tests PASS on-device in both plain and UBSan builds; build-only
targets compile clean; 33 Python + A80/A84 + JS pin-verify PASS on the Mac;
git diff --check clean. ASan still unavailable on-device (documented
shadow-memory limitation). See
`evidence/pwn-finger-breakthrough/20261214-offline-preflight-rerun.md`.

## UPDATE — 2026-12-14 (later night, deployed-provider fail-closed gap closed)

The DEPLOYED bridge at /usr/lib/nuxel/nuxel-bridge/fingerprint_provider.py was an
OLDER, materially less-secure revision (sha256 a6fe163c…): it executed a probe
binary and trusted its "healthy" stdout, read a legacy Vault metadata record as
`enrolled` (fabricating slot inventory), and implemented a metadata-only
enrollment ceremony reporting `enrolled=True` — all explicitly prohibited by this
mission. The source tree already hardens all four; only the on-device deployment
lagged.

Resolution (normal-world only, no secure-store/credential/reboot/flash): backed up
the deployed file, deployed the fail-closed source revision
(sha256 b5d22e62…), py_compile-checked, restarted nuxel-bridge.service, and
verified live: status ready/enrolled/all-*-supported = False (BLOCKED_NATIVE_BACKEND),
enroll/test/delete all fail closed, PIN/pattern fallback intact (failures 0).
See evidence/pwn-finger-breakthrough/20261214-fail-closed-provider-deploy.md.

## UPDATE — 2026-12-14 (night, enrollment-authorization gate resolved)

### Decisive finding: physical enrollment requires a genuine Gatekeeper token

Non-mutating reverse-engineering of the owner's own FINGERPRINT TA image
(SEC3-wrapped ELF, not fully encrypted) recovered the verbatim diagnostic
strings that settle the enrollment-authorization question definitively:

- `GetKey Failed to connect to gatekeeper` / `dev://gatekeeper_driver`
- `CreateAuthToken GetKey fail` / `CreateAuthToken sid is 0`
- `AuthToken HMAC Fail!!` / `IntegrityCheckAuthToken HMAC Fail!!`
- `IntegrityCheckAuthToken memcmp not match`
- `ctx->preEnrollChallenge.challenge != hat->challenge`

The FINGERPRINT TA binds enrollment/authentication to a standard 69-byte
`hw_auth_token_t` whose HMAC key is minted/held only in the Secure World: it
opens `dev://gatekeeper_driver`, calls `GetKey` on the GATEKE TA, then
`CreateAuthToken`/`IntegrityCheckAuthToken` (HMAC + challenge/SID `memcmp`).
No normal-world path can fabricate a valid token. A token from another
challenge or SID is rejected.

Additionally recovered from the GATEKE TA image: standard AOSP H/W Gatekeeper
(`gk_invoke_enroll`, `gk_invoke_verify`, `gk_enroll`, `gk_verify`,
`hal_pwd_hmac`, `TEES_DeriveKeyKDF`, connects to `KEYMST` and registers as a
driver via `SEC_FRgk_drv_open`/`gk_reg_drv`). The 4 existing GATEKE SID records
(`/mnt/vendor/efs/tee/srt/...GATEKE.../2147483648/*`) are a legitimate SID
anchor observed read-only (names/sizes only).

### Consequence and remaining gate

- Enrollment now has a single, precise blocker: a legitimate Gatekeeper
  normal-world client (libteecl-based gatekeeperd equivalent) must (a) register
  the GATEKE TA as a Secure-World driver, (b) privately verify the owner PIN,
  and (c) mint a real `hw_auth_token_t` for `BAuth_Enroll_Init`. This is
  security-sensitive and storage-affecting, so it requires owner approval.
- Nuxel's independent scrypt PIN remains a separate credential and is not a
  substitute for the Gatekeeper authority.
- See evidence/pwn-finger-breakthrough/20261214-enrollment-authorization-gate.md
  and tools/fingerprint/bauth/BAUTH-API.md.

### Compatibility runtime fix (this session)

The property-service stub (propcore.c) carried a spurious 4-byte `serial` field
that shifted every property name/value by four bytes (logged "or.tzdaemon"
instead of "vendor.tzdaemon"). Fixed: prop_msg now matches the AOSP wire ABI
(cmd+name+value, 128 bytes, `_Static_assert`-locked), SET frames are validated
(cmd/name/value bounds + NUL-termination) and only well-formed frames get
PROP_SUCCESS. Added an offline ABI/validation regression and compile-only CI
hook. The running reference runtime was NOT restarted (redeployment is a
separate owner-gated step); the fix is committed and offline-verified.

## UPDATE — 2026-12-14 (night, GATEKE Gatekeeper TA deployed + reachable)

### Decisive deployment gap closed

The enrollment authorization chain's single precise blocker was not a missing
token primitive but a MISSING RUNTIME COMPONENT. The reference chroot
`/vendor/tee/` contained ONLY the FINGERPRINT TA (46494e474502); the GATEKE
(Gatekeeper), KEYMST (KeyMaster), SKM, VLTKPR, STIMER, PRVTEE, SSUPCA, PROCA and
ROOT Secure-World APP TAs were absent, even though they exist unchanged in the
owner's version-matched `G975FXXSEFUL1` vendor image. Therefore the FINGERPRINT
TA's `dev://gatekeeper_driver` / `GetKey` could never be satisfied.

Resolution (normal-world file placement only, no patch, no secure-EFS write):

1. Read-only debugfs inventory of `/tee`: 23 APP TAs (sizes recorded).
2. Extracted all 23 from the EFUL1 vendor image (sizes byte-exact).
3. Snapshotted the chroot /vendor/tee (tee.bak-20261214T222423) and deployed the
   22 missing TAs (FINGE already present, md5 4ef21a10... byte-identical).
4. New tools/fingerprint/gatekeeper/gk-probe.c (non-mutating session open only).

Live result (native glibc client, /dev/tziwsock):

```
gk_initialize_context result=0x00000000
gk_open_session result=0x00000000 origin=4        (TG_ORIGIN_TRUSTED_APP)
```

tzdaemon: `Found file://vendor/tee/...474154454b45 size:19917`.
Secure World (dmesg, per open): `SW> [gatekeeper] TEEGRIS H/W Gatekeeper TA
version : 3.500` + `SW> [TEEgris:SCrypto] SCrypto 2.4 FIPS approved mode`.

This is the GATEKE TA's TA_OpenSessionEntryPoint (gk_reg_drv -> TEES_RegisterDriver
-> dev://gatekeeper_driver) executing. It is NOT token minting, PIN verification,
enrollment, or any biometric result.

### Gatekeeper vendor HAL identified (legitimate integration target)

`/vendor/lib64/hw/gatekeeper.exynos9820.so` links libteecl.so and drives GATEKE
via TEECS_OpenSession + TEEC_InvokeCommand. Recovered command protocol:
- Enroll: TEEC_InvokeCommand(cmd_id=0) with 0x5557 command magic.
- Verify:  TEEC_InvokeCommand(cmd_id=1) with 0x557 command magic.
- 1040-byte command shared-memory buffer + pwd/pwd-handle buffers.

This matches GATEKE's disassembly exactly and identifies the legitimate client to
reimplement natively. The stock system/binary gatekeeperd is SOFTWARE (no
libteecl) and is NOT a substitute (its software-minted token HMAC would not match
the GATEKE Secure-World key).

### Remaining gate (unchanged, owner-gated)

A genuine hw_auth_token_t must still be minted by GATEKE after the owner privately
verifies their PIN through the legitimate gk_verify path. gk_verify/gk_enroll are
storage-affecting (fail counter + SID) and require owner approval + private PIN
entry. No enroll/verify was issued; no PIN collected; no token minted.

See evidence/pwn-finger-breakthrough/20261214-gatekeeper-ta-deployment-gap.md,
20261214-gateke-session-live.md, 20261214-gateke-command-abi.md,
20261214-gatekeeper-vendor-hal.md.

## UPDATE — 2026-12-14 (final door, Gatekeeper wire format corrected + shared-buffer framing)

### CI blocker fixed (authentic, verified)

The offline-preflight CI (GitHub Actions, Ubuntu 24.04) was FAILING at compile
time: `tools/fingerprint/teecompat/propcore.c:177` ignored the `write()` return
value under `_FORTIFY_SOURCE` + `-Werror=unused-result`. Prior "all green"
reports predated this build environment. Fixed by honoring the reply write and
logging `strerror(errno)` on failure (commit 9188b091). Verified natively
(aarch64 glibc 2.42): propcore + gk-probe + bauth compile clean under
`-std=c11 -O2 -Wall -Wextra -Werror`; all 10 native C tests PASS in plain and
UBSan modes; 34 Python + JS/A80/A84 checks PASS on macOS.

### Gatekeeper wire model corrected (authoritative disassembly)

Reverse-engineered `/vendor/lib64/hw/gatekeeper.exynos9820.so` (19520 B,
recovered read-only via debugfs from /dev/sda26) and the GATEKE TA inner ELF
(SEC3-wrapped, inner ELF at file offset 8). Two corrections:

1. `0x5557` / `0x557` are the GP TEEC **paramTypes** (invoke arg w2), NOT a
   command magic in shared memory. Invoke cmd_id (w1) is 0=enroll / 1=verify.
2. Command buffer sizes: enroll params[0]=0x410 (1040), verify=0x419 (1049);
   params[1] validated size = 0x3a (58). HAL shared buffers: cmd=0x438 (1080),
   pwd_handle=0x40 (64), pwd=0x80 (128). Enroll header: cmd[0]=uid,
   cmd[4..12]=0x00000400FFFFFFFF. Response: 69-byte hw_auth_token_t (verify) /
   enrolled handle (enroll).

Implemented the corrected constants + 3-buffer shared-memory framing in
gatekeeper.{c,h} (alloc/register/grant on open, zero pwd on close, challenge
parameter added to gk_verify) with offline structural tests (commit 6c9d5b0b).
Live enroll/verify is STILL not issued: the byte-exact Samsung-tzdev SizedBuffer
request serialization diverges from upstream AOSP (user_id at offset 0 vs 4;
SizedBuffers carried as separate params) and is not yet byte-confirmed, so it
is not guessed. See
evidence/pwn-finger-breakthrough/20261214-gatekeeper-wire-format-precise.md.

### Unchanged

No enroll/verify/PIN/token was issued; no secure state mutated; provider stays
fail-closed; PIN fallback authoritative; ZeroTier/SSH/network preserved.

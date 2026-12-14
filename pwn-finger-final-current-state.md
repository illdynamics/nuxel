> Latest continuation: [2026-12-14 storage investigation](evidence/pwn-finger-final-20261214-storage/findings.md).
> Real enrollment/unlock remains BLOCKED; exact OEM integration request prepared.
> Current-boot startup verified passively; no preparation retry or storage write.
> A80 is now fixed and passing. Candidate changes are staged, NOT activated live.

# PWN FINGER FINAL — current state and forensic handoff
Audit date: 2026-12-13. Target: Samsung Galaxy S10+ SM-G975F / beyond2lte, Exynos 9820, aarch64 Fedora/Nuxel. Branch: cs/pwn-finger-final. Base: main 122f48d1cfc6ac2787bf14fdcdfb71334e24bf6f (v0.9.73-beta, PR #125, 2026-12-11). First hardening commit: 8b63f4c7a1fbe97f84cc5a025c78cad6272ba9c2.

## Evidence standard
Repository source, historical live evidence, and current physical evidence are separate. No phone was connected, no kernel was built, no phone was flashed/rebooted, and no real biometric was enrolled or verified during this preparation. No local Git checkout was possible (GitHub DNS inaccessible in execution sandbox); changes were made through the authenticated GitHub connector. No local test run is claimed. CI must qualify the candidate; tests cannot prove a genuine match. The Nov 22 audit's heuristic 24/100 engineering-groundwork score is historical only (0 physical authentication); do not assign a fresh percentage without a measured baseline.

## Repository/branch inventory
The main Git tree contained 24,991 entries, non-truncated. Two branch pages listed 159 branch names in total (including concurrent PWN branches); no branch matched the dedicated fingerprint name search before creation. Open PR list at inspection: #126 cs/pwn-cam-final and #123 release/v0.9.71-beta. Camera PR contains camera-only changes; release compare has one-line edits in auth/lockscreen/API, not a fingerprint adapter. Subsequent parallel branches were checked separately. Do not merge unrelated camera, NFC, GNSS, SSP, radio, performance or release history into this branch.
- cs/ssp (21 ahead / 474 behind), ds/ssp (6 / 474), cs/cam (13 / 474): compare reports the historical fingerprint audit as added relative to merge-base, but its blob a497fc1cedab7f13a7b9949489778445aa62af0b is already identical in main. cs/ssp and main also share the prompt ZIP blob ea271e1292fb44b1cbba779ab21224c28fb2440b. These are historical work products, not a working matcher. No duplicate merge.
- feat/ssp (1 / 476), ds/cam (7 / 474), feat/cam (1 / 477), feat/nfc (1 / 478): no fingerprint-named changed files in comparison. cs/perf03-fix-pin2pattern and feature/v0.8.7-beta-live-fixes are already ancestors (0 ahead).
- nuxel/p08-live-userspace-hardware-integration, nuxel/r32-privacy-permission-manager, nuxel/r36-security-auditor, nuxel/r51-threat-model-enforcement-proof: inspected comparison, no fingerprint provider changes. restore/known-good-20261202, fix/last-fixes, multifix and feature/pwnage-43000-final have zero ahead.
- backup/pre-restore-20261202: 11 ahead / 464 behind; old lockscreen UX changes and unrelated Amp docs, not a real fingerprint implementation; old bare credential submission would regress main's explicit PIN fallback. Do not restore wholesale.
- cs/pwn-gnss-final, cs/pwn-nfc-final, cs/pwn-sens-final and cs/pwn-cam-final: inspected changed-file lists; no dedicated fingerprint backend. Feature branches can change after this snapshot. Agent must run full git ancestry and path-level inspection across all remote refs (including ambiguous names and renamed files) to close residual branch-discovery risk; API compare file lists may be incomplete on large changes. This is a targeted audit, not a proof of every path on every stale branch.

## Hardware and kernel evidence
Historical diagnostic diagnostics/pwnage-91000/hardware/fingerprint-live.txt shows root:root 0600 char devices /dev/qbt2000_fd and /dev/qbt2000_ipc (237:0 and 237:1 in that boot), sysfs /sys/class/fingerprint/fingerprint, name QBT2000, vendor QCOM, type_check 7, position 13.77,0.00,9.00,4.00,14.80,14.80,13.00,13.00,5.00; FP_SPICLK 25000000; adm=1; fps_qbt2000 log tz:1, ldo:0, ipc:0, wuhb:0. These prove historical detection/driver exposure, NOT capture, a secure session, TA acceptance or authentication. Never assume major/minor values are stable. Do not use sysfs counters or touch events as match evidence. Read current kernel config and pinned source; checked tracked nuxel-all.fragment, live-required.config and defconfig for QBT/TEE-related uppercase names with no explicit matches; effective config and vendor defaults remain to be verified. No BOOT/DT modification was performed.
Device info: legacy v1 boot, page 2048, A-only, Heimdall/TWRP; not fastboot. See device/s10plus/deviceinfo, kernel/s10plus, docs/pwnage-89000/evidence/20261107T135556Z/baseline/system/fingerprint.txt, and historical bootloop recovery evidence. The Nov 22 archive audit refers to pinned Linux4 f7194c1d15eded1c2a1a4dc63825b26103435cc0; verify current pin and live build, not historical assumptions.

## Secure-world blocker
QBT2000 is ultrasonic, not a generic USB scanner. Normal-world kernel nodes are insufficient: trusted acquisition, feature extraction, match, slot inventory, deletion and template storage are expected inside an accepted OEM-signed TEEGris TA. Main contains no verified native TA client or evidence of genuine secure enrollment. Historical report pwn-finger/NUXEL_FINGERPRINT_AUDIT_2026-11-22.md flags startup.tzar/libtzld.so integrity questions; original evidence was missing from that snapshot. User calls this TPP; exact component/error must be identified from fresh evidence rather than assuming a specific protection mechanism. Do not patch signature checks, downgrade security, forge attestations or use signing bypasses. Resolve genuine version/provenance/dependency/ABI problems with accepted compatible components; an unavailable required signed artifact is an external dependency, not an engineering success. Native Linux runtime only; no Android HAL/Binder/framework dependency. No private templates or biometric material copied into normal-world files or Git.

## Current code map (before hardening)
- services/nuxel-bridge/src/fingerprint_provider.py: _sensor() probes hardware; _ta() formerly executed an environment-selected probe and interpreted a substring as health. status() inferred READY from sensor + executable + text while enroll/test explicitly had ta_enroll_not_implemented/ta_match_not_implemented. Legacy Vault-HMAC record authenticated metadata, not a template; synthetic edge touches and optional tokens let metadata look like enrollment. delete previously claimed success on metadata removal.
- services/nuxel-bridge/src/security_provider.py: authoritative lock state, PIN/pattern fallback, lockout, mode selection, cached fingerprint status refreshed asynchronously (~60 s). Biometric mode requires fallback verifier. Before fix, unlock_biometric accepted ordinary dictionary flags; set_biometric accepted caller enrollment and rejected disabling when provider unavailable. Generic handler exposed a result-bearing verb. Existing PIN regression coverage in tests/pwnage110000/test_security_provider_pin_fallback.py must remain green.
- services/nuxel-bridge/src/api.py: privileged HTTP bridge dispatch, fingerprint/biometrics aliases, historical owner allowlist had gaps and a direct result forwarding path; root service services/nuxel-bridge/systemd/nuxel-http-bridge.service is loopback-only, root, ProtectSystem=strict and uses writable /etc/nuxel/security and /var/lib/nuxel. Do not broaden sandbox or make device nodes public.
- pwa/nuxel-apps/settings/pwange45000-settings.js and index.html: status, Vault, enrollment and deletion UI. Former ceremony was touchscreen-generated, deletion UI ignored errors. pwa/nuxel-home/js/lockscreen-auth.js: existing artwork + PIN button; primarySurface selects PIN if not ready/enrolled/fallback; tryFingerprint uses RPC and panel-generation protection; polls ~1.5 s while panel active. Existing browser generation guard is insufficient for a future backend; server must enforce session cancellation and lock epoch.
- configs/nuxel/security/biometric-unlock.json: default disabled. tools/a80/fingerprint-enroll.py: historical simulated CLI; no actual enrollment. Historical assets pwn-finger/NUXEL_QBT2000_ULTIMATE_PROMPT_PACK_2026-11-22.zip (not unpacked here), assets/nuxel-fingerprint.png. Existing offline tests pwnage_a80, pwnage_a84, v086 and pwnage110000; historical audit notes some tests were already stale or missing jsdom. Do not assume baseline pass.

## Offline changes made
First commit closes the unfinished path before introducing a real matcher: no arbitrary probe execution, hardware metadata separate from real enrollment, ready/support flags false until a verified adapter exists, simulated ceremony and CLI refused, secure deletion refuses rather than claiming it occurred, public result-bearing unlock RPC denied, direct security provider result consumption refused without changing lock state/PIN counters, fingerprint-specific app identity allowlist, caller-provided enrollment true refused, disabling allowed without provider, malformed booleans rejected, Settings reports real refusal and disables unsupported actions. New negative regression tests tests/pwn-finger/test_fail_closed.py. Existing credential and lockscreen rendering code preserved; no intentional changes to other hardware or global release version.
The next commit adds this state, the execution plan and a PR preflight gate. Test execution is pending GitHub CI/local agent; new gate must be verified, along with full source-parity manifest, existing security tests and real-device regressions.

## Remaining work / release decision
1. Establish exact current TEE/TPP failure, verified device-specific signed artifact provenance and compatible native interface.
2. Implement actual native secure adapter and a least-privilege broker, owner-authorized enrollment/deletion, one-time operation/epoch-bound match consumption and authoritative lock transition; replace offline refusal only after security gates.
3. Integrate and package Settings, real enrollment progress, scanner UI, cancel/resume, fallback and cold-boot PIN-first policy; verify live deployment and reproducibility.
4. Run offline tests, owner enrollment and positive/negative hardware tests, reboot and suspend/resume, secure deletion/revocation, rollback and performance checks. Keep PIN active until all security prerequisites pass.
5. The hardware owner must physically enroll/touch and verify; agent cannot fabricate those events. If secure-world signing/availability prevents completion, leave device safely PIN-only, record exact evidence and external dependency, continue all independent engineering and report BLOCKED, never PASS. See pwn-finger-final-implementation-plan.md.

## 2026-12-13 continuation (live session, interrupted mission resumed)

### Live evidence gathered this session (read-only over ZeroTier SSH `root@10.11.12.99`)
- Kernel 4.14.253-g73727632c863-dirty #6; bootloader `G975FXXSEFUL1`; `androidboot.verifiedbootstate=orange`; `androidboot.wb.hs=0e03`; `androidboot.rp=14`.
- `CONFIG_TZDEV=y`, `CONFIG_TZDEV_DEPLOY_TZAR=y`, `CONFIG_SENSORS_QBT2000=y`; `/dev/tzdev` (247:0), `/dev/tziwsock` (246:0); `/dev/qbt2000_fd` (237:0), `/dev/qbt2000_ipc` (237:1); `/sys/class/fingerprint/fingerprint` = QBT2000/QCOM.
- `/proc/device-tree/qbt2000` (only `qcom,*` GPIO/pinctrl/position/modelinfo) + `/proc/device-tree/spi@10450000/qbtspi@0`.
- Rootfs is `/dev/sda31`; the *vendor* partition is `/dev/sda26` (ext2, label "vendor"), the *product* partition `/dev/sda27`.
- **`/dev/sda26:/tee/00000000-0000-0000-0000-46494e474502` is the Samsung-signed TEEGris QBT2000 fingerprint trustlet**, `SEC3` format, 2,844,141 bytes, SHA-256 `6dde50a9…d028ca`. Its strings (`init_enroll_stub`, `tl_do_enroll_stub`, `TEES_SPIRead/Write/SDISetClockSpeed`, `BAUTH_OP_CODE_*`, `Sensor QBT2000`) prove the trustlet owns acquisition + enrollment + matching inside TrustZone. It links `libtzld64.so`, `libteesl.so`, `libtzsl.so` — TEE-side runtime libraries, not Linux userspace libs.
- Other `/tee/` trustlets present include PROCA (`SEC2`), mst_TA (`SEC2`), DEAD, etc.
- The only normal-world client for the trustlet on record is the stock `sborem` (RSA-integrity saver) and `tzdaemon` userspace loader — both **Android/Bionic ELF binaries** that depend on `keystorage.bin`, `/proc/<pid>/integrity/value`, SELinux `bauthserver_service`, and the vendor `/tee` RCT mount.

### Offline changes this session
- `services/nuxel-bridge/src/fingerprint_provider.py`: added read-only trustlet inventory (`/tee/...SEC3`, format + size, no hash to avoid keeping a reproducible secret path); state is now the truthful `BLOCKED_TEEGRIS_LOADER` when the trustlet exists, `BLOCKED_SECURE_PROVIDER` when it does not. `ready`, `enrolled`, `match_supported`, `deletion_supported`, `unlock_supported` are all `False` in both states.
- `tests/pwn-finger/test_fail_closed.py`: added `test_trustlet_inventory_is_diagnostic_not_readiness` (with fixture) — PASS.
- Offline suites (`tests/pwn-finger/test_fail_closed.py`, `tests/pwnage110000/test_security_provider_pin_fallback.py`): **12/12 PASS**.
- Evidence: `evidence/pwn-finger-final-20261213/tee-chain-findings.md` (findings + blocked option matrix).

### Decision
The TPP/TEEGris blocker is now root-caused to a precise external dependency: no legitimate native-Linux loader/client for the live Samsung trustlet exists, and the only normal-world client is an Android/Bionic binary set we are contractually forbidden to deploy or fake. We do **not** run a software matcher, do **not** deploy a fake HAL, do **not** patch the trustlet/signature check, and do **not** flash mismatched firmware. The correct owner-facing state is PIN-only with a truthful scanner card; the scanner artwork (`assets/nuxel-fingerprint.png`) is already wired into both the lockscreen and Settings.

## 2026-12-13 follow-up source review (supersedes earlier categorical root-cause claims)
See [pwn-finger-final-teegris-research.md](pwn-finger-final-teegris-research.md). The pinned Linux4 kernel embeds and deploys startup.tzar itself; exact live completion remains unverified. Separate REE client ABI, secure-world TA verification, caller authorization and trusted enrollment credential issuance. The prior assertion that only OEM-signed Android clients are possible is not established by the reported observations. A supported native client remains a hypothesis, not a proven solution. SEC3 inventory does not establish signature acceptance or secure session. Latest preflight for 99430cba: success (run 49156930803). No new hardware operation, test, flash or reboot performed in this review. PIN-only remains authoritative. Owner requests no reboot unless absolutely necessary because the phone provides internet connectivity; the updated implementation plan supersedes the earlier mandatory reboot instruction. No production code was changed by this research review.

## 2026-12-14 live native-client result (current authority)

See [native TEEGris findings](evidence/pwn-finger-final-20261214/native-teegris-findings.md).
Current-boot logs report kernel startup deployment complete. A native aarch64
glibc client successfully initializes and finalizes a TEE context using its own
identity. Fingerprint session preparation returns TEEC_ERROR_BUSY (0xffff000d),
origin 3, with secure-world log `Trusted storage is not ready`. This is the first
observed blocker; fingerprint TA acceptance and client authorization remain
unproven. The preceding categorical Android-loader/private-key conclusions are
superseded. No separate TPP-labeled error was observed.

Next requirement is the supported TEEGris 3.1 trusted-storage service integration
contract/implementation preserving existing storage, followed by the fingerprint
TA API and trusted enrollment issuer. No storage reset, identity impersonation,
private-command guessing, Android runtime, flash or reboot. Native context access
is proven; secure fingerprint enrollment/matching is not. Physical owner tests
remain BLOCKED, with zero claimed successful biometric unlocks.

The requested artwork was missing live (HTTP 404); it is now installed byte-exact
and served with HTTP 200, and included in the live payload manifest. Provider
status and Settings default corrections are committed source work, not an
activated biometric backend. Shared bridge was not restarted.

## 2026-12-14 storage continuation (latest authority)

Fetched prepared head 95e1ee59 without changing the owner's untracked prompt.
The phone is on a different boot from the prior experiment; same secure OS
3.1.0.0 / 6b39a86d and driver startup completion confirmed passively. No new
fingerprint preparation attempted. Read-only vendor metadata identifies an
older/rebuilt G975FXXS9DTK9 image, not a validated firmware pair. Requested packs
are missing on this workstation; owner location clarification remains pending.

PASS: 28 Python tests plus 9 state subtests; A80/A84; 10 browser PIN/mode tests;
C framing/build, native aarch64 glibc-only build, JS syntax, release assets and
796-file package parity. Additional PERF06 boot-packaging test fails identically
on main because its old manifest fixture is absent; not marked green.

Removed Vault calls from fingerprint status/refusals and dormant touchscreen
setup controls; retained artwork and fail-closed behavior. Candidate staged at
/root/nuxel-fingerprint-candidate-20261214-final; production activation/runtime
parity PENDING because shared bridge restart removes runtime state and live UI
files need reconciliation. Phone remained operational, unlocked at observation,
with existing credentials and networking untouched. No new live PIN submission.

BLOCKED: supported native storage contract/service, TA authorization, trusted
enrollment issuer, physical enrollment and unlock. Zero biometric attempts.
See the [prepared OEM request](evidence/pwn-finger-final-20261214-storage/integration-request.md).

## 2026-12-14 continuation (Mac workstation) — firmware recovered + storage ABI characterized

### Phase 2: firmware inputs RECOVERED
The prior "missing firmware" was a host mismatch (prior agent ran on dextronux).
This session runs on the Mac at /Users/wicked/x/nuxel-pwn-finger-final, where
the original inputs are all present and no transfer is needed:
- ~/x/nuxel/packs/SAMFW.COM_SM-G975F_TNL_G975FXXS9DTK9_fac (stock G975FXXS9DTK9 AP/BL/CP/CSC)
- ~/x/nuxel/packs/fp-extract (vendor.raw.img, product.raw.img, system.raw.img)
- ~/x/nuxel/packs/fp-fw (FINGERPRINT.tlbin SHA 6dde50a9…, vendor_dump.img, stock-tee/)
Proprietary artifacts remain outside Git. NIST CMVP #4577 (SCrypto 2.4, TEEGRIS 3.1,
Exynos9820 S10+) and #3606 corroborate the platform generation only, not the ABI.

### Phase 4: trusted-storage blocker re-characterized (new decisive evidence)
`teegris-context-probe.c` already proved native glibc context init/finalize
(result 0x00000000 origin 3). Fresh offline analysis of the live vendor binaries:

- libteecl.so (42,456 B, AArch64 DYN, NEEDED only liblog/libc(Bionic)/libdl) is a
  **normal-world, non-signed** GP TEE client library. It exports TEEC_* plus the
  Samsung storage extensions TEECS_OpenSession/OpenSession1/GetSessionId/
  SetCryptoClk/WaitTADeath(Ext), and the iwd_* socket transport. It opens
  /dev/tzdev directly and can receive an fd from tzdaemon via SCM_RIGHTS over
  /dev/socket/tz. Strings: "socket://root_task_iwd_sock", "/dev/tziwsock",
  "SOCK_SEQPACKET".
- tzdaemon (59,152 B) imports ONLY GP TEEC_* + TEECS_GetSessionId/SetCryptoClk,
  uuid_parse/unparse, ordinary libc (open/mkdir/fsync/mmap/ioctl), liblog/libdl.
  Strings: "Failed to initialize trusted storage", "init secure userland",
  "/data/vendor/tee/srt", "/mnt/vendor/efs/tee/srt", "TEEC_InvokeCommand(
  CMD_WAIT_TEE_REQUEST)", "TEEC_InvokeCommand(CMD_SEND_TEE_RESPONSE)",
  "UUID of the Storage owner". Source file tzdaemon_ts.c.
- Storage driver TAs in /vendor/tee/driver (SEC2/3-signed): Sboxdv, VLTKDV, SST,
  MSTmst; loaded by tzts_daemon via libiwt.
- Boot log shows Secure OS 3.1.0.0 + "SCrypto 2.4 FIPS approved mode" but ZERO
  trusted-storage startup: tzdaemon/tzts_daemon never run on Nuxel. Hence
  TEEC_ERROR_BUSY "Trusted storage is not ready" is the expected consequence of
  the absent storage service, not (on its own) a key/ABI-incompatibility proof.

Conclusion: transport, context, session-prepare and TA-loading are visible
normal-world code, reimplementable in glibc. The trusted-storage service is also
expressible in GP TEEC + TEECS + ordinary file I/O. The remaining blocker is the
**exact version-specific storage ABI** (driver-TA command set, storage metadata
layout, init/fb framing, rollback) which is undocumented, and whose blind
re-implementation against the owner's live secure store is forbidden as an
unsupported experiment. Classified: BLOCKED_STORAGE_ABI (external dependency:
official TEEgris 3.1 SDK/contract, or owner-provided matched firmware + native
storage-service specification). This supersedes the earlier "Android loader
impossibility" framing.

### Offline/test changes this session
- tests/pwnage_a80/test_a80_lockscreen.py: subprocess now resolves jsdom from
  tests/node_modules (NODE_PATH), so the CI `npm --prefix tests ci` actually
  feeds the keypad simulation. A80 now ALL PASS (7 keypad cases included).
- Offline suites all green: 31 pytest (fingerprint/PIN/v086/perf02) + 3 vendor
  input tests + A80 + A84 + JS/C/py_compile gates. No hardware result claimed.
- evidence/pwn-finger-final-20261214-firmware/findings.md added.

## 2026-12-14 EFUL1 firmware archaeology (Mac workstation)

Acquired G975FXXSEFUL1 (Android 11) from the official Samsung FUS, extracted the
vendor cohort read-only, and compared it against the existing DTK9 (Android 10).
See pwn-finger-final-eful1-firmware-analysis.md, pwn-finger-final-eful1-compatibility-matrix.md,
pwn-finger-final-native-integration-next.md, and evidence/pwn-finger-final-eful1/.

Decisive results:
- EFUL1 (Android 11) is the matching generation for the live G975FXXSEFUL1 bootloader;
  DTK9 is the older Android 10 build.
- tzdaemon / tzts_daemon / libteecl / libiwt / teegris_v3.rc are byte-identical
  DTK9->EFUL1; the normal-world trusted-storage service did NOT change. The secure-world
  fingerprint TA + SST/Sboxdv/VLTKDV driver TAs changed; MSTmst identical.
- tsdaemon is NOT a separate executable/service; it is tzdaemon's internal
  trusted-storage subsystem ("ts_server"/"ts thread").
- LineageOS 501326 (Apache-2.0 tzts_daemon reimplementation) is abandoned and
  "broken on 9925" (our SoC family); it targets the driver loader, not storage init.

Remaining blocker: the version-specific trusted-storage backing ABI (framing/layout/
rollback) is still undocumented even though the normal-world TS_CMD_* vocabulary and the
service are now characterized and byte-stable across generations. Fingerprint session +
trusted enrollment issuer follow. Offline suites remain green (28 passed). PR #130 draft.
No flashing, no on-device execution, no secure-state mutation.

## 2026-12-14 native normal-world validation (Mac + live aarch64)

Baseline fc1c40e1; latest release-preflight CI run 49358246563 SUCCESS.
Device reconciled: boot_id cc2d508c, kernel 4.14.253-g73727632c863-dirty #6,
glibc 2.42; QBT2000 sensor polling live (tz:1); /dev/tzdev 247:0, /dev/tziwsock
246:0, qbt2000_fd/ipc 237:0/1, all root:root 0600. No storage write, flash,
reboot, or biometric operation.

ChatGPT context refactor VALIDATED on native aarch64: probe builds with zero
Android/Bionic deps (NEEDED libc.so.6 only) and --context-only returns
initialize/finalize 0x00000000 origin=3, matching prior source-defined behavior.
valid_reply() size expectations proven correct against pinned kernel
iw_messages.h (cmd_reply=16B, cmd_reply_initialize_context=24B,
cmd_reply_finalize_context=16B; reply cmd = request cmd + 11). No defect found.

Trusted-storage normal-world command vocabulary now fully characterized from the
byte-identical shipped tzdaemon (static strings + dynsym): TS_CMD_WRITE_DATA /
OVERWRITE_DATA / READ_DATA / TRUNCATE_DATA / READ_OBJ_LIST / DELETE_OBJECT /
DELETE_STORAGE / WRITE_OBJ_LIST, four CMD_TZDAEMON_REQUEST_TUI_* requests, the
two-sided CMD_WAIT_TEE_REQUEST/CMD_SEND_TEE_RESPONSE loop, init_fb/deinit_fb
framing, and paths /data/vendor/tee/srt + /mnt/vendor/efs/tee/srt. This is
reverse-documentation of the shipped normal-world service, NOT a recovered
secure-world contract.

BLOCKED_STORAGE_ABI remains the exact external dependency. The binary framing
wire format, storage metadata layout, rollback semantics and authorized native
service identity are enforced by the version-specific SST storage driver TA and
are not recoverable from the stripped normal-world binaries alone. Blindly
inferring them and connecting the result to the live secure store is the
forbidden unsupported experiment. The Samsung integration request remains the
owner-submitted intake. See
evidence/pwn-finger-final-native-normal-world/20261214-validation-and-storage-characterization.md.

Fail-closed broker and independent scrypt PIN fallback re-verified at all three
injection boundaries (security_provider.unlock_biometric, api.py security/
unlock-biometric hard-deny, api.py fingerprint/biometrics unlock=True deny).
Offline suite green: 15 pwn-finger + 18 pin/v086/perf02 pytest + A80 + A84 +
C lifecycle/reply + py_compile + node --check + git diff --check. The unrelated
pre-existing tests/pwnage110000/test_phone_ui_fixes.py navdock failure is NOT a
fingerprint regression (file untouched by this branch) and is out of scope.

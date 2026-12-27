# Enrollment window opened — EFS RW + live enrollment path verified (2026-12-15)

Session: OPERATION PWN FINGER FINAL — make EFS writable for the setup phase.
Target: SM-G975F beyond2lte / Exynos9820 / QBT2000 / TEEGris 3.1.0.0, via
ZeroTier SSH `root@10.11.12.99` (hostname spoofed Windows; it is the phone).
**STOPPED before any credential entry or enrollment.** No reboot, no flash, no
merge, no version bump. Only the legitimate Gatekeeper/fingerprint TEE path
can write the SRT.

## 1. EFS writable in the enrollment chroot (open now)

- Host `/mnt/vendor/efs` (`/dev/sda3`) remounted:
  `mount -o remount,rw /mnt/vendor/efs`
  → `rw,nosuid,nodev,noexec,relatime,seclabel,norecovery,errors=remount-ro`.
- Bound into the compatibility chroot with RW propagation:
  `mount --bind /mnt/vendor/efs /root/fp-ree-shim/rootfs/mnt/vendor/efs`
  followed by `mount -o remount,bind,rw /root/fp-ree-shim/rootfs/mnt/vendor/efs`
  → same `rw,...` options; source `/dev/sda3`.
- Chroot READ verified: GATEKE object dirs listed
  (`02e2c2f6 552f6a10 8c509781 9a9641b9` + experimental `d32544d1 dd70e80d`).
- Chroot WRITE verified: created and removed
  `/root/fp-ree-shim/rootfs/mnt/vendor/efs/tee/srt/.nuxel-write-probe.<pid>`
  (temp file only; deleted immediately).
- SRT file hashes unchanged before/after all probes: 14 files, 4 baseline
  GATEKE objects intact, no new object created.

## 2. Runtime restart in the documented order

- Stopped `tzts_daemon` first, then `tzdaemon` (SIGTERM; both gone).
- Restarted `tzdaemon --log=file --verbose=dbg` → propcore
  `vendor.tzdaemon value=Ready`; tzdaemon log 00:41:36
  `Session established` + `Tzdaemon property is Ready`.
- Restarted `tzts_daemon` → `vendor.tzts_daemon value=Ready`; dmesg
  `!@4 driver(s) were loaded` (VaultKeeper/MST/TIMA/CryptoManager).
- `Failed to make directory '/mnt/vendor/efs/tee/srt'`: only the historical
  23:57:40 pre-restart line remains; **0 occurrences after the restart**.
- New PIDs: tzdaemon 734257, tzts_daemon 734408 (propcore 657987 unchanged).

## 3. Enrollment path live checks (non-mutating only)

All built from the current sources on device (aarch64 glibc GCC 15.3.1):

| Check | Result |
| --- | --- |
| `fp-tool --status` (FINGERPRINT TA open + Prepare op1) | `bauth_open result=0x00000000 origin=4`, `bauth_prepare result=0x00000000 origin=4` |
| `gk-tool --status` (GATEKE TA open) | `gk_open_session result=0x00000000 origin=4` |
| `fp-tool --pre-enroll` | `bauth_pre_enroll result=0x00000000 origin=4 status2=0x00000000 out_len=8`, 8-byte challenge |
| `gk-tool --challenge HEX` accepts the challenge | parsed; verify with no handle returns `no enrolled handle` (exit 2, no TA write) |
| `fp-tool --cancel` (BAuth_Cancel, cmd 10) | `bauth_cancel result=0x00000000 origin=4` |
| `native_tee_backend.py` | has `fingerprint_pre_enroll`, `gatekeeper_verify`, `fingerprint_cancel`, `gatekeeper_ensure_enrolled` |

No credential/PIN/token was entered, produced or persisted by these checks.

## 4. Masked credential UI + bridge deployment (enrollment window)

Deployed (backup: `/var/lib/nuxel/security/enrollment-window-deploy-20261215T004902Z`):

- `/usr/lib/nuxel/nuxel-bridge/fingerprint_provider.py` sha256 `f56c1ce1…`
- `/usr/lib/nuxel/nuxel-bridge/native_tee_backend.py` sha256 `0b793699…`
- `/usr/lib/nuxel/nuxel-bridge/api.py` sha256 `3a7c4252…` (adds Settings-only `authorize-enrollment`)
- `/usr/share/nuxel/pwa/nuxel-apps/settings/{index.html,pwange45000-settings.js}`
- `/usr/lib/nuxel/fingerprint/{fp-tool,gk-tool}` (0755)

Settings UI: masked `type=password` Gatekeeper credential field
(`autocomplete=off`, `maxlength=16`), no `window.prompt`, input cleared before
the bridge call, no console.log. Flow: "Enter Gatekeeper credential" →
"Touch the scanner when prompted" → result. Cancel button calls the bridge
`fingerprint cancel` → `BAuth_Cancel` (cmd 10).

Temporary enrollment-window env (drop-in
`/etc/systemd/system/nuxel-http-bridge.service.d/50-fp-enrollment-window.conf`,
removed on rollback): `NUXEL_FP_NATIVE_ENABLED=1`, `NUXEL_FP_QUALIFIED=1`,
`NUXEL_FP_STORAGE_READY=1`.

Provider readiness is now explicit and fail-closed: `status().ready` is true
ONLY when all three flags are set, the native driver loads, and live non-mutating
`fp-tool --status` + `gk-tool --status` probes both succeed. `unlock_supported`
stays false (production unlock disabled). `enrollment_supported` = ready.

Live bridge verification (authenticated loopback RPC via an `nuxel-settings`
bootstrap token, token never printed):
- `fingerprint status`: `ready=true`, `enrollment_supported=true`,
  `unlock_supported=false`, `state=READY`, `provider.qualified=true`,
  `provider.secure_tee=true`.
- `security status`: `fingerprint.provider_ready=true`, `selectable=false`,
  `enrolled=false`, `enabled=false`; `available_modes` = swipe/pin/pattern.
- `security unlock-biometric`: still `internal_biometric_operation`.
- `authorize-enrollment` with empty credential (nuxel-settings): returns
  `credential_required` (bounded; no TEEC call). A non-Settings identity is
  denied by the API capability allowlist.
- `/api/v1/health` version remains `0.9.48-beta` (no version bump).

The atomic Settings flow: (1) first-time Gatekeeper credential setup via
`gatekeeper_ensure_enrolled` ONLY when no handle exists (existing credential is
never overwritten), (2) fresh `fingerprint_pre_enroll` challenge, (3)
`gatekeeper_verify` → challenge-bound 69-byte `hw_auth_token_t` (0600, never
returned/logged), (4) FINGERPRINT physical enrollment. If a Gatekeeper handle
already exists, only verify runs.

## 5. Regression / build results (actual exit codes)

- Mac: `pytest` (test_fail_closed + vendor_inputs + pin_fallback +
  lock_security + lock_state) → 46 passed; `test_pwnage45000.py` → ALL PASS;
  A80 → ALL PASS; A84 → ALL PASS; JS pin verify → pass 2 fail 0; `py_compile`
  + `node --check` → OK; `git diff --check` → OK.
- Device (aarch64 glibc): native C tests 10/10 PASS; `gk-tool` + `fp-tool`
  strict build OK.
- `bash tools/fingerprint/offline-preflight.sh` → exit 0,
  `PREFLIGHT_RESULT=PASS ... native_pass=10 sanitizers=none`
  (46 python passed on-device; node is the documented no-op stub on device —
  JS syntax/behaviour is validated on Mac).
- `FP_SANITIZE=ubsan bash tools/fingerprint/offline-preflight.sh` → exit 0,
  `PREFLIGHT_RESULT=PASS ... native_pass=10 sanitizers=undefined`.

## 6. State invariants

- EFS is RW in the chroot (expected, open enrollment window).
- 4 baseline GATEKE objects (`02e2c2f6 552f6a10 8c509781 9a9641b9`) present and
  unchanged (sha256-identical); no new SRT object created.
- Production fingerprint unlock still disabled: `biometric-unlock.json`
  `enabled:false`; `unlock_supported=false`; `available_modes` excludes
  fingerprint.
- bridge active; ZeroTier ONLINE (`10.11.12.99/24`); SSH active; PIN/pattern
  fallback intact (`lock.json` has `fallback_pin_verifier`); Vault untouched.
- No credential/PIN/token in any log or stdout. Bridge journal logs only the
  HTTP request line; no request body or credential is logged.

## 7. Rollback (future session, AFTER physical enrollment completes)

Do NOT restore RO now — the enrollment window is open. Exact commands are in
`rollback-to-ro.md`.

## Deployed artifact hashes (device, sha256)

```
f56c1ce14033b0afd9ca9aa97977c247cde3be3409f4426bb4e4cbbca901f823  /usr/lib/nuxel/nuxel-bridge/fingerprint_provider.py
0b7936995221c8a5d90555bfb5ebf0a3930740592968e98614da5b0fb96f0d39  /usr/lib/nuxel/nuxel-bridge/native_tee_backend.py
3a7c4252055304c66227219efb3c6b6e0bccbe7d41680c521f408d7cf0786bf0  /usr/lib/nuxel/nuxel-bridge/api.py
83043f3966c966864364b79a7f9bdb9b35e3b90831056c5c3898a4efb6d84701  /usr/share/nuxel/pwa/nuxel-apps/settings/pwange45000-settings.js
dcff5988a6d8de7fde4cfdcf984de8280548aa02d6e2b7dc24c118437c6f7584  /usr/share/nuxel/pwa/nuxel-apps/settings/index.html
1ca16343e7f234befa3629d63d50d858b8942aa63bad15754b664b979f70f0f3  /usr/lib/nuxel/fingerprint/fp-tool
c8dae242186752048b5cc531bde5316156d2d532e3df4a6ea08e5c558e2788ac  /usr/lib/nuxel/fingerprint/gk-tool
```

Backup of the pre-window deployed files (restore on rollback if needed):
`/var/lib/nuxel/security/enrollment-window-deploy-20261215T004902Z/`
(fingerprint_provider.py, api.py, index.html, pwange45000-settings.js, systemd drop-ins).

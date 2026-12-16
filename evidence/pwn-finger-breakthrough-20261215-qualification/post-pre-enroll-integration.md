# Post-pre-enroll integration qualification — 2026-12-15

Scope: continue from the verified pre-enroll challenge retrieval. No production
deployment, no fingerprint unlock enablement, no EFS writable remount, no
credential/template mutation.

## Verified runtime and safety state

- Host `/mnt/vendor/efs` (`/dev/sda3`) remained mounted read-only:
  `ro,nosuid,nodev,noexec,relatime,seclabel,norecovery,errors=remount-ro`.
- `/etc/nuxel/security/biometric-unlock.json` remained `enabled:false`.
- `nuxel-http-bridge.service` stayed active; the running reference runtime
  (`propcore`, `tzdaemon`, `tzts_daemon`) stayed on the same live boot.
- The reference rootfs `/root/fp-ree-shim/rootfs/mnt/vendor/efs` remained an
  empty directory and was not bind-mounted into the live runtime.
- Non-mutating native checks after rebuild:
  - `gk-tool --status`: GATEKE session open `origin=4`.
  - `fp-tool --status`: FINGERPRINT session + Prepare `origin=4`.
  - `fp-tool --pre-enroll`: `origin=4`, status 0, 8-byte challenge returned.
- No Gatekeeper handle/token was created or consumed during this qualification.

## Trusted-storage boundary finding

The shipped `tzdaemon` has two distinct backing roots selected by storage ID:

- `0x80000000`: `/mnt/vendor/efs/tee/srt` (existing protected GATEKE/VLTKPR
  objects).
- any other storage ID: `/data/vendor/tee/srt` (volatile/local backing).

The live chroot has an isolated, writable
`/root/fp-ree-shim/rootfs/data/vendor/tee/srt`, but the current live process is
in the host mount namespace with no EFS binding. Therefore the live runtime
does not reach the existing EFS-backed store.

A private mount namespace test succeeded without touching the host mount:

1. `unshare -m`, `mount --make-rprivate /`.
2. Bind `/mnt/vendor/efs` into the chroot path.
3. Remount that private bind read-only (`ro,nosuid,nodev,noexec`).

Result: the private namespace saw `/dev/sda3` under the chroot path as `ro` and
could see `tee/srt`; the host EFS remained unchanged, and the host-visible shim
`mnt/vendor/efs` remained empty after the namespace exited. This is a viable
non-mutating test harness for a read-only inspection, not a production storage
service: the live daemon still lacks a supported writable store to update
storage metadata, and the existing GATEKE objects must not be overwritten.

The non-EFS branch is therefore **not** a safe production alternative: it is a
different storage namespace, would not authorize a pre-enroll bound token
against the existing GATEKE credential state, and a fresh-session probe was
stopped after the storage session UUID mismatch/`0xffff0008` open result. No
storage-affecting command was issued against either root.

## Provider and UI integration completed

- Added a single Settings-only, readiness-gated atomic verb
  `authorize-enrollment`:
  - refuses when `ready != true` or `enrollment_supported != true`;
  - refuses unless an explicit native-qualification environment flag and
    native helper are present;
  - obtains a fresh pre-enroll challenge, calls GATEKE verify with the private
    credential over stdin, verifies the resulting 69-byte token file's mode and
    size without returning its bytes, discards stale token files, then invokes
    FINGERPRINT enrollment;
  - returns only fixed status fields and never the credential or token.
- Settings uses a hidden, masked (`type=password`, `autocomplete=off`,
  `maxlength=16`) credential input. It never uses `window.prompt`, clears the
  input before the bridge call, disables duplicate submit/cancel controls while
  the operation is in flight, and remains unreachable when the provider is not
  qualified.
- The bridge API allowlist includes `authorize-enrollment` only for the
  Settings owner surface; generic `fingerprint-enroll` and `gatekeeper-verify`
  are not exposed by the API.
- Production readiness remains false. Physical enrollment is **not** safe-ready.

## Regression results

- Mac Python regression: 42 passed (`test_fail_closed.py`,
  `test_vendor_inputs.py`, `test_security_provider_pin_fallback.py`,
  `test_lock_security.py`, `test_lock_state.py`).
- Mac A80 lockscreen: ALL PASS.
- Mac A84 security presets: ALL PASS.
- Mac JS syntax and lockscreen verify-as tests: PASS.
- Nuxel isolated staging (`/root/fp-gk-build-stage`), strict C11:
  - 10/10 plain native tests PASS.
  - 9/9 UBSan native builds/tests PASS (all applicable tests).
  - `gk-tool`, `fp-tool`, context probe, loader strict builds PASS.
  - Python `py_compile` PASS. (Node/pytest unavailable in the device staging
    environment; those checks were run on Mac.)
- `git diff --check`: PASS.

## Non-claims

The changes do not establish a production trusted-storage service, do not
establish a writable firmware-compatible backing store that preserves EFS RO,
and do not authorize or perform physical enrollment. No production fingerprint
unlock is enabled, and PIN fallback remains authoritative.

## Final fail-closed flag tightening

The provider's native helper requires three independent explicit flags
(`NUXEL_FP_NATIVE_ENABLED=1`, `NUXEL_FP_QUALIFIED=1`,
`NUXEL_FP_STORAGE_READY=1`) in addition to live readiness evidence. Those flags
are not set in production, so the production bridge remains blocked and
production fingerprint unlocking remains disabled.

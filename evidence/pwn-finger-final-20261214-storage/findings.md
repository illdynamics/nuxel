# Trusted-storage continuation — 2026-12-14

## Outcome

Hardware enrollment/unlock: **BLOCKED**. No real enrollment, match or unlock
attempt occurred. The missing input is a supported firmware-compatible native
storage integration contract/implementation, followed by fingerprint caller
and enrollment-issuer authorization. This is not a proof of impossibility or
of a requirement for Samsung private keys. The prior storage failure was not
blindly retried.

## Baseline and continuity

Fetched origin/main and cs/pwn-finger-final; feature branch already at prepared
95e1ee596ff9a23012c1abc73c1ef839ab085bfe. Untracked owner file
pwn-finger-final.md preserved and excluded from commit. Read all seven requested
research/source documents and reviewed inventory hardening. No prior Dec 13/14
session transcript was available in this workstation's session directory;
repository evidence was used. No raw session transcript committed.

Initial boot ID 0bf4d34f-e129-4056-8cb2-24b817592962 differs from prior evidence.
Kernel unchanged: 4.14.253-g73727632c863-dirty #6, aarch64, glibc 2.42.
This boot's kernel journal reports Secure OS 3.1.0.0 (22355051), binary 6b39a86d,
built 2021-08-12 13:51:50; Startuploader complete at 10:23:41 local time.
QBT2000 and root-only sensor/TZDEV nodes present. Config confirms TZDEV,
DEPLOY_TZAR and QBT2000 enabled; NWFS and both reviewed panic options disabled.
The four available kernel/source archive hashes still match the prior report.
No active TEE diagnostic was executed on this boot. Prior context PASS and
prepare BUSY remain historical results, not fresh measurements.

NetworkManager and zerotier-one active; wlan1 UP; default route nuxclat metric
2100 MTU 1480. Before/after SSH observations retained the boot ID and route.
Authoritative runtime state readback was unlocked, reason credential-verified.
No credential was submitted in this session. Existing PIN regression coverage
passes; live PIN verification from the preceding session is not relabeled new.

No reboot, flash, network/modem restart, service restart, credential change,
Vault reset or trusted-storage mutation. No EFS/RPMB contents or keys read.

## Firmware evidence and compatibility

Requested ~/x/nuxel/packs, fp-extract and fp-fw absent on this workstation;
also not found at the checked phone home paths. Asked owner for their current
location; no replacement pack was assumed. Read existing vendor partition using
debugfs WITHOUT -w, after checking partition/mount inventory. Only build.prop,
teegris_v3.rc and two ordinary vendor executable files were inspected. No
secure-storage objects were opened. No mount, vendor write or executable launch.

Vendor build.prop:

- fingerprint: samsung/beyond2ltexx/beyond2:10/QP1A.190711.020/G975FXXS9DTK9:user/release-keys
- security_patch: 2020-12-01
- date.utc: 1635676976
- incremental: eng.root.20211031.021211

This combination is metadata, not proof of an untouched Samsung release or
compatibility with the August 2021 secure OS. Folder name/model identity and
candidate TA equality cannot supply the missing vendor compatibility matrix.

Stock teegris_v3.rc starts tz_service and debug tz_msg_recv at post-fs, waits
for vendor.tzdaemon=Ready, sets vendor.TEEGRIS.loaded, writes iccc_ready, then
starts tzts_service and waits for vendor.tzts_daemon=Ready. It creates EFS tee
and iwt socket directories with restricted modes; post-fs-data creates the data
tee directory. Both main services run as system; tzdaemon also has readproc.
These are observed Android startup actions, NOT instructions to replay on Nuxel.
A property is an orchestration signal, not independently authenticated readiness.
Neither daemon is running as a named process/unit on Nuxel.

| Vendor executable | SHA-256 |
| --- | --- |
| tzdaemon | 0553e045c471156d8cbe7b809cc7840a968d4c55c90a62070f45a74aa7d07f1e |
| tzts_daemon | c7c9349af9d491811d57b45285cee570f97c59a094590b65fb8c22a9a3495762 |

Both request /system/bin/linker64 and libteecl.so, libuuid.so, liblog.so,
libc.so, libdl.so; tzts_daemon also needs libiwt.so. No ELF build ID was emitted
by readelf -n. These binaries need Android runtime as supplied; that does not
prove the secure service fundamentally requires Android. Static nonsecret
metadata copies are under /tmp/nuxel-fp-metadata.ZJdoVN, not Git.

## Legitimate source review

- [Samsung overview](https://developer.samsung.com/teegris/overview.html) offers
  architecture and GP-derived services, but no version-matched storage daemon
  wire specification or native SDK download on the reviewed page.
- [Samsung developer support](https://developer.samsung.com/support) is an
  escalation route. The [published 5.0 security target, p13](https://messervices.cyber.gouv.fr/visas/ANSSI-CC-2023-71-cible.pdf#page=13)
  identifies confidential integrator/TA guidance and m.sec.teesdk@samsung.com.
  This is a contact lead, not a 3.1 contract or permission/license grant.
  Its storage requirements describe identity binding, encrypted/authenticated
  external storage, atomicity and rollback; the newer target is not a 3.1 ABI.
- [GP Internal Core API](https://globalplatform.org/specs-library/tee-internal-core-api-specification/)
  defines TA-side C APIs and persistent-object semantics. It does not define
  Samsung's private normal-world daemon transport/backing-store layout.
- [Samsung open source portal](https://opensource.samsung.com/) was inaccessible
  through the web tool; search did not surface a matching storage SDK. This
  access limitation is not evidence that no such package exists.
- [Lineage exynos9820 inventory](https://github.com/LineageOS/android_device_samsung_exynos9820-common/blob/lineage-23.2/proprietary-files.txt)
  still lists proprietary daemon/library artifacts; its stated base package is
  N975FXXS9HWHA, not a compatibility guarantee for this device/build.
- [Lineage teegris source directory](https://github.com/LineageOS/android_hardware_samsung/tree/lineage-23.2/teegris)
  contains Apache-2.0 hermesd and a small teecl declaration header. Reviewed
  hermes.c (blob 3e9afeba705d51f2f9803d141035c4ee8749c672), teecl.h
  (0169110e838e78400d4757ef5776ac4be3a0319a) and Android.bp. It is an unrelated
  HwVault/SSP client linked to libteecl, not trusted-storage service source or
  a fingerprint enrollment issuer. Not executed, adapted or deployed.
- [Original recovery-port report](https://github.com/whatawurst/android_device_samsung_exynos9820-common/issues/15)
  records storage-not-ready on a different 2019 secure OS and a path-sensitive
  stock daemon setup. It supports investigating identity requirements; it does
  not authorize native impersonation or establish compatibility/recovery.

No reviewed source supplied the required storage ABI, service authorization,
existing-format recovery contract or native redistribution license. See
[integration-request.md](integration-request.md) for precise deliverables and
qualification gates. Request prepared, not sent. Kernel NWFS headers alone are
insufficient; no kernel change proposed. No invented commands or fake readiness.

## Independent implementation

- Fingerprint status/refusal paths no longer read legacy enrollment JSON,
  verify its Vault HMAC or call Secret Service. Those fields are explicitly
  unqueried; secure enrollment remains false. Ordinary Vault is not trusted
  storage. Existing legacy records are preserved, not migrated or deleted.
- Settings no longer gates scanning on Vault state or tells the owner to unlock
  Vault to repair trusted storage. Removed dormant touchscreen/edge enrollment
  controls, fake touch count and Vault setup entry. Exact artwork retained.
  Real enrollment/match/deletion remain disabled pending the actual backend.
- Removed an obsolete credential-example hint from lockscreen source.
- Diagnostic alarm documentation now states signal delivery may be delayed by
  uninterruptible kernel waits and is not secure-world cancellation.
- Pinned test-only jsdom 24.1.3 with npm integrity lock; no Android runtime or
  production JavaScript dependency added. CI now runs the requested legacy
  suites and the executable PIN/mode browser regressions.

## Validation and baseline failures

Baseline origin/main 122f48d1, isolated detached worktree:
A80 had the same six failures before installation. With jsdom installed, five
obsolete source assertions remained and its keypad harness exposed two closed
panel fixture errors. Updated assertions retain authoritative-state, current
credential and typed-PIN checks. Fixed fixtures to open the panel and added
closed-panel click rejection. No product PIN/lock policy changed to satisfy tests.

- PASS: requested fingerprint/PIN/v086 pytest suites, plus PERF02 state tests:
  28 tests and 9 subtests. Includes new no-Vault status/refusal checks and PIN
  unlock while fingerprint status is deliberately stalled.
- PASS: A80, including seven keypad cases; A84 security presets.
- PASS: executable typed PIN tests (2) and mode reconciliation tests (8).
- PASS: C reply framing, warning-clean host compilation, JS syntax.
- PASS: release assets and 796-file packaged source parity gate.
- FAIL (pre-existing, additional exploratory test): PERF06 boot ownership
  cannot start because tools/beta/live/nuxel-31000-preload-cinema-manifest.json
  is absent, identically on main and this branch. Not reported passed/skipped;
  unrelated obsolete whole-boot packaging fixture left unchanged.

All these are offline tests, not evidence of physical biometric acceptance.

## Deployment boundary and rollback

Shared bridge: RuntimeDirectory=nuxel/security, RuntimeDirectoryPreserve=no,
CanReload=no, Restart=on-failure, KillMode=control-group, stop timeout 5s.
A restart may remove per-boot lock state; no restart or live module reload used.
Live Home and Settings HTML hashes also differ from this branch. Replacing
whole files without reconciling those differences risks unrelated live changes.

Candidate sources staged separately under
/root/nuxel-fingerprint-candidate-20261214-final with source-sha256.json.
No production file, live manifest or service was replaced. Native diagnostic
compiled there against glibc; ELF requires only libc.so.6. It was not executed.
Staged source hash parity is verified; production runtime/source parity remains
PENDING. Rollback requires only deleting this newly created candidate directory
and the temporary metadata copies; no operational configuration needs restoring.

Existing installed fingerprint artwork SHA-256 remains
1ab88d25fd56ef34c586e5dfed7f8ceb14d03d709c92b37202e2c7a88dc53ecd.
HTTP 200 on the PWA server port 8000. An initial request to bridge port 8080
returned 401; that was the wrong server, not a missing asset.

## Acceptance ledger

| Milestone | Outcome |
| --- | --- |
| Hardware identity / startup driver report | PASS this boot |
| Native context | PASS prior boot; not repeated |
| Native storage service running / initialized / accepted | BLOCKED |
| Existing secure storage accessible and intact through supported API | PENDING; untouched, not inspected |
| Fingerprint preparation | BLOCKED at prior BUSY; not retried |
| Fingerprint TA accepted / caller authorized | PENDING |
| Trusted enrollment issuer | BLOCKED; contract absent |
| Physical Settings enrollment / secure inventory / match | BLOCKED |
| Ten owner unlocks, wrong/no finger, delete/re-enroll | BLOCKED; zero attempted |
| Hardware cancellation/timeout/replay/restart/suspend | BLOCKED |
| Offline PIN fallback with unavailable/stalled fingerprint backend | PASS |
| Live PIN submission this session | PENDING; unnecessary, device already unlocked |
| Exact live artwork | PASS hash and HTTP; foreground visual acceptance PENDING |
| No reboot / observed network continuity | PASS |
| Candidate-only native build and staging parity | PASS |
| Production activation / live runtime parity | PENDING |
| Cold boot persistence / battery acceptance | PENDING |

Next step is the exact integration package and firmware provenance, not another
preparation retry, a storage reset or opening a nonfunctional enrollment screen.

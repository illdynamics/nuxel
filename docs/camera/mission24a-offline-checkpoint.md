# Mission 24A Offline Checkpoint (ONYX R2)

Branch `cs/pwn-cam-m24`; pinned base `0d54e03c` (= origin/cs/camageddon-m22b-final).
Authoritative source: `camageddon-modes.md` SHA-256
`a32f85753c9d8824e8121071ba6ecb16e162f3e977c8fe0b0b7a13765018087c`. The R2
prompt's `24-camageddon-camera-freedom-final.md` is absent from the worktree;
§06–§21 of the M24A R2 prompt is the controlling functional spec.

## Committed batches (all pushed to origin/cs/pwn-cam-m24)

| Batch | Commit | Content | Tests |
|-------|--------|---------|-------|
| 1 | `c2db1f14` | §39 special-purpose rows end-to-end: ten MODE_ENUM entries in s5k-cis.c (exact pllinfo/setfile, PD tails), containers S5K2L4→18 / S5K3M3→10 / S5K3J1→22, register audit EXACT=70/CONFLICT=1(stock)/FACTORY=2(2L4 A18/A19)/SETB=50 over 123 rows | test-mission22-mode.py 10 OK |
| 2 | `fc127f3a` | Shared capability model schema v2 (71 modes), Python loader + JS resolver, bridge CameraCapabilities verb, owner-pinned rear-ultrawide 3P9-A10 2304×1728@60 (native readout 60.04 fps) preserved | test-mission24a-capability.py 11 OK |
| 3 | `2e7efcb1` | Transactional switching: 17 boundaries, deterministic rollback, fault injection at every boundary, FROZEN_OUTPUT rejection, max-still capture w/ preview restoration; PreferenceStore schema v1 (migration, atomic writes, corruption recovery, obsolete-mode recovery) | test-mission24a-switching.py 32 OK |
| 4 | `406174b0` | GTK Camera Freedom: profiles w/ availability labels, independent preview/photo/video config, three mirror CheckButtons, Reset, active-mode indication, advanced expander, transactional switch via V4L2Adapter (CID 0x00a00001+0x1a82), Open Gallery branding | test-mission24a-gtk.py 9 OK; test-camera-native.py 3 OK |
| 5 | `48f3a996` | PWA parity: bridge get/set-preferences verbs (CAMERA_APP_IDS + camera:capture gated), index.html resolver-before-camera.js + config UI, prefs-driven preview mirror on both transports (no double mirroring), per-role reload on lens switch, sw cache v6-m24a-config; §17 branding sweep | test-mission24a-pwa.py 14 OK; bridge suite 0 failures |
| 6 | (this commit) | Docs A01–A24 set, gates JSON, M24B handover, packaging fix (capability-model install + /etc/nuxel fallback), kernel compile evidence persisted from /tmp | re-ran affected suites |

## Final offline regression sweep (host, no device)

- Python suites: 15/16 pass. All M24A/M22 camera suites green (pwa 14, gtk 9,
  native 3, capability 11, switching 32, mission22-mode 10, csis-irq, dtbo-pack,
  first-light, handoff, media, module-crc, offline-gates, rawcap, runtime, mfc).
  `mission21-isp-counters.py` is a device-side CLI (requires live pid) — not an
  offline suite.
- services/nuxel-bridge/test-camera-bridge.py: 0 failures (incl. section 6
  preference verbs + permission gating). test-media-store.py 0 failures;
  test-security-g0.py ALL PASS; test-grant-store.py ALL PASS.
- tests/a52/test-camera-frontend.py: 0 failures.
- tools/s10plus/tests/test-camera-dt-gate.sh: SYNTHETIC OFFLINE REGRESSIONS PASS.
- generate-fixtures.sh: deterministic regeneration, zero tracked-file drift.
- Device harnesses (mission21-r8-*, r9-*, idle-reacquire, forced-death-idle,
  memfd-reconnect, reconnect-matrix): NOT RUN offline — physical qualification,
  M24B owns them.

## Kernel compile evidence (A04/A20)

Tree `kernel/s10plus/.build/src` @ f7194c1d15ed (Linux 4.14.253), aarch64-linux-gnu-gcc
15.2.0: all four camera driver objects CC'd cleanly (exynos9820-csis.o, s5k-cis.o,
ak7374.o, s10-isppre-hold.o). Host toolgen binaries absent from the macOS tree:
genksyms CRC step and `scripts/mod/modpost` fail → .ko packaging completes on
M24B Linux CI. Evidence persisted: `mission24a-kernel-compile.log`,
`mission24a-module-packaging.log`, `mission24a-kernel-build-script.sh`.

## SherloNQ second-pass certification (§25) findings — all fixed

1. **Packaging omission**: no on-device install path for capability-model.json
   (bridge default /usr/share/nuxel/camera/… unreachable). Fixed: install script
   deploys it; loader + bridge also accept live-deploy /etc/nuxel/camera location.
2. **Test truthfulness**: 3P9-A10 native fps asserted as exactly 60.0; source-backed
   value is 60.04 (pixel-rate math). Fixed to the exact value with explanation.
3. Placeholder/TODO scan of M24A runtime code: clean. Hardcoded capability lists
   in new GTK/PWA/switcher code: none — model is the sole inventory.
4. Untracked essentials: none beyond intentionally preserved `m24a.md` (pre-existing,
   not committed per handoff instruction).

## Remaining dependencies for M24B

- Final M22B reconciliation (3M3-A06 PDAF tail mismatch; MemFd 60→30 cap).
- M23 reconciliation (S5K4HA optical/FOV qualification; interface ready).
- Kernel rebuild + redeploy of s5k-cis.c containers on device; arm gates
  (`rear_main_60`, `maximum_modes`) only after physical qualification.
- All physical acceptance cycles (see mission24b-physical-handover.md).

## M24A R3 certification pass (surgical finisher)

Start `b37d6a01`; six R3 commits (batch 1–6) pushed to origin/cs/pwn-cam-m24.
Full write-up: `docs/camera/mission24a-r3-certification.md`.

- Kernel packaging completed: genksyms + modpost host tools, full vmlinux link
  and 9983-symbol authoritative Module.symvers, mux-core exports, four camera
  `.ko` with real MODVERSIONS CRCs / vermagic / dependency / ELF64 AArch64 REL
  verified. Evidence: `mission24a-r3-kernel-packaging.log`,
  `mission24a-r3-kernel-build.sh`, `tools/s10plus/verify-kernel-modules.py`.
- Actual mirror media evidence: 40/40 matrix (preview + photo stills, real
  VP8/WebM video) in `mission24a-r3-mirror-matrix.json` / `-mirror-media.md`.
- Production wiring fixed: policy-backed switcher (permission/privacy/recording
  fail-closed), non-selectable mode rejection, GTK `photo_mode` capture wiring,
  PWA photo+video mirror applied to saved media.
- Exposure audit: 71 entries, 50 exposed / 20 gated / 1 ENUM_ONLY; blocked ids
  recovered to None in PreferenceStore; unauthorized exposure = 0.
- Rollback-failure semantics + preference concurrency fixed; GTK/PWA resolver
  parity verified.
- Packaging completed: M24A modules + capability model in package-live,
  deploy-live, rootfs, install-camera-provider, bridge device-layout lookup.
- A52 camera policy bridge-verb contract reconciled (pre-existing failure).

Test totals from execution: 264 pytest pass (tools/s10plus/tests) + bridge/a52
custom runners all 0 failures. The R2 reported "89" total was an arithmetic
error; the correct R2 total was 79 (14+9+3+11+32+10). Device-only harnesses
remain M24B.

## Continuation instructions

M24A offline scope is complete at this commit. If resumed: run the sweep above,
then proceed directly to M24B handover items; do not re-run forensics.

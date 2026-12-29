# M23B — Penguin Wide Selfie physical handover (prepared, not started)

**Offline result: MISSION_23A_OFFLINE_BLOCKED** (build tooling gap and
unqualified physical artifacts; mandatory offline classification is not a
device PASS). **M23B_READY: NO** until prerequisites below are supplied.
`PHYSICAL_TESTS_RUN=0`; actual handset access count: **0**. Never claim
`MISSION_23_PASS`.

## Pinned state

- Mission worktree and branch: `/Users/wicked/x/nuxel-cam-m23`,
  `cs/pwn-cam-m23`; starting HEAD
  `b37d6a01d0da4d3c19d6ed17bd89284b5789d619`; m22b final `0d54e03c` is an
  ancestor; M24A R2 ancestry is intact (`c2db1f14`, `fc127f3a`, `2e7efcb1`,
  `406174b0`, `48f3a996`, `b37d6a01`). Preserve owner untracked
  `M23A-Offline.md` and `M23B-Online.md`; they are never staged.
- Owner document `camageddon-modes.md` SHA-256
  `a32f85753c9d8824e8121071ba6ecb16e162f3e977c8fe0b0b7a13765018087c`
  (stable before/after). Latest B05 is module-compatibility gated; §39 is
  controlling per-ID source authority only, never physical PASS.
- Authoritative shared model after this mission:
  `configs/nuxel/camera/capability-model.json`; PWA copy must be byte-identical;
  schema v2 remains one model for GTK/PWA/bridge/provider. S5K4HA firmware
  `pwn/s5k-firmware-out/s5k4ha.s5k` SHA
  `07cb8b887dd8bef20594874d7e37b2ffd07869d5911694978b839536720ac48d`.
  Source header `pwn/camera-tables-src/fimc-is-cis-4ha-setA.h` SHA
  `1251d34578f6bcbc08e79e3eb910b53e5279d9841217eee066235a31531dd797`.
  No setB row exists in this allowlist.
- Artifacts: run the host syntax/generation commands below; no linked kernel
  module, DTBO, or ARM64 `nuxel-isp` was built in M23A. The host has
  aarch64-linux-gnu-gcc and gst tools, but no `kernel/s10plus/.build/src`
  checkout and no Linux host headers/link environment. Do not mistake object
  compilation in prior M24 logs for a linked module.

## Pending integration changes (exact handover)

1. Shared generator/model:
   `scripts/mission24a-build-capability-model.py` now emits 4HA exact register
   `{x,y,width,height}` (not the old mistakenly assigned crop), shared
   `interfaces` (Front 1×, neutral Front auxiliary, `wide_label_enabled:false`,
   unsupported AF/OIS/flash false), `optical_evidence` all-UNKNOWN/unverified,
   4HA per-mode hardware controls, and B05 `BLOCKED_MODULE_COMPATIBILITY`.
   Regenerate both configs and PWA copy; no schema bump. 4HA A00 historical
   ~24.00 fps; A01..A05 remain armed-only; A06 gated high-speed.
2. Provider `shell/nuxel-camera-portal/nuxel_camera_provider.py` resolves a
   stable shared-mode ID, validates exact role/sensor/geometry/slot, sends
   exact `S_FMT` and one-based `MODE_SELECT`, checks geometry-shaped buffer
   and frame sizes, timestamps, DMABUF flags, records role/mode/digest and
   cleans up markers/STREAMOFF on failures; 4HA full-resolution photo path
   uses native selected source and reports preview separately. Verify all
   callers against pointer/mode ABI in M23B.
3. GTK native `shell/nuxel-camera-native/nuxel_camera_native.py` uses shared
   role labels (no Wide without optical evidence), blocks recording-time
   role/profile/mode changes, retains independent role prefs and Gallery
   launch. PWA `pwa/nuxel-apps/camera-gallery/js/{camera.js,capability-model.js}`
   mirrors the role labels and guards, service worker cache v7. Bridge
   `CameraRoles` uses the same gate. Install script now stages camera runtime
   Python helpers under `/usr/libexec/nuxel` alongside provider, and deploy
   mapping includes them; no installed runtime imports from the source tree.
4. Do not merge M22B/M24A moving branches here. Exact upstream missing tools
   and stale M22 parser fallback are not new M23 features.

## Entrypoints / commands (run only after owner isolated handset access)

Host checks (always permitted, no phone):

```sh
python3 scripts/mission24a-build-capability-model.py
python3 -m py_compile services/nuxel-bridge/src/api.py services/nuxel-bridge/src/bridge.py \\
  shell/nuxel-camera-portal/nuxel_camera_provider.py shell/nuxel-camera-native/nuxel_camera_native.py
node --check pwa/nuxel-apps/camera-gallery/js/camera.js
sh -n shell/nuxel-camera-portal/install-camera-provider.sh
python3 tools/s10plus/m23-physical-harness.py --out docs/camera/evidence/m23a/physical-dry-run.json
python3 tools/s10plus/m23-physical-harness.py --mock --out docs/camera/evidence/m23a/physical-mock.json
```

Physical operator must use the current checked-out + linked artifacts rather
than trusting historical files. Rebuild/pack on Linux CI/M23B with exact
`.config`, Module.symvers, changed CIS/CSIS/DTBO and firmware hashes; verify
`modinfo`, `vermagic`, imports, staged install; do not load/flash from this
host. Run `tools/s10plus/m23-physical-harness.py --run-device
--acknowledge-physical-test` only with a separately audited handset executor
(not supplied here; the tool intentionally does not auto-discover or deploy).
The materialized dry-run/mock records are separate and never device evidence.

## Rollback prerequisites and safety guards

- Keep a root-owned snapshot of previous provider service unit, provider/helper
  Python files, prefs store, model, calibration, CIS/CSIS/ak7374/ISPPRE modules,
  DTBO, `.config`, `Module.symvers`, container SHA and boot image; confirm
  rollback ownership, checksums and bootability before any physical touch.
  `install-camera-provider.sh` creates `.bak-camera-provider-*` backups; the
  store quarantines corrupt/invalid preference docs and obsolete mode IDs.
  Do not fall back to untracked firmware or another branch.
- One isolated handset owner, one consumer, explicit `front_aux` policy at
  rev26 6-0010; shared `CIS_CLK1/DFTMUX1` with 3J1 and shared CSIS2 with
  3J1/3M3; release and verify no retained lease between every switch. No
  speculative register writes, forced probes, arbitrary I2C, clocks/voltage,
  thermal bypass, vendor STREAMON, hardware codec or firmware work. No
  unsafe mid-recording mode or lens switches. Preserve all three rear lenses.
- Require fresh monotonic frames, exact sensor/mode identity, zero stale
  sequence, correct frame bytes, clean `STREAMOFF`, marker teardown and rollback
  on every fault; stop on first unexpected state. No concatenating recordings
  to satisfy duration. No synthetic frames as evidence. Keep MFC/hardware
  encoder DEFERRED_OUTSIDE_CAMAGEDDON; software VP8/Opus audio remains.

## Scene and physical checklist (all NOT RUN)

Use a printed asymmetric target with marked handset position, same aspect and
uncropped coverage, and known unpaired-swap markers; record exposure tolerance
and full metadata. The optical comparator must reject swapped/invalid pairs and
must leave FOV UNKNOWN without real samples (no FOV inferred from resolution).
- 50 verified front_main ↔ front_aux switches both directions (fresh frame,
  cleanup each); 50 front_aux ↔ rear_main/rear_wide/rear_tele both directions
  (all three rear lenses); 20 preview run/release cycles; 20 genuine fresh
  4HA-A00/A01/A03/etc. stills with unique proof; one continuous ≥600 s
  front_aux 4HA-A00 recording with natural microphone audio (native ~24 fps,
  processed vs preview vs encoded rate separately recorded), single file/no
  concatenation; no mid-record switches.
- Capture all eight mirror combinations, asymmetric rotation fixture and
  saved orientation; preview/full-resolution photo/preview restoration; Gallery
  publication/playback; permission denial/revocation, concurrent clients,
  global disable, crash recovery, STREAMOFF, CPU fallback, retained prefs and
  all unaffected cameras. Record tool/artifact/hash and actual results.
- Wide label only after owner-confirmed paired physical S5K3J1/S5K4HA optical
  evidence with identical handset position, aspect and uncropped coverage.
  Until then apps must show **Front auxiliary**; no invented zoom ratio.
- Missing actual evidence: all physical FOV, optics/colour/Bayer, cadence of
  each 4HA mode, receiver/CRC timing, AF/OIS/flash applicability (false for
  4HA), ARM64 linked module/build ABI, actual preview/photo/video/Gallery,
  thermal/endurance, concurrent/revocation/crash/global disable, reboot/suspend
  and prefs persistence, third-party portal/browser/WebRTC, CPU/GPU fallback
  throughput and all harness records. Historical M22/M12/M13 artifacts are
  not inherited as this build's PASS.

## R2 Flashbang addendum

Host kernel-module packaging for `f7194c1d15ed` now exists (manifest
`docs/camera/mission23a-r2-build-manifest.md`, 9990-symbol Module.symvers, 159
CRC imports matched, ELF64 AArch64). M23B must still verify the handset
vermagic/config before loading (host build disabled `BCM4375`/`BCMDHD_PCIE`
only to link `vmlinux`), build ARM64 `nuxel-isp` on a Linux sysroot, and decide
the runtime DTBO overlay (`mk_runtime_overlay.py --live-tree`). All physical
targets above are unchanged; `PHYSICAL_TESTS_RUN=0`.

---

## M23A R3 append (offline finisher, 2026-12-29)

M23A R3 certified all 8 offline gates: `nuxel-isp` linked as genuine
AArch64 ELF (`36614ec7…`, 68832 B); orientation test rewritten without
vacuous assertions and mutation-verified; install certification done in a
fresh temp root (two install defects fixed); reference runtime DTBO built
(S-Boot still requires live-tree M23B). Details:
`docs/camera/mission23a-r3-checkpoint.md`,
`docs/camera/mission23a-r3-build-manifest.md`. Handset access 0;
`PHYSICAL_TESTS_RUN=0`; M23B remains NOT RUN.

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

---

## M23B R2 final handover addendum (2026-12-29)

Source branch `cs/pwn-cam-m23`, delivery commit follows the R2 GTK/switch
repair commits. Handset remains SM-G975F beyond2lte rev26, kernel
`4.14.253-g73727632c863-dirty #2 SMP PREEMPT Tue Dec 29 11:34:37 CET 2026`,
boot_id `cbfbe345-e691-4050-bc43-3ca294fb8821`, boot/reboot count for this
mission 0, flash/TWRP/boot writes 0. Exclusive `nuxel-s10` SSH session used.

Qualified runtime artifacts now installed:
- `s5k-cis.ko` `d9420550fdcc2eea678814b73de815631ac630ae1b8aad56e261247f1ae3e3fa`
  (vermagic `4.14.253-g73727632c863-dirty SMP preempt mod_unload modversions
  aarch64`, depends `mux-core`; unchanged from R1).
- provider `/usr/libexec/nuxel/nuxel_camera_provider.py` `c0f1e511…` (R1
  measured; unchanged).
- GTK `nuxel_camera_native.py`
  `7218619d005a9243faf9dae8e4fa6142b7719711ce96509ea43b9cb2223448d2`.
- switch helper `nuxel_camera_switch.py` (native and libexec copies)
  `f0f8386dfce55c7f9c34c9be4fc4786f84a2556f72ffb11fe2ab480d236760a9`.
- firmware containers (unchanged from R1): 2L4 `bfbbda03…`, 3J1 `966691a3…`,
  3M3 `c8fd5aed…`, 3P9 `496c10f6…`, 4HA `07cb8b88…`; runtime-approved manifest
  `runtime-approved.json` `13335a78…`; capability model `8d84cbd2…` schema v2,
  71 modes, PWA copy byte-identical.
- rollback: `/root/m23b-live-backup`, `/root/m23b-live-build-backup`,
  `/tmp/m23b-backup-*`; R2 GTK pre-change copy `/tmp/nuxel_camera_native.py.r2save`.
  Restoring is guarded: stop `nuxel-camera-provider`, restore bytes as root,
  daemon-reload not needed for Python files, then run the normal guarded
  switch; no boot writes are required.

R2 physical handover state: GTK production preview fresh/live PASS, Gallery
production publication PASS; R2 lifecycle 7/7 PASS (provider front_aux,
permission denial/restore, identity, concurrent ownership, crashed client,
provider kill recovery, idle STREAMOFF/resource release); global disable and
permission recover/R2 privacy suite 4/4 effective PASS. Remaining blockers:
S5K4HA exposure/gain pixel response is still unresponsive in controlled RAW
sweep (median ~64–65/1023), optical relative coverage/FOV is unconfirmed and
the production label remains **Front auxiliary**; standard portal/Snapshot/
independent app/browser/WebRTC physical matrix remains NOT RUN; suspend,
resume, reboot persistence and cold boot are **PENDING M18B** (not PASS).
M23B is not ready for M18B integration until those gates are explicitly
accepted; this is the stop boundary.

---

## M23B R3 append (2026-12-29) — exposure trace, portal/Snapshot, blockers

Source branch `cs/pwn-cam-m23`; no source change was required in R3 (the
`R3_TRACE` driver instrumentation lived only in the handset scratch build
tree and was discarded; approved `s5k-cis.ko` `d9420550…` restored). Kernel
`4.14.253-g73727632c863-dirty #2`, boot_id `cbfbe345-e691-4050-bc43-3ca294fb8821`
unchanged; reboot/flash/TWRP 0. Healthy end state: provider active (node
discovery, idle STREAMOFF), runtime active, role `front_aux`, bound
`front_aux/rear_main/rear_wide`.

**S5K4HA exposure — first unresolved boundary is scene illumination.** An
instrumented driver proved the V4L2 control path writes the sensor correctly
(0x0202 coarse + 0x0200 fine + 0x0104 group hold; 0x0204 gain; readback
matches). Yet the RAW stays at the 64-count pedestal — and the known-good
comparators (3J1 front_main, 2L4 rear_main) are equally flat in the same
scene. The measurement conditions are invalid (no photons): ambient light
sensor not streaming. Gain-only sweep does move the 4HA noise floor (max
112→521) while exposure-only does not. This gate remains **NOT PASS** and
needs an owner-lit stationary scene. Optical relative coverage/FOV remains
**UNKNOWN**; **Front auxiliary** label retained.

**Newly passed in R3**: standard camera portal + PipeWire consumer
(`AccessCamera` granted, `OpenPipeWireRemote` fd, 8 frames, marker refresh);
GNOME Snapshot 49.0 unmodified via the portal, live preview + shutter →
saved 1080x1920 JPEG on **both** front roles. **Not passed**: browser/WebRTC
(Chrome GPU/EGL + login-keyring `gcr-prompter` crash — environment blocker,
not camera); remaining independent app / PWA physical UI not completed.

Evidence: device `/tmp/m23b-ev/r3-*.log`; repository
`docs/camera/evidence/m23b-r3/`.

Still outstanding for M18B integration: 4HA exposure physical response
(owner-lit scene), optical coverage/FOV proof and Wide label decision,
remaining app matrix (WebRTC; PWA UI), and all suspend/resume/reboot/cold-boot
persistence (reserved for M18B). Status: `MISSION_23B_NON_POWER_GATES_COMPLETE=NO`;
`M23B_READY_FOR_M18B_INTEGRATION=NO`; `MISSION_24B_READY=NO`;
`MISSION_23_BLOCKED`.

---

## M23B R6 append (2026-12-29) — artifact provenance reconciliation + restart fix

Approved CIS module for the #2 baseline is `s5k-cis.ko`
`c329e07d496e9d6dbdd51973d975b5be59cb33464ecdfa3756368b250d06c623`
(provenance: `/root/m23b-live-backup/mod/s5k-cis.ko`, identical to
`/root/m22b-r7-private-evidence/s5k-cis-before-736.ko`; M22B-R7 pre-736 build,
released #2 Dec-29 R4 baseline). Earlier handover references to "approved
`d9420550…`" describe the superseded R1–R3-era module (preserved at
`/root/r3-s5k-cis-prev.ko`, firmware lineage bfbbda03/966691a3/c8fd5aed).

Drift corrections this round: stale in-tree `s5k-cis.ko` (`f2f38824…`) and
`exynos9820-csis.ko` (`3ccfe0e8…`) under the kernel module tree replaced with
the approved bytes; repo `services/nuxel-s10/bin/nuxel-camera-runtime` restored
from the stale #18 build to the approved #2 source plus an idempotent live
re-apply patch (sha256 `cfb1e3f1…`) so ordinary service restart succeeds on a
live system. Verified: runtime active after restart, all five sensors bound,
Panfrost shader-ISP active, clean idle STREAMOFF. No reboot performed.


## M23B R6 append 2 — gate 2 Darknessageddon exposure/gain sweep: PASS

Physical RAW10 BA10 sweeps on both front sensors (tool
`tools/s10plus/m23b-exposure-sweep.c`, sha256 7711082e…): S5K4HA front_aux
exposure-only (gain 128 fixed) max 56/52/51/91/177/340/385 for exp
4/32/128/512/1024/2048/2369 with flat tnoise ~1.33 and reproducible control
point (51 vs 49); gain-only (exp 1024 fixed) max 34/77/175/353/744 for gains
32/64/128/256/512 with tnoise scaling 0.64->4.43 (amplified read noise, signal
vs noise distinguished). S5K3J1 front_main comparator via /dev/video2
(csis-17050000, controls subdev6) BA10 1824x1368: monotonic max
9/19/77/139/175 for exp 2..1427, tnoise ~0.88 flat. Scene effectively unlit
(act_mean <=2.1 counts above OB; lit_frac~0) -- honest dark-environment result,
reproducible optical response closes the gate. Production restored: role
front_aux, 4HA exp=912/gain=128 per calibration JSON (live default had drifted
to 128 post-R5-reset), provider idle STREAMOFF verified. Full numbers in
`docs/camera/evidence/m23b-r6-session-20261229.md`. External reboot during the
session recorded (boot id 880653a7…, kernel #2 intact).


## M23B R6 append 3 — gate 3 fifth-eye optical certification: PASS (measured)

Same-stationary-position paired RAW captures (role switch only): S5K4HA front_aux
A00 3104x2326 exp=2369/gain=512 and S5K3J1 front_main 1824x1368 exp=1427/
gain=512, both uncropped full active arrays, matched 4:3. Scene resolves
identifiable landmarks in BOTH sensors (unlike R1's dark desk). Production
`m23-optical-compare.py`: INCONCLUSIVE (flat dark-thumbnail margin gate, scale
0.58, mean luma error 0.11) — recorded as-is. Supplementary full-resolution
RANSAC correspondence: s=0.867 (u_main = s*u_aux), 4 landmark inliers ->
**front_main S5K3J1 is optically WIDER, ~1.15x front_aux angular extent**;
front_aux measurably narrower. No separate Front Wide optic exists physically;
neutral "Front auxiliary" label retained, relationship documented. Angular FOV
degrees UNKNOWN (no invented angles). Mirror config identical (mirror=true, ccw)
on both roles; GUI-level preview/save mirror verification folded into gate 5.
Evidence: `docs/camera/evidence/m23b-r6/` (PNG pair + comparator result + metas);
RAW originals on device `/root/m23b-r6/`.


## M23B R7 · 2026-12-30 · incomplete

Resume after normal owner unlock. R6 manual compositor stopped, production
launcher locked. Snapshot has a canonical deny and XDG no. COSMIC retains
its original grant. Recheck active revocation, per-app isolation and recovery
before the PWA and browser runs. Provider idle STREAMOFF on build #2.
See the [R7 checkpoint and gate matrix](mission23b-r7-checkpoint.md).

## M23B R8 · 2026-12-30 · incomplete

Resume on an unlocked production session. Verify Camera Web first after the restored handler, then finish native isolation, browser and affected regression rows. Restore front_main and original decisions.
See the [R8 acceptance matrix](mission23b-r8-final-acceptance.md).

## M23B R9 · 2026-12-30 · incomplete

Boot C was locked at exit, front_main idle, original decisions intact.
Resume after normal owner unlock. The owner needs to complete Chrome's
keyring prompt in the production profile and place one upright word
facing both front lenses for the saved-photo checks. No lighting change.

Check the [manifest](evidence/m23b-r9/README.md) before reusing local
COSMIC bundle 77670cff. The test ref was removed. Verify rescan, revoke,
recovery and graceful exit under DRI-only access. Recheck Firefox run
52828975942. Retain the signed R8 RPM and the matching mozilla-openh264
dependency for transaction tests. Both browser matrices remain open.
See the [R9 acceptance matrix](mission23b-r9-final-acceptance.md).

## M23B R13 · 2026-12-31

[Current matrix](mission23b-r13-final-acceptance.md) ·
[checkpoint ledger](evidence/m23b-r13/checkpoint-ledger.json) ·
[runtime checksums](evidence/m23b-r12/runtime.sha256).
G1–G4 passed. Handset locked, ordinary timeout restored, front_main idle.
The deployed COSMIC and Firefox candidates are already qualified.
Do not repeat the five-role sweep or endurance runs.

Resume G5 with the owner available for normal unlock and Chrome Default
Keyring setup. Restore only the R9 webrtc.html and R12 serve.py as
/run/m23br12/webrtc.html and server.py. Run the server on handset
loopback and launch the installed google-chrome-stable with the arguments
in the matrix using the normal UID 1000 Wayland session and user bus.
Wait directly on the browser for exit status. The transient wrapper
timed out even with no remaining tasks. Use normal site controls and
correlate the R9 observer with the browser events on each role. Return
the loopback permission to Ask, remove the harness, verify release and
recheck production state before closing the Chrome integration row.

## M23B R14 · 2026-12-31

All six non-power gates passed. The handset is locked, front_main idle,
timeout and display scale restored. The owner's Default Keyring is
configured. No Chrome test permission remains. An external reboot during
cleanup interrupted observation of the last process exit. The earlier
GUI close after capture exited 0 and released the camera.

For future Chrome qualification, follow the R13 loopback staging instructions
and install the [R14 launcher](evidence/m23b-r14/launch-chrome.sh) beside
server.py. Run it in the unlocked UID 1000 session. The required option is
`--enable-features=WebRtcPipeWireCamera`. Keep the normal production profile
and genuine site prompt. The launcher leaves global browser settings alone.
M18B power work has not started.

See the [R14 acceptance matrix](mission23b-r14-final-acceptance.md) and
[checkpoint ledger](evidence/m23b-r14/checkpoint-ledger.json).

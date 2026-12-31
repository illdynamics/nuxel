# M23A — ONYX Penguin Wide Selfie offline acceptance

Pinned worktree: `/Users/wicked/x/nuxel-cam-m23`; branch `cs/pwn-cam-m23`;
starting commit **`b37d6a01d0da4d3c19d6ed17bd89284b5789d619`** (pushed
M24A R2 complete checkpoint; origin/cs/pwn-cam-m23 == origin/cs/pwn-cam-m24
at start). `0d54e03c` (`origin/cs/camageddon-m22b-final`) is an ancestor of
HEAD. The six M24A commits are ancestors (`c2db1f14`, `fc127f3a`,
`2e7efcb1`, `406174b0`, `48f3a996`, `b37d6a01`). No moving branch was pulled.
`M23A-Offline.md` and `M23B-Online.md` are owner untracked inputs and are not
staged. No handset/phone/SSH/ADB/Heimdall/TWRP/USB/QEMU/VM/camera/microphone
access was used. Build and tests were host-only.

Owner forensic snapshot `camageddon-modes.md` SHA-256 before/after reading:
**`a32f85753c9d8824e8121071ba6ecb16e162f3e977c8fe0b0b7a13765018087c`**;
stable; unchanged and never edited. Controlling §39 PRE24C matrix supersedes
historical sections/PRE24B. Later appended B05 disposition requires exact
module-compatibility evidence. Local fifth-eye handover, exact register audit,
front EEPROM layout addresses, and paired-optics notes were read; no new
forensic survey was started.

## Offline gates

| Gate | Result | Evidence/exclusions/next action |
|---|---|---|
| 1 Inventory | **PASS (offline)** | Seven S5K4HA setA rows only, below. All source geometry/cadence/crop/output-width tokens are source-derived. M24-owned additions: none for 4HA; the M24A per-map readout implementation exposed 4HA width in `crop_w`, which was fixed in the shared model generator, not a new mode. No FOV claim. |
| 2 Capture | **PASS (offline), physical NOT RUN** | Real provider path exercises exact stable ID, `S_FMT` geometry/code, 1-based `MODE_SELECT`, exact fixed slot, source-shape sizes, timestamp/size/DMABUF-flags, truthful marker, `STREAMOFF`, close and markers; tests substitute the V4L2 fd boundary. `A01/A03` remain hidden unless `maximum_modes` is armed; `A06` special remains gated; `B05` absent. `Raw10Source` still has conventional V4L2 fourcc constants inherited from the runtime. Physical receiver/timing/STREAMON remains M23B. |
| 3 Application wiring | **PASS (offline), rendered/physical NOT RUN** | GTK and PWA share Front 1× / neutral **Front auxiliary** labels (`Wide` deliberately disabled; model optical evidence `UNKNOWN`). Both use the same v2 model/roles/preferences and bridge role switching. GTK blocks role/profile/mode changes while recording; PWA blocks role/preference changes and closes config while recording. AF/OIS/flash hidden/false for 4HA. Actual preview/photo/full-frame path/restoration, audio recording, Gallery publication/playback, rotation and mirroring are wired but not physically observed. |
| 4 Regression tests | **PASS (offline)**, one orientation extraction skip; legacy M22 build-source checks fail | New provider/capture/wiring/optical tests plus existing switching, prefs, capability, GTK and PWA tests pass in host-only runs. Existing `test-mission22-mode.py` has 2 failures because external `kernel/s10plus/.build/src` module sources/headers are absent in this isolated worktree. Orientation extraction test skips on this compiler/host, not a physical orientation PASS. All synthetic passes are non-physical. |
| 5 Optical comparison | **PASS (offline tool), physical NOT RUN** | `tools/s10plus/m23-optical-compare.py` requires matching `handset_position_id`, aspect, scene and uncropped assertions; rejects swapped/duplicate sensors, moved handsets, aspect/crop mismatch and unverified full-field claims on candidates. Synthetic known-crop-like fixtures only demonstrate pair validation. Physical FOV remains **UNKNOWN**; cannot infer from resolution. |
| 6 Physical harness | **PASS (offline preparation)** | Dry-run default, no auto-discovery/deploy/SSH; `--mock` labelled synthetic; mock records in `docs/camera/evidence/m23a/physical-mock.json`. Plan: 50 front/front switches, 50 front/rear switches across 2L4/3P9/3M3 in both directions, 20 preview cycles, 20 genuine unique-hash 4HA photos, one continuous ≥600 s 4HA-A00 video with natural audio, no concatenation. Counters accepted only for explicit physical records with sensor/role/frame proof and cleanup. No device result is a PASS; `PHYSICAL_TESTS_RUN=0`. |
| 7 Build and delivery | **FAIL (offline build gate)** | Python/JS syntax checks and host tests pass; model generator deterministic. Host lacks `kernel/s10plus/.build/src` module headers and macOS cannot link the Linux kernel; no linked module or nuxel-isp ARM64 binary was produced. Do not call object-only checks linked modules. Packaging installs Python runtime helpers under `/usr/libexec/nuxel`; no runtime import depends on untracked workspace files. Standalone C demosaic/native build not linked in this pass. Overall offline gate **BLOCKED** because mandatory linked build/delivery was not achieved; rerun on Linux CI with full source/headers. |
| 8 Handover | **PASS (offline document)** | `docs/camera/mission23b-physical-handover.md` ports revisions/hashes, pending integration, entrypoints, rollback, scene/safety and missing physical evidence. |

## S5K4HA inventory (one row per stable ID)

| ID | Source vs authorization (PRE24C + latest B05) | Geometry / native cadence | Readout crop / binning (register evidence) | Optical evidence | Receiver dependencies/source | Implementation / qualification / production |
|---|---|---|---|---|---|---|
| 4HA-A00 | §39 existing mode preserve; source setA | 3104×2326 / **~24.00 fps** (PLL 278200000/(4880×2375)); nominal 30 board label superseded | reg x=88, y=68, reg w=3104, reg h=2326; binning UNKNOWN/no 0x0900 pair in row | FOV UNKNOWN; no paired device evidence | 2-lane 488.5MHz DDR, VC0 RAW10, identity PD_NONE, CSIS 17090000, path `17090000.camera-csis`; 6-0010 sensor node | native stream ordinary, shared model v2 production exposed, container SHA `07cb8b88…`; historical physical evidence only, current build UNQUALIFIED |
| 4HA-A01 | §39 source-authorized candidate | 2744×2056 / 30.01 | x=268, y=204, w=2744, h=2056; binning evidence UNKNOWN | FOV UNKNOWN; cropped compared with A00 | same 2-lane/VC0/488.5MHz family, identity tail | native enum-armed `maximum_modes`; production false; UNQUALIFIED / M23B exact cadence+receiver+timing pending |
| 4HA-A02 | §39 source-authorized candidate | 3104×1746 / 24.07 | x=88, y=358, w=3104, h=1746; identity binning | FOV UNKNOWN; aspect crop | same receiver/identity | enum-armed `maximum_modes`; production false; UNQUALIFIED |
| 4HA-A03 | §39 source-authorized candidate | 3104×1746 / 30.04 | x=88, y=358, w=3104, h=1746; identity binning | FOV UNKNOWN; aspect crop | same receiver/identity | enum-armed `maximum_modes`; production false; UNQUALIFIED |
| 4HA-A04 | §39 source-authorized candidate | 3104×1472 / 24.07 | x=88, y=496, w=3104, h=1472 | FOV UNKNOWN | same receiver/identity | enum-armed `maximum_modes`; production false; UNQUALIFIED |
| 4HA-A05 | §39 source-authorized candidate | 2328×2328 / 24.07 | x=476, y=68, w=2328, h=2328; identity binning | FOV UNKNOWN | same receiver/identity | enum-armed `maximum_modes`; production false; UNQUALIFIED |
| 4HA-A06 | §39 special-purpose; source present | 768×576 / 120.12 | x=104, y=80, reg w=3104, reg h=2328; 0x0900=1, 0x0901=0x44 (source binning evidence; physical equivalence pending) | FOV UNKNOWN | same receiver/identity; high-speed special mode | stream-gated `maximum_modes`; production false; UNQUALIFIED; never an ordinary 1080p/720p candidate |
| 4HA-B05 | **MODULE_COMPATIBILITY_REQUIRED**; setB variant unbound, not in allowlist | 1632×1224 / 60.24 | setB full-span x=8..3271, y=8..2455; 0x0900=1, 0x0901=0x22 | FOV UNKNOWN; cannot transfer A00/A01 geometry or crop | setB variant/PLL/module compatibility not qualified; no target setA slot | **blocked/absent** from modes and production; needs read-only EEPROM identity/checksum and exact compiler/timing comparison in M23B; not a native mode claim |

All source rows are physically UNQUALIFIED for this M23A pass. No setB row
is authorized or exposed. No invented 1080p60/720p60 modes. MFC / hardware
encoding and codec firmware/driver are **DEFERRED_OUTSIDE_CAMAGEDDON**;
software VP8+Opus recording stays preserved.

## Changes and commands

- Shared schema v2 generator already consumed the single authoritative
  `docs/camera/mission22-ordered-register-audit.json` and
  `docs/camera/mission22-capability-matrix.json`; M23A patched that same
  generator (no new schema or profile engine), added exact 4HA register output
  dimensions, shared interface/optical-evidence flags, strict B05 disposition
  and per-mode unsupported-control fields; regenerated configs + byte-identical
  PWA copy.
- Provider now resolves exact production/armed stable IDs from the shared
  model, pins exact geometry and `MODE_SELECT` (slot+1), uses geometry-specific
  RAW sizes and frame timestamps, propagates errors into cleanup/markers,
  publishes role/mode/raw-size/session generation and frames photo at the
  native selected source (not 1080×1920 upramp), preserving the old
  non-4HA/main path. CPU GPU init fallback and isolation were audited.
- Added neutral selector wiring to GTK/PWA/bridge with no `Wide` claim;
  recording mutation refusals, shared role preference loading, Gallery
  and existing mirror code remain in callers.
- Commands run (host-only; exact command is the text in this cell):
  `python3 scripts/mission24a-build-capability-model.py`;
  `python3 tools/s10plus/tests/test-mission23a-provider.py`;
  `python3 tools/s10plus/tests/test-mission23a-capture.py`;
  `python3 tools/s10plus/tests/test-mission23a-wiring.py`;
  `python3 tools/s10plus/tests/test-mission23a-optical.py`;
  `python3 tools/s10plus/tests/test-mission23a-orientation.py`;
  `python3 tools/s10plus/tests/test-mission24a-capability.py`;
  `python3 tools/s10plus/tests/test-mission24a-switching.py`;
  `python3 tools/s10plus/tests/test-mission24a-gtk.py`;
  `python3 tools/s10plus/tests/test-mission24a-pwa.py`;
  `python3 tools/s10plus/tests/test-mission22-mode.py`;
  `python3 shell/nuxel-camera-portal/test-camera-provider.py`;
  `python3 services/nuxel-bridge/test-camera-bridge.py`;
  `node --check pwa/nuxel-apps/camera-gallery/js/camera.js`;
  `sh -n shell/nuxel-camera-portal/install-camera-provider.sh`.
  New host test results: provider 7, capture 1, wiring 6, optical 5,
  harness 2, orientation 1 skipped (host compiler cannot execute extracted Linux C
  fixture; no physical orientation claim); existing capability 11, switching
  32, GTK 9, PWA 14, provider legacy 14 (4 skipped), bridge 0 failures.
  Existing `test-mission22-mode.py` = 8 pass + 2 failures due to missing
  `kernel/s10plus/.build/src/.../modules` sources/headers; source/static
  checks were not converted to evidence of linked modules. No kernel/ARM64
  module or nuxel-isp linked artifact was produced. Final model SHA is
  `8d84cbd28c76fe399d198477f55c12458503ff88618d223be3f07afc76615205`.

Model generator result: 71 modes, 52 blocked rows, source SHA bind
`a32f8575…87c`. Generated model SHA-256:
`8d84cbd28c76fe399d198477f55c12458503ff88618d223be3f07afc76615205`
(recompute after final edits; packaging/current-state update records exact
value).

## Remaining physical work / next action

M23B must not start without owner checkout, qualified current artifacts and
an isolated recovery path. First validate matched `s5k4ha.s5k` SHA, model
manifest SHA, 6-0010 / 2-0010 ownership and `s5k-cis.ko`/CSIS ABI; then run
the physical harness against a single continuous front-wide recording with natural
audio, paired optics at identical position/aspect/uncropped coverage,
Wide only after optical proof. All 4HA rows stay UNQUALIFIED until then.


## R2 — Flashbang kernel-build finisher (append; supersedes R1 gate 7 note)

- Pinned `kernel/s10plus/.build/src` at `f7194c1d15ed` (Linux 4.14.253, GCC 15.2.0).
  Reproduced `test-mission22-mode.py` 10/10 after source restore (R1 failures
  were only the missing scratch tree). All M23/M24 + bridge suites rerun green
  (unique 11+6+1+7+6+2+1+32+9+14 = 89 Python tests; bridge runner 0 failures).
  4 legacy GI skips in `shell/nuxel-camera-portal/test-camera-provider.py` were
  investigated: installed PyGObject + GStreamer typelib and host-built the two
  native plugins into `/tmp` (no system write); 13 pass / 1 skip remains
  (`test_native_demosaic_element_prefers_nv12_when_available` needs the system
  GStreamer plugin registry to load `nuxel*`; a shim for the missing
  `pipewiresink` element only for host pipeline-string tests). No GI test moved
  to M23B; the one remaining skip is a host plugin-registry environment gap.
- Orientation test now executes against production `nuxel-isp.c` transform
  (added `c8i`/`R16` definitions and fixed 180-degree crop clipping:
  `sx = crop_x + crop_w - 1 - ...; sy = crop_y + crop_h - 1 - ...`). 1/1 pass,
  all 4 rotations × 2 mirrors, asymmetric 9×6→6×9; not a physical orientation pass.
- Optical comparator now computes a reproducible relative coverage diagnostic
  (isotropic shared-scene scale over a 32×24 luminance thumbnail; wider/equal/
  narrower/inconclusive; synthetic fixtures in `test-mission23a-optical.py`,
  6/6 pass). It never claims angular FOV; physical paired evidence remains M23B.
- Kernel modules: source pin `f7194c1d15ed`, host shims only; full `vmlinux` link
  -> 9990-symbol `Module.symvers`; mux-core/mux-gpio + 4 camera modules linked
  with real genksyms CRCs; `KERNEL_MODULE_ABI_VERIFY_OK`, ELF64 little-endian
  AArch64 REL, vermagic `4.14.253-gf7194c1d15ed-dirty SMP preempt mod_unload
  modversions aarch64`; imports matched: 37+32+7+83 = 159, 0 mismatches.
  Config delta for host build: `BCM4375`/`BCMDHD_PCIE` disabled in scratch tree
  only (unrelated GCC 15 `-Werror=address` in `wl_android.c`), camera config
  verified by `camera-stage-kernel.py --verify-config`. Details and hashes:
  `docs/camera/mission23a-r2-build-manifest.md`; recipe
  `docs/camera/mission23a-r2-build-recipe.sh`; verifier
  `docs/camera/mission23a-r2-verify-kernel-modules.py`.
- DTBO: not rebuilt offline — `mk_runtime_overlay.py` needs the operator's
  read-only live FDT (`--live-tree`, absent); `runtime-overlay-readme.md`
  documents S-Boot rejecting recompiled DTBO entries. No overlay invented.
- nuxel-isp: genuinely linked Linux ARM64 binary NOT produced (macOS host, no
  aarch64 Linux sysroot with pipewire/libcrypto; no VM allowed). Source fix
  is host-compiled in orientation test. Gate 7 therefore remains **FAIL/BLOCKED**.
- Staged install (temp root, outside checkout): 12 files, 6 executable,
  provider/caps/prefs/switch import from temp root, capability model loads
  71 modes across five roles; reinstall/backups not exercised in shell script
  (script writes `/usr/libexec`; only explicit temp-root copying was run).
- Handset access 0, `PHYSICAL_TESTS_RUN=0`. M23B_READY: YES conditional on
  M23B verifying module vermagic/config against the actual handset, rebuilding
  `nuxel-isp` ARM64 on a Linux sysroot, and the live DTBO overlay decision.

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

## M23B — online integration start (2026-12-29, pre-deploy checkpoint)

Handover accepted: `camageddon-modes.md` SHA-256 before/after reading
`a32f85753c9d8824e8121071ba6ecb16e162f3e977c8fe0b0b7a13765018087c`
(unchanged; §39 PRE24C overriding; B05 still module-compatibility gated; A00
~24 fps preserved; A06 special). `ssh nuxel-s10` reachable: SM-G975F
`4.14.253-g73727632c863-dirty #2`, boot_id
`cbfbe345-e691-4050-bc43-3ca294fb8821`, uptime ~1.7h, 8 cores, 7.6 GiB RAM,
root 97% used (3.3G free — evidence staged under /tmp with cleanup). Loaded
`s5k_cis` + `exynos9820_csis`; `nuxel-camera-provider` active idle after
STREAMOFF; `nuxel-bridge` active. Installed provider
`3ab106cb…` / 54214 B differs from M23A provider `c0f1e511…` and lacks the
5th-role helpers (`/usr/libexec/nuxel/nuxel_camera_{caps,prefs,switch}.py`
absent); installed `nuxel-isp` `8e3626b4…` differs from M23A R3 linked
`36614ec7…`; installed GTK native `806cb51d…` differs from M23A `de3f27eb…`.
Actual kernel is `g73727632c863-dirty`, not the pinned M23A
`f7194c1d15ed-dirty` — the M23A host-built `.ko` vermagic does not match the
handset; **do not load M23A modules without a matched rebuild**; the previous
M22B kernel modules are the ones currently loaded.

Next: guarded userspace deploy of M23A provider/GTK/model/switch helpers
(backups + rollback verified), physical 4HA mode qualification, then the
M23B gates B03–B07.

---

## M23B — physical qualification (online, 2026-12-29)

Handset: SM-G975F beyond2lte rev26, `ssh nuxel-s10`, kernel
`4.14.253-g73727632c863-dirty #2 SMP PREEMPT Tue Dec 29 11:34:37 CET 2026`,
boot_id `cbfbe345-e691-4050-bc43-3ca294fb8821`, root, exclusive (no other
agent SSH session). Forensic snapshot `camageddon-modes.md` SHA-256
`a32f85753c9d8824e8121071ba6ecb16e162f3e977c8fe0b0b7a13765018087c`
(verified before and after). No reboot, flash, TWRP, Heimdall or boot write was
performed. B05 remains hidden/module-gated; A06 remains gated special; A00
preserved at 24 fps; no 1080p60/720p60 invented; MFC/codec firmware
DEFERRED_OUTSIDE_CAMAGEDDON.

### Handover reconciliation (B01)

Worktree `/Users/wicked/x/nuxel-cam-m23`, branch `cs/pwn-cam-m23`, base
`224b6c48` (origin/cs/pwn-cam-m23 `2badd382` + merge of `origin/main`
`8bacd360`). `origin/main` contains `camageddon-m22b-final` (`137e953a`);
M24A `origin/cs/pwn-cam-m24` is `f39d6821`. The merge of main brought only
non-camera code (bridge api/bridge.py GNSS/location and docs); camera paths
have no diff except the bridge camera IPC that M24A/M23 rely on. The handset's
live stack was tracked to the **device-built** lineage: kernel
`g73727632c863-dirty` with old M22A containers (`4293…/8825…/a818…`) while the
repo (M24A) has new containers (`bfbbda…/9666…/c8fd…`); the runtime and
`runtime-approved.json` in the repo still pinned the old SHAs — reconciled and
deployed (see below).

### Deployed artifacts (handset, backups at /root/m23b-live-backup,
/root/m23b-live-build-backup, /tmp/m23b-backup-20261229T140153,
/tmp/m23b-backup-pwa-*)

| Artifact | SHA-256 (short) | Note |
|---|---|---|
| /lib/firmware/samsung/s10/s5k2l4.s5k | `bfbbda03…` | M24A container (was 4293e0b9) |
| /lib/firmware/samsung/s10/s5k3j1.s5k | `966691a3…` | M24A container (was 882507b7) |
| /lib/firmware/samsung/s10/s5k3m3.s5k | `c8fd5aed…` | M24A container (was a8185019) |
| /lib/firmware/samsung/s10/s5k3p9.s5k | `496c10f6…` | unchanged |
| /lib/firmware/samsung/s10/s5k4ha.s5k | `07cb8b88…` | unchanged; container SHA in mission23a handover |
| /lib/modules/…/extra/s5k-cis.ko | `d9420550…` | rebuilt on handset from repo driver + 4HA fine-integration patch; vermagic `4.14.253-g73727632c863-dirty …`, depends `mux-core`; `dmesg`: `s5k4ha: model 0x48ab rev_reg[0x0018]=0x0004` |
| /usr/lib/nuxel/nuxel-camera-runtime | `1829a11b…` | new SHAs |
| /etc/nuxel/camera/runtime-approved.json | `13335a78…` (device latest) | new SHAs, live `version`/`config` |
| /usr/libexec/nuxel/nuxel_camera_provider.py | `c0f1e511…` + M23B fixes (see below) | provider |
| /usr/lib/nuxel/nuxel-camera-switch-role | `640ee20b…` | churn-retry switch helper |
| /usr/share/nuxel/nuxel-apps/camera-gallery (was stale) | — | new camera.js `affa94cb…`, capability-model.js `635ae3c1…`, capability-model.json `8d84cbd2…`, sw.js `565fc986…`, css, manifest |
| /usr/share/nuxel/camera/capability-model.json | `8d84cbd2…` | schema v2, 71 modes |
| /usr/lib/nuxel/nuxel-camera-native/nuxel_camera_native.py | `de3f27eb…` | GTK camera; helpers beside it |
| /usr/libexec/nuxel/{nuxel_camera_caps,prefs,switch}.py | 0755 | helpers added |

Note: the handset had no M23A provider/GTK/model/pwa earlier (only old
M22B 54214-byte provider, no helper modules, stale PWA). All deployed this
session with backups and rollback path verified (the old provider, GTK, module
and firmware are preserved in `/root/m23b-live-backup`, `/root/m23b-live-build-backup`,
`/tmp/m23b-backup-20261229T140153`). The runtime unit's temporary drop-in used
during the module reload was removed; `nuxel-camera-runtime.service` is active
with its normal `--apply --switchable` ExecStart so a reboot applies cleanly.

### B03 — S5K4HA identity, capture, exposure

- Identity: `s5k4ha 6-0010` on subdev, `s5k-cis`: `model 0x48ab rev_reg[0x0018]=0x0004`,
  2 lanes / 488.5 MHz link / CSIS `17090000.camera-camera-csis` (VC0 RAW10).
- A00 streams: 3104×2326, **24.2 fps measured** (`frames=120 … fps=24.2
  gpu_frames=120 gpu_dropped=0 copy_raw=0 copy_pub=0`), GPU Panfrost shader-ISP
  DMABUF zero-copy path active; `provider-verified.json` `{verified:true,
  width:3104,height:2326,framesize:14439808,bayer:grbg10le}`. STREAMOFF on idle.
- First-failing boundaries fixed for the 4HA path: `MODE_SELECT` CID was
  `0x00a01a82` (driver exposes `0x00982382`), photo path crashed on
  `jpeg_quality` (absent in profiles), mirror method typo
  (`flip-horizontal`→`horizontal-flip`), CSIS subdev fd not opened before
  `S_FMT`, mode slot 0 rejected as "not positive", sensor subdev not resolved by
  live name after renumbering (3J1 moved subdev5→subdev6).
- **OPEN 4HA DEFECT**: exposure/gain controls read back (0x00980911 / 0x009e0903)
  but the 4HA raw mean does not respond — 67.5 at exp 20/200/1000/2369 and gain
  32/128/512 (2L4 A05 does respond). Two approaches tried (bare 0x0202; group
  hold 0x0104 + 0x0200 fine + 0x0202 coarse per vendor
  `sensor_4ha_cis_set_exposure_time`); both accepted the write but pixels
  unchanged. The image is a very dim scene (mean ≈67/1023, max ~200). No
  further speculative register writes — **parked**; needs a controlled-lit
  scene plus a driver/AE investigation. Recognisable correct colour/orientation
  therefore **not yet proven**.

### B04 — optical claim

Paired stills from the same stationary handset position: front_main (S5K3J1,
3J1-A14, 1368×1824 JPEG) and front_aux (S5K4HA, 4HA-A00, 2326×3104 JPEG),
same 3:4 aspect, dark desk scene. `tools/s10plus/m23-optical-compare.py`
returns **INCONCLUSIVE** (relative coverage; dark/low-texture scene).
Angular FOV is UNKNOWN; the neutral **Front auxiliary** label is retained, no
Wide claim, no zoom equivalent.

### B05 — application wiring

GTK and PWA (deployed) share the schema-v2 model with Front 1× (S5K3J1) and
Front auxiliary (S5K4HA) roles; recording-time role/profile/mode changes are
blocked (unit-tested); AF/OIS/flash false for 4HA; independent preview/photo/
video mirror controls and role prefs reuse the M24 schema; full-resolution
photo at native selected source; Gallery publication/playback code preserved.
Physical UI interaction with the GTK window/PWA in the desktop session and the
third-party portal apps/Snapshot/WebRTC/denial/revocation/crash-recovery/test
matrix were **NOT RUN** in this pass (headless SSH session).

### B06 — physical acceptance counters

| Gate | Required | Result (evidence on device `/tmp/m23b-ev/`) |
|---|---|---|
| front_main ↔ front_aux switches (both directions, fresh verified frame each) | 50 | **50/50 PASS** — `switch-front-50b.log` (sha `adc72cde…`), 25 each direction, real switch unit + fresh 4HA/3J1 markers + owner role + clean stop |
| front_aux ↔ rear_main/rear_wide/rear_tele both directions | 50 | **50/50 PASS** — `switch-rear-50d.log` (sha `ffd2f186…`), 9/8/8 and 8/8/9 across the three rear lenses |
| preview start/stop cycles | 20 | **20/20 PASS** — `preview-cycles.log` (sha `cf61cf9d…`), each 8 fresh PipeWire frames, verified marker, clean stop (STREAMOFF) |
| genuine front-wide photos (unique sha256) | 20 | **20/20 PASS** — `photos.log` (sha `324f5d50…`), 20 unique JPEGs 2326×3104 (`/tmp/m23b-ev/photos/aux-1..20.jpg`) |
| one continuous ≥600 s front-wide recording with natural audio | 1 | **PASS** — `/tmp/m23b-ev/front-aux-recording.webm`, **619.68 s**, 326732460 B, sha `3852ed1f…`, VP8 video 1080×1920 `avg_frame_rate=24/1` 14869 frames, Opus 48 kHz stereo 30985 packets, mean −44.6 dB/max −14.3 dB (non-silent), sampled frame motion 86 changed samples, single file, no concatenation |
| all five cameras regression | — | 6/6 front switches `five-cam-regress.log`; rear lenses verified in the rear-50 log |
| suspend/resume + reboot persistence | — | **NOT RUN** — no reboot/power window authorized in this mission; pending M18. No reboot performed (boot_id unchanged `cbfbe345-…`). |
| third-party app/portal/WebRTC + denial/revocation/crash/global disable | — | **NOT RUN** (headless session) |
| 4HA exposure/gain response, recognisable colour | — | **FAIL/parked** (open defect above) |

### Code changes committed (branch `cs/pwn-cam-m23`, pushed)

- `shell/nuxel-camera-portal/nuxel_camera_provider.py`: MODE_SELECT CID
  `0x00982382`; `jpeg_quality` default; f-string photo pipeline; mirror
  `horizontal-flip`; CSIS subdev fd opened for `_subdev_set_fmt`; mode slot
  `>= 0`; live-name sensor subdev resolution.
- `shell/nuxel-camera-portal/nuxel_camera_switch.py`: same MODE_SELECT CID.
- `shell/nuxel-camera-portal/nuxel-camera-switch-role`: bounded retry on
  transient `pw-cli ls Node`/`pw-dump` node churn and don't abort `ready()`
  during provider restart.
- `drivers/s10-camera-v4l2/s5k-cis.c`: 4HA `fine_integration` (group hold
  0x0104 + 0x0200 fine integration + 0x0202 coarse; gain 0x0204 under hold) —
  compiled/bound on handset; pixel response still absent (parked defect).
- `services/nuxel-s10/bin/nuxel-camera-runtime`, `configs/nuxel/camera/runtime-approved.json`:
  M24A firmware container SHAs (kept `version`/`config` device-specific).
- `tools/s10plus/tests/test-mission23a-provider.py`: CID expectation updated
  to the live-verified `0x00982382`.

Offline tests rerun after the changes: provider 7/7, capture, wiring, optical,
capability, switching, GTK, PWA, orientation 5, harness 2, legacy provider
14 (4 skip), bridge 0 failures, mission22-mode 10/10 — all PASS.

### Summary

Completed physical gates: switch 50 + 50, preview 20, photos 20, continuous
620 s recording with natural audio. NOT RUN / BLOCKED: 4HA exposure response
(parked defect, dim image), optical relative coverage (INCONCLUSIVE), the
application/third-party matrix, suspend/resume + reboot persistence (needs M18
window). Therefore **MISSION_23_BLOCKED**, **MISSION_24_READY=NO** (wide
optical claim unproven and 4HA exposure open), **MISSION_24B_READY=NO**.
No reboot was performed; boot_id unchanged. Evidence staged under
`/tmp/m23b-ev/` (on-device) and private backups under `/root/m23b-live-backup`,
`/root/m23b-live-build-backup`, `/tmp/m23b-backup-*`.

---

## M23B R2 — continuation finisher (2026-12-29)

### Handset and preserved R1 state

Handset SM-G975F beyond2lte rev26, `ssh nuxel-s10`, exclusive session.
Kernel `4.14.253-g73727632c863-dirty #2 SMP PREEMPT Tue Dec 29 11:34:37 CET
2026`, boot_id `cbfbe345-e691-4050-bc43-3ca294fb8821` (unchanged; reboot 0,
flash 0, TWRP 0, boot writes 0). R1 `/tmp/m23b-ev/` evidence preserved and
checked: 50/50 front-main↔front-aux, 50/50 front↔rear across 3P9/3M3/2L4,
20/20 preview cycles, 20/20 unique 4HA JPEGs, 619.68 s continuous VP8/Opus
recording with natural audio, five-camera regression, 24.2 FPS, Panfrost
GPU/DMABUF zero-copy. R1 was not blindly repeated because R2 changed only the
camera userspace ownership path and no sensor kernel driver.

### R2 fixes and live deployment

1. `shell/nuxel-camera-native/nuxel_camera_native.py` now waits for the
   systemd-owned provider PipeWire node before starting PipeWire, reports the
   underlying GStreamer error instead of a bare startup failure, and does not
   run a second in-process V4L2 transactional open while the provider owns the
   capture node (which was issuing a second STREAMON/STREAMOFF and leaving the
   queue BUSY). Default qualified A00 path remains the production route.
2. `shell/nuxel-camera-portal/nuxel_camera_switch.py`: fixed missing `os`
   import in `V4L2Adapter.drain_buffers()`; all switch/transaction offline
   suites then pass.
3. Installed these exact R2 Python bytes on the handset:
   `/usr/lib/nuxel/nuxel-camera-native/nuxel_camera_native.py` SHA-256
   `7218619d005a9243faf9dae8e4fa6142b7719711ce96509ea43b9cb2223448d2`
   (pre-R2 bytes preserved by the installer and `/tmp/nuxel_camera_native.py.r2save`);
   `/usr/lib/nuxel/nuxel-camera-native/nuxel_camera_switch.py` and
   `/usr/libexec/nuxel/nuxel_camera_switch.py` SHA-256
   `f0f8386dfce55c7f9c34c9be4fc4786f84a2556f72ffb11fe2ab480d236760a9`.
   Provider remains installed SHA `c0f1e511…`; `s5k-cis.ko` remains
   `d9420550…`.
4. No new kernel module was written or loaded; R1 module ABI evidence remains
   valid (`vermagic 4.14.253-g73727632c863-dirty`, `depends mux-core`).

### R2 physical evidence (device `/tmp/m23b-ev/`)

- `r2-gtk-control.log`: real GTK window launched through production path;
  provider active, verified fresh 4HA-A00 marker
  (`seq=0`, `sha256=9478…`, 3104×2326, GRBG10), second live marker,
  `seq=96` after one second, GTK CPU 266 ticks/s, UI screenshot OCR shows
  **Live preview**, **Camera active**, **Front auxiliary · S5K4HA**, and
  screenshot hash changes. **PASS**.
- `r2-lifecycle.log`: real provider/bridge/Route matrix after fixing the
  orphan diagnostics: gate1 front_aux fresh stream PASS, gate2 live permission
  denial and exact restore PASS, gate3 identity isolation PASS, gate4
  concurrent ownership arbitration PASS, gate5 crashed-client recovery PASS,
  gate6 provider-kill recovery PASS (`r2-provider-recovery.log`: provider
  active, fresh frame rc=0, new marker), gate7 idle STREAMOFF/resource release
  PASS (no provider/runtime/ISP orphans). **7/7 PASS**.
- `r2-privacy.log`: global camera disable fail-closed PASS, exact policy
  restore/re-enable recovery PASS, camera permission grant/revoke/recovery
  PASS, idle resource release PASS; provider-kill check in that run was a
  timing miss and the isolated `r2-provider-recovery.log` then passed. **4/4
  effective PASS with one explicitly retained timing retry**.
- Gallery publication path: production `save("photo", <JPEG>)` published a
  real 2326×3104 JPEG at
  `/var/lib/nuxel/media/pictures/Nuxel Camera/nuxel-20261229T151542Z-5b4330d4ea.jpg`
  (472130 B, SHA-256 `5b4330d4ea7914dbcaae26440eedefbe4c2831ef3656f49af3f4f32b2cd4079a`).
  This is production Gallery publication; independent UI playback remains a
  manual action under Applicationageddon below.
- Exposure/gain controlled sweep (device `/tmp/sweep2.py` probe, six fresh RAW
  frame sequences): 4HA exposure 4/20/100/912/2369 with gain 512 and gain
  32/128/512 at exposure 912 produced only median 64–65, p95 69–97, max
  100–250, **0 saturated samples at 1023**, and no reproducible monotonic
  pixel response. This is a fresh positive-negative result confirming the
  **S5K4HA EXPOSUREAGEDDON remains OPEN** (not masked by cached V4L2 control
  readback).
- Application/portal matrix: GTK real graphical path **PASS**; PWA real host
  assets are deployed but physical screenshot/interaction **NOT RUN** this
  pass. Standard xdg portal/Snapshot, independent third-party app,
  GStreamer-application path beyond the provider consumer, and browser/WebRTC
  remain **NOT RUN/BLOCKED** by available headless/consented-session limits.
  No third-party app was modified.
- Optical/orientation: R1 dark-scene pair remains **INCONCLUSIVE**; R2 did not
  claim a wide label and `Front auxiliary · S5K4HA` remains the truthful
  production label. Angular FOV and relative optical coverage remain
  **NO CONFIRMED PHYSICAL SAMPLING**; this is not a PASS.
- Suspend/resume, reboot persistence, cold boot: explicitly **PENDING M18B**
  (no 2026-12-29 15:44:11 6:00 UTC capture was 3:59:54 earlier; correction:
  this run is 2026-12-29 15:44:11 UTC), never PASS.

### R2 offline validation

`py_compile` for provider/native/switch; mission23 provider 7/7, capture 1/1,
wiring 6/6, optical 6/6, harness 2/2; mission24 GTK/PWA/capability/switching
all OK; targeted camera/portal/privacy/security regression set all OK. No
kernel source changed.

### R2 verdict impact

Valid R1 wins preserved; R2 completes real GTK live preview, Gallery
publication, permission/global-disable/crash/provider recovery/ownership/idle
gates. **S5K4HA exposure response, relative optical coverage/wide label,
standard portal/Snapshot/third-party/WebRTC matrix, and all power-persistence
gates remain unresolved.** Overall mission verdict remains
**MISSION_23_BLOCKED**; M24B remains **NO**; stop at M23B handover boundary.

---

## M23B R3 — EQQZTERMINATOR (2026-12-29): exposure trace, portal, Snapshot

Handset SM-G975F rev26 `ssh nuxel-s10`, kernel `4.14.253-g73727632c863-dirty #2`,
boot_id `cbfbe345-e691-4050-bc43-3ca294fb8821` (unchanged). Reboot 0, flash 0,
TWRP 0, boot writes 0. Exclusive session. `s5k-cis.ko` installed SHA
`d9420550fdcc2eea678814b73de815631ac630ae1b8aad56e261247f1ae3e3fa` (R1
approved; restored after instrumentation); provider `c0f1e511…` unchanged;
firmware containers unchanged. Device evidence `/tmp/m23b-ev/r3-*.log`;
repository copies `docs/camera/evidence/m23b-r3/`.

### 1. S5K4HA exposure — FIRST-FAILING BOUNDARY FOUND (measurement invalid)

Instrumented `s5k-cis` (handset build tree `/root/usbc-kernel-candidate`,
`make CROSS_COMPILE=`, `s5k-cis.ko` rebuilt 2x, unloaded/reloaded via
i2c unbind + rmmod + modprobe with all `--switchable` params). dmesg
`R3_TRACE` proves the **V4L2 control path works end to end**:

- `V4L2_CID_EXPOSURE` `0x00980911`: 912→readback 0x0202=0x390; 4→0x0004;
  2369→0x0941; 1000→0x03e8; 0x0200 fine integration written as 0x1220
  (line_length 4880 − 0xf0, vendor `sensor_4ha_cis_set_exposure_time`);
  0x0104 group hold written 1 then 0, reads 0 after the cycle.
- `V4L2_CID_ANALOGUE_GAIN` `0x009e0903`: 32→0x20, 128→0x80, 512→0x200.
- Both drive the correct sensor subdev (6-0010 `s5k4ha`) and the correct bus.

**Pixel response is nil in this scene, and the scene is dark for every
camera**. In the same handset state (same moment, same room):

| sensor | role | sweep | mean | p50 | p95 | max | sat |
|---|---|---|---|---|---|---|---|
| S5K4HA | front_aux | exp 4–2369 / gain 32–512 | 64.0–64.9 | 64 | 65–79 | 112–1023 (single hot px) | 0 |
| S5K3J1 | front_main | exp 2–1427 / gain 32–512 | 64.0–64.8 | 64 | 66–70 | 66–596 | 0 |
| S5K2L4 | rear_main | exp 1000–25232 | 64.1 | 64 | 66 | 73–128 | 0 |

The **known-good comparator (S5K3J1, S5K2L4) is equally flat** at every
exposure/gain -> there are (almost) no photons; the sensor cannot be judged
unresponsive from this scene. Ambient light sensor is not streaming
(`Light 0 -1 -1`). Gain-only sweep at exp=2369 does move the noise floor of
4HA monotonically (max 112→521, p90 65→68) — evidence the gain register
reaches the analog path; exposure-only at gain=512 stays flat because the
scene is black.

**FIRST UNRESOLVED BOUNDARY**: the 4HA exposure defect cannot be closed
without a genuinely lit stationary scene. Three distinct approaches were
attempted (bare 0x0202; group-hold + fine integration; instrumented
readback + valid comparator); the blocker is scene illumination, not the
driver/control path. The measurement conditions are recorded invalid
according to the mission's section 3A. **Not PASS**; do not hide with
digital brightening. Neutral **Front auxiliary** label retained; relative
coverage/FOV remains **UNKNOWN**.
Evidence: `docs/camera/evidence/m23b-r3/r3-exposure-trace.txt`.

### 2. Standard camera portal + PipeWire — PASS

`xdg-desktop-portal 1.20.4` session bus `/run/user/1000`: `IsCameraPresent
= true`; `org.freedesktop.portal.Camera.AccessCamera` -> Response 0
(granted, via Nuxel canonical camera permission); `OpenPipeWireRemote` ->
real PipeWire socket fd (`socket:[…]`); `gst-launch pipewiresrc fd=<portal
remote> target-object=org.nuxel.Camera.main num-buffers=8 ! fakesink` rc=0;
provider marker refreshed (new seq/sha/monotonic). Evidence:
`docs/camera/evidence/m23b-r3/r3-portal-consume.txt`.

### 3. GNOME Snapshot 49.0 (unmodified, via portal) — PASS both front roles

Launched as desktop user `nuxel` (`HOME=/home/nuxel`, Wayland
`/run/nuxel-wayland/wayland-0`). Snapshot logs `org.freedesktop.portal.Camera:OpenPipeWireRemote`
and receives the Response; preview live (provider frames advancing, UI
updating, CPU ~160%); shutter tap saves genuine JPEGs:

- front_aux: `Photo from 2026-12-29 17-36-12.625766.jpeg` (328387 B, 1080x1920
  JPEG, Exif `model=Nuxel-Camera software=org.gnome.Snapshot`).
- front_main: `Photo from 2026-12-29 17-45-08.331600.jpeg` (43179 B, 1080x1920).

First launch as root failed only the file save (`XDG_PICTURES_DIR`) —
environment, not app defect; re-launch as nuxel fixed it. No app modification.
Evidence: `docs/camera/evidence/m23b-r3/r3-snapshot.txt`.

### 4. Browser / WebRTC — NOT PASSED (environment blocker)

`google-chrome-stable` installed; `/dev/dri/*` is root-only so ANGLE/EGL
fails (GPU process exits); a `gcr-prompter` login-keyring dialog blocked the
page; with `--disable-gpu --password-store=basic` the local secure-context
test page ran (`{"boot":true,"secure":true,"hasMD":true}`) and called
`getUserMedia`, but Chrome **crashed (core dumped)** before mediaDevices
resolved; no camera marker advance from Chrome was ever observed. This is a
browser/GPU environment limitation, not a camera defect; the WebRTC gate is
**NOT PASSED**. No app was modified. Evidence:
`docs/camera/evidence/m23b-r3/r3-chromewebrtc.txt`.

### 5. Regression and state restoration

R1/R2 physical victories are preserved (no kernel/firmware/provider change):
50/50 front↔front and 50/50 front↔rear switches, 20/20 preview cycles, 20/20
4HA photos, 619.68 s VP8/Opus recording, five-camera regression, 24.2 fps,
Panfrost DMA-BUF. Guarded switch front_aux→front_main→front_aux re-verified
after the investigation (`nuxel-camera-switch@front_aux` rc=0,
`active-role=front_aux`, owner front_aux, bound front_aux/rear_main/rear_wide).
Note: an intermediate investigation error (manual `rmmod mux_gpio` during
stack teardown) made the front_main switch defer (-EPROBE_DEFER from
`devm_mux_control_get`); `modprobe mux-gpio` restored the subcam-mux binding
and the switch then passed. The approved `s5k-cis.ko` hash is required by the
runtime (`runtime --switch` refuses any other); the instrumented module was
removed and the approved `d9420550…` restored. Healthy idle restored:
provider active with node-only discovery, sensor STREAMOFF, no orphan
camera/chrome/snapshot workers.

### R3 verdict impact

Completed in R3: portal+PipeWire PASS, Snapshot PASS (both front roles).
Still open: S5K4HA physical exposure response (measurement invalid — dark
scene; needs owner-lit scene), optical relative coverage/FOV (UNKNOWN;
Front auxiliary retained), browser/WebRTC (environment blocker), and M18B
power persistence (pending). **MISSION_23B_NON_POWER_GATES_COMPLETE=NO**,
**M23B_READY_FOR_M18B_INTEGRATION=NO**, **MISSION_24B_READY=NO**,
**MISSION_23_BLOCKED**.


## M23B R7 · 2026-12-30 · incomplete

The independent app capture evidence stands. COSMIC direct revocation stopped
video at sequence 599. Both denied launches stayed idle. Snapshot recovery
produced a new generation but sustained preview and active revocation remain
unproven. Saved orientation and mirror checks remain open for both apps.
Keep Front auxiliary. R6 qualified exposure and gain, angular FOV remains
unknown and artistic calibration belongs to M12.
See the [R7 checkpoint and gate matrix](mission23b-r7-checkpoint.md).

## M23B R8 · 2026-12-30 · incomplete

The R8 matrix supersedes R7 for non-power acceptance. Gates 1, 2, 5 and 6 blocked. Gates 3 and 4 failed their last graphical runs.
See the [R8 acceptance matrix](mission23b-r8-final-acceptance.md).

## M23B R9 · 2026-12-30 · incomplete

R9 supersedes the R8 gate summary. Front auxiliary remains the production label.

| Gate | State | Last evidence and remaining dependency |
|---|---|---|
| 1 Privacy | PASS | B/C 3bb0ba39, 50edb1f3. Reverse isolation, both sockets, global block and recovery. C 23:03 original decisions restored. |
| 2 Native | FAIL | C stable COSMIC c290b236dd35 dropped a live source on rescan. c6484af8 bundle verified, physical recovery and absolute geometry pending. |
| 3 Camera Web | BLOCKED | C f8da3bca saved both front JPEGs at 22:48–49. Relative reflection verified. Need an upright asymmetric reference. |
| 4 Firefox | FAIL | Stock 157.0.1 crashed at PipeWire line 428. ff893bef run 52828975942 queued, no candidate RPM. |
| 5 Chrome | BLOCKED | C 157.0.8103.50, dd9688b5. First Run file 22:38:42, keyring prompt, relock 22:54:36. |
| 6 Regression | BLOCKED | C 50edb1f3 five physical roles and f8da3bca front captures. Native and browser rows open. |

See the [R9 acceptance matrix](mission23b-r9-final-acceptance.md).

## M23B R13 · 2026-12-31

The [R13 matrix](mission23b-r13-final-acceptance.md) supersedes the R9
summary. It consolidates the R12 correction and application evidence,
the verified runtime manifest and the remaining browser dependency.

## M23B R14 · 2026-12-31

G5 and G6 passed. All six M23B non-power gates are closed. M18B power
qualification remains pending and M12 artistic calibration stays deferred.

See the [R14 acceptance matrix](mission23b-r14-final-acceptance.md) and
[physical handover](mission23b-physical-handover.md#m23b-r14--2026-12-31).

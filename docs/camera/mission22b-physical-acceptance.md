# Mission 22B — physical acceptance checkpoint

Date: 2026-12-27 (Europe/Amsterdam)

**Status: `MISSION_22_BLOCKED`**

This records the entry checks and blockers, not a Mission 22 pass. No candidate module,
firmware table, overlay, kernel or boot image was deployed. The physical
qualification gates in §§02–19 remain open.

## 1. Governing scope and evidence

- Active worktree: `~/x/nuxel-cam-m22b-final`.
- Active branch: `cs/camageddon-m22b-final`, tracking
  `origin/cs/camageddon-m22b-final`; integration target `main`.
- Verified consolidated checkpoint and remote `main` ancestor:
  `679daeb3ff9a0e03689d1db96f1559c0c3961659` (PR #140 merged).
- Authoritative research: `./camageddon-modes.md`, 570,623 bytes, 4,714 lines,
  SHA-256 `a32f85753c9d8824e8121071ba6ecb16e162f3e977c8fe0b0b7a13765018087c`,
  matching the reported consolidated hash. PRE24C §39 is the controlling
  authorization matrix; §57 is historical where superseded. Source authorization
  is not deployment or physical qualification.
- Local handling preserved existing work; no tracked implementation file was changed. Pre-existing
  untracked `pwn/mfc-fw-out/mfc_fw.bin` was left untouched and uncommitted.
  Hardware-coded MFC, codec firmware and FIMG2D are
  `DEFERRED_OUTSIDE_CAMAGEDDON`, never PASS.

## 2. Exclusive ownership and reachability

- Ownership is **not** established. The prompt identifies FLASHBANG as sole
  online agent, but the handset showed an active unowned camera application and
  V4L2 holder on the first read-only entry.
- `ssh nuxel-s10` (ZeroTier `10.11.12.99:22`) timed out or reported no route,
  while the physical USB SSH endpoint `root@10.100.10.1:2022` responded. This
  endpoint was used only for non-mutating identity, process, file and device
  health reads.
- The USB endpoint confirmed an existing `nuxel-app-camera-1798379789076.service`
  (`io.github.cosmic_utils.camera`, PID 43201 / elapsed ~43 min), active
  `nuxel-camera-runtime` PID 74632 and `nuxel-isp` PID 74640, `/dev/video0`
  and `/dev/v4l-subdev1` held by PID 74640, `owner.json` `rear_main`, and one
  active CSIS node (`17030000.camera-csis`). No lock-free handover was shown.
- No process was killed, no app was closed, no lease was taken, no service was
  restarted, and no reboot was issued. Therefore no capture or deployment was
  attempted. `HANDSET_RELEASED=NO`; `MISSION_23_READY=NO`.

## 3. Verified reachable live baseline (USB SSH, read-only)

| Field | Observed |
|---|---|
| Device DT model | Samsung BEYOND2LTE EUR OPEN 26 board based on EXYNOS9820 |
| Kernel | `4.14.253-g73727632c863-dirty #18 SMP PREEMPT Mon Dec 21 09:47:22 CET 2026` |
| Boot ID | `62b9d790-a2e4-4f3c-81ef-e7caa723411e` |
| Boot/health | Active boot; no reboot during M22B; failed-unit query not conclusively classified |
| Media nodes | `/dev/media0..2`, `/dev/video0..3`, `/dev/v4l-subdev0..5` present alongside pre-existing video nodes |
| Active owner | PID 74632/74640, `owner.json` `rear_main`, `/dev/video0` plus `/dev/v4l-subdev1`; one CSIS active |
| Camera runtime | `nuxel-camera-runtime --status`: `busy: true`, owner sensor `rear_main` |
| Provider/ISP state | `nuxel-camera-provider.service` active; active generation `rear_main`; latest provider log generation break at 15:10:56 (`QBUF failed errno=5`) and restart |
| SSH health | Both `sshd` and `nuxel-usb-ssh` active; listener USB `10.100.10.1:2022` and ZeroTier `10.11.12.99:22`; direct TCP/ICMP probe to ZeroTier was inconclusive |
| Storage/memory | root `/dev/sda31`: 941 MiB available (100% used); 7.4 GiB RAM, ~5.4 GiB available at one check |
| Thermal | observed `thermal_zone` samples 38.1–74.0 °C, no on-device thermal action |

### Installed artifact identities

| Artifact | SHA-256 |
|---|---|
| `/lib/modules/4.14.253-g73727632c863-dirty/extra/s5k-cis.ko` | `55c3b031a8ebca266cdd9f11bac341534f9acff36440cdbb1899d7b32718bc0a` |
| `exynos9820-csis.ko` | `854db7db50021227507a16508e52aa91e45527dc969622e969d8a1089468f4e0` |
| `ak7374.ko` | `f32f09bc88d27f989bed32c9726fa3b817fe4c3b6d8be47a3b5720cbaef69734` |
| `s10-isppre-hold.ko` | `561e4a416f4f8a9ff9c6f97b4f4d2f02dedc8e469b8862c3be8b0dc2bb2f04d2` |
| `/usr/libexec/nuxel/nuxel-isp` | `1068098acb20fc528fa99b6b35d53ad826907ae3ded75180b927c9a903b5d07a` |
| `/usr/libexec/nuxel/nuxel_camera_provider.py` | `3ab106cbfb35b8753fac9c3fd9680549ab8a361ca6ded64378ccd2b2c5e104ee` |

Tracked pre-existing CIS/CSIS hashes (`104b9ccc…` / `95538bdb…`) and the
forced-vermagic candidate build hashes in the manifest are **not** the running
installed hashes. No deployed parity, ABI/symbol CRC check or rollback copy was
assembled or validated. Existing module files were left untouched.

## 4. Source and artifact reconciliation

| Item | Verification |
|---|---|
| Consolidated ancestor / main | PASS (`679daeb3…`, current `origin/main` == HEAD) |
| Research snapshot / §39 matrix | PASS against reported whole-file SHA-256 |
| Capability matrix / register audit | 61 modes, five preserved historical baselines + 56 `IMPLEMENTED_OFFLINE` rows; no new physical PASS |
| Firmware containers in workspace | five file hashes match `docs/camera/mission22-kernel-candidate-manifest.md` |
| Prior consolidation docs | reported zero M22B physical execution; no candidate was deployed |

The running `s5k-cis.ko` and `exynos9820-csis.ko` are the preserved baseline
identities, not the M22A forced-vermagic candidates. This mismatch remains an
open source/runtime parity and guarded-deployment prerequisite for any new mode.

## 5. Physical gates not executed

| Gate | Status | Reason/evidence |
|---|---|---|
| §01 exclusive ownership | **BLOCKED** | Active unowned camera app, `rear_main` lease and V4L2 fds; no release performed |
| §02 baseline rollback + five-sensor captures | **BLOCKED** | No uncontended capture; no artifact snapshot/hash verification |
| §03 ABI/CRC/module/firmware/boot reconciliation | **NOT CHECKED live** | Running artifact hashes are legacy baseline; candidate CRC parity and safe rollback were not tested |
| §04 rear-main genuine 60 FPS | **NOT RUN** | 2L4-A01; no frame cadence, uniqueness, timestamps or sequence evidence |
| §05 all new modes / all five eyes | **NOT RUN** | 56 candidates remain `IMPLEMENTED_OFFLINE`; baselines only historical |
| §06 60 FPS lifecycle | **NOT RUN** | 20/10/10/10 cycles, 60 s and 600 s runs not exercised |
| §07–§08 software recording / profiles | **NOT RUN** | No sensor, preview, PipeWire, encoded-FPS, duration, EOS or A/V evidence; no MFC probe |
| §09 full-resolution stills | **NOT RUN** | No native full-res JPEG/RAW/DNG or exposure/gain metadata test |
| §10 hardware controls | **NOT PHYSICALLY VERIFIED** | Manual focus, exposure/gain, PD tail, OIS, EIS, HDR, flash/torch have no new physical result; no flash/torch consent sought |
| §11–§12 GPU/DMA-BUF/sustainable performance | **NOT MEASURED** | M21 R9 historical baseline preserved but not re-qualified on combined M22A code |
| §13 application-level integration | **NOT RUN** | No permitted CameraPWA/Snapshot/portal matrix after source reconciliation |
| §14 regressions and §19 delivery | **INCOMPLETE** | No changes/deployment to re-test; no M22B PR created automatically |

## 6. Metrics and explicit disposition

- Mission 22 physical qualification: **0% / 0 of 56 new modes qualified in
  M22B**. Existing five historical baselines are preserved but not yet
  re-attested on the combined M22A source.
- Mission 22 overall remains **BLOCKED**, with the prior M22A offline stack
  preserved. No `MISSION_22_PASS`, no
  `CAMERA_MAXIMUM_CAPABILITIES_QUALIFIED`, no BAM claim, and no fabricated
  accepted-mode count.
- Intentional reboots: **0**. Unexpected reboot observations during this M22B
  access: **0** (boot ID constant). TWRP flashes: **0**. New genuine BAMs: **0**.
- All 56 new mode candidates remain **not physically qualified**; MFC hardware
  encode/decode remains **`DEFERRED_OUTSIDE_CAMAGEDDON`**.

## 7. Evidence-bearing next action

Provide exclusive handover from the active camera application / runtime and
restore a reachable management path; then re-read boot ID, lease status, live
module/firmware hashes, and rollback. Only after all shared CRC/vermagic checks
pass may guarded runtime deployment and the §04/§05 cadence tests start.

## 8. R5 re-entry — read-only kernel ABI reconciliation (2026-12-27 17:10–17:20 CET)

Read-only USB SSH endpoint (`root@10.100.10.1:2022`) re-checked; ZeroTier
`nuxel-s10` (10.11.12.99:22) still unreachable (host has the address on
`ztly5zthnf`, listener on :22, but no route from this Mac). Boot ID unchanged
`62b9d790-a2e4-4f3c-81ef-e7caa723411e`; kernel `4.14.253-g73727632c863-dirty
#18 SMP PREEMPT Mon Dec 21 09:47:22 CET 2026`; device tree model
`Samsung BEYOND2LTE EUR OPEN 26 board based on EXYNOS9820`.

**Exclusive ownership still NOT established.** `owner.json` at 17:02:57 holds
`rear_main`, runtime PID 281300 (started 17:02:57, wrapper
`nuxel-camera-runtime --switch rear_main --command /usr/libexec/nuxel/nuxel-isp ...`),
`nuxel-isp` PID 281333 holds `/dev/video0` + `/dev/v4l-subdev1`; transient
`nuxel-app-camera-1798379789076.service` (flatpak `io.github.cosmic_utils.camera`,
PID 43201 / bwrap 43054, elapsed ~2h19m) still running. No process was killed,
no service restarted, no module/firmware/config touched, no capture attempted.
Camera provider log shows a previous generation ended at 17:02:55 with
`V4L2 QBUF failed errno=5 after 15873 frames, gaps=90, gpu_frames=0, copy_raw=15873`
(CPU/MemFd-fallback path, not GPU) and auto-restarted at 17:02:57 (new PID
281333). The 90 gaps over 531.9 s on the currently installed baseline is noted
for M22B lifecycle work but not acted on while the device is not ours.

### Kernel export CRC comparison (read-only, host-side, no deployment)

Installed live modules were copied read-only from the handset and their
`__versions` tables extracted; the tracked source commit (`2860a5ae`, parent
`94397f52`) for `drivers/s10-camera-v4l2/` is byte-identical to `main` at
`679daeb3` (`git diff` empty). The M22B-rerun in the preserved src worktree
(`/Users/wicked/x/nuxel-cam-m22/kernel/s10plus/.build/out/drivers/media/platform/s10-camera-v4l2/`,
`CONFIG_LOCALVERSION="-g73727632c863-dirty"`, AUTO=n) produced the four
candidate `.ko` files carrying vermagic
`4.14.253-g73727632c863-dirty SMP preempt mod_unload modversions aarch64`.

| Module | Live SHA-256 | Rerun candidate SHA-256 | Live imports | Shared | Shared CRC mismatch | Cand imports vs pinned `Module.symvers` (10,744 exports) |
|---|---|---|---:|---:|---:|---|
| `s5k-cis.ko` | `55c3b031…` | `046f825a570b034906d092e1857b8df4651f8c603e39642eee3ced61684cf67d` | 82 | 81 | 0 | 81/81 found, 0 mismatch |
| `exynos9820-csis.ko` | `854db7db…` | `6b8d9ce4591468777ec045c0ff3ca4ef6f7656d18856307c802f2ea930a39f17` | 128 | 32 | 0 | 32/32 found, 0 mismatch |
| `ak7374.ko` | `f32f09bc…` | `31a163d81485c556675d5ea9a94f8198fd4d557046225461302e09de8e595025` | 37 | 37 | 0 | 37/37 found, 0 mismatch |
| `s10-isppre-hold.ko` | `561e4a41…` | `b0fd98e8c331bff47d55f4edb5666d6e1a2a561d0004b6583f1146a08f10cf60` | 7 | 7 | 0 | 7/7 found, 0 mismatch |

- The single live-only import is `of_node_put` (present in kernel, absent from
  `Module.symvers` export list, not imported by the candidate). The candidate
  CIS/CSIS import sets are strict subsets of the live import sets; the live
  CSIS module is the stock-style full driver (128 imports) while the pinned
  camera CSIS module is the lean 32-import variant.
- All candidate imported symbols exist in the pinned kernel export table with
  matching CRCs; every shared symbol also matches the live handset module's
  recorded CRC. **ABI verdict: no CRC or vermagic divergence — the loadable
  module path is viable; no boot-image/TWRP contingency is indicated.**
  This is a host-side host artifact check, NOT a physical load or acceptance.

### Still open before any device change

- Exclusive handover (close/stop the running camera app, release the
  `rear_main` lease; make `nuxel-s10` reachable or confirm USB SSH as the
  accepted management path).
- Rollback snapshot + firmware/vendor-path staging under the approval manifest
  (installed firmware: 2L4 `b9a47b96…`, 3P9 `23632888…`, 3M3
  `d7241d42…`, 3J1 `ef8decfa…`, 4HA `07cb8b88…`; runtime-approved.json pins
  legacy baseline; new containers 2L4 `4293e0b9…`, 3P9 `496c10f6…`, 3M3
  `a8185019…`, 3J1 `882507b7…`, 4HA `07cb8b88…` are not yet approved).
- `MISSION_22_BLOCKED` remains; `HANDSET_RELEASED=NO`; no physical qualification
  gained in R5 (0/56 new modes); no deployment, reboot, flash or TWRP action.

## 9. R3 — post-reboot physical execution (2026-12-27 ~17:51–18:40 CET)

Owner rebooted the handset before this run. Fresh boot, exclusive ownership
established, the M22A candidate stack deployed via the loadable-module path
(no flash, no TWRP, no further reboot). This section records real device
results; it does not claim Mission 22 PASS.

### 9.1 Fresh boot baseline and ownership

| Field | Observed |
|---|---|
| Device DT model | Samsung BEYOND2LTE EUR OPEN 26 board based on EXYNOS9820 |
| Kernel | `4.14.253-g73727632c863-dirty #18 SMP PREEMPT Mon Dec 21 09:47:22 CET 2026` |
| Boot ID | `7e55a02b-a982-493d-a48b-a32976b4ed99` (new; prior R5 boot `62b9d790…`) |
| SSH | `nuxel-s10` (ZeroTier 10.11.12.99:22) reachable again; USB `root@10.100.10.1:2022` also healthy (same boot ID) |
| Camera app | none running after reboot; no other agent SSH session |
| Provider lease | `nuxel-camera-provider.service` held an idle `rear_main` lease (PID 9292/9302); stopped gracefully, `/dev/video0` freed |
| Storage | root `/dev/sda31` 941 MiB free / 100% used; RAM 7.4 GiB |
| Live modules | CIS `55c3b031…`, CSIS `854db7db…`, ak7374 `f32f09bc…`, isppre-hold `561e4a41…` (legacy baseline) |
| Live firmware | 2L4 `b9a47b96…`, 3P9 `23632888…`, 3M3 `d7241d42…`, 3J1 `ef8decfa…`, 4HA `07cb8b88…` (legacy baseline) |
| Rollback snapshot | `/root/m22b-r3-rollback-20261227T175701/` (all live .ko + fw + provider/runtime/isp binaries, hashes in the run ledger) |

### 9.2 ABI / provenance re-verification (the R5 candidate was NOT deployable)

Re-reading the R5 "forced-vermagic rerun" `.ko` set from
`~/x/nuxel-cam-m22/kernel/s10plus/.build/out/...` showed the R5 check
verified **symbol CRCs and vermagic but not config provenance**. Two defects
were found in that artifact set:

1. **Wrong kernel config.** The rerun's `.build/out/.config` had
   `CONFIG_VIDEO_EXYNOS_FIMC_IS2=y`, vendor `CONFIG_EXYNOS_FIMC_IS=y` /
   `CONFIG_FIMC_IS_V7_0_0=y` / `CONFIG_CAMERA_CIS_*`, `CONFIG_OF_OVERLAY` unset
   and no `CONFIG_OF_DYNAMIC` (config hash `b6c0453b…`), while the running
   kernel (`/proc/config.gz`, hash `a68bd686…`) has FIMC_IS2 **unset**,
   OF_DYNAMIC=y, OF_OVERLAY=y. The 14:24 "rerun" therefore built a **different
   kernel configuration** than the one the handset runs.
2. **The candidate `exynos9820-csis.ko` was a stub.** With that wrong config
   the CSIS build collapsed to 9 functions / 0x6e0 `.text` / 32 imports (vs the
   live 49 functions / 0x48e0 `.text` / 128 imports). Loaded live it probed
   with `ISPPRE DMA owner/domain` (the `IS_ENABLED(CONFIG_VIDEO_EXYNOS_FIMC_IS2)`
   early return in `csis_iommu_init`) and never created `/dev/media*`.

**Rebuild from authoritative source with the running-kernel config.** Using
the f7194 pinned tree and the handset `/proc/config.gz` in a fresh
`kernel/s10plus/.build-kout` (never mutating the historical `.build`), with
`CONFIG_LOCALVERSION="-g73727632c863-dirty"` / `LOCALVERSION_AUTO` off (the
same forced-release trick, exported `LOCALVERSION=""` so no trailing `+`):

| Module | Deployed SHA-256 | Imports | vs live imports | CRC mismatch |
|---|---|---:|---:|---:|
| `s5k-cis.ko` | `3cd77640c92b31c07c9373d2ccb22b293d1e04d163142d845641032796564cc9` (CID-fix build) | 84 | 82 shared + 2 custom-ctrl | 0 |
| `exynos9820-csis.ko` | `47e497603d2466a08931ef972ea236c476c4b3b3e7b3ded599928029b6123316` | 128 | 128 | 0 |
| `ak7374.ko` | `041050914bf7d2efaaccc2f836052229f95646083ba784dc9d53923be25b71ab` | 37 | 37 | 0 |
| `s10-isppre-hold.ko` | `561e4a41…` (loaded baseline, source-identical) | 7 | 7 | 0 |

All carry vermagic `4.14.253-g73727632c863-dirty SMP preempt mod_unload
modversions aarch64`; the fresh-config `Module.symvers` includes `of_node_put`
(CRC `5e8dc01d`) and the mux/v4l2-fwnode/vb2-dma-contig module exports
(0x25c2bb99 / 0xb9fb09f9 / 0xd8f0b45f), all matching live. New firmware
containers (2L4 `4293e0b9…`, 3P9 `496c10f6…`, 3M3 `a8185019…`, 3J1 `882507b7…`,
4HA `07cb8b88…`) installed to `/lib/firmware/samsung/s10/`.

### 9.3 Physical defect found and fixed — PD-tail control CID collision

With the correctly-built modules loaded (`s5k-cis rear_only=1 rear_extra=1
front_main=1 rear_main_60=1 maximum_modes=1`, then `exynos9820-csis`), the
baseline 2L4 2016x1512 stream aborted: `15 frames … 16 receiver errors`,
`DQBUF EIO`. `17030000.camera-csis` debugfs showed `vc1
shadow_resolution=2f6b07e0` → PD-tail height **12139** instead of 378.

Root cause: `V4L2_CID_USER_BASE` is an alias of `V4L2_CID_BASE`; the M22A
controls registered as `USER_BASE+16/17/18` collided with `V4L2_CID_GAMMA`
(0x00980910) and `V4L2_CID_EXPOSURE` (0x00980911). `v4l2_ctrl_new()` silently
drops a duplicate id, so the CSIS PD_TAIL_H readback resolved to the live
exposure value (`s5k_exposure_default` = 12139 lines at 2016x1512) and
programmed a bogus CH1 tail → CSI receiver errors → stream abort.

Fix (commit `cb7bafc9`): private CIDs `S10_CID_PD_TAIL_W/H` (0x00982380/81)
and `S10_CID_MODE_SELECT` (0x00982382) in `s10-compat.h`, registered through
`v4l2_ctrl_new_custom()` (a `v4l2_ctrl_new_std()` for an unknown id returns
`-ERANGE` because `v4l2_ctrl_get_name()` is NULL), read by CSIS via the new
ids. Verified on device: `0x00980911` still reads the exposure 12139;
`0x00982380=2016`, `0x00982381=378`, `0x00982382=0`; baseline capture clean.

### 9.4 Physical results on the deployed candidate stack

All runs: `rawcap3 <frames> 4 <video> 4 0` (4 ramp + 30 measured). Subdev
indices resolved by `/sys/class/video4linux/v4l-subdev*/name` each time
(they renumber on reload). `MODE_SELECT` set through a small helper on
`/dev/v4l-subdev*` (private CID 0x00982382).

| Mode | Device | Geometry | Result |
|---|---|---:|---|
| 2L4-A05 baseline | video0 | 2016×1512 | **PASS** 30 frames, 0 gaps, 31.0 fps (nominal 30) |
| 3P9-A10 baseline | video1 | 2304×1728 | **PASS** 30 frames, 0 gaps, 62.2 fps (nominal 60) |
| 3J1-A14 baseline | video2 | 1824×1368 | **PASS** 30 frames, 0 gaps, 31.3 fps (nominal 30) |
| 3M3-A05 baseline | video2 (CSIS2) | 2016×1512 | **PASS** (after shared-clock hand-off: unbind 2-0010, rear_tele=Y, bind 6-002d) — 30 frames, 0 gaps, 31.1 fps |
| 4HA-A00 baseline | video3 | 3104×2326 | **PASS** 30 frames, 0 gaps, 24.8 fps (nominal 24) |
| 3M3-A00 gated | CSIS2 | 4032×3024 | **PASS** 30 frames, 0 gaps, 31.06 fps (with `maximum_modes=1` first-armed mode) |
| 2L4-A04 new | video0 | 3024×3024 | **PASS** 30 frames, 0 gaps, 31.04 fps, receiver_errors=0, 1 dropped |
| 2L4-A06 new | video0 | 2016×1134 | **PASS** 30 frames, 0 gaps, 31.07 fps |
| 2L4-A07 new | video0 | 1504×1504 | **PASS** 30 frames, 0 gaps, 31.05 fps |
| 2L4-A01 gated 60 | video0 | 4032×2268 | **FAIL** DQBUF EIO; rx0=0x10 (CSIS ERR_OVERFLOW_VC), 0 frames, phy_status=0 |
| 2L4-A02 new | video0 | 4032×2268 @30 | **FAIL** rx0=0x12 (OVERFLOW_VC + ERR_CRC), 1 frame then abort |
| 2L4-A08 new | video0 | 4032×3024 @24 | **FAIL** rx0=0x12; 1 frame then abort |
| 2L4-A03 new | video0 | 4032×1908 @30 | **FAIL** rx0=0x12; 1 frame then abort |
| 3P9-A00 gated | video1 | 4608×3456 @30 | **FAIL** rx0=0x12; 1 frame then abort |

Pattern: 2L4 modes at the 676 MHz link (2016×1512/1134, 1504×1504) and the
1027 MHz link at 3024×3024 stream cleanly; **full 4032-wide 2L4 modes at
1027/1088.75 MHz and full 4608-wide 3P9 fail with receiver overflow/CRC**
(CSIS `ERR_OVERFLOW_VC`), with a valid `shadow_resolution`. This is an
attributable receiver/DMA-path limitation (not a clock/PD-tail selector
bug); it is a real remaining functional blocker for the maximum-resolution
and genuine 60 FPS qualification gates and needs a follow-up (ISPPRE bus
rate / SRAM split / width contract) — recorded as FAIL, not PASS.

### 9.5 Explicitly NOT yet qualified

The bounded R3 program did not complete the full 56-mode matrix, the
lifecycle cycles (20 start/stop, 10 restart, 10 close/reopen, 10 recording),
60 s / 600 s sustained runs, stills/DNG, hardware controls (AF/OIS/EIS/HDR/
torch), recording profiles, GPU/DMA-BUF benchmarks, or app integration in this
session. These remain open. MFC hardware encode/decode and FIMG2D remain
`DEFERRED_OUTSIDE_CAMAGEDDON`. New genuine BAMs: 0. Intentional reboots this
run: 0. Flashes/TWRP: 0.

`MISSION_22_BLOCKED` remains (remaining functional blockers above);
`HANDSET_RELEASED=YES` (stack restored to the healthy baseline, provider
lease released, no persistent streaming).

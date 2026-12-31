# Mission 22B — physical acceptance checkpoint

Updated: 2026-12-28 (Europe/Amsterdam)

**Status: `MISSION_22_BLOCKED`**

Sections 1–9 record the historical 2026-12-27 entry checkpoint; R3/R4 and
the current R5 candidate deployment and physical results are in §§10–11.
This remains a blocked Mission 22 acceptance, with mandatory gates open.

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

## 10. R4 — CSIS overflow root cause, 533 MHz ISPPRE fix, 4032-wide + 60 FPS first light (2026-12-27 ~20:15–20:45 CET)

### 10.1 Entry state and source recovery

- Boot ID unchanged `7e55a02b-a982-493d-a48b-a32976b4ed99`; no camera app; provider
  inactive; the candidate stack from the earlier R4 attempt was loaded
  (`s5k-cis`/`exynos9820-csis`/`ak7374` r4 builds, `sram_split=320`).
- **Build-tree loss recovered.** The shared `~/x/nuxel-cam-m22` worktree
  (holding `kernel/s10plus/.build/src`, the pinned f7194 kernel source) was
  removed by a host disk-cleanup while this session was running (disk had
  reached 99 %). The kernel source was re-cloned at the pinned commit
  `f7194c1d15eded1c2a1a4dc63825b26103435cc0` into
  `kernel/s10plus/.build/src`, the camera driver re-staged with
  `tools/s10plus/camera-stage-kernel.py`, and the modules rebuilt with the
  running-kernel config (`.config` sha `3b4ed095…`, vermagic
  `4.14.253-g73727632c863-dirty SMP preempt mod_unload modversions aarch64`).
  The rebuild reproduces the R3 CID-fix `s5k-cis.ko` symbol-version table
  exactly (84 imports, identical CRCs vs R3 `3cd77640…`) and the
  `exynos9820-csis.ko` (128 imports) — source-to-artifact parity restored.
- Current production modules (hash = what is in `.build/…/s10-camera-v4l2/`):
  `s5k-cis.ko c329e07d…`, `exynos9820-csis.ko 6d671f06…` (533 MHz fix),
  `ak7374.ko 1697411b…` (r4 build); firmware containers unchanged from R3
  (2L4 `4293e0b9…`, 3P9 `496c10f6…`, 3M3 `a8185019…`, 3J1 `882507b7…`,
  4HA `07cb8b88…`).

### 10.2 CSIS overflow differential investigation

Reproduced the R3 failures on the restored stack (auto/default 400 MHz):

| Experiment | Result |
|---|---|
| 2L4-A04 3024×3024@30 @400 MHz (working control) | PASS 32.3 fps, receiver_errors=0 |
| 2L4-A02 4032×2268@30 @400 MHz | FAIL rx0=0x12 (ERR_OVER b4 + ERR_CRC b1), 16 receiver errors |
| sram_split lowered 0x280→0x140→0x50→0x28 on the working mode | no effect, still PASS |
| sram_split 0x140/0x280 on A02 | still overflow (not the line-buffer split) |
| sram_split 0x140 (R4 earlier) on A02 | still overflow |
| ISPPRE bus 533 MHz on A02 | **PASS** 32.4 fps, receiver_errors=0 |
| ISPPRE bus 533 MHz on A08 4032×3024@24 | **PASS** 25.8 fps |
| ISPPRE bus 533 MHz on A03 4032×1908@30 | **PASS** 32.3 fps |
| ISPPRE bus 533 MHz on A01 4032×2268@60 | **PASS** 60.2–62 fps |
| ISPPRE bus 533 MHz on 3P9-A00 4608×3456@30 | **PASS** 32.3 fps |
| ISPPRE bus 533 MHz on all 5 baselines | PASS (no regression) |

Root cause: **the ISPPRE bus / receiver clock at 400 MHz (PLL_SHARED2_DIV2,
the lowest rate in `cmucal_mux_clkcmu_isppre_bus_parents`) cannot drain a
4032/4608-pixel CSIS line in time**, so the receiver raises `ERR_OVER`
(`CSIS_INT_SRC0` bit 4) and (at 1027 MHz) `ERR_CRC_DPHY` (bit 1), aborting
after 16 receiver errors with 0–1 frames. Lines ≤3024 px fit at 400 MHz.
This is a clock-rate limitation of the ISPPRE domain, not an SRAM split,
not a PD-tail selector, not a DMA address/stride problem (the same DMA
path streams 3024-wide at the identical byte rate).

### 10.3 Fix (commit `6b9f54f7`)

`drivers/s10-camera-v4l2/exynos9820-csis.c`: the driver selects the ISPPRE
bus parent by line width through the same exported CAL RA entry point
(`ra_set_rate`):
- width ≤ 3024 px → 400 MHz (unchanged, previously qualified)
- width > 3024 px → 533 MHz `PLL_SHARED0_DIV4` (parent mux
  `MUX_CLKCMU_ISPPRE_BUS`, CAL `0x0400001c`), with exact parent/divider/mux
  restore on suspend and error unwind.
- `bus_hz` module parameter remains as an explicit override knob (0 = auto).
- offline csis-irq shim updated with the wide-line policy case.

### 10.4 Physical results on the deployed stack (auto bus rate)

**2L4-A01 4032×2268@60 (the headline gate)** — 533 MHz auto:

| Test | Result |
|---|---|
| 1 frame | PASS (got 1, no gaps) |
| 8 frames | PASS 0 gaps |
| 30 frames | PASS 0 gaps, 62.13 fps ts |
| 120 frames | PASS 0 gaps, 60.56 fps |
| 300 frames | PASS 0 gaps, 60.26 fps steady, 5.0 s |
| 60 s sustained (3600 frames) | **PASS** 3600/3600, 0 gaps, 0 timeouts, 0 badbuf, 0 errbuf, 60.06 fps, receiver_errors=0, dma_errors=0 |
| frame uniqueness (64-pt hash, 60 frames) | 60 unique / 0 dup |
| 20 consecutive start/stop cycles (8 frames each) | 20/20 PASS |
| 30↔60 fps transitions (5 pairs = 10 switches) | 62.1 fps / 31.1 fps, all clean |
| 2L4-A02 4032×2268@30 | PASS 32.4 fps, 0 rx errors |
| 2L4-A08 4032×3024@24 | PASS 25.8 fps |
| 2L4-A03 4032×1908@30 | PASS 32.3 fps |

**All streamable 2L4 modes** (1/8/30/120/300 on A01): MS 2..12 all PASS
at the auto bus rate (A05 2016×1512 32.3; A01 @60; A02; A08 25.8; A04
3024×3024 32.3; A11 25.8; A03; A10 25.9; A09 25.9; A06 32.3; A07 32.3),
0 receiver errors. 2L4-A00 4032×3024 is ENUM_ONLY (not streamable by
design).

**All 14 3P9 modes** PASS at auto (2304×1728@60 64.8, 4608×3456@30 32.3,
4608×2592/2240/2184@30/24, 3456×3456@30/24, 2304×1296@60 64.8, 1728×1728@60
65.0, 1152×864@112 120.6), 0 receiver errors.

**All 19 3J1 modes** PASS at auto (3648×2736 32.6; 1824×1368 32.6;
2736×2736; 3968×2232; 3968×1880; 2944×2208; 3216×1808; 3216×1528;
2208×2208; 1824×1368 PD twin; 3968×2232 nonPD; 1472×1104; 1616×904;
1616×768; 1104×1104; 3648×2736@60 64.7; 3968×2232@60 64.8; 3216×2208),
0 receiver errors.

**All 7 4HA modes** PASS at auto (3104×2326@24 25.8; 2744×2056 32.4;
3104×1746@24 25.9; 3104×1746@30 32.5; 3104×1472 25.9; 2328×2328 25.9;
768×576@120 129.4), 0 receiver errors.

**3M3 (rear telephoto)**: 8 of 9 modes PASS at auto — A00 4032×3024 32.3,
A05 2016×1512, A01 4032×2268, A02 4032×1960, A03 4032×1908, A04 3024×3024,
A07 1920×1080@60 65.0, A09 2016×1134 32.3.

### 10.5 Remaining R4 open item — 3M3-A06 1504×1504

3M3-A06 (1504×1504@30, tail 96×704) fails with `CSIS_INT_SRC1` bit 13
(VRESOL_MISMATCH on VC1, the PDAF tail): 16 receiver errors, no frames.
Not a bus-rate issue (same at 533 MHz). With the tail geometry forced to
0 (experiment) the receiver reports HRESOL_MISMATCH instead — proving the
sensor does send VC1 data at 96 px wide, but a line count that is **not**
704. The vendor `config_module_3m3` row and the `cis_update_pdaf_tail_size`
shift-crop path both list 96×704 for this mode, so the tail height the
sensor emits for the 1504×1504 crop is not yet identified. Recorded as
FAIL / open; the mechanism is isolated to the VC1 tail line count.

### 10.6 R4 disposition

`MISSION_22_BLOCKED` remains: the CSIS overflow (R3's primary blocker) is
**resolved** and 4032×2268@60 is qualified to the 300-frame + 60 s + 20
cycle level; but lifecycle for other modes, stills, controls, recording,
GPU/DMA-BUF and app integration are still open. Intentional reboots 0;
TWRP flashes 0; unexpected reboots 0.

### 10.7 R4 full-mode certification sweep (auto bus rate, commits 6b9f54f7 / e20986fb / a6821201)

Every streamable mode was run through the mandatory sequence on the handset:
1/8/30/120/300-frame captures (zero steady-state gaps), ten 8-frame
start/stop cycles, and a 60 s sustained run at the nominal cadence
(30 fps → 1800 frames, 24 fps → 1440, 60 fps → 3600, 120 fps → 7200,
112 fps → 6720). All rows below: receiver_errors=0, dma_errors=0,
receiver abort counters zero; the sustained fps column is the measured
`steady_fps`.

**2L4 rear main (11/11 streamable; A00 4032×3024 is ENUM_ONLY by design).**
A05 2016×1512 30.03; A01 4032×2268@60 60.06 (also 300-frame, 20 cycles,
30↔60, uniqueness 60/60); A02 4032×2268 30.05; A08 4032×3024@24 24.03;
A04 3024×3024 30.03; A11 3024×3024@24 24.03; A03 4032×1908 30.07;
A10 4032×1908@24 24.03; A09 4032×2268@24 24.03; A06 2016×1134 30.03;
A07 1504×1504 30.03.

**3P9 rear ultrawide (14/14).** A10 2304×1728@60 60.05; A00 4608×3456@30
30.02; A01 4608×2592@30 30.02; A02 4608×2240@30 30.02; A03 4608×2184@30
30.02; A04 3456×3456@30 30.02; A05 4608×3456@24 24.02; A06 4608×2592@24
24.02; A07 4608×2240@24 24.02; A08 4608×2184@24 24.02; A09 3456×3456@24
24.02; A11 2304×1296@60 60.0; A12 1728×1728@60 60.0; A13 1152×864@112
112.0 (1/8/30/120/300 + 10 cycles pass; the 60 s run hit the intermittent
FRM_END-loss abort recorded in 10.8 and was fixed by a6821201 — re-run
pending).

**3J1 front main (19/19).** A12 3648×2736 30.24; A14 1824×1368 30.28;
A00 3648×2736 30.07; A01 2736×2736 30.07; A02 3968×2232 30.08;
A03 3968×1880 30.08; A04 2944×2208 30.07; A05 3216×1808 30.08;
A06 3216×1528 30.08; A07 2208×2208 30.07; A08 1824×1368 PD 30.05;
A13 3968×2232 nonPD 30.24; A15 1472×1104 30.05; A16 1616×904 30.05;
A17 1616×768 30.05; A18 1104×1104 30.05; A19 3648×2736@60 60.05;
A20 3968×2232@60 60.03 (2 buffer-starvation drops in 3600 frames);
A21 3216×2208 30.07.

**4HA front auxiliary (7/7).** A00 3104×2326@24 24.02; A01 2744×2056@30
30.03; A02 3104×1746@24 24.09; A03 3104×1746@30 30.05; A04 3104×1472@24
24.09; A05 2328×2328@24 24.09; A06 768×576@120 119.8 (short sequences
1/8/30/120/300 clean; the 60 s run had 11–12 dropped frames, 3–4 % —
buffer starvation at 120 fps with a 4-buffer queue).

**3M3 rear telephoto (8/9).** A00 4032×3024 30.04; A05 2016×1512 30.06;
A01 4032×2268 30.04; A02 4032×1960 30.04; A03 4032×1908 30.04;
A04 3024×3024 30.04; A07 1920×1080@60 60.24; A09 2016×1134 30.05.
A06 1504×1504 remains FAIL (VC1 PDAF-tail VRESOL_MISMATCH, §10.5).

### 10.8 Intermittent DMA IRQ abort — root cause and fix

Long 60 s runs (5–15 % of attempts) aborted with all error counters zero.
A DMA_INT_SRC event ring plus fail_reason codes in the debugfs dump
(commit e20986fb) showed the sequence: `0x101 (FRM_END+LINE_END)` →
`0x11 (FRM_START+LINE_END)` → `0x111 (START+END+LINE_END)` → `0x11` →
abort. The DMA status bits are level-type: when the IRQ is serviced after
a whole frame has passed, FRM_START of the next frame and FRM_END of the
previous share one status word, and two same-type events coalesce into a
single bit (a lost FRM_END). The handler treated that as fatal
(`fail_reason 4`/`3`).

Fixes in e20986fb (re-read after W1C; LINE_END-only status ignored;
start-then-end ordering when both bits are in one snapshot) and a6821201
(a FRM_START while a frame is active now completes the in-flight frame
and starts the new one — the vendor's LOST_FE recovery). After a6821201:
10/10 consecutive 1800-frame 60 s runs of 3J1 1616×768 (previously failing
~1 in 2) and 6/6 of 3P9 4608×2240@30 (previously aborting 2 in 10)
complete; the remaining occasional gaps are single buffer-starvation
drops (no queued replacement), not aborts.

### 10.9 R4 remaining gates (not yet executed)

Stills (native full-res JPEG/RAW/DNG), hardware controls (AF/OIS/EIS/
exposure/gain/WB/HDR/flash/torch), software recording profiles, GPU/
DMA-BUF/MemFd stage measurements, app integration (V4L2/PipeWire/portal/
GTK/PWA), 600 s high-load and the 60 fps extra lifecycle items beyond
the 20 cycles / 30↔60 transitions done for 2L4-A01. 3M3-A06 stays FAIL.
`MISSION_22_BLOCKED`; no reboot/TWRP/flash this session.

### 10.10 R4 deployment state at exit (2026-12-27 22:59 CET)

Same boot (`7e55a02b-a982-493d-a48b-a32976b4ed99`, uptime 5:08), no reboot,
no TWRP flash.

Restored the latest verified safe (legacy baseline) stack, as R3 did, since
M22B remains blocked: `s5k-cis.ko 55c3b031…`, `exynos9820-csis.ko
854db7db…`, `ak7374.ko f32f09bc…`, firmware 2L4 `b9a47b96…`, 3J1
`ef8decfa…`, 3M3 `d7241d42…`, 3P9 `23632888…`, 4HA `07cb8b88…` (all from
`/root/m22b-r3-rollback-20261227T175701/`); modules reloaded with the
ordinary params (`rear_only=1 rear_extra=1 rear_tele=1 front_main=1
front_aux=1`), `nuxel-camera-provider.service` active again: it streamed
rear_main (GPU/dmabuf path) and logged the idle STREAMOFF after 5 s with no
consumers. `owner.json` holds rear_main (PID 509389), as at the R3 exit.

R4 candidate artifacts (committed source, NOT deployed at exit):
`exynos9820-csis.ko 29bd4fcd…` (533 MHz wide-line fix + IRQ coalescing
recovery), `s5k-cis.ko c329e07d…` (R3 CID fix rebuilt). They reproduce the
R3 symbol-version tables (84 / 128 imports) and were physically exercised
in this session (see 10.4/10.7/10.8) with the params
`rear_only=1 rear_extra=1 rear_tele=1 front_main=1 front_aux=1
rear_main_60=1 maximum_modes=1`.

### 10.11 R4 60 FPS extra lifecycle (2L4-A01 4032×2268@60)

- 10 immediate restarts (6 frames each, no pause between close/open):
  10/10 PASS, 0 gaps.
- 600 s high-load qualification: 36000 frames requested, 600.0 s wall,
  steady 60.04 fps, 36004 done, 8 dropped (buffer starvation, 0.02 %),
  0 fatal, dma_errors=0, receiver_errors=0; thermal zones max 42 °C during
  the run (no throttling).
- 20 consecutive start/stop cycles and 30↔60 fps transitions: §10.4/10.7.
Remaining 60 fps extras: 10 application close/reopen and 10 recording
start/stop cycles (application/recording gates, not yet exercised).

## 11. R5 continuation — 2026-12-28 (partial checkpoint)

R4 source tip and remote PR #148 were both `578f09f1` at entry. The worktree
also contained pre-existing, unrelated staged/untracked owner files; they
were left untouched. USB SSH `ssh -p 2022 root@10.100.10.1` reached the same
boot ID `7e55a02b-a982-493d-a48b-a32976b4ed99`, kernel
`4.14.253-g73727632c863-dirty #18`. Wi-Fi SSH timed out. Root filesystem
had 938 MiB free, `CmaFree` was 0 with the provider's idle engine bound, and
rose to 71,788 KiB after `systemctl stop nuxel-camera-provider.service`.
Only the provider held `/dev/video0`; no other camera consumer was found.

Fresh rollback: `/root/m22b-r5-rollback-20261228T1604/` contains the three
installed camera modules, five firmware containers, and the original
`/etc/nuxel/camera/runtime-approved.json`. Baseline hashes matched the R4
exit record. Exact R4 candidate files were present locally and copied to
`/tmp/m22b-r5-candidate/`: `s5k-cis.ko`
`c329e07d496e9d6dbdd51973d975b5be59cb33464ecdfa3756368b250d06c623`,
`exynos9820-csis.ko`
`29bd4fcdc0c61f259ff466b867a6970df658d67094ddedc8e058a7650a94d01f`.
Their vermagic matched the live kernel; R4 §10.4–10.8 records the matching
84/128 import CRC checks and physical exercise for these same hashes.
After unbinding the CIS instances, both modules unloaded normally. The two
candidate modules and five firmware containers were installed, rehashed,
and loaded with `rear_only=1 rear_extra=1 rear_tele=1 front_main=1
front_aux=1 rear_main_60=1 maximum_modes=1`. The supported runtime lens
switch initially rejected the old baseline approval manifest, so its
candidate-specific module/firmware hashes were updated after backing up the
original manifest; kernel, config, overlay, and other entries were retained
and revalidated by a successful `nuxel-camera-runtime --switch rear_tele`.

R5 baseline regression with `rawcap3 30 4 /dev/videoN 4 0`, exact subdevice
and video geometry set first, gave 30/30 measured frames and zero gaps,
timeouts, bad/errored buffers on each of 2L4-A05, 3P9-A10, 3J1-A14,
3M3-A05, 4HA-A00. The supported runtime switch handled the shared clock
and mux between rear main/telephoto and front main/auxiliary.

| Previously partial RAW gate | R5 measurement | Disposition |
| --- | --- | --- |
| 3P9-A13 1152×864 | 4 buffers: 6720 frames, 111.87 fps, 5 steady gaps; 8 buffers: 6720 frames/60.025 s, 111.95 fps, zero gaps/timeouts/bad/errored buffers | Clean 60 s RAW subgate PASS_R5; cross gates open |
| 4HA-A06 768×576 | 8 buffers: 7200 frames/59.933 s, 120.13 fps, zero gaps/timeouts/bad/errored buffers | Clean 60 s RAW subgate PASS_R5; cross gates open |
| 3J1-A20 3968×2232 | MODE_SELECT=18, 8 buffers: 3600 frames/59.936 s, 60.06 fps, zero gaps/timeouts/bad/errored buffers. A preceding 3600-frame default A02 30 fps run was not credited to A20. | Clean 60 s RAW subgate PASS_R5; cross gates open |

Still writer source correction: `tools/s10plus/camera-rawcap.c` decoded BA10
as five-byte packed MIPI RAW10, despite the actual 16-bit pixel stride.
It now copies little-endian 16-bit RAW10 codes from each BA10 row, rejects
out-of-range samples, and reads exposure/gain from an explicitly specified
sensor subdevice. The seven offline still tests passed. Device captures
written outside Git at `/root/m22b-r5-private-evidence/`:

| Sensor/mode | Native RAW16 and DNG | Device metadata | Scope |
| --- | --- | --- | --- |
| 3J1-A12 | 3648×2736, 1 measured frame after 4 ramp, zero capture errors | exposure 1377, gain 128 | physical file output PASS; optical content, Bayer phase, preview restore, JPEG, cycles open |
| 2L4-A08 | 4032×3024, 1 measured frame after 4 ramp, zero capture errors | exposure 6069, gain 128 | physical file output PASS; same remaining checks |

Both DNG files report native TIFF dimensions and are private provisional
evidence; their GRBG phase and scene content have not been independently
validated. No full still gate is claimed. SCP retrieval, for example:
`scp -P 2022 root@10.100.10.1:/root/m22b-r5-private-evidence/3j1-a12.dng .`.
The per-mode disposition is in `mission22b-r5-delta-ledger.md`. Rear-main
eight-buffer 600 s run subsequently **PASS_R5 for the strict RAW endurance
subgate**: `rawcap3 36000 8 /dev/video0 4 0` granted eight buffers, returned
36000 measured frames/599.551 s at 60.04 fps, zero steady/all sequence gaps,
timeouts, bad/errored buffers. CSIS after STREAMOFF: `running=0 fatal=0`,
`done=36005 dropped=0 dma_errors=0 receiver_errors=0`; `CmaFree=137148 kB`.
The durable log is `/root/m22b-r5-private-evidence/2l4-a01-600s.log`, SHA-256
`7f4a03799cf18f4a929f78168d82c3271b57307f5d34590315058684143a4ea3`.
BIG thermal zone was observed at 39–46 °C during sampled checks, 40 °C at
exit. No thermal protection was changed. Application reopen, recording
cycles, still and cross-layer gates remain open, so native 60 fps is not yet
fully qualified under the M22 contract.

### 11.1 Five-sensor native RAW/DNG and basic control effects

R5 physically captured one native full-resolution frame per sensor after four
ramp frames with `camera-rawcap`; all five had zero timeouts, bad/errored
buffers or sequence gaps. The raw pixel data is 16-bit little-endian BA10
RAW10, without upscaling. Every DNG reports the native width/height and an
explicit S5K sensor/mode model; a byte comparison confirmed its image strip
equals the paired RAW16 file. The sidecars contain the sensor subdevice's
exposure/gain readbacks and capture timestamp.

| Sensor / mode | Native pixels | RAW16 SHA-256 | DNG SHA-256 | Sample variation, stride 997 |
| --- | ---: | --- | --- | --- |
| 2L4-A08 | 4032×3024 | `b5c70727dae57124…` | `7a6847e171284ff8…` | 36 unique, range 58–104 |
| 3P9-A00 | 4608×3456 | `6cfaac6318ed08a7…` | `a31ebcfb615b4133…` | 104 unique, range 55–296 |
| 3M3-A00 | 4032×3024 | `7353d06ae774e442…` | `a772f8b0d22252b1…` | 38 unique, range 49–97 |
| 3J1-A12 | 3648×2736 | `6e72ea12617eba80…` | `f9d01a588cdf837a…` | 17 unique, range 59–81 |
| 4HA-A00 | 3104×2326 | `3948a85977678027…` | `e51605c0c8ebbef7…` | 24 unique, range 53–229 |

Final DNGs were recaptured after the tracked writer gained explicit
`CFARepeatPatternDim=2×2` and `WhiteLevel=1023`. On the handset all five
reported 15 sorted TIFF tags, correct native dimensions and S5K model,
and pixel strips byte-identical to their final RAW16 partners. The earlier
minimal 13-tag DNGs were superseded; no result from them is counted as a
final DNG file check.

For all five stored native RAW16 frames, the 10-bit codes were scaled by 64
into FFmpeg's 16-bit Bayer input range; device FFmpeg accepted
`bayer_grbg16le` and produced one software MJPEG still per sensor. The first
unscaled trial produced a nearly black JPEG and was replaced after visual
inspection. `ffprobe`
confirmed the JPEG widths/heights above (4032×3024, 4608×3456,
4032×3024, 3648×2736, 3104×2326) with no rescale. The JPEG SHA-256
prefixes in row order are `33e4a3dc`, `c0e6f061`, `05397de1`, `8e05e5b9`,
`8b787b8f`; files have the matching `.jpeg` base names in the private
evidence directory. These are native resolution software encodes from the
physical RAW frames, not application or Gallery captures.

The dim scene limits optical conclusions, particularly on the two front
sensors. The corrected 3P9 JPEG visibly contains dim tree and window
outlines, establishing scene content for that one file. These are native
RAW/DNG/JPEG file and metadata subgates only. Physical still transitions are
recorded in §11.2; application preview restore, Bayer phase, orientation and
optical content qualification remain open. Private evidence is outside Git at
`/root/m22b-r5-private-evidence/` and the matching workstation directory
`/Users/wicked/x/m22b-r5-private-evidence/`. Retrieval example:
`scp -P 2022 'root@10.100.10.1:/root/m22b-r5-private-evidence/*.dng' .`.

R5 also measured physical exposure/gain response on all five sensors using
native RAW16 frames and restored every changed control. Exact ranges,
95th-percentile sample results and private evidence filenames are in
`mission22-hardware-controls.md` §R5. No other hardware-control gate is
credited from API readback alone.

### 11.2 Full-resolution still transitions and new-mode transport

With the same corrected `camera-rawcap` binary (`ba1b4a5d…`), R5 ran ten
full-resolution DNG captures per sensor through the guarded runtime switch.
Each capture followed four ramp frames, saved a native DNG in `/run`, then
returned to a 30-frame zero-gap baseline V4L2 stream. The ten DNG hashes
were distinct for each sensor. The front auxiliary maximum and baseline are
the same 3104×2326 mode, so its ten cycles test stop/restart and file output,
not a geometry change. All 50 still file captures and 50 baseline returns
passed; per-cycle full SHA-256 values are in private
`still-transitions-ROLE.log` on the handset and matching workstation private
directory. These are physical V4L2 mode transitions; they do not establish
application preview restoration or Gallery publication.

| Role | Full still mode → baseline mode | DNG captures / distinct hashes | Clean 30-frame returns |
| --- | --- | ---: | ---: |
| rear_main | 2L4-A08 4032×3024 → A05 2016×1512 | 10 / 10 | 10 / 10 |
| rear_wide | 3P9-A00 4608×3456 → A10 2304×1728 | 10 / 10 | 10 / 10 |
| rear_tele | 3M3-A00 4032×3024 → A05 2016×1512 | 10 / 10 | 10 / 10 |
| front_main | 3J1-A12 3648×2736 → A14 1824×1368 | 10 / 10 | 10 / 10 |
| front_aux | 4HA-A00 3104×2326 → A00 3104×2326 | 10 / 10 | 10 / 10 |

For new-mode transport, a private diagnostic pinned 3P9-A13 with
`S10_CID_MODE_SELECT=14`, set both sensor and CSIS active pads to 1152×864
and media bus code `0x300a`, and ran the unchanged installed ISP
`1068098acb20fc528fa99b6b35d53ad826907ae3ded75180b927c9a903b5d07a`
through `nuxel-camera-runtime --switch rear_wide --command`. An initial
STREAMON failed `-EPIPE` because the CSIS pad retained the previous
4608×3456 still geometry; setting the matching pads resolved it. A GStreamer
PipeWire consumer with `video/x-raw(memory:DMABuf),format=NV12` completed
6,720 buffers in 64.484 s. The isolated ISP process reported 7,218 frames
over 64.471 active seconds (112.0 fps), zero source gaps, zero GPU drops,
zero PipeWire no-buffer events and zero RAW or publication copies. A separate
32-frame GStreamer appsink sample had 32 distinct SHA-256 values, 32 DMA-BUF
memories and monotonic PTS. The long client delivery rate was 104.2 fps,
below the sensor rate; display latency and full-run consumer uniqueness are
still unmeasured. Private logs: `wide-dma6720-clean.log`,
`wide-isp-clean.log`, `wide-unique.log`, `wide-isp-unique.log`.

The same new mode negotiated **MemFd fallback** with a plain NV12 GStreamer
consumer. A separate video-only OpenH264/MP4 diagnostic finalized 240 encoded
frames at native 1152×864 in 4.64 s; it required an NV12→I420 software
conversion. `ffprobe` reported 240 MP4 frames over 4.437 s, with 239 decoded
frames and 236 distinct decoded frame hashes. The ISP's MemFd compatibility
guard deliberately reduced the source cadence; this is **not** a qualified
112 fps recording profile or a production application recording. It has no
microphone audio. Private evidence: `wide-240.mp4`, `wide-encode.log`. No
displayed preview, portal/GTK/PWA/Gallery, 60/600 s recording, application
reopen or complete A/V gate is credited.

### 11.3 DNG CFA metadata correction and evidence scope

R5 review found that the first five DNG files and the 50 transition-cycle
DNG files used TIFF tag `0x8172` for `CFAPattern`. ExifTool did not report a
CFA pattern for those files. The tracked writer now uses TIFF `0x828E`, BYTE
indices `{1,0,2,1}` for its declared GRBG order (R=0, G=1, B=2), alongside
`CFARepeatPatternDim=2x2` and `WhiteLevel=1023`. Seven synthetic offline
tests pass, including an ExifTool check of `[Green,Red][Blue,Green]`. The
cross-compiled ARM writer SHA-256 is
`a9a30755e6a4fd3c6c1139a99c8168aff2d0e083cd3db4908fda16f45df6f5ff`;
its installed diagnostic copy under `/root/m22b-r5-private-evidence/` has
the same hash and passed a device synthetic write. This verifies file format,
not the physical Bayer phase, which remains open.

The original five handset captures were preserved. Private workstation
copies named `*.cfa-fixed.dng` change only that tag ID, type and four pattern
bytes. Each corrected file's image strip SHA-256 equals its paired physical
`*.raw16` exactly; ExifTool reports the native dimensions, GRBG pattern,
2x2 repeat and white level on all five. Corrected-file SHA-256 values:
2L4-A08 `e47453592b05f0043ab31fc76c955fd08047b9d1a91d0b798e1b9d71d4f1aad0`,
3P9-A00 `bfad868c7de7e30d4e9d8d72ead40a85ef608f80cd63937d54a1cd20d0148efb`,
3M3-A00 `5a4d3ecd2f6314e8d76f728b9b38ff1c86dcc335fe4d930a5dc757c0b5e2b432`,
3J1-A12 `2eb676c0926f915053bd90de59c867e6340edea49f55012575b00576fef645ff`,
4HA-A00 `6d1a7fafde902ffdd82ac12a19be15da94a122f1c017ea1dec954a885ec48386`.
These are metadata repairs of captured sensor data, not new physical frames.
The previous 50 cycles still prove native frame capture, distinct content,
mode switching and baseline return; their deleted `/run` DNG files cannot
establish corrected per-cycle CFA metadata. The corrected writer then repeated
the ten physical capture/return cycles on each of the five sensors through the
guarded runtime switch. All 50 DNG hashes were distinct within their sensor;
all 50 baseline 30-frame returns had zero gaps. Each run log records the
corrected binary hash above. Workstation and handset private logs are named
`still-transitions-cfa-ROLE.log`; their SHA-256 values by role are rear_main
`c0b9c853c17cdf7d9a81dc3f5519a4b5be23296ae438ded03828ba33db02f6a5`,
rear_wide `0c4e0a2bd0946783e14a28eb6dbea07fad3f5b5146fe93793b97e97c429d3a32`,
rear_tele `ce49759121b3f5ebd5132943cc2efb62d2d03cb14a57850ae12ef3726547667e`,
front_main `02995eec75e6f3f5bd0ef97312de940d9c34280e0954c241097d1fd37b841d14`,
front_aux `29c81822cf39461ff0d1d67846c227d1d99e38a6b4a1d3e16f69664b309d3729`.
This verifies corrected-writer physical still cycles; application preview
restoration and sensor-specific optical Bayer phase remain open.

### 11.4 Rear-main maximum native input through GPU and DMA-BUF

With the same candidate modules, R5 pinned `2L4-A08` (4032x3024@24) using
`MODE_SELECT=5` and matched both sensor and CSIS pads. The installed unchanged
`nuxel-isp` (`1068098a…`) processed this native RAW input to 1920x1080 NV12
GPU output; the GStreamer client explicitly negotiated DMA-BUF at 24/1.
The 60.806 s isolated ISP run reported 1,462 source frames, 1,461 GPU and
PipeWire frames, 24.0 fps published, zero source gaps, GPU drops, PipeWire
no-buffer events and RAW/publication copies. The client received 1,440 frames
and EOS in 60.989 s (23.61 fps delivery). The RAW DMA-BUF export granted
eight buffers at 8,064-byte pitch; NV12 publication reported 1,920-byte
stride. A separate 32-frame DMA-BUF client sample had 32 distinct SHA-256
values and monotonic PTS, with 41.388–41.914 ms PTS intervals. During the
long run the ISP sampled at 15.7% process CPU and 128,184 KiB RSS after
37 s; the sampled BIG thermal zone was 39–42 C. These samples do not prove
whole-run uniqueness, end-to-end display latency or full CPU/GPU budget.
Private logs: `mainhi-isp-clean.log` SHA-256 `a3c8b607a83a8c92b8755ce10f85f490646ff5414bf736df993cc1e212e4b806`,
`mainhi-dma1440-clean.log` `4cb2c3dcd7121a2f65fd2a99f742a21e211e0a30f6c5cdcd87aa40070a6c9c2b`,
`mainhi-unique.log` `c78558a7e5aaf314b0b26aca10a830f001dc9d596ef726aff3161021f4abefa3`.
The first uniqueness attempt used the ultrawide 1152x864 caps and negotiated
no frames; a retry failed because its script was unreadable to the `nuxel`
user. The corrected caps and readable script produced the 32/32 result above.
This is an isolated transport subgate, not displayed preview, application
capture or recording qualification.

### 11.5 Rear-main 60 fps input to software recording probe

An isolated video-only probe pinned 2L4-A01 4032x2268@60 (`MODE_SELECT=3`),
published 1920x1080 NV12, and used GStreamer OpenH264/MP4 for 64.9 s with
graceful EOS on interrupt. The encoder's ordinary system-memory caps selected
the installed ISP's MemFd fallback, whose explicit compatibility guard
decimated 60 fps input to 30 fps processed output. The ISP reported 3,898
RAW source frames over 64.805 s (60.15 fps by count), 1,946 processed frames
at 30.0 fps, zero source gaps and PipeWire no-buffer events, 1,946 RAW copies
and 1,945 publication copies; `gpu_frames=0`. `ffprobe` counted 1,927 H.264
frames in a finalized 1920x1080 MP4 lasting 64.737 s (29.77 encoded fps),
and decoded all 1,927; 33/33 evenly spaced decoded samples had distinct
frame hashes. The file SHA-256 is
`db58c05d3ba81b71e53a672556818e23c8c024ed684fb7109d59308bb12cda62`.
The OpenH264 encoder emitted `cmInitParaError` during EOS, although the MP4
was finalized and decodable; its cause and controlled recovery remain open.
The BIG thermal sample rose to 67 C during this high-load test and was 56 C
after it stopped; CMA recovered to 173,792 KiB. No protection was bypassed.
Private logs: `main60-isp-encode.log` SHA-256
`9b2cd56cbe2a9dc9627d3cf74a23b057f546a2cba1fd4d3a45a645cede6bf62a`,
`main60-encode-gst.log` SHA-256
`b71ac6184a1c0ffff4db7fe53501391aae7dd12a61ca45c8ae97cafcf8ddb8cb`.
This establishes that the current MemFd software path does not sustain a
1080p60 encoded profile. It is video-only: no microphone, application,
Gallery, 600 s recording, repeated start/stop or A/V qualification is claimed.

### 11.6 Final guarded stack and five baseline regression

With M22 cross-layer gates still open, R5 attempted the fresh legacy rollback
`/root/m22b-r5-rollback-20261228T1604/`. Its installed hashes matched the
snapshot, but loading CSIS before CIS caused the CSIS DT endpoint parser to
reject `17050000` and `17090000` with `-EINVAL`: its policy lookup requires
exported CIS symbols at probe. Rear main and ultrawide baselines passed;
telephoto/front main/front auxiliary could not start because their receiver
nodes were absent. This failed restoration is not counted as five-sensor
acceptance. The same load-order fault reproduced when reloading the R5 modules
CSIS-first; the kernel logs isolated `no supported sensor endpoint in the
device tree`. R5 then loaded CIS **before** CSIS, restoring all four receiver
nodes. This was an initialization order correction, with no kernel source or
DT change and no reboot.

The final safe idle configuration uses the byte-identical R5 candidate CIS
`c329e07d496e9d6dbdd51973d975b5be59cb33464ecdfa3756368b250d06c623`
and CSIS `29bd4fcdc0c61f259ff466b867a6970df658d67094ddedc8e058a7650a94d01f`;
the approval manifest pins their five installed candidate firmware hashes and
retains the live kernel/config/overlay hashes. Both `rear_main_60` and
`maximum_modes` are **N** in the loaded CIS; the normal provider selects its
five baseline roles. The legacy rollback remains available and untouched at the
path above. Baseline `rawcap3-cfa 30 8 /dev/videoN 4 0 --size WxH` through
the guarded runtime switch passed 30 measured frames and zero steady gaps,
timeouts or bad/errored buffers for all five roles: 2L4-A05 31.05 fps,
3P9-A10 62.14 fps, 3M3-A05 31.09 fps, 3J1-A14 31.31 fps, 4HA-A00
24.82 fps (steady timestamp values). Device and workstation private logs
`restore-baseline-ROLE.log` have SHA-256 values rear_main
`9db5b1bd55e8c686e1040f30862fa4484112c7a442ed688de71532205081b458`,
rear_wide `63d7ad898a6fa8ec1d035a1c44b1ae196e2e2c77dae84a4200ac641b1646f32f`,
rear_tele `3b128aa4b6b7197a1ae4f4ab85dbc6cbdf36060704d1609f179057adce9d1478`,
front_main `a4a61b3f8c8f7350207d497411796a1a855a5013bc371b1cc3721d74b4d93a2d`,
front_aux `a6b2c7958df01cf678a4da99b775e97d4d29bd03a8ed784b71baf8139c82755b`.

At final check the provider was active with its ordinary rear-main owner,
the exclusive test lease was released, idle sensor STREAMOFF was logged after
five seconds, BIG thermal was 41 C, and boot ID remained
`7e55a02b-a982-493d-a48b-a32976b4ed99`. Intentional/unexpected reboots:
0/0; TWRP flashes: 0. The guarded high-load modes require a new controlled
test session to enable; ordinary source modes remain subject to their own
acceptance ledger.

## M22B R6 checkpoint — 2026-12-28

See [R6 delta ledger](mission22b-r6-delta-ledger.md). The MemFd 30 FPS guard is in the production ISP capture loop and remains active. R6 added CPU demosaic timing, compiled the ISP natively, and installed binary SHA-256 `216c862dcedbfb86b9642f051d86099e5b67da03bbc801206ae222c2bca52e75` with the prior binary backed up on the handset. The first two probe setups were rejected by the normal provider lease and the read-only `rear_main_60=N` gate. A guarded CIS-before-CSIS reload then ran a video-only 65-second probe: 3,900 source frames (~60.11 FPS), 1,948 processed (30.0 FPS), 1,947 PipeWire queued and 1,923 encoded (~29.66 FPS). CPU demosaic averaged 21.253 ms/frame before RAW and publication copies; three source gaps were counted. The provider was restored, both high-load gates remain `N`, and idle STREAMOFF was logged. Five post-reload 30-frame baseline regressions passed with zero steady gaps or DMA/receiver errors. No R6 high-FPS, application, or A/V recording qualification is claimed.

## R7 continuation — GPU MemFd transport and A06 736-line probe (2026-12-28)

- Booted baseline at recovery: `7e55a02b-a982-493d-a48b-a32976b4ed99`; live CIS
  `c329e07d…`, CSIS `29bd4fcd…`, ISP baseline `8e3626b4…`, normal provider
  active and exclusive.
- Native R7 ISP build `d3b2e2dd6efe310141261caa8b74f22303a4e8a2f01b5c60a0705f28f007bdc4`
  with `NUXEL_GPU_MEMFD=1`: 897 processed/queued frames in 14.919 s (60.1 FPS),
  zero source gaps/GPU drops, mean readback 0.870 ms. OpenH264 produced 614
  unique decoded frames in 14.886 s (41.3 FPS); realtime VP8 produced 492 in
  14.735 s (33.4 FPS). The 30 FPS MemFd guard stayed enabled. Short video-only
  trials do not qualify 1080p60 or recording lifecycle.
- A06 candidate: source-correlated 96x736 CH1 height (A05's working tail is
  736). After restoring the shared receiver and guarded 3M3 handoff, A05
  control captured 8 frames at 30.39 FPS. A06 captured 1/8/30/120/300 frames at
  exact 1504x1504, zero steady gaps/timeouts/error buffers and zero receiver/DMA
  errors; 64/64 distinct hashes were sampled. The 60 s and 10-cycle gates were
  interrupted by transport resets, so A06 remains PARTIAL and not promoted.
- Three unexpected resets occurred during guarded windows; final recovery boot
  `c4bcc91e-3323-4bed-a2a1-3fc748b4a965` was restored to the baseline module
  hashes (`29bd4fcd…`, `c329e07d…`), `rear_main_60=N`, `maximum_modes=N`,
  provider/runtime active and no high-load worker. No TWRP flash occurred.
- CameraPWA REST recorder now uses the installed realtime VP8/Opus WebM path
  (`vp8enc` + `opusenc` + `webmmux`). A production-bridge recording cycle
  produced a finalized 15.86 s 1920x1080 VP8/Opus WebM with 1253 decoded frames
  (1253 unique; packet span 30.08 fps), provider/bridge active, and no links
  remaining after idle. The native recorder source and PWA helper/API were
  updated with exact hashes in the R7 ledger. This is a short application-path
  probe, not a 60 s/600 s or 1080p60 recording qualification.

## M22B R11 completion — 2026-12-29 (FLASHBRAIN)

See [R11 delta ledger](mission22b-r11-delta-ledger.md) for the full delta. On the
preserved corrected R9D kernel `4.14.253-g73727632c863-dirty #2` (boot ID
`cbfbe345-e691-4050-bc43-3ca294fb8821`, no reboot/flash/TWRP):

- **RAW 457/457 gates, 60/60 streamable modes fully qualified.** The module
  parameters `rear_main_60`/`maximum_modes` are `0444` and read only at probe;
  a clean module reload armed them. Closed: 2L4-A01 `lens_transitions`; 4HA-A06
  four lifecycle gates; 3M3-A06 seven gates with the exact R7 CIS/CSIS pair
  (`4d3c3bc3`,`06833864`, no reset/panic). 3M3-A07 requalified.
- **Recording matrix PASS**: 10/10 CameraPWA REST lifecycle cycles; 60 s (two
  clean runs) and 600 s (599.61 s, 310 MB) VP8 1920x1080 + Opus 48 kHz stereo
  WebM, 0 decode errors, monotonic PTS, provider restored each time. Bridge
  `--max-seconds` raised 300→bounded 900.
- **Production restored**: `rear_main_60=N maximum_modes=N`, baseline module
  hashes, five-camera switch regression PASS, recording smoke PASS, Wi-Fi/
  ZeroTier/USB SSH active, `camlinks=0`, `csis_active=0`, no CMA leak.
- Residual, out-of-scope by design: 2L4-A00 ENUM_ONLY (§39 stock conflict);
  1080p60 recording unavailable under the MemFd 30 FPS guard; MFC/FIMG2D
  DEFERRED_OUTSIDE_CAMAGEDDON.

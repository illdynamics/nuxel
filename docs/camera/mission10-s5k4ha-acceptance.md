# Mission 10 — S5K4HA front auxiliary camera acceptance (2026-12-19)

Status: **MISSION_10_PASS** — all physical gates below were executed on the
running rev26 handset this session. Zero flashes.

## Environment (verified live before work)

- Device: Samsung Galaxy S10+ beyond2lte SM-G975F rev26.
- Kernel: `4.14.253-g73727632c863-dirty #16 SMP PREEMPT Fri Dec 18 16:44:50 CET 2026`
  (exact vermagic for both rebuilt modules).
- CMA: `CmaTotal 360448 kB`, `cma-reserved used 11631 / maxchunk 53856` after
  stream stop (baseline), SysMMU `fault : 0`, rails all 0 users, 0 failed units.
- Session start HEAD: `de14558935f71859e45f14f0dd3b4c5e88cca51c` (Mission 09 PASS).
- Reboots this session: **4** (1 to load the corrected 4HA PHY link-frequency
  overlay/modules, 1 for the 3M3 regression boot, 1 for the 3J1 regression boot,
  1 to return to the front-aux boot). Flashes: **0**.

## Root cause found and fixed (physical): wrong 4HA V4L2 link frequency

The half-finished M10 candidate carried the vendor `s5k4ha` link as
**977 MHz** (`link-frequencies = <977000000>`, `s5k4ha_modes[*].link_freq`).
Stock `fimc-is-device-module-4ha.c` passes **mipi_speed = 977 Mbit/s per lane**
(2 data lanes), i.e. a **488.5 MHz DDR link frequency** (the V4L2 half-rate
convention used by every other native mode: 3P9 vendor 2054 Mbps -> 1027 MHz
link, 2L4 1352 Mbps -> 676 MHz link). The native CSIS computes the D-PHY lane
rate as `speed = link_freq * 2 / 1e6`, so the wrong value programmed the
0502_0003 split-2-lane PHY for **1954 Mbps** instead of 977 Mbps
(`skew_delay_sel=3, skew_cal_en=1, settle_clk_sel=0` instead of the low-rate
`skew_delay_sel=0, skew_cal_en=0, settle_clk_sel=1`), and the sensor's
`V4L2_CID_LINK_FREQ` control advertised the wrong frequency.

Physical symptom before the fix: STREAMON started, the sensor answered, but
the receiver raised `ERRSOTSYNCHS` (CSIS `INT_SRC1` bit 6, `rx1=0x40`) and
`PHY_STATUS=0xF0`, 16 receiver errors, 0 frames, `DQBUF` EIO.

Fixed: `s5k4ha_modes[*].link_freq = 488500000`; CSIS `mode4ha` contract
`link_freq == 488500000 && c->lanes == 2`; DT endpoint
`link-frequencies = /bits/ 64 <488500000>`. After the fix the same capture
path streams 3104x2326 BA10 at 24.0 fps with 0 receiver/DMA errors.

## Root cause found and fixed (construction): 4HA native support

The Mission 10 prerequisite gate (2026-12-18) recorded no native 4HA support.
Implemented from the pinned vendor sources (`fimc-is-device-module-4ha.c`,
`fimc-is-cis-4ha-setA.h`, `phy-exynos-mipi.c` `__set_phy_cfg_0502_0003_dphy`,
`fimc-is-hw-csi-v5_2.c`):

- `s5k-cis.c`:
  - `s5k4ha_model` (model `0x48ab`, `data_lanes = 2`, `rev_addr = 0x0018`,
    `rev_bytes = 1`, `rev_value = 0x04`, `reset_before_clk = true`,
    `has_master = false`, `exposure_min = 4`, `exposure_margin = 6`).
  - seven source-backed modes: 3104x2326@24, 2744x2056@30, 3104x1746@24,
    3104x1746@30, 3104x1472@24, 2328x2328@24, 768x576@120 (278.2 MHz pixel
    clock, 488.5 MHz DDR link, 2 lanes, 16x10 margins).
  - rev_reg override path (`s5k_check_id`): read an 8-bit register at
    `rev_addr` and require the exact value (rev26 `rev_reg = <0x18 1 0x04>`).
  - lane contract: `data_lanes` from the model (4 default; 4HA = 2) checked
    against the DT endpoint `data-lanes`.
  - `front_aux` 0644 policy: exact rev26 `samsung,s5k4ha`, adapter 6,
    address 0x10 (6-0010) only; exports `s5k_cis_front_aux_armed()`.
  - 4HA NORMAL ON rails: node `pre/avdd/dvdd/iovdd` + `VDDA_2.8V_FRONTSUB`,
    `VDDD_1.2V_FRONTSUB`, `VDDIO_1.8V_FRONTSUB` (by exact vendor regulator
    name, fail-closed), 2000 us after `VDDIO_1.8V_FRONTSUB`; reset gpg2-3
    active low, reset before MCLK (CIS_CLK1/DFTMUX1, clocks 158/152, shared
    with 3J1; 4HA has no subcam select mux in the vendor module).
- `exynos9820-csis.c`:
  - `samsung,phy-split-2lane` (`csis_phy_configure_split2`): the vendor
    0502_0003 split-2-lane D-PHY layout for CSI_ID_E: SC_* clock lane at
    `regs + 0x500`, data lanes SD0/SD1 at `regs + 0x000/0x100`,
    `RESETN_CFG_SEL` (bit 15) and `RXDDRCLKHS_SEL` (bit 7) in SD_ANA_CON2.
  - `mode4ha` contract: `samsung,s5k4ha`, 3104x2326, link 488.5 MHz, 2 lanes,
    VC_ONLY/PD_NONE (same register model as 3P9/3J1, VC0 RAW10, CH1-3 unknown).
  - policy-aware shared csis2 endpoint filter now accepts the 4HA endpoint
    only when `s5k_cis_front_aux_armed()` (4HA is on its own receiver
    17090000; the filter is used by 17090000 only).
- `s5k-fw.h`: container mode count 1..7 (4HA setA has seven modes).
- `s5k-fw-manifest.h`: `S5K4HA_FW_SHA256` = `07cb8b88…`.
- `nuxel-camera-runtime`: 4HA firmware digest in the manifest check;
  `--front-aux` / `--front-aux-restore`; `--apply --rear-extra --front-aux`
  loads `s5k-cis` with `front_aux=1` before CSIS probes; `load()` also
  accepts `--rear-tele` for a clean boot with the 3M3 armed.
- `nuxel-camera-v4l2.dtso`: `fimc-is-4ha@10` enabled (2 lanes, 488.5 MHz
  link), `camera-csis@17090000` enabled (`samsung,phy-split-2lane`).
- `s5k4ha.s5k` (2097 B, `07cb8b88…`) built from the pinned vendor
  `fimc-is-cis-4ha-setA.h` (global + 7 modes + dualsync master table;
  `has_master=false` so the native stream path does not write it).

## Implementation changes

| File | SHA256 (after change) |
|---|---|
| drivers/s10-camera-v4l2/s5k-cis.c | bb862e2e04aaad017a78b64e346c96aa8d00f3177e5aba18bf6350ed052108da |
| drivers/s10-camera-v4l2/exynos9820-csis.c | 64303e53018cd77d0da075e18fc375fdaefc8acd43258a9a617ccb1a789123ad |
| drivers/s10-camera-v4l2/s5k-fw.h | 7cc4854502980618d2c7cc7c21bbf3f661273992c7f158847b97abe948b44875 |
| drivers/s10-camera-v4l2/s5k-fw-manifest.h | 371fbaf6bdaf8d96387d6017609502a14c379a4f10bb46d96af1a95d138d13f9 |
| kernel/s10plus/dts/nuxel-camera-v4l2.dtso | 19c88d41271975404494e76ee9e87c7a23381ecdc8ca6002d56be152d41b20d1 |
| services/nuxel-s10/bin/nuxel-camera-runtime | e02e2254885279fe9f1e4abbbd1bee732d0f9ccf7353c04563e3795bd39164b5 |
| tools/s10plus/tests/test-camera-runtime.py | 89b7677340cfd7efd9474ad87a927677385436184864c3a24b959281ea3a3d4e |
| tools/s10plus/tests/test-camera-csis-irq.py | 31ee1592cf44fe988abeb588b386ab65f0cbf80f8da36e0faba229130468dfef |
| pwn/s5k-firmware-out/s5k4ha.s5k | 07cb8b887dd8bef20594874d7e37b2ffd07869d5911694978b839536720ac48d |

## Artifacts deployed (device)

| Artifact | SHA256 |
|---|---|
| /lib/modules/4.14.253-…/extra/s5k-cis.ko | b3daa3e168be978275c56b2648595040d4cc893fdab321dfb35cb161d1673cd9 |
| /lib/modules/4.14.253-…/extra/exynos9820-csis.ko | cc00e8c2c1ad98a438cfe739055ee1f392d4be4cd49c82a50f2428b6485cc318 |
| /lib/firmware/camera-runtime.dtbo | 8a352a39f261e1492214e90902332365fa75cde3fd6fbed95c7b6ec09206e906 |
| /etc/nuxel/camera/runtime-approved.json | 28a3bd21059cfa78f9364ea475d17c913c1b27ed8a507f464a823c53c0141818 |
| /usr/lib/nuxel/nuxel-camera-runtime | e02e2254885279fe9f1e4abbbd1bee732d0f9ccf7353c04563e3795bd39164b5 |
| /lib/firmware/samsung/s10/s5k4ha.s5k | 07cb8b887dd8bef20594874d7e37b2ffd07869d5911694978b839536720ac48d |

Build qualification (`/root/cam-m10-s5k4ha-candidate`, against
`/root/usbc-kernel-candidate` + the Mission 08 recovered export table
`/root/cam-m08-s5k3m3-candidate/exports/Module.symvers`):
- modpost: **0 undefined-symbol warnings**.
- vermagic both: `4.14.253-g73727632c863-dirty SMP preempt mod_unload modversions aarch64`.
- `camera-module-crc-check.py`: all versioned imports match.
- Rollback pre-session artifacts in `/root/cam-m10-pre/` (M09 state) and
  `/root/cam-m10-pre2/` (the first 4HA candidate state).

## Activation (physical)

```
/usr/lib/nuxel/nuxel-camera-runtime --apply --rear-extra --front-aux   # clean boot (unit)
/usr/lib/nuxel/nuxel-camera-runtime --front-aux                         # hot hand-off 6-0010
/usr/lib/nuxel/nuxel-camera-runtime --front-aux-restore                 # stop + disarm
```

## Genuine silicon identity (physical)

```
s5k-cis 6-0010: s5k4ha: model 0x48ab rev_reg[0x0018]=0x0004
exynos9820-csis 17090000.camera-csis: camera ready: video2
```

I2C client `6-0010` on `hsi2c@108D0000` (adapter 6, addr 0x10, shared bus
with 3M3 6-002d); reset gpg2-3 active low; MCLK CIS_CLK1/DFTMUX1 (clocks
158/152, shared with 3J1); no subcam select mux. Power state at read: runtime
suspended after STREAMOFF; 4HA rails 0 users.

Independent media graph `/dev/media2`:
`s5k4ha 6-0010 -> csis-17090000.camera-csis -> exynos9820-csis capture`
(video2); `/dev/v4l-subdev4` = csis-17090000, `/dev/v4l-subdev5` = s5k4ha.
`/dev/media0` (2L4) and `/dev/media1` (3P9) unchanged.

## Mode (source-backed, stock `config_module_4ha[0]`)

- 3104x2326, 2 data lanes, mipi_speed 977 Mbit/s per lane -> **488.5 MHz
  DDR link**, `CSI_MODE_VC_ONLY`, `PD_NONE`.
- Source setfile mode 0: line_length 4880, frame_length 2375; pclk 278.2 MHz
  -> expected **24.0 fps**.
- Bayer `MEDIA_BUS_FMT_SGRBG10_1X10` (0x300a) -> fourcc `BA10`, stride 6208,
  sizeimage 14439808.
- Crop 88/68 -> 3104x2326.

## Physical acceptance matrix (rawcap3, zero-copy timing loop)

| Test | Frames | Gaps | FPS | timeouts/badbuf/errbuf | dma/receiver errors |
|---|---|---|---|---|---|
| single/8 | 8 | 0 | 24.7-27.4 | 0/0/0 | 0/0 |
| 30 consecutive | 30 | 0 | 24.82 | 0/0/0 | 0/0 |
| 120 consecutive | 120 | 0 | 24.20 | 0/0/0 | 0/0 |
| 300 consecutive | 300 | 0 | 24.08 | 0/0/0 | 0/0 |
| 10x STREAMON/OFF | 8 each | 0 each | — | 0/0/0 | 0/0 |
| 76 s sustained (1800 measured + 30 ramp) | 1830 | 0 | 24.02 ts | 0/0/0 | 0/0 |

Sustained detail: `first_seq=30 last_seq=1829`, driver
`sequence=1831 done=1830 dropped=1 dma_errors=0 receiver_errors=0 rx_ends=1831`,
`running=0 fatal=0`. The `dropped=1` is the expected one-frame ramp discard at
the ring boundary, not a capture drop.

## Optical content (rawdump, 8 frames)

`4ha_0..7.raw` 14439808 B each: RAW10 in range (min 23..34, max 211..365),
mean ~71.2-71.4, nz=7219904, oor=0, changed 6.44-6.51 M samples (45 %+)
between consecutive frames; 8 distinct SHA-256. Preview saved outside Git
(`/root/cam-m10-final/optical/`).

## Regression (same modules/overlay)

- 2L4 (video0, mode5 2016x1512): 30 frames, 0 gaps, 31.05 fps.
- 3P9 (video1, 2304x1728): 60 frames, 0 gaps, 61.04 fps.
- 3M3 (video2, 2016x1512) on a `--apply --rear-extra --rear-tele` boot with
  the manual CIS_CLK0 hand-off (2L4 unbound -> 6-002d bound): 120 frames,
  0 gaps, 30.28 fps; `--rear-tele-restore` restored 2L4.
- 3J1 (video2, 1824x1368) on a `--apply --rear-extra --front-main` boot:
  120 frames, 0 gaps, 30.52 fps.
- Final boot returned to the front-aux unit
  (`--apply --rear-extra --front-aux`); 4HA 8 frames re-verified, 2L4 30
  frames / 3P9 60 frames re-verified, rails 0 users, CMA 11631, SysMMU
  fault 0, 0 failed units.

## Remaining (not M10 gates)

- Default boot remains 4HA-armed front-aux (`--apply --rear-extra --front-aux`)
  in the systemd unit; full boot-persistence policy = Mission 18.
- 3M3 ↔ 3J1 ↔ 4HA shared CIS_CLK1/CSIS2 arbitration and runtime switching =
  Mission 11. Note: after Mission 09's policy-aware CSIS2 endpoint filter the
  M08 `--rear-tele` hot hand-off only works when the boot armed `rear_tele`;
  switching belongs to Mission 11.
- Owner-visible colour/orientation for the 4HA path = Mission 12 (BA10 RAW as
  qualified).
- The 2744x2056 / 3104x1746 / 3104x1472 / 2328x2328 / 768x576 modes are
  format-negotiable only; only mode 0 (3104x2326) was physically streamed.
- 3104x2326 needs the full CMA pool; no other camera streams concurrently
  (global `csis_stream_lock`).

## Result

**MISSION_10_PASS** — genuine identification (model 0x48ab, rev_reg 0x04),
independent media graph, stable physical frames (1800 sustained, 0 gaps,
24.02 fps), optical content and prior-sensor regression (2L4, 3P9, 3M3, 3J1).
Reboots/flashes **4/0**. BAM-O-METER: 9/10.

# Mission 09 — S5K3J1 front camera acceptance (2026-12-19)

Status: **MISSION_09_PASS** — all physical gates below were executed on the
running rev26 handset this session. Zero flashes.

## Environment (verified live before work)

- Device: Samsung Galaxy S10+ beyond2lte SM-G975F rev26.
- Kernel: `4.14.253-g73727632c863-dirty #16 SMP PREEMPT Fri Dec 18 16:44:50 CET 2026`
  (exact vermagic for both rebuilt modules).
- CMA: `CmaTotal 360448 kB`, `CmaFree 13956 kB`, rails all 0 users after stop,
  SysMMU `fault: 0`.
- Session start HEAD: `d20f3baed29d4aa283d8c0a83721d7b997a55e70` (Mission 08 PASS).
- Reboots this session: **3** (one to clear an overlay/unload state after a
  hot-module reload removed the overlay-applied I2C clients; one to load the
  CSIS endpoint policy; one to load the runtime with the front policy armed
  before the shared CSIS2 notifier is parsed). Flashes: **0**.

## Root causes found and fixed

### 1. 3J1 `.s5k` container rejected by the shared firmware validator
The vendor 3J1 container declares header `tables = 4` (global + 2 modes + an
AF-init `0x0001` table) while `has_master = false`. `s5k-fw.h` previously
required `tables = 1 + modes + master` (3), so the probe failed with
`sensor runtime data unavailable or invalid` (-EINVAL). Fixed: the header table
count is accepted only for the two source-backed layouts (1+modes or 2+modes),
all table IDs are still validated, and a `has_master` model still requires the
master table. The 3J1 model keeps `has_master = false` (the vendor driver does
not write that AF table at stream start).

### 2. 3J1 power/reset contract (stock `fimc-is-device-module-3j1.c` NORMAL ON)
Native 3J1 model carried only `pre/avdd/iovdd/dvdd`, no settle delays, no
`mux_delay_us`. Added the rev26 NORMAL ON contract: after the four node rails,
`VDDA_2.95V_VT`, `VDDD_1.05V_VT`, `VDDIO_1.8V_VT`, `VDDIO_1.8V_FRONTSUB`,
`VDDIO_1.8V_SUB` by exact vendor rail name (fail-closed, no dummy), vendor
settle delays (2000 us after VDDA_VT, 100 us after VDDD_VT/FRONTSUB/SUB),
`mux_delay_us = 2000` after selecting sub-camera mux state 0. Reset uses the
live `gpg2 5 1` active-low GPIO (unchanged).

### 3. Shared CSIS2 notifier waited for an unarmed endpoint
The shared `camera-csis@17050000` node lists both the front 3J1 and the rear
tele 3M3 endpoints. 4.14 `v4l2-async` only calls `notifier->complete()` when
every listed endpoint is bound, so a 3J1-only boot could never complete the
graph. 3M3 is also excluded while 2L4 holds the shared CIS_CLK0, and a
zero-armed parse made CSIS probe fail (-EINVAL). Fixed:
- `s5k-cis` exports `s5k_cis_front_main_armed()` / `s5k_cis_rear_tele_armed()`.
- `csis_endpoint_supported()` resolves those policy getters on demand
  (`__symbol_get`, NULL = unarmed/module not loaded) and waits only for the
  armed endpoint(s). 4HA stays unsupported.
- `nuxel-camera-runtime --apply --front-main` loads `s5k-cis` with
  `front_main=1` BEFORE `exynos9820-csis` is probed, so the notifier is parsed
  with the front endpoint armed. `--front-main` / `--front-main-restore` remain
  available for the hot hand-off once the stack is up.

### 4. 3J1 CSIS stream contract (`config_module_3j1[2]`)
Added `mode3j1`: `samsung,s5k3j1`, 1824x1368, link 903.5 MHz, 4 lanes,
`CSI_MODE_VC_ONLY`, `PD_NONE`; VC0 RAW10 1824x1368, CH1..3 HW_FORMAT_UNKNOWN
with zero resolution (same receiver register model as the qualified 3P9).

## Implementation changes

| File | SHA256 (after change) |
|---|---|
| drivers/s10-camera-v4l2/s5k-cis.c | a202201070e210ca6ad7b313df921772598b46f308562c708c51914d314adacf |
| drivers/s10-camera-v4l2/exynos9820-csis.c | d2734c5385ed9ea74e3d86a498e1e98dfd91fbfb30af5cf69b0fb953a003e69b |
| drivers/s10-camera-v4l2/s5k-fw.h | 6251895bbde471cf8139b3d54f160af1059d36348fb1af02a0fd9d0fdedec30d |
| services/nuxel-s10/bin/nuxel-camera-runtime | 821fd0dd44556fcc4a458a7e079497c39617dd1f3a107d3771de49bb8c3cbecd |
| tools/s10plus/tests/test-camera-runtime.py | a96d500dc81629e3bae796ed9b4e2f5ec8561370a7f300d2a38349f8a2faaac4 |
| tools/s10plus/tests/test-camera-csis-irq.py | 1fb98fc7480df14e56074acbbceb9c4ca1c0e4382b2c2f1b74a7b95076163682 |

- `s5k-cis.c`: `front_main` 0644 policy (exact rev26 adapter 2 / address 0x10
  / `samsung,s5k3j1` only); 3J1 NORMAL ON supply list + delays + mux delay;
  `has_master = false`; exported policy getters.
- `exynos9820-csis.c`: `mode3j1` contract; policy-aware endpoint filter via
  `__symbol_get`; `mode3j1` shares the 3P9 VC_ONLY register model.
- `s5k-fw.h`: container table-count validation accepts the two source-backed
  layouts and validates every table ID.
- `nuxel-camera-runtime`: 3J1 firmware digest in the manifest check;
  `--front-main` / `--front-main-restore`; `--apply --front-main` loads
  `s5k-cis` with the front policy armed before CSIS probes.

## Artifacts deployed (device)

| Artifact | SHA256 |
|---|---|
| /lib/modules/4.14.253-…/extra/s5k-cis.ko | 2aecef1b6164e53dcd7b734177470b5191c8aeec4171963db04b3a0507ee6490 |
| /lib/modules/4.14.253-…/extra/exynos9820-csis.ko | 0ef85c0ae63b167615b33b8d9860438a64d6e0a99d2f47fac7f2c7693ef49ebd |
| /lib/firmware/camera-runtime.dtbo | 12f9c630d07794a7db105ad050b3d87362298ad20cef5bf8f94adaca4d517f58 |
| /etc/nuxel/camera/runtime-approved.json | f362d7460997135d95487d86748b41dc9b5225e68f19ce7b5f9d7e29d5568c61 |
| /usr/lib/nuxel/nuxel-camera-runtime | 821fd0dd44556fcc4a458a7e079497c39617dd1f3a107d3771de49bb8c3cbecd |
| /lib/firmware/samsung/s10/s5k3j1.s5k | ef8decfa6393ee9729d725e5fb2aa366391accde0d8bc24ac309041320c85c89 |

Build qualification (`/root/cam-m09-s5k3j1-candidate`, against
`/root/usbc-kernel-candidate` + the Mission 07 recovered export table):
- modpost: **0 undefined-symbol warnings** (`grep -c 'WARNING:.*undefined'` = 0).
- vermagic both: `4.14.253-g73727632c863-dirty SMP preempt mod_unload modversions aarch64`.
- `camera-module-crc-check.py` against `/root/cam-m08-s5k3m3-candidate/exports/Module.symvers`
  + the recovered export table: **all versioned imports match**.
- Rollback pre-session artifacts in `/root/cam-m09-pre/`.

## Activation (physical)

```
/usr/lib/nuxel/nuxel-camera-runtime --apply --rear-extra --front-main   # clean boot
/usr/lib/nuxel/nuxel-camera-runtime --front-main                         # hot rebind 2-0010
/usr/lib/nuxel/nuxel-camera-runtime --front-main-restore                 # stop + disarm
```

`--front-main` arms `front_main` (exact 2-0010 endpoint), binds `2-0010`
through the driver policy and verifies `s5k3j1 2-0010` + `csis-17050000` subdevs.

## Genuine silicon identity (physical)

```
s5k-cis 2-0010: s5k3j1: model 0x30a1 revision 0xa101
exynos9820-csis 17050000.camera-csis: camera ready: video2
```

Expected from the pinned model contract / `.s5k` container (`ef8decfa…`, model
0x30a1, revision 0xa101). I2C client `2-0010` on `hsi2c@10880000` (adapter 2,
addr 0x10). Power state at read: runtime active during capture, suspended
after STREAMOFF; 3J1 rails 0 users.

Independent media graph `/dev/media2`:
`s5k3j1 2-0010 -> csis-17050000.camera-csis -> exynos9820-csis capture`
(video2). `/dev/media0` = 2L4, `/dev/media1` = 3P9 unchanged.

## Mode (source-backed, stock `config_module_3j1[2]`)

- 1824x1368, 4 lanes, 1807 Mbps/lane -> DDR link **903.5 MHz**,
  `CSI_MODE_VC_ONLY`, `PD_NONE`.
- Source setfile 3J1 mode 5: line_length 0x4940 (18752), frame_length 0x0597
  (1431); pclk 806 MHz -> expected **30.06 fps**.
- Bayer `MEDIA_BUS_FMT_SGRBG10_1X10` (0x300a) -> fourcc `BA10`, stride 3648,
  sizeimage 4990464.
- Crop 0x0140/0x0000 -> 0x0720x0x0558 (1824x1368), output 1824x1368.
- The 3648x2736 mode is also accepted by the subdev format API.

## Physical acceptance matrix (rawcap3, zero-copy timing loop)

| Test | Frames | Gaps | FPS | timeouts/badbuf/errbuf | dma/receiver errors |
|---|---|---|---|---|---|
| single | 1 | 0 | — | 0/0/0 | 0/0 |
| 8 unique | 8 | 0 | 30.67 | 0/0/0 | 0/0 |
| 30 consecutive | 30 | 0 | 30.47 | 0/0/0 | 0/0 |
| 120 consecutive | 120 | 0 | 30.28 | 0/0/0 | 0/0 |
| 300 consecutive | 300 | 0 | 30.28 | 0/0/0 | 0/0 |
| 10x STREAMON/OFF | 8 each | 0 each | — | 0/0/0 | 0/0 |
| 60 s sustained | 1800 (1830 got, 30 ramp) | 0 | 30.28 ts | 0/0/0 | 0/0 |

Sustained detail: `first_seq=30 last_seq=1829`, driver
`sequence=1831 done=1830 dropped=1 dma_errors=0 receiver_errors=0 rx_ends=1831`,
`running=0 fatal=0`. The `dropped=1` is the expected one-frame ramp discard at
the ring boundary, not a capture drop (gaps_total=0, gaps_steady=0).

## Optical content (rawdump, 8 frames)

`FRAME 0..7: bytes=4990464 min=59..60 max=131..163 mean=67.0..67.4 nz=2495232
oor=0 changed≈1909698..1919997 (76.5 % temporal change)`. Genuine non-static
RAW content, all samples in-range RAW10. Preview saved outside Git
(`/root/cam-m09-final/optical/`).

## Regression

- 2L4 (video0, mode5 2016x1512): 30 frames, 0 gaps, 30.20 fps.
- 3P9 (video1, 2304x1728): 60 frames, 0 gaps, 60.37 fps.
- 3J1 re-run after both regressions: 120 frames, 0 gaps, 30.30 fps.
- `--front-main-restore` then `--front-main` hot rebind: clean.
- Rails all users=0; 3J1 PM suspended; SysMMU fault=0; 0 failed units; no new
  pstore record.

## Remaining (not M09 gates)

- Default boot remains 2L4 + 3P9 (unit runs `--apply --rear-extra`); front 3J1
  activation is an explicit `--apply --rear-extra --front-main` or hot
  `--front-main`. Boot-persistence policy belongs to Mission 18.
- 3M3 ↔ 3J1 share the sub-camera select mux gpg4-3 and the shared CSIS2
  receiver; only one is qualified at a time (Mission 11 handles switching).
- Owner-visible colour/orientation for the front path = Mission 12.
- 3648x2736 mode was only format-negotiated, not physically streamed.

## Result

**MISSION_09_PASS** — genuine identification (model 0x30a1 / rev 0xa101),
independent media graph, stable physical frames (1800 sustained, 0 gaps),
optical content and prior-sensor regression. Reboots/flashes **3/0**.
BAM-O-METER: 8/10.

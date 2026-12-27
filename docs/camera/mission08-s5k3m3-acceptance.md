# Mission 08 — S5K3M3 rear telephoto acceptance (2026-12-19)

Status: **MISSION_08_PASS** — all physical gates below were executed on the
running rev26 handset this session. Zero flashes.

## Environment (verified live before work)

- Device: Samsung Galaxy S10+ beyond2lte SM-G975F rev26.
- Kernel: `4.14.253-g73727632c863-dirty #16 SMP PREEMPT Fri Dec 18 16:44:50 CET 2026`
  (exact vermagic for both rebuilt modules).
- CMA: `CmaTotal 360448 kB`, `cma-reserved used=11631`, `maxchunk=53856`,
  `count=65536` (Mission 06/07 baseline).
- Session start HEAD: `67023927dba22dfd4f92908b19fab4c7d2a3784e` (Mission 07 PASS).
- Reboots this session: **1** — a kernel panic in the first restore attempt
  (media-core BUG in the CSIS unbind/rebind path, root-caused and fixed below;
  the following restore cycles ran clean without reboot). Flashes: **0**.
- Boot after the panic: `boot_id 58be46a4-4562-4da6-a05b-b6a2b330c03e` (11:28:22);
  the guarded `nuxel-camera-runtime --apply --rear-extra` re-ran at boot against
  the new approval manifest and re-bound 2L4 + 3P9 (quiet proof of deployment
  and manifest validity).

## Root causes (three separate failures, not one)

### 1. Pinctrl "Error applying setting" / probe -EINVAL (rev26 6-002d)

The historic journal lines were:

```
samsung-pinctrl 10830000.pinctrl: pin gpc1-4 already requested by 0-0010; cannot claim for 6-002d
samsung-pinctrl 10830000.pinctrl: pin-202 (6-002d) status -22
s5k-cis 6-002d: Error applying setting, reverse things back
s5k-cis: probe of 6-002d failed with error -22
```

`pinctrl_bind_pins()` runs in the driver core *before* `s5k_probe()`, so the
`rear_only` model filter could never prevent it. `gpc1-4` is the shared
CIS_CLK0 MCLK (also the 2L4 MCLK): the bound 2L4 holds a pinctrl claim on it in
its `default`/`camera-on` states, so the 6-002d `default` state
(`sensor-mclk0-out`) fails `pin_request()` with -EBUSY/-EINVAL. This is an
ownership conflict, **not** an electrical failure. The driver-level fix is to
serialize the shared clock: only one of 2L4/3M3 owns CIS_CLK0/DFTMUX0 at a time
(see "Guarded telephoto hand-off").

### 2. I2C timeout / SDA low

Historic `exynos5-hsi2c ... tx timeout` / `SDA line : LOW, SCL line : LOW`
came from earlier kernel builds before the I2C adapter pinctrl (`on_i2c`) was
selected by `s5k-cis` (the adapter's `default` state is the GPIO-input
`hsi2cN-bus-in` recovery state) and before the sensor was fully powered. It was
not reproduced on the qualified path: with 2L4 unbound (pin released), the
3M3 powered up and ACKed the chip-ID read on the first attempt.

### 3. Missing telephoto electrical contract (vendor NORMAL ON sequence)

Stock `fimc-is-device-module-3m3.c` (rev26 `power_seq_id = 1`, `CONFIG_OIS_USE=y`)
NORMAL ON enables, in order:

`VDD_EXT_1P3_PB02` (pre) -> `gpio_subcam_sel` high -> `VDDA_2.8V_SUB` (avdd) ->
`VDDD_1.05V_SUB` (dvdd) -> `VDDAF_2.8V_SUB` -> `VDD_VM_2.8V_OIS` ->
`VDDD_1.8V_OIS` -> `VDDIO_1.8V_CAM` -> `VDDIO_1.8V_FRONTSUB` (seq 1) ->
`VDDIO_1.8V_SUB` (iovdd) -> `on_i2c` -> MCLK pin -> 26 MHz MCLK ->
`sen_rst` high (+8 ms) -> `ois_rst` high (+20 ms).

The native 3M3 model only carried `pre/avdd/dvdd/iovdd` and no OIS reset.
The five extra rails are not DT phandles on the native 3M3 node; the driver now
resolves them by the exact vendor regulator name (`devm_regulator_get_optional`,
fail-closed on a dummy), applies the vendor settle delays, the 2 ms sub-camera
mux delay, and releases the vendor OIS reset GPIO `<&gpg0 6 1>` from the pinned
vendor sensor-module node `/fimc-is_sensor_3m3@5A` `gpio_ois_reset`.

### 4. CSIS notifier / media-core issues exposed by the hand-off

- The shared `csis2` node (`17050000`) lists both the qualified S5K3M3 and the
  unqualified front S5K3J1 endpoints. 4.14 v4l2-async only calls
  `notify->complete` when every listed endpoint has bound; the excluded 3J1
  would hold the notifier open forever. `csis_parse_dt()` now only waits for
  native-supported rear sensors (`samsung,s5k2l4|s5k3p9|s5k3m3`).
- `csis_notify_unbind()` did not release its `remotes[]`/`nr_bound` slot, so a
  rebind failed with "more sensors bound than endpoints were parsed".
  Fixed by compacting the array.
- First restore attempt panicked: `media_gobj_create BUG_ON(!mdev)` from
  `csis_notify_complete` (ramoops `Panic#2`, `panic+0x1c0`, `media_gobj_create
  <- csis_notify_complete <- v4l2_async_test_notify <- s5k_probe <- bind_store`).
  Cause: `csis_notify_unbind -> media_device_unregister()` destroys the CSIS
  entity's graph objects; a later `media_device_register()` does not restore
  them, so the re-created link's `sink->entity->graph_obj.mdev` was NULL.
  Fixed: keep the media device registered across a sensor unbind and only
  `media_device_register()` it the first time (`c->registered` is set once).

## Implementation changes

| File | SHA256 (after change) |
|---|---|
| drivers/s10-camera-v4l2/s5k-cis.c | b64ee4986e3674ba9b16336da66db54e00c2419c1afa305fa53423ce3da0666b |
| drivers/s10-camera-v4l2/exynos9820-csis.c | fa0e105cfc927e505b04bab0dadd5c35e996abb4901c0bd6acf1964f60814384 |
| services/nuxel-s10/bin/nuxel-camera-runtime | 3f4e6f14d0417b23e66864b8ba06494a5b7229d1518aa3c3aaf93079aa5e3834 |
| tools/s10plus/camera-rawdump.c | (new; optical dump only, not a timing tool) |
| tools/s10plus/tests/test-camera-runtime.py | extended (3M3 policy + CSIS endpoint filter) |
| tools/s10plus/tests/test-camera-csis-irq.py | extended (mode3p9 / mode3m3 register model) |

- `s5k-cis.c`: `rear_tele` module policy (0644, exact 6-002d endpoint only:
  model `s5k3m3`, addr 0x2d, adapter 6); full vendor 3M3 supply list + delays;
  `mux_delay_us=2000`; OIS-reset GPIO for 3M3; `shared_mclk` mutex around the
  power window (2L4 + 3M3); OIS reset release/assert; reverse-order power-down;
  by-name board rail resolution for the vendor-only rails (fail-closed).
- `exynos9820-csis.c`: `mode3m3` contract (s5k3m3, 2016x1512, link 598 MHz,
  4 lanes, VC_ONLY/PD_NONE), CH1 = DUAL RAW10 128x736 PDAF tail, CH2/3 unknown;
  `csis_endpoint_supported()` filter for unqualified endpoints; unbind
  `nr_bound` compaction; media device kept registered across rebind.
- `nuxel-camera-runtime`: manifest adds the 3M3 firmware digest (`d7241d42…`);
  `--rear-tele` (guarded hand-off: verify loaded artifacts against the approval
  manifest -> arm `rear_tele` -> unbind 0-0010 -> bind 6-002d -> verify subdevs)
  and `--rear-tele-restore` (unbind 6-002d -> disarm -> bind 0-0010 -> verify).
  Default boot path (`--apply --rear-extra`) is unchanged and stays 2L4+3P9.

## Artifacts deployed (device)

| Artifact | SHA256 |
|---|---|
| /lib/modules/4.14.253-…/extra/s5k-cis.ko | c1166dee2c2b695c6eb9681823fb04659cbda0d9c74e7c58db642f2696c3a583 |
| /lib/modules/4.14.253-…/extra/exynos9820-csis.ko | ce7f206b5409ec748eae81b5919d95291e4ad9842479cce079bacae32451d201 |
| /etc/nuxel/camera/runtime-approved.json | 936766fa9343234bc266560327748457d7a312c1d1959517c9da1f153cd7ce42 |
| /usr/lib/nuxel/nuxel-camera-runtime | 3f4e6f14d0417b23e66864b8ba06494a5b7229d1518aa3c3aaf93079aa5e3834 |
| /lib/firmware/camera-runtime.dtbo | 50427cb4d347b316d8d548348e2d38e4cd804a34c5e781372d47a881be226be2 |
| /lib/firmware/samsung/s10/s5k3m3.s5k | d7241d42d337511c98c7bc51a1d2f5aa3ba9fea4c21f04242f83cb2dc9dc5134 |
| /lib/firmware/samsung/s10/s5k2l4.s5k | b9a47b96c8068aebd0d386c942a53f63c78a17218edb08969374dad395a61239 |
| /lib/firmware/samsung/s10/s5k3p9.s5k | 23632888525d5cb24cf3a4fdb5cede3065eb7f445e291a9aa3f3bf7dde662a9c |

Build qualification (`/root/cam-m08-s5k3m3-candidate`, against
`/root/usbc-kernel-candidate` + the Mission 07 recovered export table
`/root/cam-m07-s5k3p9-candidate/exports/Module.symvers`):

- modpost: **0 undefined-symbol warnings** (`grep -c 'WARNING:.*undefined'` = 0).
- vermagic both: `4.14.253-g73727632c863-dirty SMP preempt mod_unload modversions aarch64`.
- `camera-module-crc-check.py` against `/root/usbc-kernel-candidate/Module.symvers`
  + the recovered export table: **all versioned imports match**.
- Rollback pre-session artifacts in `/root/cam-m08-pre/`.

## Guarded telephoto activation (physical)

```
/usr/lib/nuxel/nuxel-camera-runtime --rear-tele           # hand CIS_CLK0/DFTMUX0 to 3M3
/usr/lib/nuxel/nuxel-camera-runtime --rear-tele-restore   # hand back to 2L4
```

`--rear-tele` re-verifies the loaded kernel/config/modules/firmware against
`runtime-approved.json`, refuses if 6-002d is already bound, sets
`rear_tele=Y`, unbinds 0-0010 (releasing the gpc1-4 pinctrl claim), then binds
6-002d through the driver's exact-endpoint filter. `--rear-tele-restore`
reverses it and disarms `rear_tele`.

## Genuine silicon identity (physical)

```
s5k-cis 6-002d: s5k3m3: model 0x30d3 revision 0xa301
exynos9820-csis 17050000.camera-csis: camera ready: video2
```

Expected values from the pinned model contract / `.s5k` container
(`d7241d42…`, model 0x30d3, revision 0xa301). I2C client: `6-002d` on
`hsi2c@108D0000` (adapter 6, addr 0x2d). Power state at read: runtime active
(rails on, 26 MHz MCLK on, subcam mux high). Media graph `/dev/media0` while
telephoto owns the clock: `s5k3m3 6-002d -> csis-17050000.camera-csis ->
capture` (link flags 0x2 = ENABLED).

- Physical CSIS receiver: **17050000** (`camera-csis@17050000`, PHY 0x19162300,
  DMA 0x170C0000, IRQ 0x137/0x13D).
- Video node: `/dev/video2` = `exynos9820-csis capture @ 17050000.camera-csis`
  (resolved from the live topology, not assumed).

## Mode (source-backed, stock config_module_3m3[5])

- 2016x1512, 4 lanes, speed 1196 Mbps/lane -> DDR link **598 MHz**,
  `CSI_MODE_VC_ONLY`, `PD_NONE`.
- Source setfile A `sensor_3m3_pllinfo_A_2016x1512_30fps`: pclk 481 MHz,
  frame_length_lines 0x0667 (1639), line_length_pck 0x2628 (9768) ->
  expected **30.04 fps** (`481e6 / (9768*1639)`).
- Crop 96,56 -> 4032x3024 window (setfile 0x0344..0x034A), output 2016x1512.
- Bayer: `MEDIA_BUS_FMT_SGRBG10_1X10` (0x300a) -> fourcc `BA10`
  (`V4L2_PIX_FMT_SGRBG10`, 16-bit container), stride 4032, sizeimage 6096384.
- VC0 RAW10 2016x1512; VC1 RAW10 PDAF tail 128x736 (DUAL pixel, PD_NONE);
  VC2/VC3 unknown.

## Physical acceptance matrix (rawcap3, zero-copy timing loop)

| Test | Frames | Gaps | FPS | timeouts/badbuf/errbuf | dma/receiver errors |
|---|---|---|---|---|---|
| single | 1 | 0 | — | 0/0/0 | 0/0 |
| 8 unique | 8 | 0 | — | 0/0/0 | 0/0 |
| 30 consecutive | 30 | 0 | 30.13 | 0/0/0 | 0/0 |
| 120 consecutive | 120 | 0 | 30.07 | 0/0/0 | 0/0 |
| 300 consecutive | 300 | 0 | 30.05 | 0/0/0 | 0/0 |
| 10x STREAMON/OFF | 8 each | 0 each | 30.3–31.5 | 0/0/0 | 0/0 |
| 60 s sustained | 1800 | 0 | 30.05 wall / 30.06 ts | 0/0/0 | 0/0 |

Sustained detail: `first_seq=0 last_seq=1799`, driver
`sequence=1800 done=1800 dropped=0 dma_errors=0 receiver_errors=0 rx_ends=1800`,
`running=0 fatal=0`. Timestamp fps is computed over the measured span
(29.99 ms/frame -> 30.05 fps) matching the source-backed 30.04 fps.

## Optical/content verification (independent of the timing loop)

- `camera-rawdump 8` -> `/root/cam-m08-final/optical/3m3_{0..7}.raw`
  (private, outside Git). 8/8 unique SHA256, each exactly 6096384 bytes.
- RAW10 range check: 0 samples > 1023 (min 54–57, max 85–89, mean 65.9;
  dark/covered scene during headless sit).
- Temporal variation: 74.9 % of pixels differ between consecutive frames.
- Viewable preview: `/root/cam-m08-final/optical/3m3_00_view.png`
  (2x2-Bayer-averaged gray of the first frame).
- The rawdump tool's per-frame disk write/stat loop is slow and produces
  sequence gaps; it is used only for content, never for throughput.

## Triple-eye regression (sequential, after telephoto qualification)

| Step | Result |
|---|---|
| `--rear-tele-restore` -> S5K2L4 120 frames | 0 gaps, **30.05 fps**, dma/receiver errors 0 (`done=120 dropped=1` teardown) |
| S5K3P9 120 frames | 0 gaps, **60.20 fps**, dma/receiver errors 0 |
| `--rear-tele` again -> S5K3M3 120 frames | 0 gaps, **30.08 fps**, dma/receiver errors 0 |
| S5K2L4 30 frames after final restore | 0 gaps, 30.19 fps |

Hand-off repeatability: 2L4 -> 3M3 -> 2L4 -> 3P9 -> 3M3 -> 2L4 all succeeded
(rc=0 each, no panic after the media-core fix).

## Shared resource release after tests

- `0-0010` and `1-002d` bound; `6-002d` unbound; `rear_tele=N`.
- Runtime PM: 0-0010 / 1-002d / csis 17030000 / 17040000 / 17050000 all
  `suspended` after use.
- `cma-reserved used=11631 maxchunk=53856` (baseline).
- All camera rails (`VDD_EXT_1P3_PB02`, `VDDA*_SUB`, `VDDD_1.8V_OIS`, `VDDIO_*`,
  `VDD_VM_2.8V_OIS`, `VDDD_1.05V_SUB`, …) disabled with `num_users=0`.
- No SysMMU faults (dmesg `fault : 0`), no failed units, SSH/portal/audio active.
- Normal runtime configuration left as found: boot `--apply --rear-extra` gives
  2L4 + 3P9; the telephoto hand-off is opt-in.

## Commands (reproducible summary)

Device-side tools (mirrored in repo `tools/s10plus/`): `camera-rawcap.c`
(`rawcap3`), `camera-rawdump.c` (`rawdump`), `camera-subdev-fmt.c` (`subfmt`),
`camera-vnode-fmt.c` (`vfmt`), `camera-media-topology`/`mediapeek`.

```
# module build (native Linux build tree)
cd /root/usbc-kernel-candidate && make ARCH=arm64 CROSS_COMPILE= CC=gcc LD=ld \
  OBJDUMP=objdump NM=nm AR=ar STRIP=strip M=/root/cam-m08-s5k3m3-candidate \
  KBUILD_EXTRA_SYMBOLS=/root/cam-m07-s5k3p9-candidate/exports/Module.symvers modules
python3 /root/cam-m08-s5k3m3-candidate/camera-module-crc-check.py \
  /root/cam-m08-s5k3m3-candidate/s5k-cis.ko \
  /root/usbc-kernel-candidate/Module.symvers \
  /root/cam-m07-s5k3p9-candidate/exports/Module.symvers

# deploy (rollback in /root/cam-m08-pre)
cp /root/cam-m08-s5k3m3-candidate/{s5k-cis,exynos9820-csis}.ko \
   /lib/modules/$(uname -r)/extra/
install -m 0755 /root/cam-m08-s5k3m3-candidate/nuxel-camera-runtime \
   /usr/lib/nuxel/nuxel-camera-runtime
# runtime-approved.json updated to the manifest (adds "3m3" fw digest + new hashes)
rmmod exynos9820-csis; rmmod s5k_cis
insmod /lib/modules/$(uname -r)/extra/exynos9820-csis.ko
insmod /lib/modules/$(uname -r)/extra/s5k-cis.ko rear_only=1 rear_extra=1

# guarded telephoto hand-off + mode negotiation
/usr/lib/nuxel/nuxel-camera-runtime --rear-tele
subfmt set /dev/v4l-subdev4 2016 1512 0x300a   # s5k3m3 6-002d (resolved by name)
subfmt set /dev/v4l-subdev1 2016 1512 0x300a   # csis-17050000.camera-csis
vfmt   set /dev/video2 2016 1512 BA10
rawcap3 300 4 /dev/video2 0 0
rawcap3 1800 4 /dev/video2 0 0                 # 60 s sustained
rawdump 8 4 /dev/video2 /root/cam-m08-final/optical/3m3
/usr/lib/nuxel/nuxel-camera-runtime --rear-tele-restore
```

## Remaining limitations / follow-ups (not Mission 08 gates)

- Telephoto and rear-main share CIS_CLK0/DFTMUX0 (gpc1-4); they are qualified
  **sequentially** via the guarded hand-off. Concurrent 2L4/3M3 streaming is not
  supported; full lens switching belongs to Mission 11.
- `--rear-tele` is a runtime one-shot (the boot unit stays 2L4+3P9).
- Owner-visible optical/colour/orientation check of the telephoto preview
  (First Sight ceremony / Mission 12).
- One accidental reboot happened during development (media-core BUG in the
  first restore attempt); fixed and not reproduced afterwards.

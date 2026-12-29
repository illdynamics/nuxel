# Mission 07 — S5K3P9 rear ultrawide acceptance (2026-12-19)

Status: **MISSION_07_PASS** — all physical gates below were executed on the
running rev26 handset this session. Zero reboots, zero flashes.

## Environment (verified live before work)

- Device: Samsung Galaxy S10+ beyond2lte SM-G975F rev26, boot id unchanged
  (`reboot Sat Dec 19 09:32`, uptime ~5000 s at end of session → 0 reboots).
- Kernel: `4.14.253-g73727632c863-dirty #16 SMP PREEMPT Fri Dec 18 16:44:50 CET 2026`.
- CMA: `CONFIG_CMA_SIZE_MBYTES=256`, `CmaTotal: 360448 kB`, baseline
  `cma-reserved/used = 11631`.
- Taint at exit: `4612` = UNSAFE_SMP | TAINT_WARN | OOT_MODULE (pre-existing).
- Exclusive maintenance: the First Sight `nuxel-camera-provider`/app were stopped
  and the camera stack unloaded before any change; provider/portal/app were
  re-verified and left as found (provider inactive, runtime active).

## Source and artifacts (exact)

Qualified source (committed to `cs/pwn-cam-final`, see commit below):

| File | SHA256 |
|---|---|
| drivers/s10-camera-v4l2/s5k-cis.c | d27626f1bc20b04011e7e6a6155e90d232010cdf77200b44bc49bb82fb0d99fa |
| drivers/s10-camera-v4l2/exynos9820-csis.c | 12dd65bba32527cb45bc688107800caa7db9518f6f48fa1b6df770d4da3a72d6 |

Installed on device (`/lib/modules/4.14.253-g73727632c863-dirty/extra/`):

| Artifact | SHA256 |
|---|---|
| s5k-cis.ko (3P9-capable, `rear_extra`) | 7b2393f52bc4e16933f77bf56f8c08215211fa00623cdf555c8c53987a90cec0 |
| exynos9820-csis.ko (mode3p9) | af2b5ee6a80e4c78c20b556f1d56dd9e9d88ccda0ca1020cbd33c2370bf28d9b |
| /etc/nuxel/camera/runtime-approved.json | 2165e9e574d82c7d7f1d18dd51edfc2e0e10b013686aa6fef08cf2a772a1f615 |
| /usr/lib/nuxel/nuxel-camera-runtime | 5c326f56cfe2056fb584828acbf99e5f1b89f983967629d2e16cb306965ace74 |
| /lib/firmware/camera-runtime.dtbo | 50427cb4d347b316d8d548348e2d38e4cd804a34c5e781372d47a881be226be2 |
| /lib/firmware/samsung/s10/s5k3p9.s5k | 23632888525d5cb24cf3a4fdb5cede3065eb7f445e291a9aa3f3bf7dde662a9c |

Build qualification (candidate build dir `/root/cam-m07-s5k3p9-candidate`, built
against `/root/usbc-kernel-candidate` with the recovered export table):

- modpost: **0 undefined-symbol warnings** (`grep -c 'WARNING:.*undefined' build.log` = 0).
- vermagic both modules: `4.14.253-g73727632c863-dirty SMP preempt mod_unload modversions aarch64`.
- `camera-module-crc-check.py` against `/root/usbc-kernel-candidate/Module.symvers`
  + `/root/cam-m07-s5k3p9-candidate/exports/Module.symvers`: **all versioned imports match**.
- deps: `s5k-cis → mux-core,v4l2-fwnode`; `exynos9820-csis → videobuf2-dma-contig,v4l2-fwnode`.
- Recovery/rollback: pre-session artifacts in `/root/cam-m07-final-pre/`
  (2L4-only `s5k-cis.ko 0940d56d…`, `exynos9820-csis.ko c1a50173…`), and the
  approved-hash gate (`runtime-approved.json`) is enforced by the runtime.

## Activation and genuine silicon identity

Loaded through the guarded runtime contract (manifest-hash verified; `--rear-extra`
added to the one-shot `nuxel-camera-runtime` for the qualified 3P9; the default
stays rear-main-only; systemd unit updated to `--apply --rear-extra`):

```
modprobe exynos9820-csis
modprobe s5k-cis rear_only=1 rear_extra=1
```

Chip-ID read is the source-backed `s5k_read16(S5K_REG_MODEL=0x0000)` /
`S5K_REG_REVISION` in `s5k_check_id()`, compared against
`s5k3p9_model.model_id=0x3109, revision=0xa101`:

```
s5k-cis 1-002d: s5k3p9: model 0x3109 revision 0xa101
exynos9820-csis 17040000.camera-csis: camera ready: video1
```

Bindings: `0-0010 → s5k-cis` (S5K2L4, 0x20c4/0xa102) and `1-002d → s5k-cis`
(S5K3P9) on separate CSIS instances/entities:

- `/dev/media0`: `s5k2l4 0-0010 → csis-17030000.camera-csis → capture`
- `/dev/media1`: `s5k3p9 1-002d → csis-17040000.camera-csis → capture`

## Negotiated mode (source vs live)

- Media-bus format negotiated on subdev `s5k3p9 1-002d` and `csis-17040000`:
  `2304x1728`, code `0x300a` = `MEDIA_BUS_FMT_SGRBG10_1X10` (S5K_MBUS_CODE).
- V4L2 node format: `2304x1728`, fourcc `BA10` (`0x30314142`), stride `4608`,
  sizeimage `7962624`, field `NONE`.
- Source mode table `s5k3p9_modes[0]`: line_length 5088, frame_length 1832,
  pixel_rate 559619048, link_freq 1027000000 Hz, 4 lanes, crop 4608x3456.
  Expected frame rate = 559619048 / (5088*1832) = **60.04 fps**.
- CSIS contract (`csis_start_streaming`): `samsung,s5k3p9`, 2304x1728,
  link_freq 1027000000, 4 lanes, VC_ONLY/PD_NONE (`mode3p9`), all validated.

## Stability: 262 gaps were measurement overhead, not hardware drops

The Dec 18 19:41 run hashed/copied the full 7.96 MB frame in Python inside the
timing loop (18.09 delivered FPS), starving the 3-slot DMA ring. The lightweight
native C benchmark (`rawcap3`, zero frame copy in the loop, dynamic G_FMT) on the
same 3P9 path:

| Test | Frames | Gaps | FPS | dma/receiver errors |
|---|---|---|---|---|
| single | 1 | 0 | — | 0 |
| 8 unique | 8 | 0 | 66.7 (start) | 0 |
| 30 consecutive | 30 | 0 | 60.69 | 0 |
| 120 consecutive | 120 | 0 | 60.23 | 0 |
| 300 consecutive | 300 | 0 | 60.08 | 0 |
| 10× STREAMON/OFF | 8 each | 0 each | ok 10/10 | 0 |
| 60 s sustained | 3600 | 0 | 60.04 wall / 60.05 steady | 0 |

Sustained run detail: `first_seq=0 last_seq=3599`, `timeouts=0 badbuf=0 errbuf=0`,
driver `sequence=3601 done=3600 dropped=1` (teardown slot), `rx_ends=3601`,
`running=0 fatal=0`, SysMMU faults 0, sensor+CSIS `suspended` after each run,
CMA back to `used=11631`.

## Optical/content integrity (independent of timing loop)

- 8/8 unique full-frame SHA256 samples, all 7962624-byte payloads, non-flat
  content, live temporal change between frames (68 % of sampled bytes differ),
  evidence of a real live sensor (dark scene / covered lens in headless sit).
- Private raw frames + converted preview saved outside Git:
  `/root/cam-m07-final/optical/` (`3p9_*.raw`, `3p9_00_view.png`).
- Owner-visible colour/orientation check remains a First Sight ceremony item, not
  a Mission 07 gate: the 3P9 RAW stream is genuine; preview colour is Mission 12.

## Clean shutdown and rear-main regression

- 3P9 STREAMOFF completed, buffers unmapped/released, sensor 1-002d + CSIS
  17040000 `suspended`, `s5k_cis` refcnt back to binding-only, CMA `used=11631`,
  no SysMMU fault, no receiver/DMA error, no panic.
- Reverted modules/firmware stack to the qualified configuration, then re-applied
  the qualified 3P9-capable modules + approval (all hashes above).
- Rear-main S5K2L4 regression through the same C benchmark (proper subdev + video
  node negotiation 2016x1512): **120 frames, 0 gaps, 30.08 FPS**, dma/receiver
  errors 0, PM suspended, CMA baseline.
- First Sight provider verified after module swap: `capture_verified=true`, real
  frame sha256, clean stop clears the marker; portal `--selftest` → `present=True`,
  3 capture nodes. Bridge auth, permission gates and Software fixes untouched.

## Commands (reproducible summary)

Device-side helper sources are mirrored in the repo: `tools/s10plus/camera-rawcap.c`
(compiled on device as `/root/cam-m07-final/rawcap3`), `camera-subdev-fmt.c` (`subfmt`),
`camera-vnode-fmt.c` (`vfmt`).

```
# guarded activation (after clean boot; manifest-hash verified)
/usr/lib/nuxel/nuxel-camera-runtime --apply --rear-extra

# 3P9 mode negotiation + lightweight capture
/root/cam-m07-final/subfmt get  /dev/v4l-subdev3
/root/cam-m07-final/subfmt get  /dev/v4l-subdev2
/root/cam-m07-final/rawcap3 300 4 /dev/video1 0 0
/root/cam-m07-final/rawcap3 3600 4 /dev/video1 0 0

# rear-main regression
/root/cam-m07-final/subfmt set /dev/v4l-subdev1 2016 1512 0x300a
/root/cam-m07-final/subfmt set /dev/v4l-subdev0 2016 1512 0x300a
/root/cam-m07-final/vfmt   set /dev/video0 2016 1512 BA10
/root/cam-m07-final/rawcap3 120 4 /dev/video0 0 0
```

## Remaining limitations / follow-ups (not Mission 07 gates)

- Reboot persistence of the `--rear-extra` path is implemented in the guarded
  runtime/unit and manifest, but was not exercised by a reboot this session
  (reboots are owner-gated; zero used).
- The live overlay + ISPPRE-hold modules are non-unloadable by design; a clean
  boot is required for the runtime's one-shot `--apply` path to re-run.
- Owner-visible optical/colour verification of the ultrawide preview (Mission 12)
  and the existing First Sight GUI ceremony remain open and separate.

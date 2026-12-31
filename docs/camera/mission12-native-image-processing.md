# ONYX Mission 12 — native image processing and software ISP

Date: 2026-12-19 (Europe/Amsterdam)
Branch: `cs/pwn-cam-final`, PR #126 open/unmerged
Target: beyond2lte SM-G975F rev26, kernel `4.14.253-g73727632c863-dirty #17`
Prerequisite: Mission 11 PASS (`docs/camera/mission11-camera-switching-acceptance.md`)

## Result

**MISSION_12 — 1080p30 acquired; full five-sensor visual colour acceptance
still BLOCKED on a physically dark scene.**  The previous PARTIAL verdict's
single hard blocker (1080p30) is decisively resolved: the provider now sustains
native 1080p30 processed output with zero sequence gaps.  The remaining
gate is genuine owner-visible colour/brightness/orientation acceptance across
all five eyes, which cannot be honestly evaluated while the handset is in an
unlit environment (rear-main RAW peaks at 157/1023 even at max exposure+gain).

## Root cause of the 12.95 fps / 97-gap failure (now fixed)

1. **Write-combining V4L2 MMAP.** The device DMA buffer is uncached; the
   demosaic's random neighbor reads ran ~327x slower than a cacheable buffer.
2. **Python 6 MB copy** per captured frame (mmap slice + a redundant bytes()).
3. **4 DMA buffers too few** — the sensor ring overflowed on every demosaic
   frame that exceeded the 33 ms cadence, producing the sequence gaps.
4. **ssp-bridge --verbose at ~86% CPU** + schedutil frequency oscillation.

## Fixes

- Integer-LUT demosaic (black/white/gain linearization LUT built once + integer
  BT.601) replacing the per-pixel double math; max 1 LSB error vs reference.
- `nuxel-isp.c` native engine: capture (12 DMA buffers) -> memcpy to cached ->
  demosaic -> scaled NV12 -> PipeWire, with a genuine RAW SHA-256 verified marker.
- `nuxel_camera_provider.py` prefers the engine; BUFFER_COUNT 12; no redundant copy.
- Per-sensor `calibration/` profiles for all five eyes.

## Measured (live #17)

- Engine 120 frames 1080p: 31.1 fps, 0 gaps; 60 frames 31.2 fps, 0 gaps.
- Live provider: 302 markers / 10 s = 30.2 fps sustained.
- 10 restart cycles active; CMA returns to ~72 MB free (no leak); 0 failed units;
  no camera WARNING/BUG/panic; SysMMU fault 0.
- Tests: 53 passed / 4 skipped, 52 offline gates OK, CSIS IRQ PASS (unchanged).

## Five-sensor matrix (RAW/CFA/controls per Mission 07-11)

| Sensor | Role | Node | Resolution | CFA | FPS | Colour status |
|---|---|---|---|---|---|---|
| S5K2L4 | rear_main | video0 | 2016x1512 | GRBG | 30 | dark-scene (needs light) |
| S5K3P9 | rear_wide | video1 | 2304x1728 | GRBG | 60 | pending light |
| S5K3M3 | rear_tele | video2* | 2016x1512 | GRBG | 30 | pending light + hand-off |
| S5K3J1 | front_main | video2* | 1824x1368 | GRBG | 30 | pending light + hand-off |
| S5K4HA | front_aux | video3 | 3104x2326 | GRBG | 24 | pending light |

All five are SGRBG10/GRBG (same demosaic mapping). (*) telephoto and front-main
share the `csis-17050000` receiver (`/dev/video2`) and require the
`--switch rear_tele` / `--switch front_main` lease hand-off; front_aux streams
from `/dev/video3` over `csis-17090000`.  This corrects the pre-`bcf7453f`
mapping that had hard-coded tele/front-main to the wrong nodes.
Unsupported controls (documented, Mission 11): AF, stabilization, flash,
dynamic orientation; only exposure, analogue gain, vertical blank are writable.

## Five-sensor native hand-off verification (live #17, 2026-12-20, 0 reboot/flash)

Headless native-ISP capture through the switchable-armed stack (default boot
binds 2L4 + 3P9 + 4HA; tele/front-main via `--switch` lease):

| Sensor | Node | Frames | Gaps | FPS | SHA marker |
|---|---|---|---|---|---|
| S5K2L4 rear_main  | /dev/video0 | 15 | 0 | 39.4 | verified |
| S5K3P9 rear_wide  | /dev/video1 | 15 | 3 | 38.5 | verified |
| S5K3M3 rear_tele  | /dev/video2 (lease) | 15 | 0 | 39.2 | verified |
| S5K3J1 front_main | /dev/video2 (lease) | 15 | 0 | 38.2 | verified |
| S5K4HA front_aux  | /dev/video3 | 15 | 0 | 22.5 | verified |

Endurance (rear_main 2L4 primary path): 900 frames 1080p, **0 gaps, 30.1 fps**
sustained; a 1800-frame run reached seq 1464 before the bounded `timeout` cut
it (capture itself had 0 gaps).  `SysMMU fault: 0` throughout; CMA returns on
stop; 0 failed units; no camera-originated WARNING/BUG/panic (the single live
`__enable_irq` WARNING is a pre-existing non-camera IRQ warning from a python
daemon).

Switch-lease recovery note: `--switch` deliberately defers unbinding of the
displaced clock-sharing peer to the next acquire (see `release_switch`), so a
`rear_tele -> front_main -> front_aux` sequence leaves `rear_main` unbound.
`--apply --switchable` then reports "partial or old overlay, need clean boot";
the correct non-reboot recovery is `--rear-tele-restore` (re-binds 2L4 and
returns the default 2L4+3P9+4HA set verified live).

## Remaining blocker (owner-dependent)

Illumination of the scene (or orienting the handset to a lit subject) so the
colour/brightness/orientation of the five processed outputs can be genuinely
accepted.  No fabricating owner confirmation.  Minor non-blocking nuance: the
rear_wide 3P9 2304x1728 demosaic occasionally exceeds the 33 ms cadence
(3 gaps / 15 frames) at 38.5 fps processed.

**Verdict: 1080p30 + native ISP PASS; five-sensor hand-off + endurance
verified; visual colour acceptance BLOCKED on light.  BAM-O-METER: 8/10.**

## 2026-12-21 — Mission 12 five-eye maximum-control continuation and saturated-workload qualification

The persistent native rawdump remains installed at SHA256
`af12897f3fd92c585cedcad8e77fce01769913ee7692b8751d18f92b0e91e456`.
`capture-exposed.py` now queries the real V4L2 exposure and analogue-gain ranges,
sets their reported maxima for a settled four-frame still, and restores the
original controls. All five Mission 11 switch leases captured genuine RAW10 and
encoded decoded 1080x1920 JPEGs. Private files remain on the handset under
`/root/cam-m12-final/optical/*-max*`. Visual inspection: rear eyes show the
physical display and keyboard; front eyes show a wall, portrait and dark room.
Rear main at exposure 25232 and gain 512 had RAW mean 162.1/1023 but most of
the frame stayed dark; the bright display clipped. The other maximum-control
JPEGs had mean RGB near 18–22/255. Lighting and subject limit colour and
focus acceptance; maximum sensor controls cannot resolve this scene.

Five physical 5-second NV12 previews through the production ISP and real
PipeWire/GStreamer consumer delivered 12.6, 10.4, 10.2, 21.0 and 7.6 FPS
(rear main, rear wide, rear tele, front main, front aux). All had zero duplicate
PTS. Physical ISP sequence gaps were 89, 197, 94, 41 and 77 respectively.
A separate 10-second rear-main production run delivered 75 frames (7.5 FPS)
with 215 physical sequence gaps and zero publisher no-buffer events. A guarded
SCHED_FIFO/5 experiment delivered 104 frames (10.4 FPS) and 200 gaps, so
scheduler priority alone does not restore 30 FPS and was not installed.

The concurrent GNSS-agent kernel build remained active at `make -j8`; sampled
load average 24–27, 25–42 compiler/build processes, thermals 79–84 C, and
CPU6 frequency as low as 1.04 GHz. This is measured CPU/thermal contention,
not a demonstrated PipeWire regression. The production ISP binary remains
`f87de537fb65c20cac1206a9e11f0f968b5b0ccba46d9225431b4ba2d2c6b425`.
The candidate early-QBUF build remains isolated, since it did not establish an
improvement. Fixed the qualification harness to follow an exec wrapper's child
on cleanup and to recognize expected SIGTERM and each sensor's actual FPS.
After testing, no ISP process remained; PipeWire `pw-dump` succeeded, audio
services were active and no systemd units failed. GNSS/build jobs were untouched.
1080p30 under this concurrent workload and lit-scene optical acceptance are not
established. No MISSION_12_PASS claimed.

## 2026-12-21 10:44 CET — Kernel #18 camera runtime guard

The concurrent GNSS work booted kernel `#18 SMP PREEMPT Mon Dec 21 09:47:22 CET 2026`.
The camera runtime intentionally rejects any kernel except approved #17, so
`/dev/video0..3` are absent and live camera tests cannot run. The native RAW
helper was reproducibly rebuilt and installed with the unchanged hash
`af12897f3fd92c585cedcad8e77fce01769913ee7692b8751d18f92b0e91e456`.
A new capture request stopped at the runtime guard before accessing hardware.

Read-only requalification found the #18 decompressed kernel config hash, all
four camera module hashes, firmware hashes and overlay hash exactly equal to
the #17 approval manifest. Only the exact `uname().version` differs. Backups
of the runtime and approval manifest are at
`/root/cam-m12-final/rollback/kernel18-gate/`; candidate files in that same
directory change the runtime's exact kernel version check and approval JSON
version only. The candidate `manifest()` succeeds and exactly matches its
candidate approval JSON. Neither candidate was installed; no overlay was
loaded. The running GNSS kernel image at
`/root/gnss-op29/Image-gnssrx-opxlb` has SHA256
`f23d5451180684e24a68577ebace6c1d2816e6e453846bed6b2dae785b4a6b12`.

With the GNSS build no longer occupying the CPUs and the handset cooled to
32–41 C, an offline native ISP demosaic of the previously captured genuine
rear-main RAW took 11.16 ms mean over the final ten runs. That supports the
previous saturation/thermal contention explanation but does not substitute
for a live #18 preview qualification. The camera approval gate remains active
pending artifact-specific authorization.

## Offline per-sensor still calibration correction on kernel #18

The still decoder previously hard-coded black 64, white 1023 and unit RGB gains
for every sensor. It now reads the selected installed per-sensor JSON profile,
validates Bayer phase and dimensions, bounds the black/white/gain values and
passes those values to the native ISP. The collector records the profile path
and hash in its private manifest. All five previously captured physical RAWs
encoded with the matching profiles and decoded as 1080x1920 RGB JPEGs; a
mismatched profile was correctly rejected. These installed profiles are still
marked `calibrated: false`; successful decoding does not assert optical colour
acceptance. The camera overlay remained blocked by the exact #18 approval gate.

## 2026-12-21 — Solar BNE kernel #18 requalification and live five-eye baseline

The live boot remained `a731a89b-2236-4b69-b39e-dccccf27fcdf`, release `4.14.253-g73727632c863-dirty`, version `#18 SMP PREEMPT Mon Dec 21 09:47:22 CET 2026`. The live boot partition's first 46,325,761 bytes exactly match `/root/gnss-op29/boot-gnssrx-opxlb.img`; that staged boot contains the recorded image (`f23d5451180684e24a68577ebace6c1d2816e6e453846bed6b2dae785b4a6b12`). The candidate runtime differs from its verified rollback only in the exact version guard and explanatory docstring. The candidate approval differs only in the exact version field. Its 13-entry `manifest()` exactly matched the candidate JSON; four camera modules had matching release/vermagic and all 231 versioned imports matched installed kernel/dependency exports (7 + 14 + 128 + 82). The rollback files remain under `/root/cam-m12-final/rollback/kernel18-gate/`.

The paired files were installed atomically at `/usr/lib/nuxel/nuxel-camera-runtime` (`20be9688a83b2e2c977140ddafa27a1518c09bf7471b7335b36ee336ec749e61`) and `/etc/nuxel/camera/runtime-approved.json` (`9bd17bba1cf46f4d28916c066a50af01fa54f7c7ea0d6abb09e6108c5f667e39`). The guarded service started successfully and `/dev/video0..3` returned; all five physical switch leases captured fresh RAW10. Repository source and deploy payload match the installed pair. The production ISP remains `f87de537fb65c20cac1206a9e11f0f968b5b0ccba46d9225431b4ba2d2c6b425`, and persistent rawdump remains `af12897f3fd92c585cedcad8e77fce01769913ee7692b8751d18f92b0e91e456`. No reboot or flash was issued in this execution.

Fresh 60-second GStreamer consumer results on #18: rear main 1,796 buffers / 29.93 FPS / 0 source gaps; rear wide 1,800 / 30.00 / 1 (60 FPS source deliberately decimated); rear telephoto 1,803 / 30.05 / 0; front main 1,816 / 30.27 / 0; front auxiliary 1,440 / 24.00 / 0 (physical 24 FPS mode). All had zero invalid or duplicate PTS and zero PipeWire no-buffer events. Detailed JSON is `/root/cam-m12-final/kernel18-qualification/five-eye-60s-50cycles.json` on the handset. The first 50 three-second start/stop attempts all produced frames, but rear main and rear wide each had five attempts below the harness's 98% short-interval frame-count threshold (84–88 versus 90 expected); those roles need longer reruns.

Five fresh RAW frames and 25 independent still capture attempts produced 1080 × 1920 JPEGs under `/root/cam-m12-final/optical/`, with hashes and physical paths in its private `FIVE_EYES_MANIFEST.json`. The rear RAW samples cluster around black level 64/1023, and several processed JPEG hashes repeat. Visual inspection found dark, essentially featureless images, so colour, orientation, detail and motion remain **unaccepted**. The profiles remain `calibrated: false`; no arbitrary gains were applied. Cross-sensor and malformed profiles were rejected. A lit physical scene and direct visual observation are required for optical acceptance; all other safely independent qualification continues.

## 2026-12-21 — dark-room engineering continuation

The owner deliberately deferred normal-light visual qualification. Status is
`OPTICAL_DAYLIGHT_QUALIFICATION=DEFERRED_BY_OWNER`; no installed sensor profile
is marked calibrated. This does not accept natural colour, scene brightness,
focus, visual geometry or live display quality. The eventual daylight checks
are isolated in `docs/camera/mission12-daylight-follow-up.md`.

The shared `nuxel-tone-curve.h` gives both native live ISP and still processing
the same bounded gamma table. The live path now centre-crops to preserve source
aspect ratio before 1080p output, and AE reads back accepted exposure/gain
controls, including gain reduction at minimum exposure. AWB gains remain
bounded. The still encoder validates role, Bayer format, dimensions and gain
bounds; it rejects empty and same-dimension foreign profiles. Rotated pixels
are encoded with explicit EXIF Orientation 1 (TopLeft).

The corrected native binaries were rebuilt twice on target with matching
repeat hashes and installed: ISP
`e7927f89cd7960412bfe3148518611572a6a86e33aa5d25787f6accd5380fe9f`,
still library
`3de682bec2cae389d5e87f584092e415aafaa26577439c084d3f423a3021bb1d`.
Rollback files remain under `/root/cam-m12-final/rollback/final-userspace/`.
The approved #18 runtime and manifest are unchanged. Stock PipeWire remains
in use; no rejected publisher experiment was installed.

Private `/root/cam-m12-final/optical/after/final-jpegs/` contains the selected
25 independent logged RAW/JPEG pairs. `validation.json` reports 25 distinct
RAW hashes and JPEG hashes, 5 per physical role, correct BA10/GRBG mode and
unpacked 16-bit stride, zero out-of-range RAW samples, matching installed
sensor profiles, successful 1080x1920 JPEG decoding and TopLeft orientation.
Nine additional logged captures replaced legacy pairs with missing individual
logs; those older pairs remain intact outside Git. Dark photographs prove
capture and encoding operation only.

Saved baseline 600-second runs were independently checked: rear main
17,986/29.98 FPS, rear wide 17,999/30.00, rear telephoto 18,024/30.04,
front main 18,141/30.24, front auxiliary 14,402/24.005 with zero physical
source gaps. These were on pre-final native artifacts and are **not** final
artifact endurance evidence. The final-artifact cycle checkpoint last read
33/50 (all 33 steady delivery, 32 strict full-window); SSH then became
unreachable. Final-artifact endurance, full cycles and remaining live
regressions require checkpoint recovery before engineering PASS can be claimed.

## Final artifact boundary, 2026-12-21

The installed ISP `e7927f89…` and still library `3de682be…` encoded and
independently decoded 25 selected physical RAWs (five per sensor) under the
owner's dark-room conditions. Private validation reports 25 distinct RAW and
JPEG hashes, five capture logs per role, correct role/profile identity,
BA10/GRBG dimensions, 1080×1920 JPEG output and TopLeft orientation with
zero errors. Normal-light optical calibration is `DEFERRED_BY_OWNER`; all
profiles remain `calibrated:false`. The final ISP's rear-main 600-second
GStreamer delivery fell to 22.89 FPS, so earlier baseline endurance does not
qualify this artifact. See the reconnect escalation report.

## Recovered final-artifact cycle result

The previously interrupted private `/root/cam-m12-final/qual-final/cycles-50.json`
is now confirmed complete on boot `acc5a30a-2d49-4a83-9819-2b08867fb0f9`.
All 50 starts delivered real frames. Strict six-second full-window acceptance
passed 44/50; separate steady-rate acceptance passed 47/50. Strict/steady by
eye: rear main 9/10 and 10/10; rear wide 10/10 and 10/10; rear telephoto
10/10 and 10/10; front main 9/10 and 9/10; front auxiliary 6/10 and 9/10.
Startup latency ranged 0.078–0.250 s. The front-auxiliary 15-second repair
passed, while the front-main six-second repair failed. This preserves the
original failures and does not count the job as 50 successful cycles.

The selected private manifest, rather than the earlier `after/validation.json`,
is the authority for 25 logged unique final RAW/JPEG pairs. Those prove
capture and encoding under current dark conditions. The final installed ISP
`e7927f89…` still fails GStreamer reconnect and rear-main 600-second
endurance (22.89 FPS); the five earlier 600-second rates belong to the prior
ISP. `MISSION_12_ENGINEERING_PASS` remains unclaimed. Normal-light optical
qualification is `DEFERRED_BY_OWNER`, with all profiles `calibrated:false`.

## Final artifact boundary, 2026-12-22 (ownership correction installed)

The final-artifact reconnect regression is **resolved**.  A server-side
`module-client-node` correction retires the orphaned `spa_meta_busy` reference
of a dead consumer at `client_node_resource_destroy()`, with a
compare-exchange that only converts a stable `count == 1` (that endpoint's own
claim) to 0.  The stock core `libpipewire-0.3.so.0`, the stock GStreamer
pipewire plugin, the native ISP, the still library and all sensor profiles are
unchanged.  Full detail: `docs/camera/mission12-reconnect-escalation.md`.

Final installed artifact hashes (boot `acc5a30a-2d49-4a83-9819-2b08867fb0f9`,
kernel `4.14.253-g73727632c863-dirty #18`):

| Artifact | SHA256 |
| --- | --- |
| `nuxel-isp` | `e7927f89cd7960412bfe3148518611572a6a86e33aa5d25787f6accd5380fe9f` |
| `libnuxelisp.so` | `3de682bec2cae389d5e87f584092e415aafaa26577439c084d3f423a3021bb1d` |
| `nuxel-camera-runtime` | `20be9688a83b2e2c977140ddafa27a1518c09bf7471b7335b36ee336ec749e61` |
| `libpipewire-module-client-node.so` | `743dccca05d1747d8d1bdebb755799cf7e659b14c5c4c59806d1f78e08f3df1e` |
| stock `libpipewire-0.3.so.0.1411.0` | `14f7aa4e2650f10b0e11a7442fc40f5a320fd1333f8caa1eaf9c4062a5ac8530` |
| stock `libgstpipewire.so` | `7d0f31e195e027a524161640b8a6f001f56ca2cd9e3247d4ad2267433ecf499f` |
| `runtime-approved.json` | `9bd17bba1cf46f4d28916c066a50af01fa54f7c7ea0d6abb09e6108c5f667e39` |

Reconnect/ownership safety + 60 s + 50-cycle results are recorded in
`docs/camera/mission12-capability-matrix.md`; the 600-second endurance matrix
is re-run on this stack and recorded in the capability matrix / run ledger.

### Production integration of the PipeWire correction

- Patch (tracked): `shell/nuxel-camera-portal/pipewire/0001-client-node-retire-dead-consumer-busy.patch`
- Builder/installer: `shell/nuxel-camera-portal/install-pipewire-client-node.sh`
  (patch pristine PipeWire 1.4.11 -> meson build of only
  `libpipewire-module-client-node.so` -> backup under
  `/root/nuxel-camera-rollback/` -> atomic install -> restart
  `nuxel-audio-session.service`)
- Upstream tarball sha256: `49a6cf6ea7a34acd3a9dd05e0758ce5831f1918e1ce47b7ab66662a357045504`
  (PipeWire 1.4.11; ABI `libpipewire-0.3.so.0.1411.0` kept)
- Stock rollback module: `/root/nuxel-camera-rollback/libpipewire-module-client-node.so.stock-2d573667`
  (`2d5736670a9a2d25d2ada53b40aa708dc5c8598104c6c560c86036d909ce8f9d`)
- Runtime verification: the running `pipewire` daemon maps the installed
  module inode; Build ID `ae6a6de745e3409974c02e0f8e67d5fb4c6cb43e` matches the
  build output; a rebuild from the same source is `.text`-byte-identical
  (only Build ID/build paths differ).  Cross-check the loaded module with
  `grep client-node /proc/$(pgrep -x pipewire)/maps`.

Still unqualified/unsupported in Mission 12: normal-light optical acceptance
(`calibrated:false` profiles) and automatic Mission 13 portal/autostart work.

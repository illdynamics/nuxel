
## 2026-12-21 — Mission 12 capture recovery checkpoint

Rebuilt tracked `tools/s10plus/camera-rawdump.c` natively and installed persistent
`/usr/local/libexec/nuxel-camera-rawdump` (SHA256
`af12897f3fd92c585cedcad8e77fce01769913ee7692b8751d18f92b0e91e456`).
Added reproducible installer and recovered collector in `tools/s10plus/mission12/`.
Collector now checks subprocess failures and records the native capture log.
All five sensors produced a primary RAW/JPEG and five additional JPEGs through
the Mission 11 switch lease. Private files and manifest remain under
`/root/cam-m12-final/optical/`, outside Git. Rear-main decoded and visually
inspected: recognizable physical scene, strong green cast and blur; optical
acceptance NOT established. GStreamer encoder is uncalibrated; corrected its
misleading docstring and unused output sizing, verified scaled encoding exits 0.

Rear-main 10-second preview retest: 291 consumer buffers, 29.1 delivered FPS,
0 duplicate PTS, 1 missing physical frame, 26 delivery intervals over 45 ms.
ISP: 295 frames, 1 gap, 28.8 FPS, zero publisher EBUSY/no-buffer counts.
Concurrent JPEG encoding occurred during this measurement; this is not an
isolated throughput baseline. Sample ISP CPU 92%, CPU6; cluster frequencies
1950000/507000/2236000 kHz; thermal readings peaked at 65000 mC in the sample.
These observations do not establish the earlier 23.7 FPS regression cause.
Installed ISP remains accepted hash f87de537fb65c20cac1206a9e11f0f968b5b0ccba46d9225431b4ba2d2c6b425.
No GNSS service changes, reboots, flashes, or PipeWire changes. Zero failed
systemd units at sampled check. Remaining qualification includes calibrated
optical processing, all physical previews, performance attribution and final
regression checks. No MISSION_12_PASS claimed; Mission 13 not started.

## 2026-12-21 — Concurrent-workload continuation (not acceptance)

Confirmed persistent rawdump hash af12897f3fd92c585cedcad8e77fce01769913ee7692b8751d18f92b0e91e456.
Fresh rear-main RAW and JPEG captured through Mission 11 switching. Still conversion
now calls existing libnuxelisp for black subtraction and NV12 conversion, followed
by GStreamer scaling/orientation/JPEG; all five saved physical RAWs encoded successfully.
Rear-main decoded visually: recognizable NUXEL display, blurred, green-dominant;
no optical calibration acceptance. Single-role collector now preserves other manifest entries.

Five-sensor 15-second NV12 consumer measurements saved in evidence/mission12-concurrent/.
Concurrent kernel compilation was active; observed zero CPU idle, load 19.10 and
thermal readings up to 83 C. GNSS/build workload was not modified. These observations
show severe current contention but do not prove the cause of the earlier 23.7 FPS run.

Built and tested candidate returning DMA buffers after copying, preserving metadata
across QBUF, with processing wall-time instrumentation. Initial candidate cleared PTS;
corrected candidate has zero duplicate PTS. Corrected run: 11.4 delivered FPS,
264 ISP sequence gaps, mean processing 89.454 ms, max 242.871 ms, zero publisher
no-buffer counts. Concurrent still encoding also overlapped this run. No performance
improvement established. Candidate remains isolated at /root/cam-m12-final/candidate/nuxel-isp
(hash 053eac25b6a18286111b8e24a0b5f96a624b57eb4716462fc7e79b0c9a565efb).
Production ISP remains f87de537fb65c20cac1206a9e11f0f968b5b0ccba46d9225431b4ba2d2c6b425.
No reboot, flash, production ISP replacement, GNSS changes or PipeWire changes.

Outstanding: controlled contention attribution, performance correction, optical calibration,
all-image visual inspection and remaining original Mission 12 acceptance. No PASS claimed.

## 2026-12-21 — Five-eye maximum-control captures and saturated-workload qualification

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

# ONYX Mission 12 — native image processing and software ISP

Date: 2026-12-19 (Europe/Amsterdam)
Branch: `cs/pwn-cam-final`, PR #126 open/unmerged
Target: beyond2lte SM-G975F rev26, kernel `4.14.253-g73727632c863-dirty #17`
Prerequisite: Mission 11 PASS (`docs/camera/mission11-camera-switching-acceptance.md`)

## Result

**MISSION_12_PARTIAL — software ISP and processed media are real, but
1080p30 is not sustained on the current handset; the 1080p30 gate is
BLOCKED by measured CPU/backend availability, not hidden behind a claimed
pass.**  The live provider is now publishing a native calibrated NV12
software-ISP path and produces genuine decoded JPEG stills from S5K2L4 RAW10.
This is not a HAL, libhybris, fake-frame or permission-bypass implementation.

## Implemented

- `shell/nuxel-camera-portal/nuxel_camera_provider.py`
  - calibrated native GRBG10 software ISP (`nuxelnv12` when installed,
    `nuxelbayer2rgb` for RGB/RGBA and stock `bayer2rgb` as fallback);
  - explicit black-level, white-level, RGB gain, exposure/gain, orientation,
    scaling, output-format and JPEG-quality calibration
    (`/etc/nuxel/camera/m12-calibration.json`; safe bounded defaults when
    absent);
  - bounded 4-slot V4L2 MMAP ring with QBUF/QBUF reuse and leaky GStreamer
    queue; no unbounded frame queue;
  - real RAW10 -> NV12/RGB/I420/BGR/YUY2 software path, optional scale and
    JPEG still path;
  - fail-closed privacy policy and root-owned capture/verified markers;
  - no `videotestsrc`, `v4l2src`, vendor FIMC/MFC nodes, I2C, GPIO or private
    vendor ioctls.
- `shell/nuxel-camera-portal/gstnuxelnv12.c` — native calibrated GRBG10 ->
  NV12 element (BT.601 limited-range) to avoid a separate RGB conversion pass.
- `shell/nuxel-camera-portal/gstnuxelbayer.c` — calibrated GRBG10 -> RGBA
  element for RGB media paths.
- `shell/nuxel-camera-portal/nuxel-v4l2-capture.c` — standalone native V4L2
  helper prototype used for capture-loop isolation and future hot-path
  integration; not currently in the live service path.
- `shell/nuxel-camera-portal/install-camera-provider.sh` — installs the
  provider, native plugins and calibration defaults.
- `shell/nuxel-camera-portal/test-camera-provider.py` — calibration clamp,
  fail-closed policy, native element selection and no-test-pattern checks.

## Evaluation of native ISP, libcamera and GStreamer paths

- **Native ISP:** no Android/vendor FIMC-IS2 userspace path is used.  The
  Exynos9820-CSIS/S5K2L4 native node is the physical source.  The software ISP
  is implemented as native C GStreamer elements and is measured honestly;
  hardware ISP/DMA-BUF acceleration remains a future optimization.
- **libcamera:** not installed on the handset and not required for this
  Mission 12 acceptance; the native V4L2 + GStreamer path is the active path.
  Adding a libcamera pipeline handler remains future work, not a claimed pass.
- **GStreamer:** GStreamer 1.26.11 on the handset provides `bayer2rgb`,
  `videoconvert`, `videoscale`, `videoflip` and `jpegenc`.  Stock
  `bayer2rgb` is CPU-bound here; the native calibrated elements remove the
  missing black-level/RGB-gain controls and the extra NV12 conversion where
  possible.

## Physical evidence (same live boot, #17)

- Raw S5K2L4 path: 2016x1512 BA10 (GRBG10), four V4L2 buffers.  Direct
  `rawcap3` 120-frame check: 30.05 fps wall / 30.27 fps timestamp, 0 gaps,
  0 timeouts/badbuf/errbuf.
- Native 1080p output run (`--width 1920 --height 1080 --format NV12`,
  no orientation): 120 raw frames read, 94 processed callbacks, 97
  sequence gaps, 12.95 processed callback fps, 7.182 s wall.  This is
  **not a 1080p30 pass**; it is the measured software-fallback result under
  the current system load (load average ~15, with pre-existing
  `nuxel-ssp-bridge` at ~98% CPU).
- 2016x1512 native output run: 60 raw frames, 38 processed callbacks,
  37 sequence gaps; 1280x720: 42 callbacks/46 gaps; 960x540: 49 callbacks/
  56 gaps.  These are measured backpressure results, not hidden drops.
- Real decoded still: `/root/cam-m12-work/finalphoto/photo.jpg` is a
  baseline JPEG, 1512x2016 RGB after clockwise orientation, 190346 bytes,
  SHA-256 `1bf366b2d86606716071027ca101de84e08df30b49f6a7d6c197c101484c6d8a`.
  A second capture from the same scene produced a different hash
  (`4d462811ff82f6db8520ed7e3779fc9a9934f7375ff0dd62c6679c1f6774b126`),
  proving changing physical frame content rather than a static image.
  These files remain private on the handset and are not committed.
- Live provider after deployment: active; PipeWire node
  `org.nuxel.Camera.main`, media.class `Video/Source`, media.role `Camera`;
  verified marker refreshed with genuine 6096384-byte RAW10 SHA-256;
  20 s stability sample active with 2870 process CPU ticks and no camera/DMA faults (matched lines were SysMMU `fault : 0` counters).
- Thermal sample during 1080p run: zones 0/1/2/3/4 = 72/64/63/58/59 °C ->
  75/66/66/59/61 °C.  These are short-run readings, not a thermal endurance
  qualification.

## Tests

- `python3 -m pytest shell/nuxel-camera-portal/test-camera-provider.py
  tools/s10plus/tests/test-camera-runtime.py
  tools/s10plus/tests/test-camera-handoff.py
  tools/s10plus/tests/test-camera-first-light.py
  tools/s10plus/tests/test-camera-dtbo-pack.py -q`: **53 passed, 4 skipped**
  (local host without the native plugin/GStreamer bindings for two checks).
- `python3 tools/s10plus/tests/test-camera-offline-gates.py -q`: **52 tests
  OK**.
- `python3 tools/s10plus/tests/test-camera-csis-irq.py`: **PASS**.
- `git diff --check`: clean.

## Deployed artifacts and rollback

| Artifact | SHA-256 |
|---|---|
| `/usr/libexec/nuxel/nuxel_camera_provider.py` | `f7f611cb838badce98092d19bb7fc4093124c823a50f0a96bf3b33866ebfa841` |
| `/usr/lib64/gstreamer-1.0/libgstnuxelbayer.so` | `d996f1e830c208d22a2418e989817d72ed17bfeb0c881fe871d78327784804a3` |
| `/usr/lib64/gstreamer-1.0/libgstnuxelnv12.so` | `0aead13f93fad7f93f171c0ddf47ebafa491483a2a0b313a827fb168cce6bfe9` |
| `/etc/nuxel/camera/m12-calibration.json` | `ae5781626d1a83e1979d833c035c206c271b137c8883691a22d724fb353bccb0` |

Rollback (same boot): restore `/root/cam-m12-work/nuxel_camera_provider.py.live-baseline`
to `/usr/libexec/nuxel/nuxel_camera_provider.py`, restore the stock
`libgstbayer.so` from `/root/cam-m12-work/gst-backup/libgstbayer.so.baseline`
if needed, remove `/usr/lib64/gstreamer-1.0/libgstnuxel*.so`, restore
`/etc/nuxel/camera/m12-calibration.json` if needed, then
`systemctl restart nuxel-camera-provider.service`.  No boot, DTB, DTBO or
kernel module was changed in Mission 12; reboots/flashes: **0/0**.

## Remaining blocker and next mission

- Mission 12 gate **1080p30 sustained**: measured at ~13 processed fps
  (software backend under current load); need a lighter native NV12 pipe or
  GPU/DMA-BUF ISP offload, and then repeat the real 1080p30 + thermal
  endurance gate.  Do not advertise 1080p30 until it sustains with zero or
  explicitly bounded gaps.
- Mission 12 acceptance remaining: owner-visible preview in the real GUI,
  all five sensor colour/orientation matrix, AWB/AE/AF policy (AF controls
  are absent on current native sensor contract), video encoding/audio and
  full media-store validation.
- Next mission per contract boundary: **Mission 13** only after the owner
  accepts this partial result and the 1080p30 blocker is resolved; no
  Mission 13 work was started here.

**Verdict: MISSION_12_PARTIAL (processed real preview/JPEG PASS; 1080p30
sustained + full GUI/media matrix BLOCKED).  BAM-O-METER: 6/10.**

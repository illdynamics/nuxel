<!-- AUTHORITATIVE POINTER (2026-12-27, FLASHBANG consolidation): this historical record is

## 2026-12-31 · M18B blocked before power qualification

M23A complete, M23B 6/6 non-power merged in #171. M18A integrated at
33fdfbba. [M18B physical checkpoint](docs/camera/mission18-persistence-acceptance.md) records d8017bb3,
199 focused tests, 10/10 selected files verified and healthy current idle.
Restore verified recovery access, finish launcher, lifecycle and media checks,
then qualify three reboots and one physical cold boot (0/4 so far).
Release held. M24B unstarted, M12 deferred, hardware codecs outside scope.

     superseded for current-status questions by docs/camera/CAMAGEDDON-CURRENT-STATE.md and
     docs/camera/CAMAGEDDON-CONSOLIDATION-LEDGER.md. Content below is preserved unchanged. -->

## 2026-12-27 12:35 CET — MISSION 21 R9 FLASHBANG: MISSION_21_COMPLETE=YES (18/18)

**MISSION_21_COMPLETE=YES · MISSION_21_ACCEPTANCE_GATES=18/18 ·
MISSION_21_SOURCE_RUNTIME_PARITY=PASS · MISSION_22B_READY=YES.**
Branch `cs/pwn-cam-final`, PR #126 open/unmerged. Handset kernel
`4.14.253-g73727632c863-dirty #18`, boot `8959c560-ed78-444c-b049-83018e41d111`
(unchanged; reboots 0, flashes 0). Installed ISP `1068098a…`.

R9 finished the remaining physical gates on the installed accelerated stack:

- **PWA Home lifecycle leak fixed** (gates 06/09/14). Root cause: the Camera
  Web 2 s policy tick in MJPEG mode (`stream` null before/after `stopStream`)
  re-attached the preview after Home retired the helper. Fix: Home sends
  `nuxel:suspend` with a nonce and waits for the app's `nuxel:suspend-ack`
  before the launcher-bound bridge `POST /api/v1/camera/live/retire-home`
  (per-app retire); Camera Web acks suspend and guards its policy tick on
  `suspended || document.hidden || request !== generation`. 10/10 genuine
  graphical Home/reopen cycles on the final api.py `ce9ba5d1…` (release 5–6 s:
  link 0, CSIS 0, helper 0; reopen reacquires).
- **Per-app camera consent enforced on the MJPEG preview + recording routes**
  (gate 14): `/api/v1/camera/live` and `record/start` now call D-Bus
  `CheckPermission(app_id, camera:capture)` fail-closed (403
  CAMERA_PERMISSION_DENIED). Privacy matrix re-qualified (global block/unblock,
  revoke/restore, 2 concurrent clients).
- **DMA-BUF 600 s endurance PASS** (gate 13): 36500/36500 genuine DMA-BUF,
  614.718 s, 59.406 FPS, max gap 60.9 ms, p95 25 ms, CPU 33–35 %, RSS flat,
  fds 59→59, GPU 51.8 % avg, thermal ≤58 °C; reacquire 60/60; CSIS suspended.
- **Five sensors PASS** (1900/3800/1900/1900/1500 DMA-BUF at 29.7/59.5/29.7/
  30.0/23.7 fps), **20 directed lens edges PASS** (120/120 DMA-BUF each),
  **Snapshot 51 PASS** (MemFd-fallback, live preview, 1080x1920 photo decode
  rc=0, clean release), **5 recording cycles PASS** (H.264 1080x1920 + AAC 48k
  stereo, real beep audio, PTS monotonic), all on ISP `1068098a`.
- Regression: 84 passed / 5 skipped (same baseline) + 28 media/handoff/
  first-light/dtbo-pack, bridge camera/media-store/grant-store/security-g0 pass.
- Codecs/FIMG2D remain `DEFERRED_OUTSIDE_CAMAGEDDON`. Full ledger:
  `docs/camera/mission21-r9-acceptance-ledger.md`, evidence
  `evidence/mission21-r9-flashbang/`.

## 2026-12-26 01:35 CET — MISSION 21 GPUBAMAGEDDON finisher: zero-copy RAW dmabuf + 60 fps

**MISSION_21_IMPLEMENTATION_COMPLETE_PENDING_FINAL_QUALIFICATION** (acceleration
path). Branch `cs/pwn-cam-final`, PR #126 open/unmerged. Kernel
`4.14.253-g73727632c863-dirty #18`, boot `d824eff0-…` unchanged; **reboots 0,
flashes 0** this session.

Sensor-side DMA-BUF export is proven: `VIDIOC_EXPBUF` on the CSIS VB2 MMAP
buffers returns valid DMA-BUF fds; EGL imports them as `DRM_FORMAT_GR88`.
`nuxel-isp --dmabuf` reads the sensor RAW directly (no CPU copy, no GL
upload) and renders via the Panfrost shader to linear NV12 udmabufs
published as `SPA_DATA_DmaBuf`.  Installed artifacts:
`/usr/libexec/nuxel/nuxel-isp` SHA-256 `c4e026529963b3568b7c4fdb2fb70cb9076e0fe59eb4d56902483a406db422b1`,
`nuxel_camera_provider.py` `3f1ed6c6a5887d5a4c8d516142142ed91afdd448046e50d71cd7fefa8b6bef0b`.
Rollback: `/root/nuxel-camera-rollback/mission21-finisher-20261226/`
(prior `nuxel-isp` d6fbc7cf…, provider 36636a91…).

Measured: rear_main 30.0 fps / 0 gaps / **10.3 % of one core** (CPU path
101 %); rear_wide 60 fps **59.8–60.8 fps / 0 gaps / 15.9 % CPU**; provider
auto-selects the accelerated path (capability-aware default, fallback
dmabuf→gpu→cpu); five-sensor zero-copy smoke OK; 20/20 start/stop and 10/10
consumer-kill reconnect (no corruption).  Correctness: same-frame CPU-vs-GPU
Y mean abs diff 3.3–4.5.  Fixed: GPU shader geometry/range, EGL sync
cross-thread heap corruption, pw_nobuf_busy starvation (deferred activation +
no enqueue while paused), marker SHA-256 hot-path cost (async worker),
unsigned gap underflow.

Still open (deferred): FIMG2D (unsafe, unchanged), MFC hardware encoder (no
qualified firmware), full five-sensor/application visual acceptance,
app close/reopen and recording lifecycle matrices, 30/60 and lens
transitions, 600 s load.  See
`docs/camera/mission21-accelerated-pipeline-acceptance.md`.

## 2026-12-25 23:04 CET — MISSION 21 GPUBAMAGEDDON: shader-ISP + DMA-BUF path, BLOCKED

**MISSION_21_BLOCKED.** Entry HEAD `6afcf999`; branch `cs/pwn-cam-final`,
PR #126 open/unmerged. Handset kernel `4.14.253-g73727632c863-dirty #18`,
boot `d824eff0-fff9-4a04-bbbc-b7c4b26b097e`; **reboots 2 observed** (G2D
IOMMU panic, later MFC/probe reboot), **flashes 0**.

Implemented and deployed `/usr/libexec/nuxel/nuxel-isp` SHA-256
`d6fbc7cf09e1e0ef54b906f6a5cd1919288e01efbe39f845613c84a814a11390` and
`nuxel_camera_provider.py` `36636a916f0e97b4f34cc227d5ba81c227da4bdf4e385244af901fb5a6e49596`
(rollback: `/root/nuxel-camera-rollback/mission21-20261225/`). The default
production path remains the qualified CPU pipeline. `--gpu` (provider
`NUXEL_CAMERA_GPU=1`) adds a Mali-G76 MC12 Panfrost GLES2 shader ISP with
packed-raw upload, GRBG demosaic, black/white, WB, gamma, crop/orientation,
scale and NV12 conversion into 8 linear udmabuf targets, advertised through
PipeWire as `SPA_DATA_DmaBuf` with `DRM_FORMAT_MOD_LINEAR`; a plain NV12
`SPA_DATA_MemFd` offer is the explicit compatibility fallback for GStreamer
videoconvert/GTK.

Evidence: live EGL probe (`Mali-G76 MC12 (Panfrost)`, GLES 3.2, DMA-BUF
import/export); 50-pass shader probe 4.01 ms/frame; live production
DMA-BUF test (`camera-gpu: negotiated DmaBuf`) delivered Y plane 2088960 B +
UV 1044480 B (pitch 1088, 1080x1920); GStreamer `pipewiresrc ! fakesink`
received frames; `pipewiresrc ! videoconvert` explicitly negotiated
MemFd-fallback. GPU production measured ~17-25 processed FPS under current
load, not an improvement over ~29-30 FPS CPU, so no speedup is claimed.
CPU deployment regression: rear_main 30.2 FPS with 147/147 queued and
GStreamer 60 frames exit 0. 60 FPS source: 20/20 direct start/stop clean,
62.337 s run gave 3562 source RAW frames (57.1 FPS), 1781 processed (28.6
FPS), gaps=177; 10/10 killed-consumer reconnect cycles healthy. Mandatory
60 FPS stop/restart/application/recording matrix and full five-sensor
accelerated physical acceptance are incomplete.

Blocked hardware paths: VB2 `VIDIOC_EXPBUF` unsupported (MMAP-only), FIMG2D
DMA-BUF path kernel-panicked in `ion_iovmm_map` (do not retry; see
`evidence/mission21-gpu-dmabuf/g2d-kernel-crash-notes.md`), MFC firmware
`mfc_fw.bin` unavailable (`open /dev/video7` ENOENT; no approved firmware).
Default provider active on rear_wide, no test consumer/orphan; 0 failed units.
See `docs/camera/mission21-accelerated-pipeline-acceptance.md`,
`mission21-buffer-copy-ledger.md`, `mission21-60fps-lifecycle-investigation.md`.

## 2026-12-23 23:10 CET — MISSION 13 THE LAST PORTAL: MISSION_13_PASS

**MISSION_13_PASS.** HEAD `f55500b1` (+ this docs commit), branch
`cs/pwn-cam-final`, PR #126 open/unmerged. Handset boot
`1bef27f4-7082-432f-bf22-0ccf4bd46220` (unchanged all session), kernel
`4.14.253-g73727632c863-dirty #18`; zero reboots, zero flashes.

Root cause of `org.freedesktop.portal.Camera.IsCameraPresent=false` (fixed):
xdg-desktop-portal 1.20.4 implements the public Camera interface natively
(`src/camera.c`); `IsCameraPresent` comes only from the frontend's own PipeWire
monitor seeing a `Video/Source` + `media.role=Camera` node. (1) the nuxel impl
started the provider only after AccessCamera, so no node existed to discover;
(2) WirePlumber's `support.dbus`/`portal-permissionstore` failed at boot
because the user session bus appeared 16 s after WirePlumber started;
(3) `nuxel.portal`/`nuxel-camera.portal` both claimed
`org.freedesktop.impl.portal.desktop.nuxel` (the FileChooser's name) and
`portals.conf` mapped `impl.portal.Camera=nuxel` (not upstream architecture).

Fixes deployed + verified: discovery-publisher lifecycle (impl starts the
provider; `nuxel-session.sh` starts it at session start; idle-streamoff keeps
the sensor cold); `nuxel-audio-session.sh` waits for the user bus before
PipeWire/WirePlumber and gives both the user bus; camera impl owns
`org.freedesktop.impl.portal.desktop.nuxel.camera`, FileChooser restored to
`org.freedesktop.impl.portal.desktop.nuxel`; `portals.conf` reconciled;
`nuxel_consentd.py` deny verification fixed; `access-portal.lua` host-appid
store honouring + working `destroyClientStreams` + changed-handler iteration.

Measured: restart+consent 10/10; frontend restart 10/10; consumer crash 10/10;
provider crash 5/5; five sensors portal 5/5 x 60 s (26.3/26.2/26.3/26.5/21.1
fps, zero PTS defects); apps 21/21 cycles (cosmic/snapshot/native, moving
preview); mic physical samples (peak 4678/RMS 1409), global mic disable =>
silence; simultaneous camera+mic PASS; denial/recovery, identity isolation,
live revocation (stream destroyed) PASS; FileChooser regression PASS; repo
parity 15/15. Measured delivered ≈26 fps vs negotiated 30/1 (not
misrepresented). Evidence: `evidence/mission13-last-portal/`,
`docs/camera/mission13-camera-portal-acceptance.md`. Mission 12 optical
daylight calibration remains deferred/separate. Mission 14 not started.

## 2026-12-20 20:40 CET — PIPEWIRE EXTERMINATOR: wedge fixed and deployed (HOTFIX)

**PIPEWIRE_WEDGE_PERMANENTLY_FIXED.** The GStreamer `pipewiresink mode=provide`
camera publisher (installed `/usr/libexec/nuxel/nuxel-isp`, sha `7e87c537`) was
replaced with the native `pw_stream` publisher from the repo
(`shell/nuxel-camera-portal/nuxel-isp.c`, installed by the fixed
`install-camera-provider.sh`, installed sha `f87de537fb65c20cac1206a9e11f0f968b5b0ccba46d9225431b4ba2d2c6b425`).

Evidence (stock PipeWire 1.4.11 daemon unmodified, boot `25f346df`, kernel #17):
- Baseline GStreamer publisher, front_main: 409 buffers then permanent stall
  at 13.6 s while ISP processed 1828 frames (0 gaps).
- Native publisher, installed artifact: 3 x front_main 60 s (1816/1816/1810
  buffers, 30.28/30.28/30.18 fps) + 3 x rear_main 60 s (1799/1795/1801,
  30.03/30.00/30.03 fps), all full 60 s, `pw_nobuf_busy=0` (no EBUSY).
- 600 s front_main 1080p NV12: 18157 consumer buffers, 30.26 fps, 0 invalid/dup
  PTS, ISP 18171 frames / 3 source gaps, `pw_nobuf=0 pw_nobuf_busy=0`; ISP
  VmRSS 64 MB, 3 threads, no OOM, temp 48-59 C.
- Consumer disconnect/reconnect (unclean kill x3) and switching
  tele->front->rear_main->front->tele->rear_main all pass at ~30 fps.
- Audio playback+capture OK, 0 failed units, no stale processes, GNSS/SSP
  bridge untouched.

Evidence files: `evidence/mission12-pipewire-exterminator/`. Remaining
Mission 12 items (optical colour/calibration, previews, 25 photos, 50 cycles,
full five-camera 10-min endurance, docs) are NOT part of this hotfix and stay
open. PR #126 open/unmerged.

## 2026-12-20 — Astra async-ring experiment failed; stock restored

Mission 12 incomplete. Exact ISP executable/marker cleanup fixed and deployed;
consumer timeout cleanup added. Smoke: 300 frames/10 s, clean exit.
Stock front-main: 1752 buffers/60 s, 29.2 FPS, 68 source gaps.
Async-ring candidate built and tested: client-only 365 buffers before stall at
12.13 s (1829 captured, zero gaps); matched daemon/client 358 before stall at
11.90 s (1831 captured, zero gaps). Candidate is NOT a permanent correction.
First incorrect ownership transition remains unproven. Recovered 1.6.12 does
contain pw-link, contrary to previous notes.

Evidence: evidence/mission12-astra-ring/. Harness and experimental patch:
tools/camera/mission12/. Stock restored; override absent; WirePlumber and
pipewire-pulse running; zero failed units; no ISP worker; boot unchanged.
No reboot, partition write, optical acceptance or endurance breakthrough.
Audio playback/capture and remaining gates not rerun. No pass claimed.

## 2026-12-20 18:55 CET — PIPEWIRE PUNISHER MK III continuation (BLOCKED, handset healthy)

HEAD `7ea1d1b6` (+ this docs checkpoint); kernel #17; boot
`25f346df-7bc4-4b4a-b511-b4f7c117e7c7`; 0 failed units; system stack restored
to stock PipeWire 1.4.11 (`/usr/lib64/libpipewire-0.3.so.0.1411.0`), audio
session active and `pw-play` OK. The earlier experimental drop-in
`20-pw-fix-test.conf` was moved to `/root/pw-fix/20-pw-fix-test.conf.saved`.

Findings this continuation:
- Isolated 1.6.12 stack built at `/root/pw1612/` (meson, `/root/pw1612/inst`,
  private runtime `/root/pw1612/run2`). With the stock config the daemon runs
  and `pw-dump`/`pw-cli` work; **client-node export does not complete in any
  no-session-manager stack** (the provider node stays suspended; no links;
  `param_changed`/`process` never fire). Same on stock 1.4.11 with a private
  runtime dir — so an isolated full-stack camera reproducer needs the real
  WirePlumber session manager and was not qualified live without touching the
  production stack.
- The 1.4.11 patched daemon (reliable tee + 3 stream backports) still wedges:
  front_main 30 s gave 900 buffers/30.0 fps (clean), then 60 s wedged at
  521 buffers / 17.3 s at 30.06 fps. `port_check_reliable`'s reliable-tee is
  not reached for exported client-node ports: `module-client-node` calls
  `pw_impl_port_set_mix(port, &p->mix_node, ...)` which replaces the port's
  default `impl->mix_node`, so `impl_mix_process`/`impl_mix_port_reuse_buffer`
  (`-ENOTSUP`) run instead.
- Master 1.6.12 `schedule_mix_input()` differs from 1.4.11 by preserving
  `io->buffer_id` across the two-cycle async ring; that is the next daemon
  patch candidate (see run-ledger for the exact next experiment).

MISSION_12 remains **BLOCKED** (no 60 s repeatable front/rear delivery; no
optical/preview/10-min gates attempted). Detail:
`pwn-cam-final-run-ledger.md` 18:55 entry. BAM-O-METER 8/10.

## 2026-12-20 03:20 CET — ONYX MISSION 12 FINISHER (continuation): five-sensor hand-off + endurance verified

HEAD `bcf7453f` (3 commits ahead of origin, all Mission 12 finisher work:
`aa4cd1b3` bounded native AE/AWB, `057790e3` arm-all-five `--apply --switchable`,
`bcf7453f` corrected per-sensor capture-node/CSIS mapping).  Live kernel
`4.14.253-g73727632c863-dirty #17`, new boot `6d9d40be-0971-4102-9f91-b53288bbcf27`
(handset rebooted since the prior 21:15 CET checkpoint).  Reboots/flashes issued
this continuation: **0/0**.

Live verified (all evidence-backed, headless):
- **SSP bridge CPU is resolved.** No `ssp-bridge` userspace hog; kernel `ssp_*`
  threads idle at 0%.  The persistent load ~12-15 is the 8 D-state
  `tz_worker_thread` (TrustZone) kernel threads, not CPU consumption; current
  runnable tasks ~2 of 575.  Not a camera defect.
- **Five-sensor native hand-off matrix PASS** (native ISP, SHA-marked, 15 fr each):
  2L4 video0 39.4fps/0gaps, 3P9 video1 38.5fps/3gaps, 3M3 video2(lease)
  39.2fps/0gaps, 3J1 video2(lease) 38.2fps/0gaps, 4HA video3 22.5fps/0gaps.
- **1080p30 endurance** (rear_main 2L4): 900 frames 0 gaps 30.1 fps; a 1800-frame
  run reached seq 1464 before the bounded `timeout` (capture itself 0 gaps).
  SysMMU fault 0, CMA returns on stop, 0 failed units, no camera WARNING/BUG.
- **Switch-lease recovery:** `--switch` defers unbinding to next acquire, so
  tele->front_main->front_aux leaves rear_main unbound; `--apply --switchable`
  then demands a clean boot, but `--rear-tele-restore` restores the default
  2L4+3P9+4HA set live (verified, no reboot).
- Offline provider tests 10 passed / 4 skipped; `git diff --check` clean.

Remaining (owner-dependent): visual colour/brightness/orientation acceptance on
all five eyes still requires a lit scene (rear-main RAW reads black-level 64 in
the unlit environment).  Rear_wide 3P9 occasionally exceeds the 33 ms cadence
(3 gaps/15 fr) at 38.5 fps processed — non-blocking nuance.
BAM-O-METER: **8/10**.  Projected Mission 12 completion: ~90% (visual acceptance
is the only owner-gated item).

## 2026-12-19 ~19:45 CET — ONYX MISSION 12 FINISHER: 1080p30 acquired, PARTIAL -> near-complete

**The primary Mission 12 blocker is resolved.** Native 1080p30 processed preview
is now sustained with zero sequence gaps on the live rev26 #17 handset.

### Root causes found and fixed (all evidence-backed)

1. **V4L2 MMAP DMA memory is write-combining.** The demosaic's random
   neighbor reads (row0/row1/x0/x1) were ~327x slower against the device mmap
   than a cacheable buffer (single real-frame demosaic 4115 ms mmap vs 12.9 ms
   cached). Fix: memcpy DMA->cached (sequential, 30 fps) then demosaic cached.
2. **Python 6 MB/frame copy.** `read_frame_view` sliced the mmap and the hot
   loop made a second `bytes()` copy, limiting capture to ~17 fps.
3. **BUFFER_COUNT=4 too small.** The sensor ring overflowed whenever a demosaic
   frame exceeded the 33 ms cadence -> sequence gaps. 8 buffers gave 27.5 fps/10
   gaps; **12 buffers gave 29.9 fps/0 gaps**.
4. **ssp-bridge --verbose consumed a full core (~86% CPU)** plus schedutil
   frequency oscillation (big cores toggling 1.05<->1.95 GHz every 0.5 s).
   Controlled stop/restore showed CPU 92% idle; service restored afterwards
   (GNSS/sensor hub preserved, selftest PASS).

### Implemented

- `gstnuxelnv12.c` / `gstnuxelbayer.c`: fixed-point integer LUT linearization +
  integer BT.601 (no per-pixel double). Max 1-LSB error vs the double reference
  across all 3.05 M pixels of a real frame.
- `nuxelisp.c`: shared native GRBG10->NV12 ISP core (LUT built once, C ABI).
- `nuxel-isp.c`: native capture (12 DMA buffers) + memcpy + demosaic + scaled
  NV12 + PipeWire engine; writes a genuine RAW SHA-256 verified marker each
  frame (openssl); `org.nuxel.Camera.main` published directly.
- `nuxel_camera_provider.py`: prefers the native engine when installed;
  BUFFER_COUNT 12; dropped the redundant bytes() copy; uses calibration scale.
- `calibration/` per-sensor profiles for all five physical eyes.

### Measured

- Native engine: 120 frames 1080p, **31.1 fps, 0 gaps**; 60 frames 31.2 fps.
- Live systemd provider: **302 verified markers advanced in 10 s = 30.2 fps**.
- 10 provider restart cycles all active with fresh marker seqs.
- CMA returns to ~72 MB free on stop (no leak); 0 failed units; no camera WARNING/BUG/panic; SysMMU fault 0.
- Tests: 53 passed / 4 skipped; 52 offline gates OK; provider tests 10 passed / 4 skipped.

### Remaining (owner-dependent)

- **Visual colour/brightness/orientation acceptance is BLOCKED by a dark
  scene**: the rear-main sensor is reading max raw 157/1023 even at max
  exposure 25232 + gain 512 (mean 64), i.e. the camera is in an unlit
  environment or the lens is covered. The ISP produces a correct but dark
  image. Owner must illuminate the scene (or orient the handset to a lit
  subject) to accept colour/brightness/orientation.
- Per-sensor black/white/gain calibration on the other four eyes requires a
  lit scene + the Mission 11 `--switch` lease (multi-sensor media-bus
  negotiation is the next headless step; `rear_wide` S5K3P9 is on /dev/video1
  @2304x1728, front_aux S5K4HA on /dev/video2 @3104x2326).

Reboots/flashes this continuation: **0/0**. PR #126 open/unmerged.
Commit `9cadb242` native 1080p30 ISP.
BAM-O-METER: 8/10 (1080p30 real; visual all-sensor colour still gated on light).

## 2026-12-19 18:42 CET — ONYX MISSION 12 native image processing: PARTIAL

**MISSION_12_PARTIAL** (see `docs/camera/mission12-native-image-processing.md`).
Mission 11 PASS prerequisite re-verified.  Live kernel #17, boot
`a32a8f0f-1093-40e6-87a4-05d4d46ddeb0`.  Deployed calibrated software-ISP
provider, `libgstnuxelbayer.so`, `libgstnuxelnv12.so`,
`/etc/nuxel/camera/m12-calibration.json`; provider active, PipeWire
`org.nuxel.Camera.main` published, verified marker refreshed from RAW10.
Real decoded JPEG 1512x2016 (sha256 `1bf366b2…`; second capture differs).
Raw baseline 30.05 fps/0 gaps.  1080p software fallback 12.95 callback fps
with sequence gaps under load ~15, so **1080p30 is not qualified**.  Tests
53 passed/4 skipped; 52 offline gates; IRQ PASS.  Reboots/flashes 0/0.
Remaining: lighter native/GPU NV12 path for sustained 1080p30, owner-visible
preview and all-sensor GUI media matrix.  BAM-O-METER 6/10.  No Mission 13
work started.

## 2026-12-19 — ONYX MISSION 11 camera switching: PASS

**MISSION_11_PASS** — all supported switches, concurrent-client rejection,
crash recovery, control validation and final regression passed on the rev26
live handset (kernel #16, boot `452eb42e-efee-4e3f-ac35-e6388d14a240`). Latest
accepted source state includes shared MCLK/I2C/mux/PHY/regulator/receiver
arbitration, kernel handoff fencing, runtime exclusive `--switchable` /
`--switch --command` leases and safe rollback. See
`docs/camera/mission11-camera-switching-acceptance.md`.

- Prior evidence preserved: live switching matrix **60/60 directed switches,
  63 captures, 0 gaps, CMA 11631**.
- Final pass: concurrent clients rejected while owner completed 300 frames;
  crashed parent kept inherited worker lease authoritative; recovery capture
  passed; all five sensors passed exposure/gain round-trip/restore, range
  clamping and absent unsupported AF/stabilization/flash/orientation controls;
  one full 20-edge regression route passed 21 captures with 0 gaps and CMA
  11631. No camera-originated WARNING/BUG; final status idle.
- Artifacts: `s5k-cis.ko 55c3b031…`, `exynos9820-csis.ko 854db7db…`,
  runtime `dffb65c1…`, manifest `d6a81b88…`; all exact #16 vermagic and CRC
  checks pass. Offline: **43 pytest passed**, **52 offline gate tests OK**.
- Reboots/flashes: **0/0** in this completion pass. PR #126 open/unmerged.
- Next boundary: **Mission 12** (colour/orientation); do not start it here.
- BAM-O-METER: **10/10**.

## 2026-12-19 — Mission 11 continuation: initialization fix, BLOCKED

This entry supersedes the older repeated "latest" labels below. Mission 10
PASS remains the prerequisite evidence; Mission 11 acceptance is not met.
Entry source HEAD `274648dbb5449f9169ecb4607a4a81d08e791a96`, branch
`cs/pwn-cam-final`; PR #126 verified OPEN/unmerged.

Fixed an uninitialized `ret` in `csis_vb2_start_streaming()` at
`drivers/s10-camera-v4l2/exynos9820-csis.c:1485`: the idle-entity path read it
before assignment. It now starts at zero. This is a definite source defect,
not a demonstrated explanation for all historical `STREAMON: Broken pipe`
failures. Source SHA256 after fix:
`3d8ce5b8adc60915d54e4ef44c7ac3a96d8b4b066f73278837e81f641926d88b`.

Validation this continuation: 41 pytest passed, 52 offline gate tests OK,
`git diff --check` clean. Native build attempted in isolated module directory
`/root/cam-m11-ret-init-274648db`, but stopped with exit 143 and an empty log:
other make processes (25708, 53245, 54030, 61152) were concurrently using
`/root/usbc-kernel-candidate`. Only our exact-argv-verified make PID 62378
was terminated. No new module, ABI qualification, deployment or physical
capture result is claimed. Other builds and untracked bam-cam files preserved.

Live SSH verified kernel `4.14.253-g73727632c863-dirty #16`, boot ID
`452eb42e-efee-4e3f-ac35-e6388d14a240` (unchanged); runtime active/exited 0,
media0/1/2 present. NetworkManager-wait-online remains failed. Presence of
nodes and successful runtime activation do not establish camera health.
All ten files in `/root/cam-m11-pre/SHA256SUMS` verified OK; installed recovery
artifacts unchanged (full hashes in Mission 11 escalation report).
No live reload, rebind, capture or privacy/security changes. Reboots/flashes
issued this continuation: **0/0**; no new boot observed.

Next: coordinate exclusive use of the #16 build tree, build/qualify the fix,
and arrange the escalated bounded graph/format diagnosis with the owner
before disruptive live work. Historical -32 is EPIPE, not EBUSY; the kernel
clears entity pipes during failure unwind, so null pipes after failure are
not proof of a lifetime defect. Repeated switches, concurrent hardware clients,
and the control-validation matrix remain unaccepted. Stay on Mission 11;
do not start Mission 12. Subjective BAM-O-METER: **4/10**.

## 2026-12-19 16:40 CET — Mission 11 resumed: recovery checkpoint BLOCKED

Mission 10 PASS prerequisite confirmed. Entry source HEAD
`75c8c2634d2da87487c242c2e57ab8ccdff7f7f6`; branch `cs/pwn-cam-final`;
PR #126 verified OPEN, unmerged. Untracked bam-cam files preserved.
Read-only SSH succeeded using strict host verification: kernel
`4.14.253-g73727632c863-dirty #16`, boot ID
`452eb42e-efee-4e3f-ac35-e6388d14a240`, uptime 7 minutes.
Runtime active since 16:33:35 CET, ExecStart `--apply --rear-extra --front-aux`
exited 0. NetworkManager-wait-online is failed; pstore lists pmsg-ramoops-0
(contents not inspected). Runtime activation is not streaming acceptance.

Checks: `uname -a`, boot ID, uptime, `systemctl --failed`, runtime status and
ExecStart, bounded dmesg tail/filter, and `gh pr view 126`. No capture tests,
builds, deployments or artifact changes this continuation; prior artifact
hashes and test results remain historical, not revalidated. Reboots/flashes
issued: 0/0; a different boot from the previous checkpoint was observed.
Remaining blocker: video0/video2 media-pipeline failure and unresolved handset
health incidents from the preceding attempts. Follow the existing escalation
in `docs/camera/mission11-camera-switching-blocked.md`: owner confirms handset
health/recovery before coordinated clean-boot graph diagnosis; do not repeat
reload/rebind failures. Next mission remains Mission 11, not Mission 12.
Subjective BAM-O-METER: 4/10; physical acceptance remains BLOCKED.

## 2026-12-19 16:35 CET — MISSION 11 recovery attempt: BLOCKED (latest)

**MISSION_11_BLOCKED.** Resumed the interrupted Mission 11 on kernel #16 from
HEAD `f90ae146a6a7f9b64a6b3c64a4e8e4516ff87b8d`. Mission 10 PASS remains the
latest accepted gate; no switching acceptance is claimed.

- Verified the live handset had recovered (`boot_id 47115874…`, runtime failed
  with approval mismatch, no camera modules loaded). Built recovery modules in
  `/root/cam-m11-recovery-build`; exact installed candidates are `s5k-cis.ko`
  `8b10992c…` and `exynos9820-csis.ko` `d028d2a9…` (vermagic exact, CRC check
  pass, manifest `f740496f…`). 0 flashes.
- Fixed the probe `-EBUSY` blocker for 3P9/4HA: `s5k_check_hwcfg()` parsed the
  local sensor endpoint while link-frequency lists live on the CSIS endpoint;
  the probe now derives the menu from the model allowlist. `s5k_check_endpoint`
  also verifies live compatible plus adapter/address; full-size modes remain
  TRY-only and mode-range programming is transactional.
- Fixed CSIS media-pipeline 4.14 compatibility: shared multi-sensor links are
  enabled in `notify_complete`; canonical `video_device.pipe` is used and the
  per-entity pipeline array is sized from `entity_internal_idx_max`; idle
  stale entity pipe fields are cleared.
- Runtime now fences old `--front-main`/`--front-aux`/`--rear-tele` restore
  paths while a switch lease is live, uses the same boot lease for `--apply`,
  and restores the previous endpoint if a new bind fails.
- Live before the handset dropped: recovery module loaded 2L4 `0-0010`, 3P9
  `1-002d`, 4HA `6-0010` (genuine model reads; `6-002d` deliberately failed
  shared pin claim). 3P9 `video1` streamed 8/8 frames, 0 gaps, 62 fps, and
  30/30 frames in a second run. 2L4 `video0` and 4HA `video2` still returned
  `STREAMON: Broken pipe`; the new diagnostic shows `vdev_pipe` and entity
  pipes null after failure. The handset stopped responding by SSH again after
  the last bounded tests; final state is unverified. Reboots/flashes for this
  attempt: **0/0 intentional** (reboot count in this session includes
  uncontrolled recovery boots observed at 16:17, 16:20, 16:27; do not count
  as acceptance).
- Offline evidence at current tree: `41 pytest passed`, `52 offline gate tests
  OK`, `git diff --check` clean. Source hashes: `s5k-cis.c 5274efd9…`,
  `exynos9820-csis.c bf79cc42…`, `s10-compat.h 36fcd386…`, runtime
  `be6dce55…` (the last two rebuilt/deployed before final handset drop).
- Remaining blocker: repeated live module reload/rebind still leaves the
  sensor/CSIS media graph unable to start `video0/video2`; 3P9 works. Need
  owner/SSH restore and a clean-boot graph lifetime test before further
  switching attempts. Do not start Mission 12. PR #126 open/unmerged.

## 2026-12-19 15:20 CET — ONYX MISSION 11 CAMERA SWITCHING: BLOCKED (latest)

**MISSION_11_BLOCKED.** Prerequisite Mission 10 PASS was verified at entry
HEAD `94fc497579e90d51d9312af8ed98cbc2042eec8e` on kernel #16. Implemented
source-only arbitration and switch helpers in `s5k-cis.c`, `exynos9820-csis.c`
and `services/nuxel-s10/bin/nuxel-camera-runtime`; built candidate modules
against `/root/usbc-kernel-candidate` (0 undefined modpost, exact #16 vermagic,
CRC tables check) and passed 38 pytest + 52 offline gate tests.

Physical gate did **not** pass. Mission 11 module candidates on the live
handset returned `STREAMON: Broken pipe` / CSIS
`cannot start the pipeline: -32` on video0/video1/video2 before switching;
the diagnostic snapshot showed `vdev_pipe=0`, no stream counts and connected
remote `s5k2l4 0-0010`. The device then became unreachable by SSH during
bounded diagnostics (last observed boot `ed530fa2-b240-44a9-8354-027c237ffdce`).
Session reboot/flash count: 0/0 intentional (health incident unresolved).
Pre-session rollback is `/root/cam-m11-pre/`; no Mission 11 acceptance claim,
no boot flash, no security/privacy changes. Full escalation and exact source
hashes are in `docs/camera/mission11-camera-switching-blocked.md`. Next: owner
restore/check handset health, inspect last-boot/pstore and media pipeline
lifetime, then resume Mission 11 (do not start Mission 12).

## 2026-12-19 ~14:40 CET — ONYX MISSION 10 S5K4HA FRONT AUXILIARY CAMERA: PASS (latest)

**MISSION_10_PASS.** The fifth sensor (Samsung S5K4HA front auxiliary on rev26
`6-0010`, I2C adapter 6 / hsi2c_19 addr 0x10) was physically qualified on the
live handset (kernel `4.14.253-g73727632c863-dirty #16`, 0 flashes, 4
controlled reboots). See `docs/camera/mission10-s5k4ha-acceptance.md`.

- **Root cause fixed:** the half-finished M10 candidate declared the 4HA link
  at 977 MHz instead of the vendor half-rate 488.5 MHz (mipi_speed 977 Mbit/s
  per lane, 2 lanes). The native CSIS computes speed = 2 x link_freq, so the
  0502_0003 split-2-lane PHY was programmed for 1954 Mbps and the receiver
  raised ERRSOTSYNCHS (`rx1=0x40`, `PHY_STATUS=0xF0`) -> 16 receiver errors,
  0 frames. Corrected to 488.5 MHz in `s5k4ha_modes`, the CSIS `mode4ha`
  contract and the DT endpoint; stream then succeeded with 0 errors.
- **Silicon:** `s5k-cis 6-0010: s5k4ha: model 0x48ab rev_reg[0x0018]=0x0004`.
- **Graph:** `/dev/media2` = `s5k4ha 6-0010 -> csis-17090000.camera-csis ->
  exynos9820-csis capture` (video2); `/dev/v4l-subdev4` = csis-17090000,
  `/dev/v4l-subdev5` = s5k4ha. media0 (2L4) and media1 (3P9) unchanged.
- **Mode:** 3104x2326 SGRBG10 -> BA10 stride 6208 sizeimage 14439808; 2 data
  lanes, 488.5 MHz link, VC_ONLY/PD_NONE; 278.2 MHz pclk, llp 4880, fll 2375
  -> 24.0 fps expected, 24.02 measured (seven source-backed modes modelled).
- **Acceptance:** 8/30/120/300 frames, 10x STREAMON/OFF (8 each), 1800
  measured frames sustained (1830 got, 30 ramp) = 0 gaps, 24.02 fps ts,
  0 timeouts/badbuf/errbuf, dma_errors=0 receiver_errors=0, done=1830
  dropped=1 (ramp), no SysMMU fault; rawdump 8 unique frames (RAW10 23..365,
  mean ~71.3, 45 %+ temporal change); preview saved outside Git
  (`/root/cam-m10-final/optical/`).
- **Root causes resolved (implementation):** 4HA model (2 lanes, rev_reg
  0x18 = 4, has_master=false), 7 modes, `front_aux` 0644 policy (exact rev26
  6-0010), FRONTSUB rails by vendor name + delays, split-2-lane D-PHY
  (`samsung,phy-split-2lane`), `mode4ha` (3104x2326, 488.5 MHz, 2 lanes),
  `s5k-fw.h` modes 1..7, 4HA firmware digest, runtime `--front-aux` /
  `--front-aux-restore` / `--apply --rear-extra --front-aux`, `load()` also
  accepts `--rear-tele`.
- **Artifacts:** s5k-cis.ko `b3daa3e1…`, exynos9820-csis.ko `cc00e8c2…`,
  overlay `8a352a39…`, runtime-approved.json `28a3bd21…` (adds 4ha fw
  07cb8b88…), runtime `e02e2254…`; sources s5k-cis.c `bb862e2e…`,
  exynos9820-csis.c `64303e53…`, s5k-fw.h `7cc48545…`, dtso `19c88d41…`;
  build 0 undefined, CRCs all match, vermagic exact; rollback
  `/root/cam-m10-pre/` (M09) and `/root/cam-m10-pre2/` (first 4HA candidate).
- **Regression:** 2L4 30 fr 0 gaps 31.05 fps; 3P9 60 fr 0 gaps 61.04 fps;
  3M3 120 fr 0 gaps 30.28 fps (rear-tele boot + hand-off); 3J1 120 fr 0 gaps
  30.52 fps (front-main boot); final boot returned to front-aux; rails 0
  users, CMA 11631, SysMMU fault 0, 0 failed units.
- **Policy:** `front_aux` 0644 exact 6-0010 only; unit runs `--apply
  --rear-extra --front-aux`; boot-persistence = Mission 18; 3M3/3J1/4HA
  shared clock/CSIS2 arbitration = Mission 11; colour/orientation = Mission
  12; only mode 0 physically streamed.
- BAM-O-METER: 9/10.

## 2026-12-19 ~12:15 CET — ONYX MISSION 09 S5K3J1 FRONT CAMERA: PASS (latest)

**MISSION_09_PASS.** The front main camera (Samsung S5K3J1 on rev26 `2-0010`,
I2C adapter 2 addr 0x10) was physically qualified on the live handset
(kernel `4.14.253-g73727632c863-dirty #16`, 0 flashes, 3 controlled reboots).
See `docs/camera/mission09-s5k3j1-acceptance.md`.

- **Silicon:** `s5k-cis 2-0010: s5k3j1: model 0x30a1 revision 0xa101`.
- **Graph:** `/dev/media2` = `s5k3j1 2-0010 -> csis-17050000.camera-csis ->
  exynos9820-csis capture` (video2); media0 (2L4) and media1 (3P9) unchanged.
- **Mode:** 1824x1368 SGRBG10 -> BA10 stride 3648 sizeimage 4990464; link
  903.5 MHz, 4 lanes, VC_ONLY/PD_NONE; 30.06 fps expected, 30.28 measured.
- **Acceptance:** 1/8/30/120/300 frames, 10x STREAMON/OFF, 60 s sustained =
  1800 frames, **0 gaps, 30.28 fps**, 0 errors; rawdump 8 unique frames, RAW10
  59..163, 76.5 % temporal change.
- **Root causes fixed:** 3J1 `.s5k` tables=4 validation; 3J1 NORMAL ON rails
  (VDDA_2.95V_VT, VDDD_1.05V_VT, VDDIO_1.8V_VT, VDDIO_1.8V_FRONTSUB,
  VDDIO_1.8V_SUB) + mux delay; shared CSIS2 notifier policy-aware endpoint
  filter (`__symbol_get` of `s5k_cis_*_armed`); `mode3j1` contract; runtime
  `--front-main` loads s5k-cis with policy armed before CSIS probes.
- **Artifacts:** s5k-cis.ko `2aecef1b…`, exynos9820-csis.ko `0ef85c0a…`,
  overlay `12f9c630…`, manifest `f362d746…`, runtime `821fd0dd…`; rollback
  `/root/cam-m09-pre/`.
- **Regression:** 2L4 30.20 fps, 3P9 60.37 fps, 3J1 re-run 30.30 fps; rails
  0 users, PM suspended, SysMMU fault 0, 0 failed units.
- **Remaining:** default boot stays 2L4+3P9 (front via `--front-main`); 3M3/3J1
  shared mux + CSIS2 switching = Mission 11; colour/orientation = Mission 12;
  boot persistence = Mission 18; 3648x2736 not streamed. Reboots 3, flashes 0.
- BAM-O-METER: 8/10.

## 2026-12-19 ~11:35 CET — ONYX MISSION 08 S5K3M3 REAR TELEPHOTO: PASS

**MISSION_08_PASS.** The third rear eye (Samsung S5K3M3 on rev26 `6-002d`) was
physically qualified on the live handset (kernel `4.14.253-g73727632c863-dirty
#16`, CmaTotal 360448 kB, CMA used=11631 baseline, 0 flashes; 1 accidental
reboot — see below). See `docs/camera/mission08-s5k3m3-acceptance.md`.

- **Silicon:** `s5k-cis 6-002d: s5k3m3: model 0x30d3 revision 0xa301` (genuine
  read via `S5K_REG_MODEL`, matches the pinned model contract / `.s5k` container).
- **Graph:** `/dev/media0` (live) `s5k3m3 6-002d -> csis-17050000.camera-csis ->
  capture`, video node `/dev/video2` (resolved from topology).
- **Mode:** 2016x1512, `MEDIA_BUS_FMT_SGRBG10_1X10` (0x300a) -> BA10 (SGRBG10
  16-bit), stride 4032, sizeimage 6096384; link 598 MHz (1196 Mbps/lane, 4
  lanes), VC_ONLY/PD_NONE, ppclk 481 MHz, llp 9768, fll 1639 -> 30.04 fps.
- **Acceptance (rawcap3, zero-copy):** 1/8/30/120/300 frames, 10x
  STREAMON/OFF, 60 s sustained = 1800 frames, **0 gaps, 30.05 fps**,
  timeouts/badbuf/errbuf 0, dma/receiver errors 0, no SysMMU faults, PM
  suspended, CMA 11631. 8/8 unique raw frames (6096384 B), RAW10 in range
  (54–89), 74.9 % temporal pixel change.
- **Root causes resolved:** (1) pinctrl -EINVAL was the shared CIS_CLK0 pin
  gpc1-4 claimed by 0-0010 (2L4) at `pinctrl_bind_pins` before the 3M3 probe —
  an ownership conflict, not electrical; (2) historic I2C timeout/SDA-low was
  the pre-`on_i2c` adapter pin state / incomplete power, not reproduced;
  (3) the native 3M3 power sequence missed the stock NORMAL ON rails
  `VDDAF_2.8V_SUB`, `VDD_VM_2.8V_OIS`, `VDDD_1.8V_OIS`, `VDDIO_1.8V_CAM`,
  `VDDIO_1.8V_FRONTSUB` and the OIS reset (`gpg0/6`), now added with the
  vendor delays; (4) CSIS notifier waited for the excluded 3J1 endpoint on the
  shared csis2 node (filtered); (5) CSIS unbind/rebind bugs (`nr_bound` not
  released; media-core `media_gobj_create BUG_ON(!mdev)` panic on the first
  restore attempt, caused 1 reboot) — fixed by keeping the media device
  registered and only registering it once.
- **Guarded policy:** `s5k-cis rear_tele` (0644, exact 6-002d model/addr/adapter
  only) + runtime `--rear-tele` (verify loaded manifest, arm `rear_tele`,
  unbind 0-0010 to release the shared pin, bind 6-002d) and
  `--rear-tele-restore`; default `--apply --rear-extra` stays 2L4+3P9.
  `shared_mclk` mutex serializes the CIS_CLK0/DFTMUX0 power window.
- **Artifacts:** `s5k-cis.ko c1166dee…`, `exynos9820-csis.ko ce7f206b…`,
  `runtime-approved.json 936766fa…` (adds `3m3` fw), runtime `3f4e6f14…`,
  overlay `50427cb4…`, firmware `3m3 d7241d42…`; sources `s5k-cis.c b64ee498…`,
  `exynos9820-csis.c fa0e105c…`. Build: 0 undefined modpost, CRC all match,
  vermagic exact. Rollback `/root/cam-m08-pre/`.
- **Triple-eye regression (sequential):** 2L4 120 frames 0 gaps 30.05 fps
  (post-restore), 3P9 120 frames 0 gaps 60.20 fps, 3M3 again 120 frames
  0 gaps 30.08 fps, 2L4 30 frames 30.19 fps. Rails disabled/users=0,
  sensors+CSIS suspended, no failed units.
- **Reboots/flashes:** 1 / 0 (accidental panic on first restore attempt,
  fixed; boot runtime re-applied the new manifest cleanly).
- **Remaining:** telephoto is sequential (shared CIS_CLK0); lens switching and
  owner-visible colour/orientation are Mission 11/12; `--rear-tele` is a
  runtime one-shot (boot unit stays 2L4+3P9).
- BAM-O-METER: **8/10** — full physical matrix and regressions, offset by the
  accidental panic-reboot and the sequential-only shared-clock ownership.

## 2026-12-19 ~11:00 CET — ONYX MISSION 07 S5K3P9 PHYSICAL ACCEPTANCE: PASS

**MISSION_07_PASS.** Completed the S5K3P9 rear ultrawide qualification on the live
rev26 handset (kernel `4.14.253-g73727632c863-dirty #16`, CmaTotal 360448 kB,
0 reboots / 0 flashes; uptime unchanged across the session).

- **Genuine silicon ID:** `s5k-cis 1-002d: s5k3p9: model 0x3109 revision 0xa101`
  from the source-backed `S5K_REG_MODEL=0x0000` / revision read, matching
  `s5k3p9_model`.
- **Independent media graph:** `/dev/media1` = `s5k3p9 1-002d → csis-17040000 → capture`;
  `/dev/media0` = S5K2L4 unchanged.
- **Mode (source vs live):** 2304x1728, `MEDIA_BUS_FMT_SGRBG10_1X10` (0x300a),
  fourcc BA10, stride 4608, sizeimage 7962624, link 1027000000 Hz, 4 lanes,
  expected 60.04 fps from `llp*fll` (5088×1832); CSIS `mode3p9` contract validated.
- **262 gaps were measurement overhead, not HW drops:** the earlier run hashed
  full 7.96 MB frames in Python inside the loop (18.09 fps). Lightweight C
  `rawcap3` (zero frame copy in loop) on the same path: 1/8/30/120/300 frames,
  10× STREAMON/OFF and 60 s sustained = **3600 frames, 0 gaps, 60.04 fps**,
  dma_errors=0 receiver_errors=0, no SysMMU faults, PM suspended, CMA baseline.
- **Artifacts:** 3P9-capable `s5k-cis.ko 7b2393f5…`, `exynos9820-csis.ko af2b5ee6…`
  installed (vermagic exact, 0 undefined modpost, CRC check pass); approval
  manifest `2165e9e5…` adds the 3P9 firmware hash; `/usr/lib/nuxel/nuxel-camera-runtime`
  now supports `--rear-extra` (default stays rear-main-only) and the unit runs it.
- **Clean shutdown + regression:** 3P9 STREAMOFF, buffers released, PM suspended,
  CMA 11631; rear-main S5K2L4 re-run 120 frames 0 gaps 30.08 fps; First Sight
  provider `capture_verified=true`, portal present=True, 3 capture nodes; bridge
  auth and Software fixes untouched.
- Source: `drivers/.../s5k-cis.c d27626f1…`, `exynos9820-csis.c 12dd65bb…`;
  report `docs/camera/mission07-s5k3p9-acceptance.md`.
- Remaining (not M07 gates): reboot persistence of `--rear-extra` not exercised
  (owner-gated); owner-visible colour/orientation + First Sight GUI ceremony.
- **MISSION_08_READY: YES** (Mission 07 PASS; Mission 08 not started here).
- BAM-O-METER: **9/10** — full physical matrix + stability root-cause + regression;
  only reboot-persistence and owner-visible colour remain (both owner-gated).

## 2026-12-18 22:50 CET — FIRST SIGHT: color pipeline + 401 verified live

Rear-main restored and re-verified on #16 (120 RAW frames gaps=0 dma/receiver
errors=0, 24.04 FPS). New native provider `shell/nuxel-camera-portal/
nuxel_camera_provider.py` publishes a genuine PipeWire Video/Source node
(NV12 2016x1512 30fps, media.role=Camera) from the physical S5K2L4 via a software
ISP (appsrc→bayer2rgb→videoconvert→NV12→pipewiresink); measured 14.88 FPS
processed. `capture_photo()` produces a genuine 209KB 1512x2016 JPEG.
`nuxel_camera_portal_impl.py` (standard org.freedesktop.impl.portal.Camera) fixed
to detect `exynos9820-csis capture` (was matching only `fimc-is` -> false NO_CAMERA);
verified `IsCameraPresent=true`, 3 capture nodes.

Software 401 root cause fixed + deployed (bridge api.py 0.9.80 + Software 0.8.7 via
canonical live-deploy): `native-software` issuer via `_start_software`/
`LoadCredential`; unauthenticated=401, self-bootstrap=403, Security G0 ALL PASS.
TLS/GPG untouched.

Remaining (owner-visible, device session locked): install org.gnome.Snapshot via
Software GUI; wire provider into app shutter; launcher icons + stale GNOME Calls
removal; Gallery indexing; reboot persistence; optical color/orientation check.
See docs/camera/first-sight-progress.md. No success markers beyond the RAW/auth
mechanism emitted. Mission 07 remains paused.


## 2026-12-18 21:20 CET — First Sight reconciliation (BLOCKED)

Fresh read-only audit found #16 running but runtime inactive; installed sensor and
CSIS modules differ from approval hashes, and unqualified 1-002d is bound alongside
0-0010. Qualified backups remain at /root/cam-m07-pre-live/. Device writes are
paused pending confirmation of exclusive access; no candidate artifacts changed.
Local POST /api/v1/flatpak/install returns 401 with auth_present=False: deployed
Software has no bearer and deployed bridge lacks the repository credential launcher.
Self-bootstrap is not a valid replacement for scoped mutation authority. Snapshot
Flatpak is absent in system and nuxel-user scopes; native Snapshot 49 RPM exists.
Security G0 offline suite ALL PASS; no GUI/capture/reboot qualification. Reboots/
flashes 0/0. Missions 12–16 gain no physical acceptance; Mission 07 stays paused.
See docs/camera/first-sight-intermission-reconciliation.md for exact hashes, HTTP
evidence, recovery sequence and limitations. No success markers emitted.

## 2026-12-18 — Mission 07 conquest: dependency export recovery, still BLOCKED

Fresh #16 rear-main baseline delivered 150 buffers (120 + 30 warmup), gaps=0,
DMA/receiver errors=0, sensor suspended, CMA used/maxchunk=11631/53856.
Recovered missing modular exports using exact-tree modpost on isolated retained
objects. Baseline native sensor and CSIS builds now have no undefined-symbol
warnings; all versioned imports match supplied kernel/dependency tables and
vermagic matches. Added fail-closed CRC checker and two passing tests.
See docs/camera/mission07-export-recovery.md for commands, hashes and limitations.
No camera module, firmware, overlay, approval manifest or partition deployed.
Reboots/flashes 0/0. S5K3P9 stream implementation and physical acceptance remain
unfinished; no chip ID or RAW frame obtained. MISSION_07_BLOCKED. Next: finish
runtime-provider qualification and source-backed 3P9 contract before deployment.

## 2026-12-18 ~18:11 CET — ONYX MISSION 10 prerequisite gate (BLOCKED before implementation)

**Prerequisite:** Mission 10 (remaining S5K4HA) requires Mission 09 PASS or ALREADY_VERIFIED with evidence. Mission 09 is recorded **BLOCKED at its prerequisite gate** (and Mission 08/07 remain BLOCKED), with no later qualification evidence, so Mission 10 stops here without implementation.

**Read-only verification:** HEAD `68732d4f587732b14aed3875045469c63f5d788d` == `origin/cs/pwn-cam-final`; PR #126 open/draft/unmerged. Live kernel `4.14.253-g73727632c863-dirty #16`, boot `f33e7f18-8c34-4953-a52c-cbfb8e909cff`; `CmaTotal=360448 kB`; camera runtime active; `s5k-cis` bound only to `0-0010`; `1-002d`, `2-0010`, `6-002d` and `6-0010` unbound (`6-0010` absent from sysfs; live DT `hsi2c@108D0000/fimc-is-4ha@10` exists with `samsung,s5k4ha`, `reg=<0x10>`, `status=disabled`). Installed CSIS v12 `c1a50173…`, sensor `0940d56d…`, 2L4 firmware `b9a47b96…` and manifest unchanged; no `s5k4ha.s5k` firmware exists. No source, module, overlay, firmware, manifest or partition was changed.

**Source-only preflight (not implemented/qualified):** stock `fimc-is-device-module-4ha.c:42-100` and `fimc-is-cis-4ha-setA.h:458,536` define 2-lane 977 Mbps (`278.2 MHz` pixel rate) VC_ONLY PD_NONE modes up to 3104x2326; `fimc-is-cis-4ha.h:25-26` native 3104x2326; model id read at 0x0000 and 8-bit revision at 0x0002. Native `s5k-cis.c` has no 4HA model; `exynos9820-csis.c:1065-1073` only admits S5K2L4 mode5; `kernel/s10plus/dts/nuxel-camera-v4l2.dtso:198,368-395` keeps CSIS/4HA disabled but declares 4 lanes and `598000000` link (conflicts with stock 2-lane/977 MHz), reset `gpg2 3`, `CIS_CLK1`/`DFTMUX1` 158/152 and shared `buck2/ldo11/ldo3/ldo7`.

**Tests:** offline only — camera handoff/runtime/first-light/dtbo-pack `29 passed`; camera offline gates `52 OK`; CSIS IRQ model `PASS`. No chip-ID read, probe/force, I2C scan, GPIO/regulator/mux action, build, deploy, capture, reboot or flash. Reboots/flashes **0/0**. Device healthy on #16, runtime active.

**Result: MISSION 10 = BLOCKED at prerequisite gate.** Next: obtain Mission 09 PASS/ALREADY_VERIFIED (and its Mission 08/07 prerequisites) with real RAW evidence, then implement/qualify S5K4HA. BAM-O-METER (subjective, separate): **N/A (gate stop)**.

# PWN CAM FINAL — current state and branch reconciliation


## 2026-12-18 ~18:15 CET — ONYX MISSION 09 prerequisite gate (BLOCKED before implementation)

**Prerequisite:** Mission 09 (front S5K3J1) requires Mission 08 PASS or ALREADY_VERIFIED with evidence. Mission 08 is recorded **BLOCKED** in the ledger/current state (stopped because Mission 07 is BLOCKED), with no later qualification evidence, so Mission 09 stops here without implementation.

**Read-only verification:** HEAD `3176fa145f582208f5d4e55ae27112dacbb5585c` == `origin/cs/pwn-cam-final`; PR #126 open/draft/unmerged. Live kernel `4.14.253-g73727632c863-dirty #16`, boot `f33e7f18-8c34-4953-a52c-cbfb8e909cff`; runtime active; `s5k-cis` bound only to `0-0010`; `2-0010` (3J1) unbound and its live DT node `status=disabled`; `1-002d`, `6-002d`, `6-0010` unbound. `/dev/media0` contains only the 2L4/CSIS0 graph. Read-only source notes: `s5k-cis.c:1054-1055` filters non-2L4 probes; `s5k3j1_model` (`:182-194`) and overlay `:341-366` map 3J1 to `hsi2c_2@10`, `CIS_CLK1`/`DFTMUX1` 158/152, reset `gpg2 5`, shared `subcam_mux` `gpg4 3`, and supplies `buck2/ldo13/ldo6/ldo5`; `exynos9820-csis.c:1059-1073` has only the 2L4 mode5 stream contract. No source, module, overlay or manifest changed.

**Tests:** offline only — camera handoff/runtime/first-light/dtbo-pack `29 passed`; camera offline gates `52 OK`; CSIS IRQ model `PASS`. No chip-ID read, probe/force, I2C scan, GPIO/regulator/mux action, build, deploy, capture, reboot or flash. Reboots/flashes **0/0**. Device healthy on #16, runtime active.

**Result: MISSION 09 = BLOCKED at prerequisite gate.** Next: obtain Mission 08 PASS/ALREADY_VERIFIED (and its Mission 07/Mission 06 prerequisites) before starting S5K3J1 qualification. BAM-O-METER (subjective, separate): **N/A (gate stop)**.

## 2026-12-18 ~18:05 CET — ONYX MISSION 08 prerequisite gate (BLOCKED before implementation)

**Prerequisite:** Mission 08 (rear telephoto S5K3M3) requires Mission 07 PASS or ALREADY_VERIFIED with evidence. Mission 07 is recorded **BLOCKED** in the ledger and current state (S5K3P9 build/ABI symbol blocker, zero 3P9 silicon evidence), not PASS/ALREADY_VERIFIED, so Mission 08 stops here without implementation.

**Read-only verification:** HEAD `724035ab1513351d4e2a57d82f7142ec886ea515` == `origin/cs/pwn-cam-final` (PR #126 open/unmerged); no later commit or tracked change records a 3P9 qualification. Live SSH: kernel `4.14.253-g73727632c863-dirty #16`, `CmaTotal=360448 kB`, `CmaFree=0 kB`, camera runtime active, `s5k-cis` bound only to `0-0010` (S5K2L4); `1-002d` (`fimc-is-3p9@2D`) and `6-002d` (`fimc-is-3m3@2D`) have no driver bound; installed `s5k-cis.ko` `0940d56d…`, `exynos9820-csis.ko` `c1a50173…`, `runtime-approved.json` unchanged. `/root/cam-m07-*` + `/root/cam-m07-pre/` are the only 07 artifacts; `/root/cam-m08/` holds 14:50 read-only capture notes, not a qualification.

**Mission 08 actions:** read-only SSH/sysfs/dmesg/git only. No chip-ID read, probe/force, I2C scan, GPIO/reset/AF-OIS/power toggle, module build, deploy, capture, reboot or flash. Reboots/flashes 0/0. Device healthy on #16, runtime active.

**Result: MISSION 08 = BLOCKED at prerequisite gate.** Next: resolve Mission 07 (regenerate exact-tree `Module.symvers` for `MULTIPLEXER=m`/`V4L2_FWNODE=m`, reject modpost warnings, add pinned 3P9 2304x1728/1027 MHz CSIS path, bounded 3P9 ID/graph/RAW/clean-shutdown qualification) to PASS/ALREADY_VERIFIED, then start Mission 08. BAM-O-METER (subjective, separate from tests): **N/A (gate stop; no Mission 08 work performed)**.

## 2026-12-18 ~18:05 CET — ONYX MISSION 07 S5K3P9 qualification (BLOCKED)

**Prerequisite:** Mission 06 PASS is present in the ledger (physical rear-main RAW acceptance, CMA256, reboot-persistent). Current HEAD is `ef8dbe55ca6e25016140de3d67e0661736893879` on `cs/pwn-cam-final`; PR #126 remains open/unmerged.

**Live verification (read-only except reversible runtime files, zero boots):** `ssh nuxel-s10`: kernel `4.14.253-g73727632c863-dirty #16`, `CmaTotal=360448 kB`, `CmaFree=8 kB`, runtime service active, `/dev/media0` and `/dev/v4l-subdev0..1` present, `s5k2l4 0-0010` bound to `s5k-cis`, `1-002d` unbound. Camera runtime parameters: `rear_only=Y`. Installed CSIS v12 `c1a50173…`, sensor `s5k-cis` `0940d56d…`, overlay `50427cb4…`, `s5k3p9.s5k` `23632888…`.

**Board and vendor-source mapping reconciled (SOURCE_VERIFIED):**
- `hsi2c@10870000/fimc-is-3p9@2D` is the physically unique 3P9 client: compatible `samsung,s5k3p9`, `reg=0x2d`, active-low `reset-gpios=<&gpg0 3 1>`.
- Native clock contract is `CIS_CLK3` (160) and `DFTMUX3` (154), matching the live DT clocks `<&clock 160>, <&clock 154>` and `clock-names = "mclk", "mclk-mux"`.
- All five supplies are explicit: `pre=_buck2` (VDD_EXT_1P3_PB02), `avdd=_ldo15` (VDDA_2.8V_WIDESUB), `dvdd=_ldo4` (VDDD_1.05V_WIDESUB), `iovdd=_ldo8` (VDDIO_1.8V_WIDESUB), and `vtio=_ldo6` (VDDIO_1.8V_VT). 3P9 shares the `_buck2` pre-rail and the VTIO/VDDIO rail with other camera sensors; no concurrent ownership was exercised.
- Vendor `fimc-is-device-module-3p9.c` power sequence matches active-low reset, all rails including conditional VTIO, `on_i2c`, reset deassert, MCLK/DFTMUX enable, and ~26 MHz sensor clock; modes are 4-lane, 2054 Mbps/lane (`1027000000 Hz` link), VC_ONLY, PD_NONE. The native `s5k3p9_modes[0]` uses the same 1,027 MHz link and 559,619,048 pixel rate; the installed 3P9 firmware header matches native model `0x3109`, revision `0xa101`. No new board/clock/regulator mismatch was found.

**Native implementation gaps found (not deployed):**
1. `drivers/s10-camera-v4l2/s5k-cis.c:1054` currently rejects every non-2L4 client when `rear_only=1`; an on-device candidate that adds 3P9 to this filter was built, but is not loadable/deployable because of the ABI/symbol blocker below.
2. `drivers/s10-camera-v4l2/exynos9820-csis.c` `csis_start_streaming()` accepts only the 2L4 mode5 contract (`samsung,s5k2l4`, 2016x1512, 676 MHz). Its 3P9 2304x1728/1027 MHz path is not qualified and `STREAMON` would return `-EOPNOTSUPP`.
3. The source candidate for the 3P9 probe filter and the unchanged driver built as a module, but `modpost` reports six undefined mux/fwnode symbols (`devm_mux_control_get`, `mux_control_select`, `mux_control_deselect`, `v4l2_fwnode_endpoint_parse`, `v4l2_fwnode_endpoint_alloc_parse`, `v4l2_fwnode_endpoint_free`) plus the CSIS `vb2_dma_contig_memops` warning; `/root/usbc-kernel-candidate/Module.symvers` lacks those entries while the installed dependency modules contain the versioned CRCs. No candidate was installed or loaded.
4. No 3P9 graph entity (the only graph is `s5k2l4 0-0010` -> CSIS0), no genuine 3P9 chip-ID read, no 3P9 RAW frame, and no 3P9 STREAMON/OFF shutdown test exist. Rear-main was not re-run this mission.

**Tests:** host camera handoff/runtime/first-light/dtbo-pack/diagnostic suites passed (29 passed in this run; see ledger for exact commands). Device module builds exited 0 but are **FAILED post-build qualification** because of 7 undefined-symbol warnings. No new runtime install was made; backups remain in `/root/cam-m07-pre/`. Live CSIS/sensor/overlay/runtime hashes were rechecked unchanged after the failed qualification attempts.

**Reboots/flashes this mission: 0/0.** No boot-critical write, no register write, no GPIO/regulator toggle, no forced probe, no frame capture, no privacy/security gate changes. Device remains healthy on #16 with runtime active.

**Remaining blocker:** produce a cleanly linked, hash-qualified `s5k-cis` (and a separately source-backed CSIS 3P9 stream path), then re-run the guarded runtime and bounded physical tests. Escalation and exact commands are in the ledger. **Result: MISSION 07 = BLOCKED.** BAM-O-METER (subjective, separate): **6/10** — board mapping and native contract were reconciled and the exact deployment blocker was isolated, but no 3P9 silicon or frame was qualified.

## 2026-12-18 ~14:42 CET — ONYX MISSION 07 prerequisite gate (BLOCKED before implementation)

**Prerequisite:** Mission 07 requires Mission 06 PASS or ALREADY_VERIFIED with evidence. Mission 06 is explicitly **BLOCKED** in the ledger and current state (not PASS/ALREADY_VERIFIED): repeatable capture cannot reach STREAMON because global DMA-CMA is exhausted at boot (`CmaTotal 163840 kB`, `CmaFree 0 kB`, `cma-reserved used=11631/16384`, `maxchunk=4704 pages`), and the Mission 06 post-fix v12 capture logs contain `cma_alloc: alloc failed, req-size: 1489 pages, ret: -12`. Per the contract, Mission 07 therefore stops rather than assumes the prerequisite.

**Live verification (read-only; no module or partition changes):** HEAD `41a9723c00feea5eedc396fad3f9e538224d8b97` on `cs/pwn-cam-final`; PR #126 OPEN/draft; kernel `4.14.253-g73727632c863-dirty #13`; camera runtime active with only `s5k2l4 0-0010` bound, `1-002d` unbound, `/dev/media0`/video0-2 present. `CmaFree=0`, used/maxchunk unchanged. A bounded Mission 07 first-light attempt was not usable because the only device copy of the qualified tool is the older 179-line version and the repo's newer diagnostic could not be invoked without deploying new code; no frame was claimed.

**Board/source evidence collected for the next gate (no code applied):** live `/hsi2c@10870000/fimc-is-3p9@2D` has `reg=<0x2d>`, `status=okay`, compatible `samsung,s5k3p9`, clocks phandle 2 indices `160` (`CIS_CLK3`) and `154` (`GATE_DFTMUX_TOP_CIS_CLK3`), reset `<&gpg0 3 1>` (gpg0 phandle 756), and explicit supplies `pre` (buck2, 920), `avdd` (ldo15, 933), `dvdd` (ldo4, 923), `iovdd` (ldo8, 927), `vtio` (ldo6, 925). Stock rev26 DTS `fimc-is_sensor_3p9@2D` is id 4, `mclk_ch=3`, `sensor_i2c_ch=4`, `gpio_mclk=<gpc1 7 1>`, `gpio_reset=<gpg0 3 1>`; vendor `fimc-is-device-module-3p9.c:42-115` says 4 lanes, 2054 Mbps/lane, VC_ONLY, PD_NONE and 4608x3456/2304x1728 modes. Vendor power sequence `fimc-is-device-module-3p9.c:220-255` requires reset low, VDDA/VDDD/VDDIO rails, optional VTIO when `power_seq_id==1`, `on_i2c`, reset high, pin-function 2, then MCLK; native `s5k-cis.c` supplies and `reset_before_clk=true` are consistent with that shape, but native power-on currently enables MCLK before reset deassertion and must be checked against the vendor delay/order before 3P9 activation.

**Artifact/health:** installed firmware hashes `s5k3p9.s5k=23632888525d5cb24cf3a4fdb5cede3065eb7f445e291a9aa3f3bf7dde662a9c` and `s5k2l4.s5k=b9a47b96c8068aebd0d386c942a53f63c78a17218edb08969374dad395a61239`; CSIS v12 `c1a50173a9861fca23f5f1124a49420aa5bc00a522e46419d4222b0ffc9c3cca`; s5k-cis `0940d56ded5a47bbb9c35148452c465960f5bf98705bdf41afff71914ea213c5`. Reboots/flashes this mission: 0/0. No boot-critical write, no forced probe, no GPIO toggle, no hardware register write. Health: SSH/kernel intact; no new panic or failed units.

**Result: MISSION 07 = BLOCKED at prerequisite gate.** No S5K3P9 implementation, build, deploy, chip-ID claim, graph claim, or frame claim is made. Next: resolve Mission 06 CMA blocker with approved boot-memory work (or qualify the root-cause and obtain owner approval), then re-run Mission 06 to PASS/ALREADY_VERIFIED before Mission 07. BAM-O-METER (subjective, separate): **5/10** — gate discipline and board evidence preserved; sensor acceptance untouched.

## 2026-12-18 ~14:40 CET — ONYX MISSION 06 RAW CAPTURE STABILITY (BLOCKED)

**Prerequisite:** MISSION 05 PASS verified in the ledger (genuine physical 2016x1512 BA10 first light). No inventory was repeated.

**Implementation (source + native Linux module):**
- `drivers/s10-camera-v4l2/exynos9820-csis.c`: changed `CSIS_NUM_SLOTS` from 2 to 3 so the three already-qualified VB2 buffers map 1:1 to hardware frame slots; the temporary two-slot/queued-replacement model was causing repeating full-frame/slot overlap and sequence gaps in repeated runs.
- `tools/s10plus/camera-first-light.py`: added bounded repeated capture cycles, exact per-frame SHA-256 and timestamp lists, monotonic+SOE flag validation, right-aligned 10-bit GRBG/Bayer distribution checks, CMA preflight, active-capture marker cleanup, and no-Git private reports.
- `tools/s10plus/tests/test-camera-first-light.py` and `test-camera-csis-irq.py`: updated UAPI include path, clock/rate mocks, slot-rotation and repeated-cycle regression cases.
- Native build on the #13 build tree succeeded (`make -C /root/usbc-kernel-candidate M=/root/cam-m05-astra-v10 ... modules`), vermagic `4.14.253-g73727632c863-dirty SMP preempt mod_unload modversions aarch64`, 123 unresolved symbol names all present in `Module.symvers`.
- CSIS v12 module `c1a50173a9861fca23f5f1124a49420aa5bc00a522e46419d4222b0ffc9c3cca` (468248 B) installed to `/lib/modules/.../extra/exynos9820-csis.ko`; runtime approval manifest updated to the same hash. Rollback v11 `85e6059419da50c22431fdb3a5e3de8e14686f3dc1a2d0abbcbe0b5b4ff1ef2c` and manifest saved under `/root/cam-m06-pre/`.

**Proof and test results:**
- Host tests: `python3 -m pytest tools/s10plus/tests/test-camera-first-light.py tools/s10plus/tests/test-camera-handoff.py tools/s10plus/tests/test-camera-runtime.py tools/s10plus/tests/test-camera-dtbo-pack.py -q` => **29 passed**; `python3 tools/s10plus/tests/test-camera-csis-irq.py` => **PASS** (IRQ storm bounds, W1C ownership, starvation, timestamps, mode5, clock unwind, 3-slot rotation).
- Physical attempt before CMA exhaustion (v11, pre-fix): `frames=8` returned `sequence gap or repeated timestamp`; driver debugfs counters showed `sequence=6 done=2 dropped=4 dma_errors=0 receiver_errors=0 rx_ends=6`, proving the two-slot overlap/reuse defect rather than a diagnostic error.
- After loading v12, the same bounded test failed before STREAMON with `insufficient CMA for 3 buffers: {'total_kb': 163840, 'free_kb': 0, 'cma_reserved_used_pages': 11631, 'cma_reserved_maxchunk_pages': 4704}`; kernel log: `cma: cma_alloc: alloc failed, req-size: 1489 pages, ret: -12`, `dma_alloc_coherent of size 6098944 failed`. This persisted after stopping the Wayland/PWA process tree and after one controlled reboot (reboot count +1, flash count 0). Boot logs/`/proc/meminfo` show global `cma-reserved` 64 MiB with `used=11631/16384` and `maxchunk=4704` pages; `/sys/kernel/debug/ion/heaps/*` shows zero active ION buffers in all heaps except `ion_system_heap` 37752 kB. The dedicated `camera_contig` reserved-memory node is a separate 14 MiB CMA heap (`0x98200000, 0xe00000`); this is a kernel memory-layout/boot-state blocker, not camera-buffer leakage.
- No physical repeated capture acceptance was obtained after the change. The first-light artifact retained from Mission 05 remains `/root/cam-m11-8f/` (6096384 B, SHA `6ddeb64e…`), explicitly not a Mission 06 pass.

**Remaining blocker:** global CMA exhaustion at boot (`CmaFree=0`, `used=11631/16384`, `maxchunk=4704`) before camera STREAMON. Next experiment: audit/qualify the kernel CMA reservation and camera coherent-DMA ownership (including the separate `camera_contig` ION heap versus `fimc_is`/other boot consumers), then obtain owner approval for any boot-critical DT/kernel change; do not bypass with speculative register writes or a boot flash. Dev health: SSH/kernel #13 intact, camera runtime active, no panic; reboot #14/0 flash.

**Result: MISSION 06 = BLOCKED.** Next mission is **MISSION 07** only after this gate is resolved; not started here.

BAM-O-METER (subjective): **6/10** — found and fixed a real two-slot stability bug, added exact capture qualification, and isolated the remaining failure to a boot-time CMA budget; no acceptance pass claimed.


## 2026-12-18 ~02:15 CET — ONYX MISSION 04 rear-main chip ID (PASS; supersedes the entries below)

**Acceptance gate met with fresh, independent evidence.** The rear main at `0-0010` is a genuine S5K2L4 and its
subdevice is genuinely registered. Mission 03 already achieved this at activation time; this mission re-proved it
by two routes that do not depend on the driver's in-memory model table:

1. **Boot-time kernel evidence recovered from the persistent journal.** The dmesg ring has wrapped (8630 lines,
   zero camera entries — the carried "dmesg wrap" defect), so `journalctl -k -b 0` was used instead:
   `Dec 18 01:07:59 kernel: s5k-cis 0-0010: s5k2l4: model 0x20c4 revision 0xa102`, then
   `exynos9820-csis 17030000.camera-csis: camera ready: video0`. Unit state `active (exited)`,
   `ExecMainStatus=0`, invocation `5a74be3b3b8645c19e4b7b8b2ce02f59`.
2. **Userspace I2C re-read, independent of the driver.** The first attempt failed with `Remote I/O error` because
   the sensor was runtime-**suspended** (`/sys/bus/i2c/devices/0-0010/power/runtime_status = suspended`), so
   `s5k_power_off()` (`drivers/s10-camera-v4l2/s5k-cis.c:431`) had gated MCLK and set I2C pinctrl to `off_i2c`.
   Resuming through the driver's own bounded path (`echo on > …/power/control`, runtime ops registered at
   `s5k-cis.c:1235`) made it active, and then:
   ```
   i2ctransfer -f -y 0 w2@0x10 0x00 0x00 r2  ->  0x20 0xc4     (model, big-endian)
   i2ctransfer -f -y 0 w2@0x10 0x00 0x02 r2  ->  0xa1 0x02     (revision)
   ```
   stable across three consecutive reads. Selectivity check on bus 0: `0x11` and `0x2d` both return
   `No such device or address`, so the ACK at `0x10` is sensor-specific, not a bus artifact. Runtime PM was then
   restored to its original `auto`/suspended state.

**Corroboration that 0x20c4 really is S5K2L4.** The vendor-derived setfile `pwn/s5k-firmware-out/s5k2l4.s5k`
(sha256 `b9a47b96…`, == `S5K2L4_FW_SHA256` at `drivers/s10-camera-v4l2/s5k-fw-manifest.h:5`) begins
`53 31 30 53 35 4b 31 00 01 00 c4 20 02 a1` — ASCII "S10S5K1" followed by model `0x20c4` and revision `0xa102`,
i.e. the same values the silicon returns. The DT node is still vendor-named `/hsi2c@10860000/fimc-is-2l4@10`
with compatible `samsung,s5k2l4`. All seven rails came up at exactly the voltages `s5k2l4_supplies[]` demands:
`VDDD_RET_1.0V_CAM=1025000` (matches `.retention_uv = 1025000`), `VDDA_2.8V_CAM=2800000`, `VDDA_2.4V_CAM=2400000`,
`VDDD_1.0V_CAM=1050000`, `VDDAF_COMMON_CAM=3300000`, `VDDIO_1.8V_CAM=1800000`, `VDDQ_1.1V_CAM=1100000`.

**Sensor subdevice registration proven by graph enumeration.** New bounded tool
`tools/s10plus/camera-media-topology.c` (compiled natively on device, gcc 15.3.1, binary sha `186a60a8…`, built
against `/root/usbc-kernel-candidate/include/uapi/linux/media.h`) enumerates `/dev/media0` via
`MEDIA_IOC_ENUM_ENTITIES`/`MEDIA_IOC_ENUM_LINKS`:
```
entity 1:  'csis-17030000.camera-csis'   type=0x00020000  pads=2
           link: src e1 p1 -> sink e4 p0
entity 4:  'exynos9820-csis capture'     type=0x00010001  pads=1
entity 10: 's5k2l4 0-0010'               type=0x00020001 (MEDIA_ENT_F_CAM_SENSOR)  pads=1
           link: src e10 p0 (SOURCE) -> sink e1 p0
```
So the sensor is a registered CAM_SENSOR entity whose source pad links into the CSIS sink — exactly the graph the
mission-03 `csis_notify_complete()` fix was supposed to create. `/sys/class/video4linux/v4l-subdev1/name` =
`s5k2l4 0-0010`.

**Artifacts unchanged (no rebuild, no deploy).** Installed set still matches the mission-03 qualified table:
s5k-cis `0940d56d`, exynos9820-csis `87f878ce`, s10-dt-overlay `539ef471`, ak7374 `f32f09bc`,
s10-isppre-hold `561e4a41`, mux-gpio `39a68c9d`; overlay `5bf9e6e9` (13064 B); manifest 694 B. Device-staged
`s5k-cis.c` sha prefix `d59a3a18` == HEAD. Boot partitions untouched; no flash.

**Tests.** Host: `python3 -m pytest tools/s10plus/tests/test-camera-{handoff,runtime,first-light,dtbo-pack,media}.py -q`
=> **29 passed, 1 failed**; the only failure is the Linux-only `test_camera-first-light.py::TestLight::test_abi`
(`fatal error: 'linux/videodev2.h' file not found` on macOS). Re-run natively against the #13 uapi headers using
the test's own generated source (`gcc -x c -fsyntax-only -I include/uapi -I include -I arch/arm64/include`) =>
**PASS** (exit 0). Effective offline result: **30/30**. The new topology tool compiles clean with `-Wall`.

**Carried blocker #1 sharpened and escalated (`6-002d` / 3M3).** Four distinct evidence-backed observations now
contradict each other, so this is escalated rather than retried: boot-time `s5k-cis 6-002d: Error applying
setting, reverse things back` + `probe of 6-002d failed with error -22` (01:07:59); a manual sysfs bind at
01:49:05 reproduced the identical `-22`; a bind at 02:10:11 returned silent `-ENODEV` (`write error: No such
device`). Sibling binds `1-002d` (3P9) and `6-0010` (no of_node) are silently rejected, as the filter predicts.
The installed module provably contains the filter — disassembly of `s5k_probe` shows `tbz rear_only`,
`bl of_device_get_match_data`, `cmp` against `&s5k2l4_model`, `b.ne` to the `-ENODEV` path — and the staged
source matches HEAD. Bus 6 carries `fimc-is-3m3@2D` (okay, `samsung,s5k3m3`) plus `fimc-is-4ha@10` (**disabled**,
compatible `samsung,s5k4ha`, which is absent from `s5k_of_match[]`).

**Other carried items.** MCLK rate is not measurable live (`/sys/kernel/debug/clk` absent — no CONFIG_CLK_DEBUG);
it is enforced in-driver at exactly 26 MHz with `-ERANGE` (`s5k-cis.c:395-398`) and the successful ID read is the
functional proof. `camera-csis@17090000` still disabled with compatible `samsung,exynos982-csis`. Boot persistence
still absent (static unit, timer not enabled). **Capture remains unverified** — no frame has been read.

Reboots this mission: **0**. Flashes: **0**. Hardware writes: sensor powered on/off through runtime PM only; I2C
reads only, no sensor register writes. Health preserved: 0 failed units, no new pstore records (only the older
23:08 ramoops and 00:56 pmsg), SSH/Wi-Fi/modem untouched, load average ~13 unchanged.

Next mission: **MISSION 05** — bounded rear-RAW first light on `video0`/`media0` (S_FMT/QBUF/DQBUF only), plus the
escalated `6-002d` probe-path experiment and the two carried DT defects.

## 2026-12-18 ~01:15 CET — ONYX MISSION 03 guarded runtime deployment (PASS; supersedes the entries below)

**Rear-main is live.** Guarded activation through the existing approval workflow succeeded on a clean boot:
`nuxel-camera-runtime --apply` exited **0**, the unit is `active (exited)`, and the kernel logged
`s5k-cis 0-0010: s5k2l4: model 0x20c4 revision 0xa102` followed by
`exynos9820-csis 17030000.camera-csis: camera ready: video0`. Live state now has **/dev/media0**,
`v4l-subdev0 = csis-17030000.camera-csis`, `v4l-subdev1 = s5k2l4 0-0010` and three
`exynos9820-csis capture` nodes (video0/1/2). **No kernel panic** — the mission-01 blocker is fixed.

**Source change (committed).** `drivers/s10-camera-v4l2/exynos9820-csis.c`: remotes are recorded in a new
`c->remotes[]` array at bind, their `entity.links` head is initialised defensively, and the sensor→sink pad
link is created in **`csis_notify_complete()` after entity registration** instead of in `csis_notify_bound`.
This matters because this tree's `v4l2_async_test_notify()` (`drivers/media/v4l2-core/v4l2-async.c`) calls
`v4l2_device_register_subdev()` *after* the `bound` callback, and `media_device_register_entity()`
(`drivers/media/media-device.c:575`) is what runs `INIT_LIST_HEAD(&entity->links)`. Registering inside
`notify_bound` (the mission-01 proposed fix) makes that second call fail with `-EINVAL`, which is exactly the
first activation attempt's failure. `s5k-cis.c` gained stage-level probe diagnostics plus a defensive
`v4l2_device_unregister_subdev()` on remove.

**Artifacts (installed, vermagic == running kernel `4.14.253-g73727632c863-dirty`).** s5k-cis `0940d56d`
(336640 B), exynos9820-csis `87f878ce` (429184 B), s10-dt-overlay `539ef471` (64160 B), ak7374 `f32f09bc`
(250480 B), s10-isppre-hold `561e4a41` (173416 B); mux-gpio `39a68c9d` unchanged. Both rebuilt modules resolve
**0 undefined symbols** against 10758 Module.symvers exports; build logs `/root/cam-m03-build.log`,
`/root/cam-m03-build2.log` (exit 0, only benign `clamp()` signedness warnings). Overlay is the mission-02
rear-only blob `5bf9e6e9` (13064 B), applied at runtime by `s10-dt-overlay.ko`. Approval manifest regenerated:
`/etc/nuxel/camera/runtime-approved.json` = 694 B, mode 644, root-owned (`b4eec08ed00be2ff…`), digesting the new
module hashes. Rollback staged at `/root/cam-m03b-rollback-20261217/` (pre-deploy .ko set + overlay + old
manifest). Boot-critical partitions untouched: sda12 `abc9d45d`, sda13 `de3bc025`, sda14 `7565422b`.

**Tests.** Host gates **24 passed / 1 failed**; the single failure is the Linux-only `test_abi`
(`linux/videodev2.h` missing on macOS), re-run natively against the #13 uapi headers => **PASS**, i.e. effective
**25/25**. `test-camera-runtime.py::test_async_graph` needed its `struct csis` stub extended for the new
`remotes`/`max_sensors` fields (stub staleness, not a behaviour regression).

**Open items.** (1) `6-002d` (`samsung,s5k3m3`) probed despite `rear_only=Y` and failed `-EINVAL` after a
pinctrl rollback — the filter at `s5k-cis.c:1054` should have returned `-ENODEV`; unresolved, needs an
entry-point probe log. (2) `camera-csis@17090000` is `status="disabled"` **and** carries compatible
`samsung,exynos982-csis` (missing the `0`), so only 3 of 4 CSIS instances bind. (3) Boot persistence still
absent: `nuxel-camera-runtime.service` is static/not enabled and its timer is not enabled, so nothing loads the
stack automatically after a reboot. (4) Capture itself remains unverified — no frame has been read yet.
Reboots this mission: **1** (controlled normal reboot; required because `s10-isppre-hold` cannot be unloaded).
Flashes: **0**. Health preserved: 0 failed units, SSH/Wi-Fi/modem untouched, 9.1G free (92%), load ~13.


## 2026-12-17 ~23:55 CET — ONYX MISSION 01 re-run #4 baseline reconciliation (PASS; supersedes the 20:45 entry below)

Read-only live audit at source SHA `d0d34fe2` (== origin/cs/pwn-cam-final, fetch clean). **Material drift
found**: the ledger's MISSION 02 checkpoint ("no deployment") was stale. A concurrent agent (`onyx768-03`,
log ended 23:26) deployed the mission-02 artifacts and rebooted twice without committing or writing a ledger
entry. Live state now: kernel **#13** still running (`4.14.253-g73727632c863-dirty`, built 12:05 CET), current
boot **23:09:12 CET**; model string confirms rev26 BEYOND2LTE; boot-critical partitions unchanged (sda12
`abc9d45d`, sda13 `de3bc025`, sda14 `7565422b`). Installed modules **are** the qualified HEAD artifacts
(s5k-cis `b587968b`, csis `5ef47b24`, dt-overlay `56d560ca`, ak7374 `30e7dee9`, isppre `45bb0da1`; vermagic
matches the running kernel) but **none are loaded**; deployed overlay is now the rear-only blob `5bf9e6e9`
(13064 B), not applied this boot, live DT clean. All five I2C clients present and unbound (`6-0010` included —
its earlier absence was an old-overlay artifact). No `/dev/media*` and no CSIS capture nodes this boot; the
"video0/1/2 = exynos9820-csis" state is void. **Persistence regression**: `nuxel-camera-native.service` was
deleted, so nothing auto-loads the camera stack at boot (only static `nuxel-camera-runtime`, not enabled).
**Approval manifest `/etc/nuxel/camera/runtime-approved.json` is 0 bytes** (truncated 23:08:30 during a hang),
so mission 03's written-manifest state is not live. Health: battery 100% Full/Good, thermals ≤44 °C, 9.1G free
(92%), zero failed units; load average still ~13 (unexplained). Baseline correction: `/sys/firmware/fdt` sha is
non-deterministic per boot (third distinct value at identical size) — use size/structure/model, not the hash.

**New blocker, root-caused:** activating the stack panics the kernel. Verified from pstore `dmesg-ramoops-0`:
`s5k_probe` reaches `v4l2_async_register_subdev` (so power-on, DFTMUX MCLK and the 2L4 chip-ID read **work**),
then `csis_notify_bound → media_create_pad_link → media_add_link → __list_add_valid` data-aborts. Cause: the
sensor subdev is never registered into a media device (`s5k-cis.c:1053/1161/1163/1173`; `v4l2-async.c:276-306`
does no entity registration), so its `entity.links` stays zeroed while the only list init lives in
`media_device_register_entity()` (`media-device.c:575`). Fix path for mission 03 re-run: register the remote
subdev via `v4l2_device_register_subdev(&c->v4l2_dev, sd)` in `csis_notify_bound` before linking. Build env
verified fresh (native GCC 15.3.1 aarch64, tree `/root/usbc-kernel-candidate`, utsrelease #13, Module.symvers;
LD/OBJDUMP/NM/AR/STRIP override still required). Tests: host gates **24 passed / 1 failed** (`test_abi` needs
Linux headers) and the ABI gate re-run natively on device => **PASS**, i.e. effective **25/25**. PR #126 open,
unmerged (mergeStateStatus=DIRTY vs main's +2; `is_draft` is now null). Main's newer commits touch no camera
paths. Dirty owner edits and untracked ONYX docs preserved. Next gate: MISSION 03 re-run (link-list fix →
rebuild/re-qualify → regenerate manifest → guarded activation on a clean boot). Subjective BAM-O-METER 7/10;
actual test results above stand on their own (verification-only mission, zero hardware writes, 0 reboots).

## 2026-12-17 ~20:45 CET — ONYX MISSION 01 baseline reconciliation (PASS; supersedes 12:50 entry below)

Read-only live audit at source SHA `3e6782ad` (branch up to date with origin; main +2
since merge base, no merge). Kernel **#13 still running** (`4.14.253-g73727632c863-dirty
#13`, built 12:05 CET today), booted ~13:46 CET; boot-critical partitions unchanged
(sda12 `abc9d45d…`, sda13 `de3bc025…`, sda14 `7565422b…` — read-only hashes equal the
known-good set). **Milestone past the NACK handoff:** the DFTMUX MCLK gate (`ddbf39c8`)
is live and effective — runtime overlay applied, `s5k-cis` probe SUCCEEDED (chip-ID ACK)
on 2L4 `0-0010`, 3P9 `1-002d` and 3J1 `2-0010`; CSIS capture nodes /dev/video0/1/2 exist
for 1703/1704/1705. 3M3 `6-002d` still unbound (subcam-mux open). Persistence now exists:
enabled oneshot `nuxel-camera-native.service` (`/usr/local/sbin/nuxel-camera-start`)
re-applies overlay + module chain at boot (active since 13:47:18 CET), superseding the
"runtime-only" note. Installed s5k-cis.ko/s10-dt-overlay.ko were built 13:45 from source
hash `3447eeb1` == git `ddbf39c8`; HEAD's newer driver changes (`8287fe41`, `3e6782ad`)
are **source-only, not deployed**, and `/lib/firmware/camera-runtime.dtbo` predates the
updated `mk_runtime_overlay.py`. Health: battery 100% Full, thermals ≤41°C, 9.2G free,
zero failed units, no pstore crashes since boot; dmesg ring wraps on SSP_MCU spam so
probe/"camera ready" logs must be re-captured via bounded first-light tooling. Build env:
native on-device tree `/root/usbc-kernel-candidate` (GCC 15.3.1 aarch64, Module.symvers);
host offline gates 14/15 pass at HEAD (`test_abi` needs Linux headers — by design). No
other agents active; dirty owner edits and untracked ONYX docs preserved. Next gate =
MISSION 02 (rebuild HEAD modules + regenerate overlay against exact ABI), then MISSION 03
(bounded rear-RAW first light via `tools/s10plus/camera-first-light.py`). See run-ledger
ONYX MISSION 01 section for full evidence. Subjective BAM-O-METER 8/10; actual test
results: verification-only mission, zero hardware writes.

### Mission 01 reconfirmation (2026-12-17 ~20:55 CET, ALREADY_VERIFIED)

Re-run of ONYX mission 01 found the audit already complete at HEAD `8750e23c`
(== origin/cs/pwn-cam-final; fetch clean). Read-only liveness probe (ssh nuxel-s10):
kernel `4.14.253-g73727632c863-dirty` (#13) still running, uptime 7h08m at 20:54 CET
(boot ~13:47 CET, consistent with the audit), `nuxel-camera-native.service` enabled,
failed units = 0, camera DT nodes present — no drift since the 20:45 audit; full
inventory not repeated per contract. PR #126 confirmed open/unmerged via gh api. Main
divergence unchanged (merge base `9cdf9990`; main +2: `8a9d0a1a` #129, `2631d400`
#135). Dirty owner edits and untracked ONYX docs preserved untouched. No concurrent
agent sessions. Next gate unchanged: MISSION 02 (rebuild HEAD modules + regenerate
runtime overlay against exact #13 ABI), then MISSION 03 bounded rear-RAW first light.

### Mission 01 re-verification #2 (2026-12-17 ~21:25 CET, ALREADY_VERIFIED)

Third execution found mission 01 already complete at HEAD `e47d10ce` (== origin; fetch
clean). Read-only liveness probe (ssh nuxel-s10, 21:23 CET): kernel #13 still running
(uptime 7h37m, boot ~13:47 CET), persistence service enabled + active/exited, failed
units = 0, camera DT nodes present, runtime-overlay blob prefix `b15248c1` unchanged —
no drift since the 20:45 audit; full inventory not repeated per contract. PR #126 OPEN/
unmerged (mergeStateStatus=DIRTY vs main's +2; rebase needed before merge, kept open per
contract). No other agents active. Next gate unchanged: MISSION 02 rebuild + overlay
regeneration against exact #13 ABI, then MISSION 03 bounded rear-RAW first light.

## 2026-12-17 12:50 CET — runtime overlay breakthrough (agent-log reconciliation)

Latest supplied run ledger supersedes the #9 baseline below. Reported live kernel #13 (Image hash prefix 82002a4f, BOOT 7565422b), original DTB abc9d45d and DTBO de3bc025 restored after fourth DTBO hang. CONFIG_OF_OVERLAY=y, FIMC_IS2=n, camera_class stub. Runtime overlay applied id=0; three native CSIS receivers bound after endpoint lanes and shared PHY mapping changes. Sensor probes fail: 2L4 0-0010, 3P9 1-002d, 3J1 2-0010 NACK; 3M3 6-002d timeout. Adapter on_i2c pinctrl now enables transactions; 26 MHz request and AF rail did not resolve failure. No successful chip ID, no physical frames, no verified application capture. 4HA native support remains open. Runtime activation is not persistent. Agent reports commits 210cef8d and d0db9552 plus ledger commit pushed. These are supplied-run observations, not a new live audit.

Next: revalidate #13 and current branch, compare exact vendor MCLK parent/gate/pin and power sequence including OIS rails, reset polarity and mux; audit shared PHY ownership, overlay lifecycle and ABI. Prioritize rear-main first light. No TWRP now; only consider a qualified owner-approved BOOT change if built-in changes are necessary. Never repeat failed DTBO experiments. Software HTTP 401 and stale Calls launchers are separate unverified userspace issues. See implementation plan for acceptance. Estimated engineering progress 63%, subjective, not a release gate.

## 2026-12-17 — fresh read-only audit; #9 running, camera activation remains NO-GO

This entry supersedes conflicting historical baselines below. **Overall PARTIAL / boot-critical work BLOCKED; zero physical frames verified.** No phone writes, module loads, camera-node opens, streaming, reboot or flash in this run.

- **LIVE_VERIFIED:** strict existing-key SSH; beyond2lte rev26; running `4.14.253-g73727632c863-dirty #9`. Full current BOOT/DTB/DTBO/RECOVERY and active FDT captured off-device using `scripts/camera_readback_host.py`, with source-before/source-after/host hashes equal. Kernel sysfs `PARTNAME` independently identifies the partitions; by-name links/lsblk labels are absent. Private evidence: `~/Nuxel-private-camera-recovery/readback-20261217T1001Z/`; diagnostics and reconciliation: sibling `audit-20261217T095947Z/`. Do not commit these directories.
- BOOT SHA256 `a408554a415e8bb12a588d67068b9a157091eeb3cb13c187da50f5fd2b58081f`, 57,671,680 bytes. Embedded raw Image SHA256 `14092ead87fc8fcfd89845611187582495c58d79f767b4acfed4f913ef4f0644` (#9). BOOT is **not** the old `3032ad40…` image. It contains an appended 383,179-byte camera FDT (`e7e91bd82efc3f33bcdf7ea0cd696ff360b317e29a2cfe01c2f694477e0dfcf5`, four native CSIS nodes); active FDT has **zero** native CSIS nodes. Exact bootloader tree-selection proof remains open.
- DTB SHA256 `abc9d45d3745866346fd94c7c04028cc2c62ade4dd274b400dbbfec0c2ef4780`; DTBO `de3bc02526c66647992a744608fdf61548823866e822a7400619d74126095c23`; each 8,388,608 bytes. RECOVERY `4cc71d6277e020cdec729b85934cfb6111e9abee8db2fbcc344aad3173335d87`, 67,633,152 bytes. Active FDT `c11ffb1be532b80689123c5de604e4cb13e757206eca591e917f8798713ac97f`, 372,657 bytes. Readback is **not** signed authorization or newly tested recovery.
- **Health NOT fully qualified:** ~10.5h uptime, load ~13, 12 D-state threads (mostly TZ workers plus other kernel workers), two failed units including a fingerprint owner-window service. These are observations, not a proven camera regression or proof every D-state kernel worker is abnormal. Battery 33%, 28.3°C; phone free space 9.4GiB, host 26GiB. No native media nodes. ADB/Heimdall available on host, but no current ADB device; physical recovery was not exercised. Owner coordination requested before live changes because other phone work may be active.

### Corrected DT evidence and tested fixes

**SOURCE_VERIFIED/OFFLINE_TESTED:** the prior claim that base phandles exhaust an 8-bit space and prove the S-Boot hang is false. Current base has **749** phandles (max 749/0x2ed), vendor overlay 216; all 216 numbers overlap before relocation. Stock `fdtoverlay(base, entry9)` succeeds, yielding 944 unique phandles (max 965). Upstream libfdt relocates overlay phandles/local references; overlapping input numbers alone do not prove a collision. See [libfdt overlay implementation](https://github.com/dgibson/dtc/blob/main/libfdt/fdt_overlay.c). S-Boot hang root cause and compatibility of rebuilt overlays remain **UNPROVEN**. The untracked `fix_sboot_compatible.py` was left untouched; its bootloader claims are not certified.

- Fixed graph gate blind spot: `samsung,sensor-module-*` platform devices are vendor FIMC owners too. Original candidate passed the old gate despite five enabled vendor modules; strengthened gate rejects it. Disable the five exact board-overlay module symbols in the symbolic camera DTS. The corrected sequential merge SHA256 is `982dbb0d9b1327c38c6335da83a0f692c076e88ffb98d2989478a72bb45a0ab1`; graph reports FIMC=0/native CSIS=3, and 2L4/3J1/3M3/3P9 I2C handoff passes. This is **not a deployable combined Samsung overlay** or sensor power/stream qualification.
- Binary FDT parser now rejects conflicting `phandle`/`linux,phandle` aliases.
- Replaced the legacy hardcoded DTBO repacker with a refusal pointing to `tools/s10plus/camera-dtbo-pack.py`. New explicit offline tool preserves full partition size, other entries, offsets, extended metadata and exact board identity; refuses overwrite, unknown nonzero trailer on changed payloads, and unsupported layouts. Current DTBO has 2,262 nonzero bytes in the first 4,000 bytes after its declared container end: do not silently discard or overwrite them. An exact unchanged-entry9 packing reproduces the full partition hash byte-for-byte, including this trailer. Changed candidate packaging remains blocked pending trailer analysis.
- Added source-only CI for boot/DT/trust, handoff and packaging regressions. Local: **52 offline-gate tests + 3 handoff tests + 10 packaging tests pass**; A52 bridge/media/frontend/portal/diagnostic suite passes. Historical portal tests do not establish standards compliance or hardware enforcement. Clean kernel compilation, modpost, live load/unload, provider/portal runtime and all physical acceptance remain unverified in this run.

### Failed gates and reproducible evidence

Commands, JSON and compiler diagnostics are retained in the private evidence directories. Initial new packer test `test_exact_noop` failed because it rounded an unchanged unaligned container total; fixed to retain total when payload fits, then all ten tests passed. First real no-op packing rejected nonzero trailer; permit byte-identical payload only, retain rejection for changed payload; real no-op now exact. Old candidate fails strengthened exclusivity; corrected candidate passes. `camera-dt-diff.py --baseline vendor-merged.dtb --candidate camera-merged.dtb` rejects 239 unapproved changes: no audited exact-property allowlist was supplied, and no blanket exception was added. Final semantic-delta/release/S-Boot gates remain open. The final corrected tree versus active-tree `dt-merge-verify.py` run rejects 518 unapproved semantic deltas (includes bootloader additions); `camera-release-gate.py` rejects the unsigned raw capture with missing mandatory signed options. These are expected fail-closed results, not release passes. Pytest also passes all 13 packaging/handoff tests; shellcheck passes the A52 runner.

Repository start `625804bb`; fetched all remotes; local `main` is stale (`122f48d1`), `origin/main=8a9d0a1a`. Inspected all 168 remote refs via path-limited history, stable patch identities and per-file comparison, including generic branch names; retained newer driver/gate code instead of wholesale old-branch merges. Private `patch-identity.json` records comparisons. Existing unrelated branch ancestry and owner edits (`pwn-cam-final.md`, untracked helper) preserved. No version/tag/merge.

### Required gates still open

| Gate | Current evidence/status |
|---|---|
| Fresh backups / boot container | LIVE_VERIFIED readbacks; OFFLINE_TESTED raw Image/header/container; recovery trial and owner-signed manifest BLOCKED |
| Exact boot DT selection / S-Boot candidate | BLOCKED: appended camera tree differs from active vendor tree; no validated activation artifact |
| Camera semantic delta / container trailer | FAILED/OPEN: exact allowlist and nonzero trailer analysis required |
| Kernel clean build / module ABI / failure paths | Historical #9 build only; fresh reproducible qualification NOT TESTED |
| Five sensors / DQBUF / processed preview | NOT VERIFIED, no native binding or physical frames |
| Controls / AF / OIS / flash / auxiliary | NOT VERIFIED; 4HA native driver absent |
| GTK / PWA / independent app still and microphone video, each lens | NOT TESTED; no recorded media PASS |
| Public portal / per-client restrictions / privacy revoke | NOT VERIFIED; existing offline tests insufficient |
| Gallery persistence / A/V sync / endurance / suspend / reboots | NOT TESTED |
| GPU/audio/phone/NFC/network regression | Full functional/owner baseline NOT TESTED |
| Release-ready packaging / fresh install / remote CI | NOT VERIFIED; new CI definition only until remote execution |

Next owner inputs: confirm maintenance/physical availability and whether concurrent phone work is active; identify existing approved camera trust registration/public key and independently verified public fingerprint (no secret contents). No request to flash is pending. Engineering must first finish boot-selection/trailer analysis, minimal rear-only DT/resource audit, semantic delta and fresh build; then present exact bytes and recovery plan for owner signature and explicit boot-critical approval. Do not retry vendor STREAMON or any historical failed DTBO.


## 2026-12-16 01:40 CET — live revalidation: running #5 (not #7), #9 built on disk; 3P9 link-freq root cause; overlay contract gaps

**Revalidated live (SSH root@10.11.12.99, uptime ~1 h):**
- Running kernel is `4.14.253-gf7194c1d15ed-dirty #5 SMP PREEMPT Tue Dec 15 22:34:47 CET 2026` (built `wicked@infranux`, GCC 15.2), **not** #7/#9. `/proc/config.gz` shows `# CONFIG_MEDIA_CONTROLLER is not set`; `lsmod` is empty. So the native camera stack cannot load on the currently running kernel; the earlier "#7 booted with modules loaded" claim does not describe the live state.
- On disk, `/root/usbc-kernel-candidate` holds a complete newer build: `Image` 45,850,632 B SHA256 `14092ead87fc8fcfd89845611187582495c58d79f767b4acfed4f913ef4f0644`, banner `4.14.253-g73727632c863-dirty #9 SMP PREEMPT Dec 15 23:54:58 CET 2026`, `.config` with `MEDIA_CONTROLLER=y`, `VIDEO_V4L2_SUBDEV_API=y`, `V4L2_FWNODE=m`, `VIDEOBUF2_DMA_CONTIG=m`, `VIDEO_S10_CAMERA=m`, `MULTIPLEXER=m`, `MUX_GPIO=m`, `VIDEO_EXYNOS_FIMC_IS2=y`; `Module.symvers` present; modules built at 23:54 (`s5k-cis.ko`, `exynos9820-csis.ko`, `ak7374.ko`, `s10-isppre-hold.ko`, `mux-core.ko`, `mux-gpio.ko`) all vermagic `4.14.253-g73727632c863-dirty` (match #9 Image). This #9 build is **not flashed** (neither the #7 nor #9 banner is running).
- Partition readback: `sda12` = `abc9d45d3745866346fd94c7c04028cc2c62ade4dd274b400dbbfec0c2ef4780` (known-good base DTB, Samsung DTH 1 entry, 239,644 B FDT), `sda13` = `de3bc02526c66647992a744608fdf61548823866e822a7400619d74126095c23` (known-good DTBO, 10 entries, entry[9] = original vendor rev26 overlay, 181,684 B FDT), `sda14` = `429386ffd238ca0a3283fda7ac4c37ecc4671fc6079ee659d75935b82aefae0f` (booted #5 image, kernel size 45,848,584 B). All three match the documented known-good set.
- Live I2C clients on standard hsi2c buses (sysfs driver links): `0-0010` S5K2L4, `1-002d` S5K3P9, `2-0010` S5K3J1, `6-002d` S5K3M3, `6-0010` S5K4HA, plus eeproms `3-0050`, `1-0051`, `8-0051`; all bound to vendor FIMC CIS drivers. Root-level vendor platform nodes `fimc-is_sensor_{2l4@20,3m3@5A,3p9@2D,3j1@10,4ha@10}` present; no native nodes (`camera_csis*`, `s5k2l4`, `isppre_clock`, `subcam_mux`) in live DT.
- Live DT = `/sys/firmware/fdt` 372,657 B = `fdtoverlay(boot-image appended DTB 376,101 B, DTBO entry9 181,684 B)` + bootloader-added `/firmware/android/fstab*`, `/firmware/android/vbmeta`, `/memory@*`, `/reserved-memory/{el2_code,el2_earlymem,kaslr}`. The boot image's appended DTB is **already the merged (base+entry9) tree** (fdtoverlay(in,entry9) is byte-identical to in). `fdtoverlay(base_dtb, entry9)` (from sda12 base) is 376,865 B, 1854 nodes, lacking the `/firmware/android/*` nodes that sda12 base has vs boot append.

**3P9 link-frequency mismatch — ROOT CAUSE RESOLVED (SOURCE_VERIFIED):**
Vendor `fimc-is-device-module-3p9.c` sets `mipi_speed = 2054` (Mbps/lane) for every mode incl. 2304x1728@60; native `exynos9820-csis.c` derives PHY speed as `div_u64(link_freq*2, 1e6)`, and the vendor PHY's Mbps/lane is `link_freq*2/1e6`, so the required link frequency is 2054/2 MHz = **1027000000 Hz** — exactly the driver's `s5k3p9_modes[0].link_freq`. Also `s5k-pclk` for 3P9 (559,619,048) matches the vendor PLL formula `(26 MHz/6 * 0xE2 / 7) * 4`. The DT's `676000000 596000000` came from the beyond1lte reference and makes `s5k_check_hwcfg` reject the endpoint (`v4l2_link_freq_to_bitmap` EINVAL). Fixed in `kernel/s10plus/dts/nuxel-camera-v4l2.dtso`: 3P9 endpoint `link-frequencies = <1027000000>`.
(2L4's DT link-frequencies 923/676 MHz match the native mode table as written; vendor 2L4 4032x3024 mode has mipi_speed 2054 → 1027 MHz, so the 2L4 4032x3024 mode[0] link_freq=923 is a candidate for later correction/qualification, but DT and driver agree today so hwcfg passes.)

**Overlay application semantics (OFFLINE_TESTED):** `dtc -@` compiles the dtso to a `__fixups__` overlay whose regulator fixups (`__ldo4_reg`, `_ldo6_reg`, `_buck2_reg`, ...) do not exist in the base DTB `__symbols__` (sda12 has none for regulators; those nodes come from entry9). `fdtoverlay(base-fdt, camera-overlay)` fails `FDT_ERR_NOTFOUND`; `fdtoverlay(boot-appended-merged, camera-overlay)` succeeds, then `fdtoverlay(that, vendor entry9)` also succeeds (camera nodes survive 4× CSIS). This proves an overlay-only activation must be applied against the **merged** tree (i.e. as merged entry9 content or into the boot image appended DTB), not against the sda12 base alone. Also, the vendor entry9 itself uses `target-path = "/"` in 9 fragments (incl. `fragment@camera`), so the Session-7 "target-path unsupported" diagnosis was wrong; the rejected merged overlay must have failed for another reason (duplicate phandle/re-numbering in the ad-hoc merge), to be re-tested carefully.

**Remaining native DT/driver contract gaps (all still OPEN, NOT activated):**
1. CSIS clocks in the staged dtso point at a fabricated `isppre_clock` (`samsung,exynos9820-isppre-clock-test`, no driver exists) and `&exynos_dm` (not a clock provider). Real CMU is `samsung,exynos9820-clock` (phandle 2) with `CIS_CLK0..4` = ids 157..161 and `MUX_CIS_CLK0..4` = 151..155, `GATE_IS_ISPPRE_CSIS0..3` = 381..384, `UMUX_CLKCMU_ISPPRE_BUS` = 380. CSIS driver names "csis","dma","mmu","bus" must be re-bound to real CMU clocks.
2. `s5k-cis.c` reads pinctrl states "default"/"camera-on" from `client->adapter->dev.parent`, but the vendor adapter (`hsi2c_0` etc.) has states `default`, `on_i2c`, `off_i2c`, and the sensor MCLK pin states (`sensor-mclk0-out`/`sensor-mclk0-fn`) live on the sensor-module child (`pinctrl-0/1/2`). Driver must use the child states for MCLK pin muxing and the adapter `on_i2c`/`off_i2c` for I2C pinmux (or a compat fallback).
3. CSIS `samsung,phy`, `pmu-phy-offset`, `phy-reset-bit`, CSIS `reg` windows and interrupts must be cross-checked against the vendor `fimc_is_sensor*`/`dphy_*` nodes on the live tree before enable (dtso values are from the s10-linux beyond1lte reference).
4. Vendor/native exclusivity: overlay disables `&fimc_is` + `&fimc_is_sensor0..5`; must also ensure vendor CIS i2c drivers do not bind the same 7-bit clients (compatible replaced on the exact vendor child nodes via `fimc-is-2l4@10` etc. — the current dtso edits the same child names, ok) — verify post-boot that native driver claims them.
5. 4HA remains `status = "disabled"`; no native 4HA driver exist.

**Gate status:** `test-camera-handoff.py` 3/3 and `test-camera-offline-gates.py` 51/51 pass locally after the 3P9 dtso edit; `camera-stage-kernel.py` config delta gate passes. No boot-critical change made, no flash, no owner action requested yet: a TWRP session will be needed to flash the #9 BOOT (camera kernel) and, if the DT activation is done via DTBO/entry9, the modified DTBO (or a BOOT with the camera overlay merged into its appended DTB). This session did not reach native sensor probe, binding, first frame, ISP, PipeWire/portal, app or acceptance work.

## SUPERSEDED (2026-12-15 23:28 CET): kernel #7 recorded as running



**LIVE_VERIFIED from agent ledger, not first light:** `52d06fcd` contains the successful BOOT-only trial and evidence. Main `9cdf9990` (v0.9.80-beta) is an ancestor, 0 behind. The candidate BOOT image SHA256 `1c7899a114f9c9afd8bfb22d3175be84cddea7e8762f26c022b683dab7490c15` matched the image-length readback before reboot. Known-good DTB and DTBO were left untouched. Kernel #7 booted, SSH recovered, five camera modules loaded; no reported panic/oops/IOMMU fault during ~8 minutes, services and devices present. Full subsystem functional regression is not yet demonstrated. Final in-OS `dd` output was the SHA256 of empty input (invalid readback), not additional evidence. Re-measure using verified by-name device and exact byte count; retain rollback. No physical frame, native sensor binding, or independent camera capture yet. The earlier BUILT/not booted section below is historical.

Agent commits `5f85060f`, `a8bfa8cb`, `b333623a`, `52d06fcd` correct GPIO mapping/mux, document successful boot, add 3P9 vtio, and append evidence. 51 existing offline gate tests + 3 handoff tests passed in that run; these do not certify new changes or merged DT acceptance. 3P9 reset gpg0/3, shared mux gpg4/3, OIS reset gpg0/6, 4HA disabled pending driver. Current 3P9 vtio binding is present, superseding the earlier missing-rail note. Host disk had ~14 GiB free; phone earlier ~9.4 GiB; recheck before work. USB-C attachment contained startup only; no new camera or USB-C functional evidence.

### New offline source preparation

- Implement 2L4 model retention voltage 1,025,000 uV in power-on before regulator enable; regulator failure aborts and unwinds. Source: recorded vendor NORMAL ON/HW INIT SET_PIN_VOLTAGE for dedicated VDDD_RET_1.0V_CAM. Do not equate this with the complete rail sequence: AF/OIS and conditional rails, MCLK and pin timing, off sequencing, shared ownership remain open.
- Require GPIOLIB and select MUX_GPIO alongside MULTIPLEXER; pinned downstream drivers/mux/Kconfig confirms GPIO provider separate from mux core. Extend opt-in build and config delta verification; retain built-in dependencies and test missing/downgraded provider. Native #7 currently loads mux-core; do not assume mux-gpio is built/installed. Rebuild/install the provider and updated modules from exact #7 kernel provenance, with verified ABI, before activating DT. New changes are source-only here, not compiled or hardware-tested.
- Remaining independently identified blocker: s5k3p9_modes specifies link_freq=1027000000, while overlay lists 676000000/596000000. `s5k_check_hwcfg` validates endpoint frequency against model; reconcile PLL/setfile, link-frequency DDR semantics, actual lane rate and CSIS settle before enabling 3P9. Do not guess which value is correct. Parent adapter currently requests default/camera-on; vendor on_i2c/off_i2c and separate child MCLK pinctrl must be reconciled, including shared MCLK0; do not patch blind. New gpio-mux requires exclusive shared controller, not raw GPIO competing with other owners. Prepare rear 2L4-only DT first, all unqualified native nodes disabled, verify full merged tree and exact Samsung container entry[9] before any flash.

### Current decision

GO for SSH-based build, module updates, read-only mapping, offline DT merge and userspace preparation. NO-GO for repeating BOOT-only flash, unqualified DTBO activation, simultaneous vendor/native ownership, or vendor STREAMON replay. Expect one further TWRP session for DTBO if no safe supported runtime activation exists; more possible if bootloader or hardware faults. No claim of 100% until real image plus synchronized A/V from Nuxel GTK/PWA and independently installed standard GTK/Flatpak client, privacy, endurance, reboots, full regressions. Engineering estimate 72%, not measured acceptance. PR #126 remains draft.

## 2026-12-15 continuation — authoritative correction and next gates

**Status: BUILT, not booted; zero physical frames.** Agent log and run ledger record a healthy #6 kernel `4.14.253-g73727632c863-dirty`, readback-matched BOOT/DTB/DTBO, and a successful #7 Image build (45,850,632 bytes; SHA256 `1e6ee31ea886c1c519ecdc0a79c82b9b63ff93eed1bbee60e0f02a3dd574590b`) with native modules CSIS, S5K, AK7374, ISP-pre hold and mux-core. Effective additions: MEDIA_CONTROLLER=y, VIDEO_V4L2_SUBDEV_API=y, V4L2_FWNODE=m, VIDEOBUF2_DMA_CONTIG=m, VIDEO_S10_CAMERA=m, MULTIPLEXER=m. Kconfig select MULTIPLEXER fixed by 9e2a8a7a. #7 is NOT flashed and is NOT first light; source tree dirty provenance and package/signature/readback gates are still required. 9.4 GiB free at last check. Probe /dev/video101 returned SENSOR_BOUND (frames=0); /dev/video131 returned FORMAT_UNCOMMITTED (frames=0), so no STREAMON. Vendor probe logs show 3M3/3P9/4HA probe messages, not proof of all chip IDs or frames.

**Major root-cause correction:** the previous ledger confused Samsung root-level sensor-module platform nodes (logical channel and historical unit-address names, no reg) with the actual CIS I2C device nodes. The exact rev-26 board source at Linux4/android_kernel_samsung_exynos9820 pinned commit f7194c1d15eded1c2a1a4dc63825b26103435cc0, arch/arm64/boot/dts/samsung/exynos9820-beyond2lte_eur_open_26.dts, lines 3487–3730 and fixups 8192–8204, explicitly contains the following standard I2C children:

| Sensor | Role | Vendor fragment / target | Actual I2C child and 7-bit reg | Logical sensor_i2c_ch |
|---|---|---|---|---|
| 2L4 | rear main | 18 / hsi2c_0 | fimc-is-2l4@10 / 0x10 | 0 |
| 3P9 | ultrawide | 20 / hsi2c_1 | fimc-is-3p9@2D / 0x2d | 4 |
| 3J1 | front main | 21 / hsi2c_2 | fimc-is-3j1@10 / 0x10 | 4 |
| 3M3 | tele | 23 / hsi2c_19 | fimc-is-3m3@2D / 0x2d | 2 |
| 4HA | front auxiliary | 23 / hsi2c_19 | fimc-is-4ha@10 / 0x10 | 2 |

Source: https://github.com/Linux4/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/arch/arm64/boot/dts/samsung/exynos9820-beyond2lte_eur_open_26.dts#L3487-L3730 ; target fixups same file #L8192-L8204. Each of five vendor drivers under drivers/media/platform/exynos/fimc-is2/sensor/module_framework/cis/fimc-is-cis-{2l4,3m3,3p9,3j1,4ha}.c registers a struct i2c_driver; CIS stores struct i2c_client. Example 2L4 lines 3720,3797,3984,3995,4010. This source proves the software model is standard Linux I2C; verify actual sysfs parent and bound driver on this handset. Do not equate root-level @20/@5A with 7-bit reg, or substitute charger buses hsi2c_45/46. No evidence currently justifies a new proprietary FIMC I2C transport.

**Actual defects and new offline fixes:** staged native DTS originally created differently named sensor@ nodes at addresses already occupied by vendor CIS nodes. Retarget those four nodes by exact vendor child name, so board-overlay composition updates existing nodes rather than creating duplicate I2C clients. Requires applying to the exact board overlay/merged tree, not standalone base-only overlay. No native 4HA driver yet; do not advertise IR, do not claim physical depth functionality. A new read-only camera-i2c-handoff.py checks the vendor baseline/candidate path, reg, compatible and exclusivity, explicit required supply phandles, reset and mux resource presence, and parent pinctrl contract. This is a supplemental gate, not hardware proof or a replacement for existing binary DT and signed flash checks. Existing candidate is expected to FAIL because supply phandles, mux-controls and adapter pin states are still missing. Resolve those from vendor sensor-module power sequences and exact-board regulator/clock topology, not guesses or dummy supplies. Native driver currently asks pinctrl on adapter parent for default/camera-on; vendor bus has default/on_i2c/off_i2c and child MCLK pin states are a separate contract. Audit native driver ownership/clock/reset polarity (vendor gpio_reset is a legacy integer GPIO property, not standard descriptor polarity). Vendor sensor modules, CIS and actuator clients must not own native resources concurrently. Stock FIMC-only baseline remains rollback.

**Boot plan:** qualify the new camera-enabled kernel with stock DT and native modules inactive first. Reconcile all source/config differences including current main sensor changes and preserve GPU/USB/NFC/SSP/audio; rebuild after changes. Then design and qualify minimal active board-overlay changes, preserving DT_TABLE metadata and all other entries. Prefer BOOT-only first and separately qualified DT activation; no old no-op DTBO, raw replacement base DTB, or blind combined flash. 1–2 planned TWRP sessions, more if hardware debugging demands, not a promise. No flash until current rollback backup, exact readback, signed manifests and owner gate are satisfied.

**End-to-end gate remains open:** libcamera/soft ISP, PipeWire policy, portal, GTK/PWA app, independent Snapshot via Software, physical photo plus synchronized intelligible mic audio video, and reboot/endurance/regression remain unverified. Treat any percentage as engineering estimate only; no physical camera capture has passed.

### Additional source-backed power preparation (same continuation)
Vendor module NORMAL ON/OFF sequences independently prove physical low = reset asserted, high = deasserted for all four RGB sensors. Native driver uses logical 1 = asserted, so former flags 0 inverted the sequence. Corrected four reset polarity cells; native driver now requires explicit available supply phandles and active-low reset before driving output, preventing a dummy-supply power-up. Supplemental gate and synthetic test reject active-high reset. Bound six direct 2L4 CIS supply names to actual rev26 board symbols (__ldo4/6/5/1/3/2_reg, corresponding to VDDD_RET_1.0V_CAM, VDDA_2.8V_CAM, VDDA_2.4V_CAM, VDDD_1.0V_CAM, VDDIO_1.8V_CAM, VDDQ_1.1V_CAM). Added direct 3M3/3P9/3J1 regulator links; these are not complete power contracts. Conditional rails (3P9 vtio, 3M3 power_seq_id=1 shared front-sub and CAM I/O, OIS/AF, 2L4 retention voltage, 3J1 power_seq_id and optional TOF), exact reset GPIO controller for 3P9, shared pin mux and pinctrl/clock timing remain mandatory to resolve before activation. In particular vendor source asks for 2L4 retention voltage 1,025,000 uV; do not assume default voltage correct. Never drive an unresolved GPIO. Source: pinned Linux4 vendor modules drivers/media/platform/exynos/fimc-is2/sensor/module_framework/modules/fimc-is-device-module-{2l4,3m3,3p9,3j1}.c (normal-on sequences ~270–301, 188–227, 216–235, 269–290 respectively) and board DTS symbols 8031–8069. Source-only changes are NOT rebuilt or tested on phone; #7 is historical prior to these changes. Run all tests locally before flash.

## Historical starting-state audit (2026-12-13; superseded where newer evidence differs)

Snapshot: 2026-12-13; repository illdynamics/nuxel; base main 122f48d1cfc6ac2787bf14fdcdfb71334e24bf6f (v0.9.73-beta, PR #125). Target SM-G975F beyond2lte, Exynos9820, board rev 26 historically; downstream 4.14.253. Current running phone identity must be measured again. This is a repository/static audit, not a live-device or compiled certification. Historical reports are labelled as such. No physical frame is verified by this preparation. No flash, partition write, test capture or software installation performed here.

## Branch provenance

GitHub branch list pages 1–2 and camera-name search returned cs/cam, ds/cam, feat/cam and nuxel/r27-camera-gallery. The only open PR at audit time was #123, release/v0.9.71-beta, not camera. Compared branch change lists against main, then actual tree/blob identities for cs/cam and ds/cam (merge base 4b4e1702e5800cfad7fa145c738eb5c2a8947c1a).

| Ref | Tip | Ahead/behind main | Disposition |
|---|---|---|---|
| cs/cam | 21a56e40df095c0c5de836b90d3477e763a736e9 | 13/474 | Camera prompts, signed-artifact tooling, generated register tables, DT fixtures, readback script and gates already byte-identical in main. Keep newer main SSP patch; exclude unrelated SSP, NFC, fingerprint, modem and removed key.md. |
| ds/cam | 63e6d0792ecce0de4e7d338d1a70db93cf1066fa | 7/474 | Main already has capture probes, architecture, reference docs and tables. Main has more advanced compat port, Kconfig, hold driver, config and Session 7 recovery log; do not revert to modern upstream API driver snapshots. Recover unique cam-report.md as historical source evidence. |
| feat/cam | 414f0b9bb7f7f173dd2d0a353e2f071a5dc4fd36 | 1/477 | Only README trailing blank-line removal; nothing to import. |
| nuxel/r27-camera-gallery | compare ref | 2/683 | Only PROMPT-R27.md; an explicitly unexecuted v0.6.0-era brief, archived as historical reference, superseded by this plan. |

No whole-branch merges: they would bring old code and unrelated changes. Two old upstream research gitlinks omitted because main lacks them and no reproducible submodule mapping was established; use pinned upstream sources in pwn/VERIFIED_PUBLIC_REFERENCES.md and CAMERA_IMPLEMENTATION_LOG.md. Do not recover key.md or accidental shell-output files. Other branches were enumerated by name, not exhaustively diffed one by one; agent must inspect any outstanding camera-related commits hidden under generic refs before claiming total coverage.

## Evidence chronology

* A52 (Oct 22): APPLICATION_READY_HARDWARE_BLOCKED; gallery, permission/store APIs, PWA and GTK UI exist. Offline test claims in docs/a52-camera/FINAL-STATUS.md are historical only.
* Nov 20 vendor FIMC-IS2: eight DTK9 blobs reported hash-matched at /system/vendor/firmware and /usr/lib/firmware. Direct filp_open of vendor path bypassed patch 0022 request_binary fallback. SAK2L4 rev 0xA102, OIS and AK737x init reported. ION camera_heap id 5 DMABUF accepted four two-plane buffers, and private S_SENSOR_SIZE unlocked 2016x1512 SBGGR10 S_FMT. Sensor STREAMON then caused watchdog panic; no DQBUF. Do not replay old capture3 or leader probes with streaming enabled. Evidence: cam-report.md and pwn/CAMERA_IMPLEMENTATION_LOG.md, CAMERA_LIVE_ACCEPTANCE.md. Vendor firmware hash identity is not executable DDK ABI validation; old report's 3j1/4ha hash duplication needs provenance investigation, not an automatic change.
* Strategy B: butztill/s10-linux reference d8135b2465b3 (beyond1lte, not exact phone); gangg111/S10Plus_Linux b194b70acf90 topology reference only, Android runtime rejected. Main now contains ported CSIS, S5K, AK7374, s10-isppre-hold, s10-compat.h, Kconfig and Makefile. Old Nov 21 audit saying they are missing is superseded by source inventory, not by live success.
* Session 7 in main implementation log: new BOOT + merged DTBO returned to recovery with no pstore. Suspected root target-path="/" fragment unsupported; not definitively proved. With original DTBO, candidate kernel booted then ABOX panicked ~37.9s. Later source analysis attributed ABOX/NFC faults to omitted Nuxel patches 0004 and 0007, rather than compiler version. Historical rebuilt patched kernel Image 45,848,584 bytes with media config and camera modules reported built. Triple partition replacement (base DTB + no-op DTBO + BOOT) led to hard hang/no USB; no native capture. These are previous incidents, NOT today's live state. Do not apply those old images or assume their partition mapping. Current recovery and original active DT provenance are mandatory.

## Source inventory and remaining gates

| Layer | Present in main | Assessment |
|---|---|---|
| Sensor register tables | pwn/camera-tables-src, camera-tables-out, s5k-firmware-out, drivers/s10-camera-v4l2/s5k-fw*.h | Four generated runtime containers exist. Reproduce pinned GPL inputs, check hashes, package in exact request_firmware path. No physical validation. |
| Camera kernel | drivers/s10-camera-v4l2/{exynos9820-csis.c,s5k-cis.c,ak7374.c,s10-isppre-hold.c,s10-compat.h,Kconfig,Makefile} | Port is staged; compat and old API changes exist, not equivalent to current-kernel build or successful streaming. |
| Kernel build | kernel/s10plus/build-kernel.sh, configs/nuxel-camera-v4l2.fragment | Default build script uses nuxel-drm-kbase.fragment and supports a single override; camera config not default. Must combine capabilities without replacing GPU/NFC/SSP/network/audio config, wire driver into pinned kernel and verify .config/module ABI. |
| Device tree | kernel/s10plus/dts/nuxel-camera-v4l2.dtso and merged/beyond2lte_eur_open_26-camera-merged.dts | Four CSIS/sensor links, FIMC disable entries, fragment@100 target-path="/", test hold/clock compatibles. Existing candidate is unsafe to flash unchanged. Check clocks/PM domains/PHY/reset/pinctrl/I2C/lanes/DMA/SysMMU ownership and exact board variants. |
| Boot and trust | tools/s10plus/{camera-dt-gate.py,camera-dt-diff.py,camera-release-gate.py,verify-boot-image.py,dt_graph.py,fdt_binary.py}; scripts/camera_readback_host.py, owner_init_camera_trust.sh, owner_sign_camera_manifest.sh; test-camera-offline-gates.py | Use existing fail-closed gates; verify current key, signed manifest, candidate and readback. Never sign for owner or use template as signed proof. |
| Sensor coverage | configs/nuxel/camera/camera.json and older vendor log | Rear-main S5K2L4, tele S5K3M3, ultrawide S5K3P9, front-main S5K3J1, front depth vendor name 4HA vs policy s5k4h7/front_ir. Four native drivers' sensor data sets, depth not implemented/proven; resolve exact identity and role. |
| ISP | raw Bayer native CSIS path | Need pinned libcamera pipeline/soft ISP and sensor tuning for usable RGB/YUV, AE/AWB/AF, orientation and calibration. No proof of first light. |
| PipeWire/WirePlumber | configs/s10plus/wireplumber/99-nuxel-no-v4l2.conf | Intentionally disables hardware.video-capture because Samsung MFC opens blocked in firmware load/D state, stalling audio policy. Do not globally re-enable monitor until safe enumeration/filtering or isolated camera provider proven. |
| Private broker | shell/nuxel-camera-portal/nuxel_camera_portal.py | Selects private FIMC nodes (first discovered or explicit), generic v4l2src mmap, fixed 1440x1080 YUYV, no RAW10-to-ISP integration. Pipeline PLAYING/node ID does not prove physical frames. Synthetic path VM-only. |
| Public portal integration | shell/nuxel-camera-portal/nuxel_camera_portal_impl.py, .portal, service, configs/nuxel/portals.conf | Wrong assumption: separate impl Camera backend takes public portal-like methods. Public XDG camera is managed by xdg-desktop-portal with PipeWire restricted connection and access-dialog/permission store. Existing implementation opens socket via os.open (invalid), checks FIMC + socket existence, queries CameraStatus.permission absent in bridge, has test env bypass and permissive fallback. Must reconcile actual installed upstream XML/ABI, enforce global and app policy, never expose unrestricted PipeWire FD. |
| Bridge | services/nuxel-bridge/src/bridge.py ~3312 onward | capture_verified hardcoded false; node enumeration from topology snapshot not frame proof. CameraStatus lacks permission field; CheckPermission(app_id, camera:capture) is canonical bridge method. CameraCapture stores caller bytes, not a hardware test. Native capture acquisition and runtime indicator missing. |
| Nuxel GTK | shell/nuxel-camera-native/nuxel_camera_native.py | Gtk4 viewfinder gated on capture_verified and PipeWire node; retry/photos/close actions; no complete shutter/recording UX or capture lifecycle evidence. |
| Nuxel PWA | pwa/nuxel-apps/camera-gallery/js/camera.js, Photos PWA | getUserMedia/MediaRecorder and bridge store exist; validate actual WebKit media source, secure context, device selection, audio capture, playback. |
| Reference apps | GNOME Camera/Snapshot org.gnome.Snapshot from Flathub or Fedora Software | Not installed/tested in this session. Independent app required; actual audio stream must be verified, not assumed from app marketing. |
| Release | v0.9.73-beta base | PR #125 repaired live payload for missing built fimc probe binary and source-only mapping. Rebuild source, avoid stale tracked probe executables and protect current release workflow. |

## Offline changes in this branch

1. Preserve ds/cam's unique historical cam-report.md and archive R27 prompt. Preserve main's newer implementation log and driver source.
2. Fix s10-compat.h media remote-pad lookup: destination entity can hold backlink for sensor->CSIS, so skipping backlinks can falsely return -ENOLINK on the sink. Only enabled links with the exact pad match are eligible. Move include guard end after final helpers to prevent repeated definitions.
3. Bridge camera storage and status fail closed when privacy provider is unavailable/throws; add regression cases for absent and throwing provider. This is a policy/store fix, not sensor acquisition enforcement. Kernel and portal capture enforcement still requires implementation.
4. This state report and final agent implementation plan.

No local compilation or test execution through the GitHub connector. All code edits are static candidates to build and test before use. Current live boot, native CSI registration, buffer IRQs, first frame, ISP, real preview, JPEG, video/audio, third-party camera interoperability, reboot and stress gates remain NOT VERIFIED. Do not report a percentage or a green camera status based on code presence.

## Go/no-go

GO for offline code/build, read-only live baseline and recovery planning. NO-GO for unqualified boot/DT/DTBO writes, vendor STREAMON, automatic scanning of private video nodes, insecure portal FD forwarding, or declaring CAMERA_FULLY_FUNCTIONAL. See pwn-cam-final-implementation-plan.md for ordered closure and evidence.

## 2026-12-15 TWRP session — BOOT kernel flashed, authoritative rev-26 evidence gathered

**CAMERA KERNEL #7 BOOTED.** Flashed `nuxel-boot-camera-7.img` (SHA256 1c7899a114...) to sda14 (BOOT-only; known-good sda12 dtb abc9d45d... and sda13 dtbo de3bc025... UNCHANGED). Readback matched before reboot. Device boots:
`Linux WIN-CLIENT 4.14.253-g73727632c863-dirty #7 SMP PREEMPT Dec 15 20:15 CET 2026 aarch64`, bootloader G975FXXSEFUL1, revision 26. ZeroTier SSH restored. Existing Nuxel functionality VERIFIED preserved: phoc compositor, pipewire/pipewire-pulse/wireplumber, flatpak-portal, GPU card0+renderD128, DRM, SSP (/dev/ssp_sensorhub+data_injection), USB-C typec port0, no failed systemd units. NFC probe retry (-110 CORE_RESET) is the pre-existing Nuxel sequence, not a camera regression.

**Modules rebuilt natively with fixed s5k-cis.c** (setfile hash 79bfd60d... == repo). s5k-cis.ko 324,560 B (reset-polarity + explicit-supply fixes), exynos9820-csis.ko 425,264 B, ak7374.ko, s10-isppre-hold.ko, mux-core.ko installed to /lib/modules/4.14.253-g73727632c863-dirty/ and depmod. All load cleanly with correct deps (videobuf2_dma_contig, v4l2_fwnode, mux_core). Native drivers do NOT bind: live DT uses `samsung,sensor-module-2l4/3m3/3p9/3j1/4ha` (vendor platform) + vendor FIMC CIS compatibles, not `samsung,s5k*`/`exynos9820-csis`. DT overlay activation (next phase) is the remaining binding gate; still NO-GO.

**Authoritative live rev-26 GPIO/regulator evidence (read-only /proc/device-tree + vendor module source):**

GPIO controller phandle resolution (phandle -> pinctrl): 0x96=gpg2, 0x2f4=gpg0, 0x1a3=gpc1(MCLK), 0x8b=gpg3, 0x17b=gpg4. Sensor contract:
- 2L4: reset gpg2/6, ois_reset gpg0/6, mclk gpc1/4. CORRECT already.
- 3M3: reset gpg3/0, subcam_sel gpg4/3, ois_reset gpg0/6, mclk gpc1/4, power_seq_id=1.
- 3P9: reset **gpg0/3** (was wrongly gpg4/3 in overlay), mclk gpc1/7.
- 3J1: reset gpg2/5, subcam_sel gpg4/3, mclk gpc1/5.
- 4HA: reset gpg2/3, mclk gpc1/5.

Overlay fixes applied (commit 5f85060f): 3P9 reset gpg4->gpg0 pin3; added OIS reset gpg0/6 to 2L4+3M3; replaced raw subcam-sel-gpios (never read by driver) with mux-controls + `gpio-mux` node on gpg4/3 (matches driver`s devm_mux_control_get); added disabled 4HA node (depth/aux role, not IR).

Regulator map (DTBO symbols -> board rail): s2mpb03 -> 2L4 (__ldo{1..6}_reg = core/vddq/iovdd/retention/avdd24/avdd28). All six 2L4 supplies in overlay are CORRECT. s2mpb02 -> 3P9 pre=_buck2_reg, avdd=_ldo15_reg(VDDA_2.8V_WIDESUB), dvdd=_ldo4_reg(VDDD_1.05V_WIDESUB), iovdd=_ldo8_reg(VDDIO_1.8V_WIDESUB), **vtio=_ldo6_reg(VDDIO_1.8V_VT) — STILL MISSING in overlay** (must add before 3P9 activation). 2L4 retention = s2mpb03-ldo4 VDDD_RET_1.0V_CAM, vendor SET_PIN_VOLTAGE 1,025,000 uV (min 0.7V/max 1.025V) — confirmed; driver does not yet program the retention voltage, only 1.025V via vendor sequence.

REMAINING for native first light (NOT done, NOT flashed): add 3P9 vtio=_ldo6_reg; program 2L4 retention 1.025V; reconcile shared VDDIO_1.8V_VT (3P9 vtio == 3J1 iovdd == shared front rail) with shared refcounts; reconcile OIS/AF rails (VDDAF_COMMON_CAM, VDD_VM_2.8V_OIS, VDDD_1.8V_OIS) with AK7374 ownership; complete DT overlay merge against entry[9] and prove S-Boot acceptance (the historical hard-hang); then libcamera/ISP, PipeWire policy, portal permissions, GTK/PWA/independent app, physical A/V acceptance, endurance, 3 reboots. All still PARTIAL/NO-GO.

## 2026-12-17 21:35–21:50 CET — ONYX mission 01 re-run #3 (read-only baseline, HEAD `8efc8668`)

Status **ALREADY_VERIFIED** (original PASS recorded at `8750e23c`). No hardware changes.

- Live kernel still **#13** `4.14.253-g73727632c863-dirty` (built 12:05:15 CET); boot ~13:47
  CET (uptime 7h52). Model `/proc/device-tree/model` = "Samsung BEYOND2LTE EUR OPEN 26 board
  based on EXYNOS9820" => SM-G975F rev26. Config: OF_OVERLAY=y, VIDEO_S10_CAMERA=m,
  MULTIPLEXER=m, MUX_GPIO=m.
- Module ABI verified live: vermagic `4.14.253-g73727632c863-dirty … aarch64` matches the
  running kernel; s5k_cis / exynos9820_csis / ak7374 / s10_dt_overlay initstate=live.
- Runtime overlay applied and unchanged (`camera-runtime.dtbo` sha256 `b15248c1…`); DT nodes
  camera-csis@1703/1704/1705/1709, camera-isppre-hold, subcam-mux present. Persistence unit
  `nuxel-camera-native.service` enabled + active (oneshot, RemainAfterExit=yes).
- **Correction:** the on-device build tree has NO `kernel/release`; exact ABI proof is
  `include/generated/utsrelease.h` = `4.14.253-g73727632c863-dirty`, Module.symvers present,
  GCC 15.3.1 (Red Hat) aarch64 at `/root/usbc-kernel-candidate`.
- **Correction:** all three deployed camera sources predate HEAD — s5k-cis.c `3447eeb1` vs
  `44d6c5d2`, exynos9820-csis.c `b0fdea70` vs `eff73f26`, s10-dt-overlay.c `003b2896` vs
  `009cd0e2`. Mission 02 rebuild is therefore still fully pending, not partially deployed.
- **Correction:** sensor bindings (0-0010 S5K2L4, 1-002d S5K3P9, 2-0010 S5K3J1 -> s5k-cis;
  6-002d S5K3M3 still unbound) have **no proven bind time**: dmesg ring (8577 lines) contains
  no camera lines at all (max77705 CCIC + SPI clock spam), and sysfs attribute mtimes refresh
  on read, giving contradictory values. Whether bindings survive reboot is UNRESOLVED —
  `nuxel-camera-start` only modprobes and never binds an i2c device explicitly.
- V4L2: video0/1/2 = `exynos9820-csis capture`; coexisting in-kernel Exynos nodes (s5p-mfc,
  exynos-jpeg, camerapp-gdc:m2m, exynos5-scaler:m2m). Still **no /dev/media\*** nodes.
- Health: battery 100% Full; thermal BIG 43 C; rootfs 92% used (**9.2G free**); pstore has no
  crash entries; failed units = 0; load average ~13 (elevated, unexplained — flagged).
- Host gates re-run fresh at HEAD: `tools/s10plus/tests/test-camera-{handoff,runtime,first-light}.py`
  => **14 passed / 1 failed**; the failure is `test_abi` (`linux/videodev2.h` missing on macOS,
  Linux-only by design). Not a regression.
- Repo: HEAD == origin/cs/pwn-cam-final; merge base with main `9cdf9990`, main +2 (#129 nfc,
  #135 btaudio), branch +33 unique. PR #126 open/unmerged (draft). Dirty work preserved.

Next gate: MISSION 02 rebuild all three modules from HEAD against the exact #13 ABI and
regenerate the runtime overlay; then MISSION 03 bounded rear-RAW first light. Reboots since
handoff: 1 (prior session). Flashes this mission: 0. Camera remains PARTIAL — no frame, no
DQBUF, no preview proven.

## ONYX MISSION 02 — DFTMUX module build and qualification (2026-12-17, PASS)

Prerequisite: MISSION 01 ALREADY_VERIFIED. HEAD `6c74bd6b` == origin/cs/pwn-cam-final; main +2 /
branch +34 unique; PR #126 OPEN, unmerged, draft, mergeStateStatus=DIRTY. Dirty work preserved.

**Build is now DONE and qualified (offline).** The three divergent modules were rebuilt on device from
HEAD against the exact #13 ABI (`utsrelease.h` = `4.14.253-g73727632c863-dirty`, native gcc 15.3.1):

- s5k-cis.ko `b587968b…` (334992 B, depends mux-core,v4l2-fwnode)
- exynos9820-csis.ko `5ef47b24…` (427376 B, depends videobuf2-dma-contig,v4l2-fwnode)
- s10-dt-overlay.ko `56d560ca…` (64272 B, no deps); ak7374 `30e7dee9`, s10-isppre-hold `45bb0da1` rebuilt too.

All five vermagic == running kernel; **0 unresolved symbols** vs Module.symvers (10758 exports);
build log has 0 errors (only benign `clamp()` `-Wcompare-distinct-pointer-types` at csis.c:949).

**Build blocker resolved and recorded.** kbuild defaults OBJDUMP/LD to a missing Android toolchain
(`./toolchain/gcc-cfp/.../aarch64-linux-android-{objdump,ld}`) → `Error 127` at modpost. Working
invocation: `make -C /root/usbc-kernel-candidate M=<cam dir> CC=gcc LD=ld OBJDUMP=objdump NM=nm AR=ar
STRIP=strip modules`.

**Provenance (content-based) of the previously installed set:** old s5k-cis.ko (`8a3b9fb1`) carried the
ddbf39c8-era *optional* `"no mclk-mux"` string, not HEAD's required variant → it predated
`8287fe41`/`3e6782ad`. Staged Makefile was also the old unconditional one. Now replaced in the build tree;
**live modules are still the old ones (no deployment)**.

**Mapping verified against the live tree:** 2L4/3M3 → CIS_CLK0 **157** + DFTMUX **151** (mux 0);
3P9 → 160+154 (mux 3); front 3J1/4HA → 158+152 (mux 1). Rear main 157/151 at 26 MHz confirmed in code.

**Overlays regenerated** from HEAD dtso (`d1dd2a1c`) + `mk_runtime_overlay.py` (`d6fafc1b`) against the
verified clean base `/sys/firmware/fdt`: all-sensor `/root/cam-m02-runtime.dtbo` (`f7d0fbaa…`, 13060 B)
and **rear-only** `/root/cam-m02-runtime-rear.dtbo` (`5bf9e6e9…`, 13064 B, front main 3J1 disabled).
Both pass magic + `fdt_totalsize == size` + `__symbols__`; `fdtoverlay` merge yields all six required
paths. Deployed blob `b15248c1…` untouched.

**Tests:** host pytest (handoff/runtime/first-light/dtbo-pack) = **24 passed, 1 failed**; the failure is
the Linux-only `test_abi`, which was re-run natively on device against #13 uapi headers => PASS
(**effective 25/25**).

Next gate: MISSION 03 bounded rear-RAW first light. It requires a **clean boot** (overlay apply refuses
a tree that already has camera nodes), so swapping the rebuilt modules + rear-only blob needs an
owner-coordinated reboot; backups for rollback are at `/root/cam-m02-backup-20261217/`. Reboots this
mission: 0. Flashes: 0. Hardware writes: 0. Camera remains PARTIAL — no frame, no DQBUF, no preview.

## ONYX MISSION 02 re-verification (2026-12-18 ~00:05–00:10 CET) — ALREADY_VERIFIED at d0d34fe2

Mission 02 was already completed (`d0d34fe2`); this run verified zero drift instead of repeating it.
HEAD `775640ae` == origin/cs/pwn-cam-final; PR #126 open/unmerged. No driver source changed after
`3e6782ad`, so HEAD is the current equivalent of ddbf39c8/8287fe41/3e6782ad; HEAD source sha256
prefixes match the mission-02 staged values (s5k-cis.c `44d6c5d2`, exynos9820-csis.c `eff73f26`,
s10-dt-overlay.c `009cd0e2`). Mapping reconfirmed from HEAD: rear main 2L4/3M3 = CIS_CLK0 **157** +
DFTMUX **151** (mux 0), 3P9 = 160+154 (mux 3), front 3J1/4HA = 158+152 (mux 1); MCLK enforced at
exactly 26 MHz (`s5k-cis.c:47,395-396`). Live delta (read-only): same boot as the checkpoint, kernel
#13 unchanged; all five installed .ko hash/size-identical to the qualified table (s5k-cis `b587968b`,
csis `5ef47b24`, dt-overlay `56d560ca`, ak7374 `30e7dee9`, isppre-hold `45bb0da1`); vermagic and deps
match; rear-only overlay `5bf9e6e9` (13064 B) deployed but unapplied; modules unloaded; approval
manifest still 0 bytes. No rebuild, no deployment, 0 reboots, 0 flashes, 0 hardware writes. Carried
blockers: sensor entity.links list-init panic on activation (fix path documented), empty manifest,
lost boot persistence. Next gate: MISSION 03 re-run.


### Astra live reconciliation — 2026-12-18
Kernel #13 remains live over SSH; no modules loaded, runtime service inactive, no media node. Read-only runtime manifest passes clean-state checks. Installed CSIS v7 SHA256 is d12d3f2cc677c8c47ca96dd5282bd671d06585534a5d2721d6c11d0eebfb2bfc, whereas runtime-approved.json requires 87f878ce018be752211274b5f0c86b96afb024b609d84bd9d49a36f8938e35c4. Other manifest fields match. Do not bypass this gate or fabricate approval.

CMA diagnosis corrected: CmaFree=0 is not proof of DMA ownership exhaustion. Debugfs cma-reserved: count=16384, used=11631, maxchunk=4704 pages; crypto and vstream pools report used=0. DMA-BUF lists 178 udmabuf objects totaling 123572224 bytes; ownership by processes remains unresolved. ISPPRE reports off-0; applicability of the hold driver's power-cycle warning to this downstream kernel needs verification before touching registers.

No runtime writes, capture attempts, reboots or flashes in this intervention. Existing source changes preserved. First light remains unverified. Next: audit exact downstream routing and power-domain implementation, qualify corrected module, restore approval-compatible runtime through the existing workflow, then bounded capture. Mission 06 not started.

### MISSION 05 (Astra) — BLOCKED, 2026-12-18
Boot #6 (`52a20b70`), kernel #13. Installed CSIS v8 `25ebe652` (rollback chain m03-orig 87f878ce → v1 f5a01650 → v2 d6e12ec0 → v3 5d7308fe → v4 772afcda → v5 c728853e → v6 963ddeed → v7 b89cb3e2). NEGOTIATE_OK (SGRBG10 2016×1512, BA10 stride 4032, sizeimage 6096384, LINK_FREQ 676 MHz=1352 Mbps/lane, 4 lanes). v8 fixed the CMA/-ENOMEM STREAMON failure (lazy scratch). Blocker: CSIS receiver `ERR_OVER` (src0 bit4) storm ~50 kHz → 0 FRAMEEND → 0 DQBUF. Root cause: `UMUX_CLKCMU_ISPPRE_BUS` (clock 380) parent `MUX_CLKCMU_ISPPRE_BUS_USER` is undefined in clk-exynos9820.c, so the ISPPRE domain runs at 26 MHz instead of 400 MHz and the receiver FIFO cannot drain. Escalated. Reboots +1 (vclk debugfs WDT), flashes 0. Camera: PARTIAL (negotiates + streams, no frame).


## 2026-12-18 ~11:35 CET — MISSION 05 clock-tree root-cause REVISED + hardware-verified (BLOCKED, next blocker = VC1 PDAF)

**Prior hypothesis was WRONG and is now corrected.** The previous ledger claimed
`MUX_CLKCMU_ISPPRE_BUS_USER` is "undefined" in the clock driver. It is fully defined
(cmucal-node.h:296, cmucal-node.c:1188) with parents {OSCCLK_ISPPRE=26 MHz, CLKCMU_ISPPRE_BUS}.
The downstream Nuxel clock driver registers everything as CAL VCLKs (samsung_register_vclk →
cal_clk_* → vclk.c/ra.c), not standard CCF muxes. cal_clk_is_enabled() is a hardcoded 0 stub.

**Hardware-verified register state (new read-only `cmu_peek.ko`, ioremap of documented CMU windows):**
- VDDI mux `MUX_CLKCMU_ISPPRE_BUS` (CMU_CMU 0x1a240000+0x1094) = 0x03 → SEL[1:0]=3 → PLL_SHARED2_DIV2 = 400 MHz (already correct).
- `CLKCMU_ISPPRE_BUS` divider (0x1a241884) DIVRATIO[3:0]=15 → ÷16 = 25 MHz (stale/default, WRONG).
- `GATE_CLKCMU_ISPPRE_BUS` (0x1a2420a0) CG_VAL=1 (clock flowing).
- USER mux `MUX_CLKCMU_ISPPRE_BUS_USER` (CMU_ISPPRE 0x17000000+0x100) MUX_SEL[4]=0 → **OSCCLK_ISPPRE 26 MHz (WRONG)**.

So every ISPPRE ACLK (CSIS0, PDP_TOP_DMA=385, SYSMMU=386, CSISX4_PDP_DMA=394) descended from the
OSC at 26 MHz. `clk_set_rate(380, 400 MHz)` is a semantic no-op: clock 380's calid is
`MUX_CLKCMU_ISPPRE_BUS_USER`, whose `ra_set_mux_rate` only sees OSC(26) and the ÷16 bus(25) — never
400 MHz — so it "approximately selects" and returns 0 with no change. The DVFS path that would program
DIVRATIO/USER_SEL (ACPM `dvfs_int`) is not exposed to modules (cal_dfs_set_rate/cal_clk_* have no
EXPORT_SYMBOL and no Module.symvers entry); devfreq shows `int`@200 MHz and `intcam`@630 MHz but the
ISPPRE bus mux/divider never follow it (vendor FIMC-IS2 disabled, so nothing exercised this domain).

**Two fixes applied and tested (both module+overlay, NO flash):**
1. Added `GATE_IS_ISPPRE_PDP_TOP_DMA` (385) to driver clock list + both dtsos (commit 8d27e769). It is
   a distinct required gate (ACLK_PDP_TOP_DMA). Live overlay now carries `csis dma top_dma mmu bus`.
2. Corrected the bus via a source-verified register write (`cmu_set.ko`): DIVRATIO 15→0 and USER mux
   bit4 0→1. All five clocks then read **400 MHz**.

**Result after fixes:** ERR_OVER (src0 bit4) is GONE. New, different error: `src1=0x200` =
`ERR_LOST_FE_CH1` (VC1 lost frame end) — the S5K2L4 mode5 native stream includes a VC1 PDAF stream
(2016×378) that the receiver does not consume. Enabling `pdaf_vc1=1` at 400 MHz produced a CSIS
interrupt storm (irq 162 = 518 hits) → watchdog panic (pstore `dmesg-ramoops-0`, sec_debug magic
0x66262564, upload cause 0xc8). DO NOT repeat `pdaf_vc1=1`; the device rebooted clean and healthy.

**Status:** clock-tree blocker RESOLVED (hardware-verified 400 MHz, ERR_OVER eliminated). Physical
first light NOT yet achieved — remaining blocker is the VC1 PDAF receiver framing (ERR_LOST_FE_CH1),
needing careful CH1 config / VC routing, and the naive CH1 enable is a panic hazard.

**Artifacts:** module v9 `bb829575…` (verbatim 25ebe652→bb829575), overlay v9 `50427cb4…`
(5bf9e6e9→50427cb4). Rollback under `/root/cam-m05-clock-rollback/` on device. Reboots this
session: 2 (1 controlled deploy, 1 watchdog from the pdaf_vc1=1 experiment). Flashes: 0.


## Astra reconciliation and source audit — 2026-12-18 (no capture)

Reconciled HEAD `34935a48173cb2e36d108ae3a2a7ec3d2e8d11a7`, branch
`cs/pwn-cam-final`; PR #126 remains OPEN/draft. Existing untracked work preserved.
SSH confirms kernel #13 and boot `a7e67882-ed88-43ad-a59f-65e1c900a817`,
no camera/CMU modules loaded, native service inactive, no failed systemd units.
Installed CSIS SHA256 `bb8295756df5045ea56bd18e9388885675b58cf64580db33aaeb2b2c6a059c39`;
overlay `50427cb4d347b316d8d548348e2d38e4cd804a34c5e781372d47a881be226be2`.
Rollback directory verified: v8 module `25ebe652d2ab32dc2566b4f27a2fbcda4a0b32e511e980d0fa1b52288c67095b`,
overlay `5bf9e6e90f4d6ed25907073c72ce4d6667a6edf6ca662ca65c2f26d09bd3fed3`,
manifest `b4eec08ed00be2ff5725a80ffcd2932edcc3fa934513f0ca5bd0188ad1e7259d`.

Read `/root/cmupeek/cmu_set.c`: diagnostic helper has no runtime-PM ownership,
no coordination with CAL/DVFS locking, no parent-rate validation, no restoration
on partial failure, and returns -EINVAL even after successful writes. Partial
ioremap failure also leaves the successful mapping unfreed. Its measured success
is preserved as evidence, but it is NOT a reproducible production clock lifecycle.
Do not install it as a boot service. A private driver mutex alone cannot serialize
against the clock provider/firmware. Clock integration remains unresolved.

Stock source inspected directly in `/root/usbc-kernel-candidate/drivers/media/platform/exynos/fimc-is2/`:
`module_framework/modules/fimc-is-device-module-2l4.c` mode 5 specifies
2016x1512@30, four lanes at 1352 Mbps, CSI_MODE_VC_ONLY, PD_MOD3;
VC0 RAW10 2016x1512 and VC1 RAW10 2016x378. VC1 output is
HW_FORMAT_UNKNOWN/VC_NOTHING/0x0. This distinction does not by itself prove
that the incoming VC1 packets can be discarded. `sensor/csi2/fimc-is-hw-csi-v5_2.c`
`csi_hw_s_config()` selects dual pixels for VC0 and quad pixels for VC1 with
PD_MOD3. Native optional CH1 config already uses quad pixels/RAW10/map1 and
height/4; simply enabling it again is not a new correction.
Stock modes 12 and 13 declare PD_NONE but change resolution/frame rate/lane speed;
they are not evidence of a safe PDAF-disable bit for mode5.

Native IRQ audit: receiver acknowledges SRC0/SRC1 before accounting, fails after
256 errors, masks receiver and DMA interrupts, and calls vb2_queue_error.
DMA acknowledges only when DMA_IRQ_MASK matches and fails after 16 errors.
The prior watchdog proves these bounds are insufficient evidence of safe IRQ
quiescence. Pending: audit shared DMA status ownership, masked-pending behavior,
concurrent receiver/DMA handlers, and acknowledgement readback against stock.
No new channel configuration is qualified for deployment.

No modules built/deployed, no register writes, no capture, no reboot or flash in
this audit. Zero physical DQBUF remains the exact acceptance blocker. Next work:
resolve provider-owned clock lifecycle and IRQ quiescence, then complete stock
routing/DMA comparison before selecting a minimal correction and ABI build.
Optical participation and all physical acceptance checks remain pending.
Mission 06 not started.


## 2026-12-18 ~12:56 CET — MISSION 05 PHYSICAL FIRST LIGHT (PASS)

**Genuine physical S5K2L4 RAW10 first light achieved.** The complete chain is now
verified end-to-end on the unchanged #13 kernel, with no boot-partition flash.

**Root cause of the final blocker (corrected from the prior "ERR_LOST_FE_CH1" label).**
`src1=0x200` is `HRESOL_MISMATCH` on receiver CH1 (SRC1[11:8] in
`sensor/csi2/fimc-is-hw-csi-v5_2.h`), not "lost frame end". The S5K2L4 mode5 native
stream emits VC0 image (2016x1512 dual) + VC1 PDAF (2016x378 quad); the receiver must
configure all four CH inputs (stock `csi_hw_s_config`). The prior watchdog came from
the naive `pdaf_vc1=1` + unmanaged ISPPRE bus, both now removed.

**Clock lifecycle fixed without a flash.** The downstream Exynos9820 clock binding omits
the ISPPRE bus divider, so `clk_exynos9820` drives clock 380 (UMUX_CLKCMU_ISPPRE_BUS) via
a user mux whose only high-rate parent is the orphaned divider (DIVRATIO=15 -> 25 MHz).
No CCF clock, devfreq node write, or `cal_clk_setrate`/`cal_dfs_set_rate` export can reach
it (`dvfs_int` min_freq is read-only; the DVFS LUT leaves this domain at power-on default).
The fix uses the exported CAL RA entry point (`ra_set_rate`, `ra_recalc_rate`,
EXPORT_SYMBOL_GPL) to program the divider (`CLKCMU_ISPPRE_BUS = 0x05000033`) then the user
mux (`MUX_CLKCMU_ISPPRE_BUS_USER = 0x040100ce`) to the source-verified 400 MHz
(PLL_SHARED2_DIV2 = 800/2), with prior-rate save/restore and partial-failure unwind under
the driver's stream lock. This is the documented provider API, not a raw register write.

**Measured physical acceptance:**
- `dma addresses: slot0=0x12000000 bus=400000000 csis=400000000 dma=400000000 top_dma=400000000 mmu=400000000`
  (all five ISPPRE clocks at 400 MHz, ERR_OVER eliminated).
- 8-frame capture: `frames=8 unique_samples=8 elapsed_us=233272 last_sequence=7`,
  geometry 2016x1512 BA10, green_range [60,154], sha256 `6ddeb64e…` — 8 distinct,
  sequentially-numbered, ~34 fps frames with changing optical content.
- Single-frame probe: 6096384-byte payload (== sizeimage), 1008x756 preview.
- Clean STREAMOFF: runtime_status returns to "suspended", no CSIS/DMA/receiver errors,
  no leaked buffer refcount (exynos9820-csis refcount 0), no watchdog/panic.
- Device healthy: 100% battery, /dev/media0 + video0 intact, all services running.

**Artifacts:** CSIS v11 `85e60594…` (v10 17518c97 -> v11), overlay v9 `50427cb4…` unchanged,
manifest updated; rollback at `/root/cam-m11-rollback/exynos9820-csis.ko.v10` plus earlier
`/root/cam-m05-clock-rollback/`. Reboots this session: 2 (one manual-reload cleanup, one
guarded-deploy). Flashes: 0.

**Remaining:** owner optical review of `/root/cam-m11-8f/` (and `/root/cam-m11-final/`)
to confirm the scene visually (the 8 unique samples already prove non-static content).
Mission 06 not started.


## 2026-12-18 ~17:00 CET — MISSION 06 CMA256 BUILD QUALIFIED (awaiting owner flash approval)

**Owner decision: 256 MiB default CMA (supersedes the 128 MiB candidate from 4663e148).**
The previously staged 128 MiB candidate (`/root/cam-m06-cma128/`) has NOT been flashed and
will NOT be flashed. A new 256 MiB candidate is built and fully qualified on-device, staged at
`/root/cam-m06-cma256/`, and copied to the Mac for independent hash verification.

**Why 256 MiB instead of 128 MiB:** owner requested the larger pool for Missions 06-20 headroom
(five sensors full-res RAW + ISP RGB/YUV working buffers + DMA-BUF/PipeWire sharing + MFC encode).
128 MiB covered the measured ~46 MiB display + ~26 MiB camera peak with modest margin; 256 MiB
provides comfortable headroom for simultaneous multi-sensor/ISP/encode while keeping the
display/GPU udmabuf model untouched. No hardware conflict: 256 MiB is 3.4% of the ~7.2 GiB
available RAM and carves from the top of the Normal zone (~8 GiB spanned), fully clear of the
fixed DT reserved-memory carveouts (camera 440 MiB ION, secure_camera 34 MiB, camera_contig 14 MiB,
el2/modem secure regions) and the 32-bit DMA window.

**Build tree:** `/root/usbc-kernel-candidate` (HEAD `73727632c863`, verified == running #13 tree:
its `.config` differs from running `/proc/config.gz` by exactly one line).
Single config change only: `CONFIG_CMA_SIZE_MBYTES=64 -> 256` (`CONFIG_CMA_SIZE_SEL_MBYTES=y`).
UTS_RELEASE / vermagic unchanged: `4.14.253-g73727632c863-dirty SMP preempt mod_unload modversions aarch64`.
Module.symvers unchanged; no exported-symbol CRC change; installed CSIS v12 `c1a50173…` /
s5k-cis `0940d56d…` remain loadable with no rebuild.

**Artifacts (staged /root/cam-m06-cma256/ + Mac /tmp/cma256-staging/):**
- `Image-cma256` 43,831,304 B, SHA256 `3f3af3fcd05a8262e99e3036f254170b08977dcb0df42f67ef1ee2b966c9e602`
- `boot-cma256.img` 57,671,680 B, SHA256 `7d25e1ff6efae58a29f6b3249259225eaf1e11e304d1ae6fcc8693f45070ba96`
- `boot-rollback.img` 57,671,680 B, SHA256 `7565422bf0a454f2385a04d0cdaeac7020e8fd472bdc19afdd1050d0df9f7c20` == live `/dev/sda14`
- Plus `SHA256SUMS`, `build-manifest.txt`, `config-delta.txt`, `kernel-config-cma256`.

Effective config delta verified: ONLY `CONFIG_CMA_SIZE_MBYTES 64 -> 256` (config-delta.txt).
`build-cma256.img` header byte-identical to the verified 128 candidate donor; byte-diff vs 128
candidate is 35 bytes (the CMA constant + embedded IKCONFIG text). Kernel payload embedded in the
BOOT image verified to equal `Image-cma256` (hash match). Embedded IKCONFIG extract confirms
`CONFIG_CMA_SIZE_MBYTES=256`.

Expected post-flash: `/proc/meminfo CmaTotal = 262144 kB` (256 MiB); aggregate CMA
(~cma-reserved 256 + crypto 24 + vstream 72) ≈ 360448 kB. Three ~6 MiB rear-main RAW buffers
will allocate reliably.

**Status: BUILD COMPLETE, NOT FLASHED.** Awaiting owner artifact-specific approval per the
boot-critical gate. Reboots this session: 0. Flashes: 0. Device healthy throughout (SSH #13,
battery 100% Full, no failed units, no panic).


## 2026-12-18 ~17:40 CET — CMA256 DEPLOYED, MISSION 06 ACCEPTED (CURRENT)

- **Kernel:** `4.14.253-g73727632c863-dirty #16` (was #13) — the only delta is the
  owner-approved `CONFIG_CMA_SIZE_MBYTES 64->256`; UTS_RELEASE/vermagic/symvers unchanged.
- **BOOT:** `/dev/sda14` holds `boot-cma256.img` (`7d25e1ff…`), readback-verified.
  Rollback `boot-rollback.img` (`7565422b…`) kept staged (not needed).
- **CMA live:** CmaTotal 360448 kB (352 MiB); areas `cma-reserved` 65536 pages (256 MiB),
  `cma-vstream_hea` 18432 (72 MiB), `cma-crypto_heap` 6144 (24 MiB).
- **Camera:** runtime-approved.json requalified to #16 (config `a68bd686…`); modules
  unchanged (CSIS v12 `c1a50173…`, s5k-cis `0940d56d…`); service auto-activates on boot.
- **Physical RAW:** rear-main S5K2L4 2016x1512 BA10 fully qualified — single/8/30/120/300
  frames, 10× cycles, 60 s sustained (1800 frames @ ~30 FPS) all `gaps=0`,
  `dma_errors=0 receiver_errors=0`.
- **Health:** battery 100%, no failed units, no panic. Reboots 1, flashes 1.
- **Next:** Mission 07 (Flash Thinking will drive Missions 07–20). PR #126 open/unmerged.

## 2026-12-18 ~23:05 CET — First Sight: provider wired + honest capture_verified (latest)

See run ledger ~23:00 entry. Core camera integration is now code-complete and
live-verified on #16: root provider service publishes org.nuxel.Camera.main from
genuine S5K2L4 RAW10 (~28 FPS, changing frame sha256), bridge truthfully flips
capture_verified true/false on a fresh per-frame marker, portal impl (`exynos9820-csis`)
deployed and starts the provider on AccessCamera. Camera runtime remains the
qualified rear-main-only baseline (0-0010 bound, unqualified sensors unbound,
CMA 352 MiB). Stale GNOME Calls removed from device registry + launcher.

Deployed-artifact drift note: the device bridge.py is 0.9.73-based (api.py is
0.9.80); the repo HEAD bridge.py is 0.9.80. This session applied SURGICAL patches
to the deployed 0.9.73 bridge (marker read + provider-on-grant) rather than force
deploying the whole 0.9.80 bridge.py (unrelated 47a0e660 changes). The canonical
bridge.py (0.9.80, committed) carries the equivalent changes via camera_capture_blocked().

Still open (owner/GUI): Snapshot install through Software, first-use camera consent,
optical color/orientation, reboot persistence, alternating preview/capture cycles.


## 2026-12-20 ~15:00 CET — ONYX Mission 12 continuation (BLOCKED)

Front-main PipeWire stall root-caused to the PipeWire 1.4.11 provide-mode
buffer-reuse accounting (`spa_meta_busy.count` stuck at 1 → `pw_stream_dequeue_buffer`
EBUSY → `GstPipeWirePool.acquire_buffer` parks in `g_cond_wait`); see
`docs/camera/mission12-front-main-wedge-investigation.md` and the 2026-12-20
run-ledger entry.  The stall is not front-main-specific (rear_main stalls the
same way in the same session) and persists with the upstream master-only
stream fixes backported; a native `pw_stream` publisher avoids the permanent
wedge but loses ~40 % frames to the same EBUSY (18–21 fps).  Upstream issue
#5378 (open) describes the wedge.  No committed source/deployment changed
this continuation; device left clean (audio session restarted and active,
runtime idle, 0 failed units).  MISSION_12 remains BLOCKED — the front-main
stall, sustained 30 fps consumer delivery, five-eye optical colour and live
preview gates are not satisfied.  BAM-O-METER: 8/10.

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

## 2026-12-21 — Solar BNE live #18 continuation

The exact owner-approved kernel #18 camera runtime and approval pair passed independent image, manifest, module CRC and rollback verification and are installed. The guarded service activated `/dev/video0..3`; all five physical switch leases captured fresh RAW10. Installed hashes: runtime `20be9688a83b2e2c977140ddafa27a1518c09bf7471b7335b36ee336ec749e61`, approval `9bd17bba1cf46f4d28916c066a50af01fa54f7c7ea0d6abb09e6108c5f667e39`, ISP `f87de537fb65c20cac1206a9e11f0f968b5b0ccba46d9225431b4ba2d2c6b425`. Repository source and deploy payload match the installed pair. Boot `a731a89b-2236-4b69-b39e-dccccf27fcdf`; no reboot or flash issued.

Fresh #18 five-eye 60-second consumer runs delivered 29.93, 30.00, 30.05, 30.27 and 24.00 FPS (rear main, wide, tele, front main, auxiliary), all with valid unique PTS. First 50 short start/stop attempts all produced frames, but 10 rear-main/wide attempts missed the strict 98% three-second threshold and need longer reruns. Rear-main ten-minute endurance delivered 17,986 frames / 29.98 FPS, with 20 source gaps and 21 missing PTS frames. The remaining four ten-minute runs are underway.

Fresh 25 still attempts were recorded in `/root/cam-m12-final/optical/FIVE_EYES_MANIFEST.json` on the handset. The scene is too dark for reliable optical quality acceptance; several processed JPEG hashes repeat. Profiles remain `calibrated: false`. Cross-sensor and malformed profiles reject. **MISSION_12_PASS is not established.** Detailed evidence: `docs/camera/mission12-native-image-processing.md` and `docs/camera/mission12-capability-matrix.md`.

## 2026-12-21 — Mission 12 engineering finisher (latest)

Owner override: ordinary-light optical qualification is `DEFERRED_BY_OWNER`.
No lighting, phone position, display brightness or flashlight change was
requested. No dark-room colour coefficients were adopted; all five installed
sensor profiles remain `calibrated:false`.

On kernel #18, boot `acc5a30a-2d49-4a83-9819-2b08867fb0f9`, the five-eye
dark-room collection reached 25 unique RAW and 25 unique JPEGs. Nine legacy
pairs lacked per-photo logs, so nine new independent captures were added and
the final selected 25 now have complete capture logs. Private manifest and
validation: `/root/cam-m12-final/optical/after/final-jpegs/`; validator found
zero errors across physical role, BA10/GRBG mode, dimensions, profile hashes,
unique RAW, JPEG decode and `TopLeft` orientation metadata. The older media
was retained outside Git. This is capture/encoding acceptance, not daylight
optical acceptance.

The final source rebuild was installed with rollback copies at
`/root/cam-m12-final/rollback/final-userspace/`: native ISP SHA256
`e7927f89cd7960412bfe3148518611572a6a86e33aa5d25787f6accd5380fe9f`,
still library SHA256
`3de682bec2cae389d5e87f584092e415aafaa26577439c084d3f423a3021bb1d`.
Reproducible source builds were checked twice. Gamma, aspect crop, bounded
AE/AWB and control readback changes are retained. The final-artifact cycle
qualification is checkpointed at `/root/cam-m12-final/qual-final/cycles-50.json`.

The last reachable checkpoint contained 33/50 cycles, all 33 passing the
separate steady-rate criterion (32/33 passed the strict full-window count).
SSH then returned `Host is down` / `No route to host`; completion, health and
remaining live gates must be read from the checkpoint after the link recovers.
No reboot or flash was issued by this finisher. **Engineering PASS is not yet
claimed.** Mission 13 has not started.

### Link recovery and final-artifact cycle/switching result

SSH returned on the **same boot**. The first final-artifact run completed
50/50 start/stop attempts; 48/50 met steady-rate delivery and 44/50 met the
strict whole-window count. The two steady misses were front main (six source
gaps) and front auxiliary (23.45 FPS). Independently captured replacement
cycles passed, yielding ten steady-rate successes for each physical role
without hiding the original misses. Selected strict full-window count is
46/50. Per-role startup latency was measured separately (median 101–174 ms;
maximum 250 ms). Evidence remains in `/root/cam-m12-final/qual-final/`.

One full five-eye switch route passed 20 directed transitions / 21 captures
with zero RAW gaps and unchanged CMA ownership. Concurrent-client rejection,
inherited lease after parent crash, release and recovery capture passed.
Final 25 RAWs were re-encoded with the installed still library; the private
`optical/after/final-encoded/validation.json` reports 25 distinct RAW and
JPEG hashes and zero format, identity, decode or orientation errors.

Unclean consumer disconnect/reconnect remains an engineering failure on the
production node: three-kill reconnect delivered 16.12 FPS; a single-kill
diagnostic delivered 26.29 FPS with 38 publisher busy-buffer events. The
owner's Camera app was concurrently linked to that production source. It was
not stopped. See `docs/camera/mission12-reconnect-escalation.md`. A temporary
isolated-source diagnostic is prepared after the active final-artifact
endurance run. **No engineering PASS claim yet.**

### 2026-12-21 isolated reconnect comparison (latest)

Owner-deferred daylight optical qualification remains `DEFERRED_BY_OWNER`.
The private final still validation reports 25/25 logged independent RAW/JPEG
pairs with zero errors; this is capture/encoding evidence only. Installed ISP
and still-library hashes remain `e7927f89…` and `3de682be…` on boot
`acc5a30a-2d49-4a83-9819-2b08867fb0f9`. Final-artifact rear-main
600-second delivery failed at 13,736 frames / 22.89 FPS with 3,100 EBUSY
returns. With a uniquely named physical source excluding the owner's Camera
app, three unclean GStreamer disconnects left 17.7 FPS and 146 busy events;
GStreamer without its buffer pool reached 24.2 FPS and 57 busy events; a
minimal native consumer reached 29.6 FPS and zero busy events. See
`docs/camera/mission12-reconnect-escalation.md`. No production binary,
PipeWire, GNSS service, camera app, boot or flash was changed during this
comparison. Engineering PASS is not established.

### Final checkpoint recovered, 2026-12-21

The private final-artifact cycle job completed on boot
`acc5a30a-2d49-4a83-9819-2b08867fb0f9`: 50/50 starts delivered frames,
47/50 passed steady rate, and 44/50 passed the strict six-second window.
Strict/steady passes by role: rear main 9/10 and 10/10; rear wide 10/10 and
10/10; rear telephoto 10/10 and 10/10; front main 9/10 and 9/10; front
auxiliary 6/10 and 9/10. Startup latency was 0.078–0.250 s. The selected
private manifest has 25/25 logged unique RAW/JPEG pairs. The final ISP's
GStreamer endurance and reconnect failures remain; engineering PASS is not
established. Daylight optical qualification is `DEFERRED_BY_OWNER`.
# 2026-12-21 live reconnect continuation

Isolated publisher tracing confirmed that after GStreamer consumer termination,
several exported buffers keep `spa_meta_busy.count=1` across later publish
attempts. A no-exit GStreamer control delivered 300/10 s with zero EBUSY;
three exits reduced the stock publisher to 138/10 s and 195 EBUSY. Stream
recreation and two in-place reconnect variants were built and tested in
isolation. One in-place trial passed, then repeated trials failed at 74/10 s
and zero frames. No candidate was installed. Native control delivered 292/10 s
with 8 busy events, below the strict rate gate. Production ISP remains
`e7927f89cd7960412bfe3148518611572a6a86e33aa5d25787f6accd5380fe9f`.
Reconnect, final-artifact endurance and cycle gates remain open; daylight
optics remain `DEFERRED_BY_OWNER`. See the reconnect escalation and
`evidence/mission12-reconnect-live/`.

## 2026-12-22 — FINAL FLASHAGEDDON: reconnect ownership correction installed and qualified (latest)

**PIPEWIRE_RECONNECT_CORRECTION=PASS.** The 2026-12-21 escalation's
server-side `module-client-node` retirement is qualified and installed as the
final production artifact.  A single tracked patch
(`shell/nuxel-camera-portal/pipewire/0001-client-node-retire-dead-consumer-busy.patch`)
is built by `shell/nuxel-camera-portal/install-pipewire-client-node.sh` from
pristine PipeWire 1.4.11 and installed at
`/usr/lib64/pipewire-0.3/libpipewire-module-client-node.so`, SHA256
`743dccca05d1747d8d1bdebb755799cf7e659b14c5c4c59806d1f78e08f3df1e`
(Build ID `ae6a6de745e3409974c02e0f8e67d5fb4c6cb43e`).  It adds
`retire_dead_input_mixes()` to `client_node_resource_destroy()` in
`src/modules/module-client-node/client-node.c`: for the dead consumer's input
mix it retires exactly a stable `count == 1` `spa_meta_busy` reference with
`SPA_ATOMIC_CAS(busy->count, 1u, 0u)`; a count > 1 (a live consumer holds it)
is left for the producer's normal EBUSY contract.  The stock core
`libpipewire-0.3.so.0` (`14f7aa4e…`), the stock GStreamer pipewire plugin
(`7d0f31e1…`), the native ISP (`e7927f89…`) and the still library
(`3de682be…`) are untouched.  The running `pipewire` daemon maps the
installed module (inode + Build ID verified); the stock rollback module is
`/root/nuxel-camera-rollback/libpipewire-module-client-node.so.stock-2d573667`
(`2d573667…`) and the pre-CAS winning candidate is also retained.

**BUFFER_OWNERSHIP_SAFETY=PASS / MULTI_CONSUMER_REGRESSION=PASS.**  On boot
`acc5a30a-2d49-4a83-9819-2b08867fb0f9`, kernel #18:

- product reconnect matrix (isolated source, 3 consumer kills then fresh
  10 s GStreamer): 300/300/299/302/240 buffers at 30.0/30.0/29.9/30.2/24.0 FPS,
  zero busy, zero dup/invalid/backward PTS (all five roles);
- two concurrent consumers (native + GStreamer), SIGKILL one: survivor keeps
  full-rate clean delivery (native 354/12 s @29.5; gst 359/12 s @29.9), zero
  busy; five alternating hard kills then fresh GStreamer 360/12 s @30.0 FPS;
  graceful SIGTERM then fresh native 358/12 s, zero busy;
- link removal while the client stays alive (`pw_stream_disconnect()`), caps
  renegotiation (`pw_stream_update_params`) and four reconnect generations:
  all clean, zero invalid PTS, zero busy, fresh GStreamer 300/10 s @30.0 FPS.

**Final-artifact 60-second matrix (5/5 PASS):** rear main 1801 / 30.02 FPS,
rear ultrawide 1801 / 30.02, rear telephoto 1803 / 30.05, front main 1814 /
30.23, front auxiliary 1440 / 24.00.

**Final-artifact 50-cycle matrix (50/50 PASS):** all five roles 10/10
strict full-window and 10/10 steady-rate on the final artifacts
(`/root/cam-m12-final/qual-cas-final/cycles-50.json`).  The first attempt
recorded one transient strict miss (front main cycle 2: 176 buffers in 6 s,
18 gaps > 45 ms, 29.43 FPS, during a system load average ~14); a single-sensor
front-main rerun passed 10/10 at 30.44 FPS and the complete 50-cycle matrix
was rerun clean 50/50.  Both attempts are retained in
`evidence/mission12-solargeddon/runs/`.

**Final-artifact 600-second endurance (5/5 PASS, 3000 s):** rear main 18007
/ 30.01 FPS / 1 PTS missing; rear wide 18008 / 30.01 / 3; rear tele 18017 /
30.03 / 10; front main 18159 / 30.27 / 3; front aux 14402 / 24.00 / 2.  All
zero dup/invalid/backward PTS and `pw_nobuf_busy=0`.  Thermal 64-67 C, CMA
returns to 124 MB free, SysMMU fault 0, no camera kernel warnings.

**Switching/recovery (final stack):** 20 directed transitions + 21 captures
PASS (CMA unchanged, zero gaps); concurrent-client rejection and
inherited-lease recovery PASS; cross-sensor/empty/range-bad profiles rejected
fail-closed; runtime default state restored, no stale workers or leases.

**System regressions PASS:** boot ID unchanged, 0 new failed units (only the
pre-existing NetworkManager-wait-online; NM active/connected), audio playback
and monitor capture OK, GNSS/SSP, ModemManager, fingerprint, wifi and SSH
healthy; camera portal inactive by design (session-scoped; Mission 13).  One
pre-existing SSPBBD MCU timeout transient near 13:51 auto-recovered; not
camera-caused.

**Production integration:** patch + installer + hashes + rollback are in
`docs/camera/mission12-reconnect-escalation.md` and
`docs/camera/mission12-native-image-processing.md`; Mission 13 handover is
`docs/camera/mission12-mission13-handover.md`.

**DAYLIGHT OPTICAL QUALIFICATION is `PENDING_PHYSICAL_LIGHT`.**  The withdraw
of the earlier deferral is honoured; a fresh MAX-gain/MAX-exposure rear-main
probe on 2026-12-22 still reaches only green mean ~53–62/1023 (target 115) in
the unlit scene, so no `calibrated:true` profile was written.  All five
profiles remain `calibrated:false`; 25/25 dark-room RAW/JPEG pairs remain
capture/encoding evidence only.
# Mission 14 checkpoint — 2026-12-24 00:05 CET — BLOCKED

Continuation at 00:09 CET: read-only handset check still finds the owner's
Camera process PID 1232885 on the same kernel and boot. Installed native/PWA
hashes match source. The provider and bridge are running; no live application
acceptance was attempted while that window remains open. Normal close was
requested from the owner. Mission 14 remains BLOCKED; see the latest ledger.

Mission 13 PASS is documented in the run ledger (2026-12-23 23:10 CET).
Mission 14 source and installed app files now allow an idle verified provider to
wake on consumer connection, require a fresh real-frame marker before PWA
preview acceptance, close on privacy/marker loss, and show a native active
indicator. The source and installed hashes match: native
`6857701eb29c432ed324aa16b84c59cc52314e0105c4c61fbd9915afaf1115fe`,
PWA JS `f61925ca44acf6db3f15c0dada43cceb80b757b68b23215f4e1530353b591d1c`,
PWA HTML `57050dcaf9e75efae08fff607a6e64f5ee3ea27e9b966c8c5a301113383489e5`.
Rollback copies: `/root/nuxel-camera-rollback/mission14/` on the handset.

Acceptance remains blocked: a native Camera process predating deployment is
open; no fresh GTK/PWA UI run, decoded photo, gallery persistence, orientation,
or lens switch was verified this session. The provider publishes one role at a
time, and changing roles via `nuxel-camera-set-role` restarts its service; do
not invoke while the owner app is open. The only fresh bridge sample reported
`camera_present=true`, `privacy_blocked=false`, `capture_verified=false`
(idle marker). Kernel `4.14.253-g73727632c863-dirty #18`, boot
`1bef27f4-7082-432f-bf22-0ccf4bd46220`; Mission 14 reboots/flashes 0/0.
# Mission 14 current state — 2026-12-24 00:17 CET

Mission 13 PASS preserved. Mission 14 is BLOCKED despite verified native preview, real decodable JPEG capture, durable gallery list and clean provider idle release. All five provider roles produce real decodable JPEGs, and rear_main is restored. The GTK and PWA capture paths now require bridge verification before saving. Installed hashes and exact evidence are in the latest run-ledger checkpoint. PWA physical UI and permission revocation remain unverified; in-app five-lens switching is absent. Kernel #18, boot `1bef27f4-7082-432f-bf22-0ccf4bd46220`; reboots/flashes 0/0.

## 2026-12-24 Gallery delivery correction — BLOCKED graphical acceptance

Gallery's direct `<img>` URL received HTTP 401 JSON; camera captures also used the wrong Files root in its grid. Authenticated, Photos-bound HTTP byte endpoints and an updated Gallery frontend are deployed with byte-identical JPEG/PNG retrieval and negative authorization tests. The handset is locked, so no graphical PASS is claimed. See `docs/camera/mission14-camera-gallery-acceptance.md`. Five lens application switching and the remaining physical matrix are open. Mission 14 remains BLOCKED; Mission 12 daylight optics stays separate.

## 2026-12-24 01:40 CET — Mission 16 independent Flatpak app (Snapshot): PARTIAL

Independent app `org.gnome.Snapshot` 51.0 (aarch64, Flathub, org.gnome.Platform
51) launched through the Nuxel Bridge, gets the physical camera through the
standard `org.freedesktop.portal.Camera` (IsCameraPresent=true, AccessCamera
granted from the permission store, OpenPipeWireRemote fd linked to
`org.nuxel.Camera.main`), shows live moving preview, takes a real 1920x1080
JPEG via its own shutter (Exif software=org.gnome.Snapshot, sha256
fe014507…), and records a real 1920x1080 H264 + 44.1 kHz mono MP3 audiovisual
MP4 with live microphone audio (Peak -37.5 dB / RMS -52.8 dB). Details:
`evidence/mission16/snapshot-capture-probe.txt`.

Three Nuxel compatibility defects fixed and deployed (rollback under
`/root/nuxel-camera-rollback/mission16`): (1) nuxel-home-layout.sh wrote
root's $HOME into nuxel's user-dirs.dirs -> no Pictures/Videos dir for
Flatpak (Snapshot FileSink empty path); (2) Bridge /apps/exec now exports the
session user's XDG_PICTURES_DIR/XDG_VIDEOS_DIR (Flatpak propagates them into
the sandbox); (3) nuxel-session.sh reconciles WirePlumber onto the new user
bus after a nuxel-wayland restart (stale connection killed the portal
permission store -> "No Camera Found"). A persistent INPUT_PROP_DIRECT touch
injector (`tools/s10plus/a67/nuxel-touch-inject-persist.c`) lets the GUI be
driven without the one-shot uinput unplug that wedges phoc via
evdev_release->synchronize_rcu on this kernel.

**MISSION_16 is NOT PASS**: remaining gates are the five-role Snapshot
photo/video matrix with role switching, long durations (60/30/15 s), A/V
synchronisation measurement, permission denial/revocation as the Snapshot app
identity, launch/close and forced-termination cycles, Software
remove/reinstall, Gallery import, system regressions and the final docs/commit.

## 2026-12-25 — Mission 15: video + microphone recording (BLOCKED)

Recording now works in both frontends: Camera Web (bridge recorder) and GTK
Camera produce real H.264/AAC MP4 from the physical camera and the physical
microphone (1080x1920, 48 kHz stereo, atomic .part → os.replace, metadata,
video thumbnails endpoint).  Five camera roles recorded ≥15 s in both
frontends; Camera Web 60 s+ recordings exist (up to 80 s).  Source == device
(api.py 96643224, camera_preview_stream.py 2975275a, nuxel_camera_native.py
d713f918, camera.js 49d5efbc, index.html a6b753ca).

Not passed: measured A/V synchronization (correlated flash+beep stimulus was
inconsistent — visible flash weak when the display is at the frame edge, beep
below noise floor in the last attempt), GTK 60 s (three attempts died at stop ~95 s
after launch; app auto-stops at 75 s from stream start), 300 s sustained,
Gallery video playback/seek/persistence, denial/revocation/recovery matrix,
M13/M14 regressions, perf metrics.  See
`docs/camera/mission15-video-audio-acceptance.md`.

## 2026-12-25 (afternoon) — Mission 15: GTK long-recording blocker destroyed, rear moving-scene videos, Gallery + privacy fixes (BLOCKED on one gate)

**MISSION_15_BLOCKED** (one remaining functional blocker: Gallery in-app `<video>`
playback stalls in the long-lived launcher WebKitGTK WebProcess; everything else
in §02–§05 is implemented and evidenced this run).  Mission 13 PASS + Mission 14
functional qualification retained.  Kernel `4.14.253-g73727632c863-dirty #18`,
boot `1f103c82-cf2d-4737-b675-cbc9b9342752`; **reboots 0, flashes 0**.

**GTK long-recording blocker = destroyed (Mission 15 §03).**  Root cause: the
finalized MP4 crossed the system bus as a base64 `CameraCapture` string;
`/etc/dbus-1/system.d/org.nuxel.Bridge.conf` sets `max_message_size=10000000`
and beyond ~28 s dbus-daemon closed the client connection
(`g-io-error-quark: connection is closed (18)`) so the app crashed at stop with
no file.  Fix: same-filesystem staging dir `/var/lib/nuxel/media/.staging`
(root:nuxel 0770, provisioned by `nuxel_camera_provider.py` + tmpfiles.d) →
GStreamer filesink writes `<nonce>.part` → rename `<nonce>.mp4` → bridge
`CameraCaptureFile` D-Bus method → `MediaStore.save_staged()` (bare-name,
O_NOFOLLOW, regular file, owner uid nuxel, bounded size, streaming sha256,
atomic os.replace).  GTK auto-stop is now counted from recording start (90 s).
Evidence: GTK 69.71 s clip `nuxel-20261225T124316Z-7cb0f47649.mp4` (18.5 MB,
h264 1080x1920 + aac 48 kHz stereo, decode 0, 1678/3268 packets, 0
non-monotonic PTS, audio peak −1.8 dB / RMS −39.7 dB, metadata, mode 0640),
app stayed alive, "Saved …" shown, file in the canonical store.

**Three rear moving-scene videos (GTK app, owner turned the handset):**
rear_main `…124529Z-9e21df0e17.mp4` 18.61 s (frame-diff mean 0.535, 106/553
pairs > 1.0, block-max mean 36.3) · rear_wide `…124745Z-7dda99a2f0.mp4` 19.17 s
(block-max 11.5, localised motion; 1 retry `…124927Z-1e0714b849.mp4` 33.74 s) ·
rear_tele `…125139Z-871dce20d7.mp4` 36.84 s (frame-diff 0.286, 38/1097 pairs
> 1.0, block-max 17.0).  All: H.264 1080x1920 + AAC 48 kHz stereo, decode 0,
monotonic PTS, genuine mic audio (mean −36…−39 dB), `camera` metadata; frame
movement quantified per 12x12 block (the dark scene makes the frame-mean
understate real motion).

**Gallery (§04).**  Camera videos appear automatically; thumbnails JPEG OK;
metadata; auth (bearer: 200, anon 401, other app 403; `?t=` page token: Photos
200, other 403, anon 401).  New: `photos.js` `directVideoUrl()` streams
same-origin `…/gallery/camera-media?…&t=` (WebKitGTK stalls `blob:` videos at
readyState 0) and `api.py` `_stream_media_file()` adds HTTP Range (206) to
`/gallery/camera-media`.  Viewer: `<video>` loads (readyState 4, duration 18.597,
1080x1920, unmuted), play/pause/resume advance currentTime.  **Remaining
blocker:** in the long-lived launcher WebProcess playback stalls partway
(currentTime frozen at 7.6 s with `buffered.end = duration`; a seek errors) —
a fresh standalone WebKitGTK process plays the same HTTP URL to the end.  Four
approaches tried and documented in the acceptance doc.

**Privacy / recovery (§05).**  Verified: camera denied → "Permission denied for
camera:capture" (no preview/recording); restore → live preview; microphone
denied → "Permission denied for microphone"; live revocation during recording →
"Camera unavailable or permission revoked", staged file removed, nothing
published; cancel (close during recording) → staged removed, 0 PipeWire camera
links; SIGKILL during recording → no orphan encoder, 0 camera links, orphan
`.part` never published (swept >1 h; cleaned); subsequent recording OK
(`…132020Z-c53198e321.mp4` 26.99 s).  Fixed two permission-store defects found
here: `bridge.py _persist_grant` now always sets ACL u:nuxel/u:nuxel-bridge rw
(portal had `EACCES` on the replaced nuxel-camera.json), and `_check_capability`
no longer merges the stale in-memory snapshot over the reloaded store (portal
revokes were being resurrected).

**Source == device (sha256 prefix):** api.py `a12ee0b4f1048bed` · bridge.py
`7549ec1a444c01b4` · media_store.py `efe9fc03ea0a29d5` ·
nuxel_camera_native.py `92f88f5273268f87` · nuxel_camera_provider.py
`32a651e2672b4676` · photos.js `8b7222a0437e3d8d` · photos/index.html
`9cec7f8cb30fdabe` · photos/sw.js `1550aa473d4f2330` ·
tmpfiles-nuxel-portal-doc.conf `974d8f588209fd25`.  Rollback snapshot:
`/root/nuxel-camera-rollback/mission15b-20261225/`.

**Deferred (owner-authorized, Mission 17):** precise physical A/V offset,
60 s A/V drift, repeated ten-combination matrix, exhaustive extended recording,
300 s sustained, final performance qualification, Mission 12 daylight optics —
`DEFERRED_OWNER_AUTHORIZED`.

Services: all active (nuxel-bridge, nuxel-http-bridge, nuxel-camera-provider,
nuxel-portal, nuxel-wayland, nuxel-notifications, nuxel-web, nuxel-audio-session,
NetworkManager, ModemManager, nuxel-ssp-bridge; pipewire/pipewire-pulse running
as session processes); 0 failed units; wifi up; Snapshot installed; camera role
restored to rear_main; no camera consumer (0 PipeWire links); all test apps
closed; permission files restored to their pre-test content.  See
`docs/camera/mission15-video-audio-acceptance.md` and the run ledger.
# 2026-12-26 Mission 21 offline continuation

Isolated worktree `cs/m21-finish-offline` at `39b6ad8a`; integration branch
and untracked agent notes preserved. Handset read-only parity: kernel #18,
installed ISP `d6fbc7cf…`, provider `36636a91…`, boot ID
`d824eff0-fff9-4a04-bbbc-b7c4b26b097e`. No ownership transfer was
recorded, so no camera operation, deployment, reboot or flash was performed.
Source fixes: correct full-byte-width NV12 UV R8 rendering, link EGL/GLESv2
in the installer, and stop counting DMA-BUF fd publication as a CPU copy.
Matching kernel source already supports VB2 MMAP export via `VIDIOC_EXPBUF`;
runtime export and import remain open. Mission 21 stays BLOCKED.

# 2026-12-26 Mission 16 finalization — independent Linux camera (Snapshot)

Verdict: **MISSION_16_PASS**. Canonical record:
`docs/camera/mission16-independent-camera-acceptance.md`.

Application/runtime: org.gnome.Snapshot 51.0 Flatpak on native aarch64 GNOME
platform 51 (flatpak 1.16.6, bwrap 0.12.0 setuid=false user namespaces). Installed,
removed and reinstalled through the graphical Nuxtore Software (Stevia) workflow:
catalog discovery (3176 apps via REST remote-ls after bridge drop-in), search,
AppStream metadata/icon verification, install progress, installed-state detection,
drawer refresh, launcher icon, normal session launch, removal with media preserved,
reinstall. No sideload-only path; no Snapshot fork.

Five-sensor matrix (pre-reboot boot #2 / post-reboot boot #3): photos 1080x1920
EXIF Software=org.gnome.Snapshot on all five sensors pre-reboot (#16 rear_main,
#17 rear_wide, #19 rear_tele, #20 front_main, #22f front_aux flash) and four of
five post-reboot (#23 rear_tele, #24 front_main, #25 rear_main, #26 rear_wide via
30fps workaround; front_aux dead post-boot). Videos: ≥15 s on all five sensors,
30.51 s representative (rear_tele #25vid), 88.14 s + 304.53 s long captures,
23 min 09 s orphan endurance record (h264@60+mp3, clean sequential decode). Real
microphone sound captured pre-reboot throughout clips (−16..−18 dB beeps); post-boot
#3 mic acoustic regression documented (start click + bursts only; concurrent direct
Pulse capture proves speaker/mic/Pulse path fully functional at full scale −0.0 dB).
A/V sync measured on front_aux sync clip: offsets +0.930/+0.353 s, drift −0.577 s over
32.53 s (~1.8%) from correlated physical events; rear sensors night-frozen-dark →
rear sync unmeasurable (M12 daylight dependency, inherited).

Permissions/lifecycle battery gate06 P0–P14 complete on boot #3: camera grant/deny/
restore, mic grant/deny (portal-broker-only enforcement documented honestly), live
mid-recording revocation freezes file growth, identity isolation (Snapshot denied
while CameraPWA records simultaneously via REST), global privacy disable → 403
CAMERA_PRIVACY_BLOCKED + dead shutter, 20/20 launch/close cycles, 10/10 SIGKILL
recoveries with fresh ashpd OpenPipeWireRemote reacquisition, clean mic release,
no stale ISP workers.

Persisted fixes: camera-runtime boot-ordering cycle-fix drop-in (verified on boot
#3), touch-injector persistence unit (append-only taps, FTL focus activation),
http-bridge flatpak-paths ReadWritePaths=/var/lib/flatpak drop-in (remote-ls 3176
apps survived reboot). Device==repo bridge hashes verified post-boot: media_store.py
efe9fc03…, bridge.py 7549ec1a…, api.py a12ee0b4…. Committed to repo under
`tools/s10plus/m16/`.

Reboots=2 (Dec 25 22:01 unintentional hardware watchdog; Dec 26 02:54 intentional
recovery after rec7 dirty-overlay refusal), TWRP flashes=0. Snapshot launch via
direct systemd-run User=nuxel units (pwa-host FIFO launcher broken even on fresh
boot — documented). Sink volume resets to 35% every boot (manual 100% set; recurring
regression, candidate persistence fix).

Post-boot #3 defect cluster escalated per three-approaches rule: rear_wide 60fps
portal starvation (mux_state=null on CIS_CLK3/DFTMUX3; healed via calibration
profile fps 60→30 workaround), front_aux total death (/dev/video3 csis-17090000,
zero frames portal+REST), rear_tele post-boot frame stall (rec8 4.258 s; boot-default
lease near-dead frames=63/440.9s), Snapshot portal-mic acoustic regression.

Mission 12 daylight optical qualification remains deferred/inherited-unresolved,
recorded separately. Mission 17 untouched — STOP at Mission 16 boundary. PR #126
open/unmerged.

## Mission 21 final-finisher source audit — 2026-12-26

Fetched integration HEAD `022e6aa6`. Historical direct GPU/RAW DMA-BUF results
remain valid for the prior artifact. The current MemFd fallback source had a
RAW ownership defect; a correction awaits build and handset qualification.
Accelerated idle V4L2 recycle still needs RAW export/EGL import renewal.
The 2026-12-26 candidate now prevents in-generation RAW DMA-BUF recycle,
finishes GPU work before teardown, and unmaps the actual exported length.
It built on the handset to `/tmp/nuxel-isp-m21-candidate` (SHA-256
`031947ef7b3650809996726f42ff9484216b5ab18e44a3a7dbf4be802c`),
but is not installed. Exclusive handset ownership has not been confirmed;
no camera test or service restart occurred in this continuation. Idle
reacquisition and the revised Mission 21 gates remain BLOCKED/PENDING.
Under R4, hardware codec work is `DEFERRED_OUTSIDE_CAMAGEDDON`.
## 2026-12-26 — Mission 21 R4 live deployment (latest)

Deployed `2449fbea` ISP candidate on boot `b7027f27-55d0-4acd-9b78-6b4d45e81b0e`, kernel #18. Installed SHA-256 `031947ef7b3650809996726f42ff9484216b5ab18e44a3a7dbf4be78c4be802c`; exact preinstall files and hashes are in `/root/nuxel-camera-rollback/mission21-r4-20261226/`. Fresh rear_wide generation delivered 60 DmaBuf buffers, but a client connecting after five-second idle STREAMOFF timed out: safe RAW generation exit replaced the PipeWire node without reconnecting the waiting client. Revised verdict `MISSION_21_BLOCKED`, `MISSION_22_READY=NO`. Camera service is active; no reboot or flash. See final lifecycle acceptance for exact reproduction and open gates. Codec capability remains `DEFERRED_OUTSIDE_CAMAGEDDON`.

## 2026-12-26 — M21 R5 continuation (latest)

Continuation from `7874cebc`; installed ISP now SHA-256
`18d0e5e8c32470ec68e90c9860de5b807b73f92e11fa410fa8f835d1066b645f`
(source==build==installed), rollback
`/root/nuxel-camera-rollback/mission21-r5-20261226/nuxel-isp` (`d9cd3abc…`).
Qualified on this artifact: 600 s rear_wide 60.0 FPS (36 000 frames, gaps 0,
copy_raw=0, upload=0.000ms), five sensors 60 s each at native cadence, 20
directed lens edges, 20/10/10/10 rear_wide lifecycle, 10/10 idle
reacquisition with CSIS suspend, provider suite 10 passed/4 skipped. Boot
`b7027f27-55d0-4acd-9b78-6b4d45e81b0e`, kernel #18, no reboot/flash, handset
idle with all CSIS suspended. **New blocker**: MemFd-fallback (plain NV12
`pipewiresrc`) consumers receive no frames on this and the prior artifact;
GTK/PWA/Snapshot/recording gates BLOCKED. Status `MISSION_21_BLOCKED`,
`MISSION_22_READY=NO`.

M21 R7 2026-12-26 21:03 CET: MemFd reconnect still FAIL on installed R5 hash `18d0e5e8…`; second link stalls in `init` with no format after first EOS. Reproducer and target evidence paths in final lifecycle acceptance. Camera recovered to CSIS suspended; no production deployment. M22B readiness NO.

## 2026-12-27 — M21 R7-ZWEI (latest)

Root cause of the MemFd wedge identified and fixed in production: rear_wide
GPU-active provider runs CPU demosaic ~31 fps against a 60 fps sensor
(`src_fps=0 step=1`, `--out-fps 60`), overflowing the capture ring; a silent
break ends generations rc=0 and the GTK app died fatally on bus EOS (single
reconnect could fail terminally at authorize during provider restart). Fix
(commit `2acd3c8f`, installed ISP `1068098a…`, app py `21fe2f27…`): MemFd
decimation guard to the 30 fps preview cadence + cause logging at every silent
break + bounded (≤3) preview reconnect. Proven live: GTK consumer survived
>60 s with `negotiated MemFd-fallback`; real-UI photo decoded mjpeg 1080×1920;
real-UI recording finalized h264+aac 90 s with real mic audio (max −0.7 dB);
second concurrent NV12 client memfd=300/300 at delivered_fps 28.45 (max_gap
116 ms); clean close suspended all four CSIS devices autonomously. Regression
rerun: 84 passed / 5 skipped, identical to R6 baseline; `os` NameErrors do not
reproduce. Handset went network-unreachable ~03:52 CET (ZeroTier + LAN both
dead); boot ID reverification pending on reconnect. Reboots/flashes observed:
0/0 up to that point. M22B readiness: pending remaining gates (endurance,
parity matrix rerun, lifecycle ×10, recording cycles, PWA/Snapshot graphical,
privacy). Codec work remains `DEFERRED_OUTSIDE_CAMAGEDDON`.
# Mission 21 R8 live state — 2026-12-27

New boot `8959c560-ed78-444c-b049-83018e41d111` after owner-reported 0% battery; previous boot journal ends without a proven shutdown cause. ISP installed/running parity was verified (`1068098a…`); GTK source/installed parity was verified (`21fe2f27…`). The lost 17,000-frame MemFd run is unverified. R8 fixed the PWA photo session-snapshot scope defect and the camera-runtime boot ordering cycle, restored the provider, and passed ten MemFd one-buffer opens plus sequential MemFd/DMA-BUF 1,1,60,60 checks. Battery 8–11% charging; 600-second, graphical, recording, privacy and final 18-gate qualification remain open. See `evidence/mission21-r8/checkpoint.md`. No Mission 21 PASS or Mission 22B readiness claimed.


## Mission 22 isolated branch update (offline, 2026-12-26)

`cs/pwn-cam-m22` carries a default-off source-backed S5K2L4 4032×2268@60 RAW candidate. No handset deployment or physical acceptance occurred. Details: `docs/camera/mission22-maximum-capabilities-acceptance.md`. Status: MISSION_22_BLOCKED.

Mission 22 second offline increment is now built: default-off 3P9 full RAW, 3M3 full RAW, 3J1 full RAW and 4HA 768×576@120 candidates. Built CIS/CSIS modules have `gf7194c1d15ed-dirty` vermagic and cannot be loaded on the current `g73727632c863-dirty` handset. No new mode was deployed or physically measured. See the Mission 22 candidate manifest.

## Mission 22A current state (offline, 2026-12-26, sessions 5–7)

`cs/pwn-cam-m22` now carries the complete M22A offline stack: 61 native S5K modes
across all five sensors (S5K2L4 ×12, S5K3P9 ×14, S5K3M3 ×9, S5K3J1 ×19, S5K4HA ×7),
five physically verified baselines preserved additively and 56 new modes implemented
offline pending physical qualification. Firmware containers rebuilt from the pinned
stock setfile source and manifest-hash verified live; MODE_SELECT disambiguation and
PD-tail CSIS receiver contracts in place.

The kernel vermagic blocker is resolved offline: forced-LOCALVERSION build produces
the exact handset release string `4.14.253-g73727632c863-dirty SMP preempt mod_unload
modversions aarch64` for all four modules; CRC harness passes. The live running-kernel
commit is still unrecoverable offline — M22B read-only retrieval + symbol-CRC comparison
is the documented path, with one consolidated camera-only boot image as contingency.

Full-resolution still capture (PGM/DNG/RAW16+sidecar from device RAW10) and manual
focus/exposure/gain controls are implemented and offline-tested; AE/AWB, flash/torch,
HDR, EIS-as-sensor-control and native zoom remain BLOCKED with measured reasons.
Mission 21 GPU path and Mission 15 software recording baseline preserved unchanged;
hardware MFC is DEFERRED_OUTSIDE_CAMAGEDDON per owner ruling R4.

Offline test sweep: 113 ran / 112 passed / 1 skipped (build-host GStreamer C lib),
plus csis-irq PASS, handoff OK, MFC regression suite 39/0/0, module CRC pytest 2 passed.

Deliverables: `docs/camera/mission22a-offline-acceptance.md`,
`docs/camera/mission22b-physical-handover.md`, updated capability matrix (61 modes),
sensor-mode timing doc and kernel candidate manifest. Status:
MISSION_22A_OFFLINE_COMPLETE_WITH_DOCUMENTED_BLOCKERS; MISSION_22B_READY=YES.
Handset connections 0, reboots 0, TWRP flashes 0. Overall Mission 22 estimate ~75%.

## M22B R5 continuation — 2026-12-28

On the same #18 boot as R4, SOL deployed the byte-identical R4 candidate after fresh rollback, passed 30-frame regressions on all five sensors, and closed three 60 s RAW buffer-starvation rows with eight buffers. Corrected the physical BA10 still writer and captured native 3J1-A12 and 2L4-A08 RAW16/DNG privately. Rear-main A01 eight-buffer 600 s run is active at this checkpoint. The remaining M22 gates, especially telephoto A06, full stills, controls, GPU, recording and application integration, remain open. See `docs/camera/mission22b-physical-acceptance.md` §11. No reboot or flash; handset not released at this checkpoint.


## 2026-12-29 — Mission 18A offline checkpoint (camera-only R4)

Offline implementation and fixture qualification completed on `cs/pwn-cam-m18a`
from M24A baseline `f39d6821610ba5afdbd22244ed8a23d204abc345`. Handset actions:
0 (no SSH/ADB/USB/network probe/deploy/restart/reboot/TWRP/Heimdall/flash).
Added the tracked `nuxel-camera-boot.service` recovery gate, startup checker,
provider/unit ordering and bounded retry state, staged-root installer lifecycle,
FIFO launcher bounded deferred/refusal reporting, and packaging mappings.
Offline tests: 276 passed across `tools/s10plus/tests/test-*.py`; focused new
`test-camera-boot.py` 12 passed; bridge/A52 contract suites passed. Source
payload `2cbff469416f0f7a8d7589bb91e23bedfa6dbd857189912783b6452470807207`
(851 files, v0.9.90-beta) passed source-only verification. Physical startup,
installed parity, real media, reboots, cold boot and hardware recovery remain
NOT RUN pending M18B handover/M23B merge. Codec capability remains
`DEFERRED_OUTSIDE_CAMAGEDDON`. See `docs/camera/mission18a-offline-handover.md`.

## M23A offline checkpoint — 2026-12-29

M23A host-only work on `cs/pwn-cam-m23` from pinned `b37d6a01` integrated the
fifth eye in the existing schema v2 capability model and provider. The
frozen `camageddon-modes.md` SHA is `a32f8575…87c`; its seven setA 4HA rows
remain the only implemented S5K4HA modes. A00 is ~24.00 fps, A01/A03 remain
priority gated candidates, A06 is special high-speed, and B05 is
`BLOCKED_MODULE_COMPATIBILITY`/absent. The generator fixes the 4HA register
`x/y/width/height` readout metadata, unverified optics/all-unknown FOV, neutral
Front auxiliary label, and unsupported AF/OIS/flash flags. Provider capture
now resolves stable mode IDs, exact S_FMT and one-based MODE_SELECT, geometry
sized frames/timestamps/markers, and failure cleanup; GTK/PWA/bridge use
shared labels and block unsafe changes during recording. Details and test
counts: `docs/camera/mission23-front-wide-acceptance.md`; physical steps:
`docs/camera/mission23b-physical-handover.md`.

Host tests exercised provider/capture/wiring/optical fixtures plus existing
M24 capability/switching/GTK/PWA and bridge regression; two source-only M22
checks are blocked by absent isolated kernel source headers/modules. The
mandatory build gate is **FAIL/BLOCKED**; no ARM64 linked module or nuxel-isp
artifact was built, no nuxel-camera hardware,
microphone, SSH/ADB/Heimdall/TWRP/USB or QEMU/VM was touched. Overall M23
offline status **MISSION_23A_OFFLINE_BLOCKED**, physical tests 0; M23B
prepared but **NOT READY** until Linux/ARM64 linked artifacts and explicit
handset prerequisites exist. Historical evidence is not promoted; no
`MISSION_23_PASS`.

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

## M23B append (2026-12-29) — Penguin Wide Selfie, online qualification

Branch `cs/pwn-cam-m23`, fixes committed (MODE_SELECT CID 0x00982382, photo
path, subdev resolve, switch-helper churn retry, 4HA fine-integration patch,
runtime/approved new container SHAs). Handset SM-G975F rev26
`4.14.253-g73727632c863-dirty #2`, boot_id `cbfbe345-…` unchanged (no reboot).
Deployed M24A containers + rebuilt `s5k-cis.ko` `d9420550…` + runtime/approved
+ GTK/PWA/model; backups in `/root/m23b-live-backup`, `/root/m23b-live-build-backup`,
`/tmp/m23b-backup-*`.

Physical results: 50/50 front↔front switches, 50/50 front↔rear switches (all
3 rear lenses), 20/20 preview start/stop, 20/20 unique 4HA-A00 photos,
620 s continuous VP8+Opus recording with natural audio (619.68 s, 14869
frames @24fps, Opus 48 kHz stereo) — all PASS. 4HA A00 measured 24.2 fps,
3104×2326, GPU DMABUF zero-copy. Open: 4HA exposure/gain control accepted but
pixels unresponsive (dim scene, parked); optical relative coverage INCONCLUSIVE
(neutral Front auxiliary label retained); portal/third-party/denial/revocation
matrix and suspend/reboot persistence NOT RUN. Formal status
**MISSION_23_BLOCKED**; **MISSION_24_READY=NO**; **MISSION_24B_READY=NO**.
Full detail: `docs/camera/mission23-front-wide-acceptance.md` (M23B section).

## M23B R2 state (2026-12-29)

Preserved R1 physical victories (50+50 switches, 20 preview cycles, 20 unique
4HA photos, 619.68 s VP8/Opus recording, five-camera regression, 24.2 FPS,
Panfrost DMABUF). R2 fixes and physically rechecked: production GTK preview
(`r2-gtk-control.log`, live marker seq 0→96, UI OCR Live preview/Camera
active), Gallery production JPEG publication (2326×3104, SHA `5b4330d4…`),
lifecycle 7/7 (`r2-lifecycle.log`: permission denial/restore, identity,
concurrent ownership, crashed client, provider kill recovery, idle STREAMOFF
and resource release), and global camera disable/re-enable. R2 kernel load
count 0, reboot/flash/TWRP 0.

Open blockers: S5K4HA exposure/gain RAW sweep remains flat (median 64–65/1023,
0 saturation at exp 4–2369/gain 32–512), optical coverage/FOV remains unknown
and production label remains **Front auxiliary**; standard portal/Snapshot/
independent-app/browser/WebRTC physical matrix is not run; M18B power/cold
boot is pending. Verdict: **MISSION_23_BLOCKED**; `MISSION_24B_READY=NO`.

## M23B R3 state (2026-12-29)

Handset `nuxel-s10`, kernel `4.14.253-g73727632c863-dirty #2`, boot_id
`cbfbe345-e691-4050-bc43-3ca294fb8821` unchanged (reboot/flash/TWRP 0).
Approved `s5k-cis.ko` `d9420550…` restored; provider `c0f1e511…`;
role `front_aux`; healthy idle (provider active node discovery, sensor
STREAMOFF, no orphans).

R3 findings: instrumented driver proved the 4HA V4L2 control path writes
sensor registers correctly (0x0202/0x0200/0x0104/0x0204 read back), but the
whole scene is dark — 3J1 and 2L4 comparators are equally flat at 64-count
pedestal, so the exposure gate is **measurement-invalid** (needs owner-lit
scene). Portal+PipeWire and GNOME Snapshot (both front roles) are newly
**PASS**; browser/WebRTC blocked by Chrome GPU/keyring crash; optical
coverage UNKNOWN (Front auxiliary retained). **MISSION_23B_NON_POWER_GATES_COMPLETE=NO**,
**M23B_READY_FOR_M18B_INTEGRATION=NO**, **MISSION_24B_READY=NO**,
**MISSION_23_BLOCKED**. Detail: `docs/camera/mission23-front-wide-acceptance.md` (R3 section).


## M23B R7 · 2026-12-30 · incomplete

R7 deployed Flatpak permission synchronization and camera link checks.
Global disable refused startup. Normal session locked. Native application
recovery, production PWA, both browsers and final physical regressions open.
See the [R7 checkpoint and gate matrix](docs/camera/mission23b-r7-checkpoint.md).

## M23B R14 · 2026-12-31

G5 and G6 passed. All six M23B non-power gates are closed. M18B power
qualification remains pending and M12 artistic calibration stays deferred.

See the [R14 acceptance matrix](docs/camera/mission23b-r14-final-acceptance.md) and
[physical handover](docs/camera/mission23b-physical-handover.md#m23b-r14--2026-12-31).

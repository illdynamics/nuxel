# Mission 21 — R9 final acceptance ledger (FLASHBANG)

Date: 2026-12-27 CET. Branch `cs/pwn-cam-final`, PR #126 open/unmerged.
Target beyond2lte rev26, kernel `4.14.253-g73727632c863-dirty #18`, boot
`8959c560-ed78-444c-b049-83018e41d111` (unchanged the whole session; reboots
0, TWRP flashes 0). Installed ISP `1068098acb20fc528fa99b6b35d53ad826907ae3ded75180b927c9a903b5d07a`.

## Verdict

**MISSION_21_COMPLETE=YES · MISSION_21_ACCEPTANCE_GATES=18/18 ·
MISSION_21_SOURCE_RUNTIME_PARITY=PASS · MISSION_22B_READY=YES**

Hardware codec work (MFC encode/decode) and FIMG2D remain
`DEFERRED_OUTSIDE_CAMAGEDDON` (owner-approved R4 scope), not Mission 21 gates.

## Artifacts qualified this session (final)

| Artifact | Path | SHA-256 |
| --- | --- | --- |
| nuxel-isp | /usr/libexec/nuxel/nuxel-isp | `1068098a…` (source `1e0023de…` == HEAD, last change 2acd3c8f) |
| camera provider | /usr/libexec/nuxel/nuxel_camera_provider.py | `3ab106cb…` == source |
| HTTP bridge api.py | /usr/lib/nuxel/nuxel-bridge/api.py | `ce9ba5d1…` == source (R9: retire-home + per-app consent) |
| Camera Web camera.js | /usr/share/nuxel/pwa/nuxel-apps/camera-gallery/js/camera.js | `f76a22ca…` == source |
| Camera Web index.html / sw.js | same tree | `fcb5729b…` / `f6b074ca…` == source |
| Home app.js | /usr/share/nuxel/pwa/nuxel-home/js/app.js | `5fd7435d…` (installed variant carries unrelated fingerprint work; R9 logic identical to source `6c64b61d…`) |

Rollback: `/root/nuxel-camera-rollback/mission21-r9-pwa-lifecycle-20261227/`
(bridge api.py, Home app.js, camera.js, index.html, sw.js, Snapshot keyfile).

## Acceptance gates

| # | Gate | State | Evidence |
| --- | --- | --- | --- |
| 01 | GPU acceleration | PASS | Mali-G76 Panfrost shader ISP (`gpu_backend`), GPU util ~52 % avg during endurance; provider `camera-gpu: negotiated DmaBuf`. R7/R8 GPU evidence on 1068098a. |
| 02 | Native sensor DMA-BUF export | PASS | `VIDIOC_EXPBUF` on CSIS VB2 MMAP buffers; `isp: RAW dmabuf fresh exports=12`, `RAW dmabuf export active buffers=12 (zero-copy)`. |
| 03 | RAW CPU-copy elimination | PASS | `copy_raw=0`, `upload=0.000ms`, `copy_pub=0` on the DmaBuf path (stats line); DMA-BUF endurance uses the exported RAW directly. |
| 04 | Rear-wide 60 FPS starvation | PASS | DMA-BUF endurance 36500/36500 at 59.406 FPS over 614.718 s, 0 gaps, max gap 60.9 ms; five-sensor rear_wide 3800/3800 at 59.5 FPS. |
| 05 | GTK acceleration and compatibility | PASS | R8 gate09-rerun on 1068098a: 10 GTK launch/close cycles with real camera link + concurrent NV12 60/60 + zero links/CSIS suspended after close. GTK uses the MemFd NV12 fallback (GStreamer/videoconvert). |
| 06 | PWA acceleration and compatibility | PASS | R8 genuine Camera Web photo (`nuxel-20261227T093515Z-4c95bda22d.jpg`, 1080x1920); R9 10/10 graphical Home/reopen cycles (link/helper/CSIS release + reacquire), re-qualified on final api.py `ce9ba5d1`. PWA preview is MJPEG via the bridge (documented compatibility path). |
| 07 | Independent Snapshot negotiation | PASS | R9: `org.gnome.Snapshot` 51.0, `OpenPipeWireRemote`, link `Camera.main:capture_1 -> Snapshot:input_1`, `negotiated MemFd-fallback`, live preview (MAD 2.7), photo `Photo from 2026-12-27 12-17-19.418457.jpeg` mjpeg 1080x1920 decode rc=0, clean close -> CSIS suspended. |
| 08 | Five-sensor accelerated operation | PASS | R9 five-sensor on 1068098a: rear_main 1900/1900 29.7 fps; rear_wide 3800/3800 59.5; rear_tele 1900/1900 29.7; front_main 1900/1900 30.0; front_aux 1500/1500 23.7 — all DMA-BUF, eos=1, empty=0, csis_active=0. |
| 09 | Application lifecycle | PASS | R9 PWA 10/10 Home/reopen cycles (release 5–6 s: link 0, CSIS 0, helper 0; reopen link 1); R8 GTK gate09-rerun 10/10 close/reopen + 10/10 forced disconnect; R8 transport 20 start/stop + 10 immediate restart + 4 transport transitions. |
| 10 | Accelerated recording lifecycle | PASS | R9 five CameraPWA REST cycles on final api: all completed, H.264 1080x1920 + AAC 48k stereo, 12.6–12.7 s, decode clean, real beep audio, PTS monotonic; camlinks=0/CSIS=0 after. (Software pipeline: openh264enc/fdkaacenc; MFC deferred.) |
| 11 | GPU-safe lens switching | PASS | R9 20 directed edges (+ initial) on 1068098a: every edge 120/120 genuine DMA-BUF eos=1; fail=0; CSIS suspended; fresh generation per edge. |
| 12 | Idle STREAMOFF and reacquisition | PASS | R8 idle-dma 10/10 post-idle DMA-BUF reacquisitions on same node (60/60 each) + CSIS suspended after each; DMA endurance reacquire 60/60; PWA home idle -> CSIS suspended. |
| 13 | Sustained acceleration performance | PASS | R9 DMA-BUF endurance: 36500/36500, 614.718 s, 59.406 FPS, max gap 60.9 ms, p95 25.0 ms, CPU 33–35 % of one core, RSS 128.3→129.7 MB, fds 59→59, GPU util 51.8 % avg, thermal ≤58 °C, EOS, reacquire 60/60. Solarflare R8 MemFd endurance: 19000/19000, 649.6 s, 29.273 FPS (NV12 MemFd fallback), reacquire 60/60. |
| 14 | Privacy and resource ownership | PASS | R9 privacy matrix on final api: global camera block -> live/record 403 CAMERA_PRIVACY_BLOCKED, link 0/CSIS 0; unblock restores; per-app revoke -> live/record 403 CAMERA_PERMISSION_DENIED (new enforcement); restore -> 200; two concurrent clients both 60/60 DMA-BUF; final relaxed state restored. |
| 15 | CPU/MemFd fallback | PASS | R8 MemFd NV12 endurance (Solarflare): 19000/19000 memfd, 649.6 s, 29.273 FPS, max gap 330 ms, eos, reacquire 60/60; R8 10x MemFd one-buffer opens; mixed matrix MemFd/DMA-BUF transitions. |
| 16 | Durable implementation and source parity | PASS | api.py ce9ba5d1 == installed; camera.js f76a22ca == installed; index/sw == installed; ISP 1068098a built from source 1e0023de (== HEAD, unchanged since 2acd3c8f); provider 3ab106cb == installed; Home installed variant carries identical R9 logic. |
| 17 | Relevant regression tests passed | PASS | 84 passed / 5 skipped (native + provider + offline gates + runtime, same baseline as R6/R7); +28 media/handoff/first-light/dtbo-pack passed; module-crc rc=0; bridge camera 0 failures; media-store ALL PASS; grant-store ALL PASS; security-g0 ALL PASS; launcher/hw-providers/system-indicators/wifi/doom tests pass. Skips: GStreamer GI unavailable on macOS (4 provider) + 1 native environment-dependent. |
| 18 | Scope completion and transfer readiness | PASS | MFC/FIMG2D deferred (DEFERRED_OUTSIDE_CAMAGEDDON); no new sensor modes; handset left idle (link 0, CSIS suspended, charging, unlocked, provider active). |

## Notes

- Earlier R9 PWA harness attempts before the suspend-ack protocol: first run
  3/10 Home timeouts, second (policy guard only) 1/10; the final run (ack +
  guard) 10/10 on bridge api.py `ce9ba5d1`.
- A pre-existing `pwa/nuxel-common/verify-wiring.js` mismatch
  (`org.nuxel.CameraPWA` vs expected `org.nuxel.Camera`) is unrelated to this
  work and unchanged in HEAD.
- Snapshot 51 was persisted in capture-mode='video'; the layout probing produced
  3 video clips (2 unfinalized — no moov, not counted). Snapshot's own keyfile
  capture-mode was set back to 'photo' for the M16-consistent photo acceptance.

# Mission 21 R9 — FLASHBANG checkpoint (2026-12-27 ~11:30 CET)

## Identity and takeover

- Worktree `cs/pwn-cam-final`, local == remote HEAD `c3087101` (PR #126 open/unmerged).
- Pre-existing uncommitted work inherited: `m21.md` (R9 brief), `pwa/nuxel-home/js/app.js` (retire-home hook, +9 lines), `services/nuxel-bridge/src/api.py` (`_retire_camera_live_helpers(app_id)` + `/api/v1/camera/live/retire-home`), `tools/s10plus/tests/mission21-r8-endurance.sh`.
- Untracked R8/R9 owner briefs and R7/R8 evidence preserved; not touched.
- Handset `nuxel-s10`: kernel `4.14.253-g73727632c863-dirty #18`, boot `8959c560-ed78-444c-b049-83018e41d111` (unchanged from Solarflare's session — no reboot, no flash). Battery 53% Charging (rising).
- Installed artifacts: ISP `1068098acb20fc528fa99b6b35d53ad826907ae3ded75180b927c9a903b5d07a`; provider `3ab106cbfb35b8753fac9c3fd9680549ab8a361ca6ded64378ccd2b2c5e104ee`; bridge api.py `a12ee0b4...` (== git HEAD, pre-retire-home); Home installed app.js `07ebd59f...` (contains unrelated fingerprint work, no retire-home hook yet).
- Services: `nuxel-camera-provider` active, `nuxel-bridge` active; `nuxel-pwa-host`/launcher inactive (normal idle). No camera links; all four CSIS receivers suspended.

## Solarflare R8 evidence recovered

- `/root/m21-r8-endurance-nv12-20261227T110515/` (on handset): MemFd NV12 endurance PASS (rc=0, 19000 requested/received, dma=0 memfd=19000, 649.639 s, 29.273 fps, max gap 330 ms, p95 34.7 ms; reacquire 60/60 memfd; CSIS suspended after ~7 s).
- That is MemFd-fallback endurance, NOT DMA-BUF endurance.
- Local `evidence/mission21-r8/` (Solarflare R8 checkpoint, logs, screenshots) preserved.

## R9 in flight

- Opened 11:26:38 CET: DMA-BUF endurance on node 61, `mode=dma count=36500`, boot `8959c560...`, ISP `1068098a`, battery 53 charging. Evidence dir `/root/m21-r8-endurance-dma-20261227T112638/`. Not yet PASS.
- Offline during endurance: reproduced the PWA Home leak ownership chain and confirmed the inherited retire-home fix's auth path (Home top-frame `_appBoundToken()` mints `issuer=nuxel-launcher` token via the native relay; bridge `_retire_home_camera_preview` requires app_id+issuer+body app_id == org.nuxel.Home).

## Next action

1. Finish DMA-BUF endurance, capture result, preserve evidence into `evidence/mission21-r9-flashbang/`.
2. Deploy retire-home fix (bridge api.py + surgical Home app.js patch preserving fingerprint code), restart bridge only, qualify 10 graphical Home/reopen cycles.
3. Snapshot qualification, recording matrix, five-sensor, 20-edge lens switching, privacy/idle, regression, source/runtime parity, docs + push.

## 11:57 CET update — DMA-BUF endurance PASS + PWA Home lifecycle fixed

- **GATE 13 (DMA-BUF sustained) PASS**: `/root/m21-r8-endurance-dma-20261227T112638/`
  on handset (node 61, ISP 1068098a, boot 8959c560): rc=0, 36500/36500 genuine
  DMA-BUF (memfd=0, other=0, empty=0), elapsed 614.718 s, 59.406 FPS, max gap
  60.9 ms, p95 25.0 ms, EOS. Engine CPU 33–35% one core, RSS 128.3→129.7 MB,
  fds 59→59, GPU util 51.8% avg, thermal ≤58 °C. Reacquire 60/60 DMA-BUF EOS;
  all four CSIS suspended after idle. Copied to evidence/mission21-r9-flashbang/dma-endurance/.
- **PWA Home lifecycle (gates 06/09/14) PASS on final source**: 10/10 graphical
  cycles via the normal `nuxel-pwa-host` FIFO (`launch`/`home`). Each cycle
  preview → link=1 CSIS=1 helper=1; Home → release in 5-6 s (link=0 CSIS=0
  helper=0); reopen → re-acquire link=1 CSIS=1 helper=1. Evidence
  evidence/mission21-r9-flashbang/pwa-home-lifecycle/run.txt (target
  /root/m21-r9-pwa-home-20261227T115249/run.txt).
- Root cause of the residual leak: the Camera Web policy timer (2 s) awaited
  checkHardware(); in MJPEG mode `stream` is null before and after stopStream,
  so a stale tick re-attached the preview after Home retired the helper (a GET
  ~60 ms after retire-home). Fixed with a suspend-ack protocol (Home sends
  nuxel:suspend with a nonce, waits for the app's ack then retires) plus a
  `suspended || document.hidden || request !== generation` guard after the await.
- Deployed artifacts (rollback `/root/nuxel-camera-rollback/mission21-r9-pwa-lifecycle-20261227/`):
  bridge api.py `a4e5de91…` (nuxel-http-bridge.service restarted, not sound),
  Home app.js `5fd7435d…` (installed fingerprint-bearing variant patched
  surgically; branch app.js carries the same logic), Camera Web camera.js
  `f76a22ca…`, index.html `fcb5729b…` (camera.js?v=mission21-r9-1), sw.js
  `f6b074ca…` (cache v5).
- Commit pushed: `532cfc99` (local == remote). Device unlocked via the documented
  static PIN fallback after a reload-launcher reconciled the lock; lock state now
  unlocked (credential-verified).
- Note: the very first R9 harness run (before the suspend-ack + guard) had 3/10
  Home timeouts; the second (with the guard alone) 1/10; the third (with the
  ack protocol) 10/10. Only the third is the qualifying result.

## 12:20 CET update — gates 08, 11, 07, 10 qualified on ISP 1068098a

- **GATE 08 five-sensor PASS**: `/root/m21-r8-five-sensors-20261227T115700/` on
  ISP 1068098a: rear_main 1900/1900 (29.7 fps), rear_wide 3800/3800 (59.5 fps),
  rear_tele 1900/1900 (29.7), front_main 1900/1900 (30.0), front_aux 1500/1500
  (23.7) — all genuine DMA-BUF, eos=1, empty=0, fail=0, csis_active=0.
  Evidence `evidence/mission21-r9-flashbang/five-sensors/`.
- **GATE 11 lens switching PASS**: `/root/m21-r8-lens-edges-20261227T120410/`:
  initial + 20 directed edges (Euler route covering all five sensors), every
  edge 120/120 DMA-BUF eos=1 memfd=0, fail=0, csis_active=0.
  Evidence `evidence/mission21-r9-flashbang/lens-edges/`.
- **GATE 07 Snapshot PASS (MemFd-fallback transport)**: org.gnome.Snapshot 51.0
  launched through the normal flatpak unit; `OpenPipeWireRemote` called; link
  `org.nuxel.Camera.main:capture_1 -> org.gnome.Snapshot:input_1`; provider
  logged `negotiated MemFd-fallback` (dtype=0x6, NV12 1080x1920) — GStreamer
  pipewiresrc/videoconvert compatibility path, no DMA-BUF import claimed;
  live preview (preview-region MAD 2.7 between two 2 s grim shots); photo
  `Photo from 2026-12-27 12-17-19.418457.jpeg` mjpeg 1080x1920 344563 B,
  ffmpeg decode rc=0; clean stop -> link 0, CSIS suspended.
  Note: Snapshot's persisted capture-mode was 'video' (from an earlier run);
  probing the layout produced 3 video clips (2 cut before finalize — no moov,
  not counted). Set Snapshot's own keyfile capture-mode back to 'photo' to
  match M16's photo-mode acceptance; photo captured after that.
  Evidence `evidence/mission21-r9-flashbang/snapshot/`.
- **GATE 10 recording PASS (software path)**: 5 CameraPWA REST cycles
  (`/root/m21-r9-recording-20261227T121833/`): all state=completed,
  H.264 1080x1920 + AAC 48000 2ch, 12.65–12.67 s, decode clean, real beep
  audio (max -13.0 dB), PTS monotonic (video 330 pkts, audio 594 pkts);
  after: camlinks=0 csis=0. Evidence
  `evidence/mission21-r9-flashbang/recording/run.txt`.
- Still to do in R9: gate 12 idle reacquire re-check (R8 idle-dma 10/10 was on
  1068098a — already valid), gate 14 privacy/resource, gate 15 MemFd fallback
  (R8 memfd endurance valid), gate 04 rear-wide 60fps application, gate 05 GTK
  (R8 gate09-rerun on 1068098a valid), gate 16 parity, gate 17 regression,
  gate 18 scope, docs + ledger + final report + push.

## 12:40 CET — FINAL state

- Verdict: **MISSION_21_COMPLETE=YES, MISSION_21_ACCEPTANCE_GATES=18/18,
  MISSION_21_SOURCE_RUNTIME_PARITY=PASS, MISSION_22B_READY=YES.**
  Ledger `docs/camera/mission21-r9-acceptance-ledger.md`.
- Final installed artifacts: ISP `1068098a…`, provider `3ab106cb…`,
  bridge api.py `ce9ba5d1…`, Camera Web camera.js `f76a22ca…`,
  index.html `fcb5729b…`, sw.js `f6b074ca…`, Home app.js `5fd7435d…`
  (installed fingerprint variant, R9 logic == source).
- Commits pushed (local == remote): `532cfc99` (PWA lifecycle + DMA-BUF
  endurance evidence), `c2e51a74` (five sensors, lens edges, Snapshot,
  recording), `f588b639` (per-app camera consent), plus this docs commit.
- Gates: 01–18 PASS (see ledger). Gate 14 privacy matrix PASS on final api.
  Re-qualified on final api: PWA lifecycle 10/10, recording 5/5, privacy.
- Regression: 84 passed / 5 skipped (GStreamer GI absent on macOS x4 + 1
  native env-dependent), +28 media/handoff/first-light/dtbo-pack, bridge
  suites pass.
- Codecs (MFC) and FIMG2D: DEFERRED_OUTSIDE_CAMAGEDON. Mission 22B NOT started.

- Final pushed commit: 6f797379 (local == remote, PR #126 OPEN). Inherited uncommitted `m21.md` (R9 brief) and untracked owner/R7-Zwei files left untouched.

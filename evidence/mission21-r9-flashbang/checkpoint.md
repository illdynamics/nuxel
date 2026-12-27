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

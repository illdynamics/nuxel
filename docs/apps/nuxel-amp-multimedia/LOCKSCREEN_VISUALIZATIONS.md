# Lockscreen visualizations

## What ships

- Source: `pwa/nuxel-home/js/amp-lockscreen.js` (+ `#amp-lock-media` in
  `css/lockscreen.css`). Mounted into `#lockscreen .lockscreen-meta`, never over
  `#lockscreen-auth`.
- Card always renders while an MPRIS session exists: artwork, title, artist ·
  album, BOOST badge, progress + times, prev/play-pause/next, mode button and a
  viz on/off button.
- Modes: **Spectrum**, **Peak** (amber peak caps), **Mirror**, **Oscilloscope**,
  **Off**. Preference persisted in `localStorage["nuxel.amp.lockscreen.viz"]`.
- Frames: `org.nuxel.Amp.Visualizer1.GetFrame -> (available, preset, levels[24], wave[128])`
  read through the restricted `lock-controls` `frame` verb (lease-gated).
- Rendering stops when display-off / lock hidden / auth overlay / document
  hidden; the card calls `lock-controls release-display` so the player only
  analyses while a renderer holds the 1.5 s lease. Resume on wake never restarts
  playback.

## Verification status (2026-12-03)

- MPRIS `GetFrame` returns `available=True, preset=mode:spectrum, levels=24,
  wave=128` once `lock_visual_enabled` is on (verified on the device with
  `ampctl frame`).
- The PCM analysis tap was still delivering silent buffers under playbin3 on
  this GStreamer build at the time of writing; **owner-visible audio-reactive
  lockscreen bars are NOT yet confirmed** (see FINAL_REPORT). This is the
  remaining blocker for a `FULLY_COMPLETE` claim.

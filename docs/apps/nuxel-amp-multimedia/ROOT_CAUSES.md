# ROOT CAUSES — why lockscreen visualizations were not visible

## 1. Lockscreen visualization companion never installed
- `apps/nuxel-amp/lockscreen/amp-lockscreen.js` existed in source and in the
  RPM (`/usr/share/nuxel-amp/lockscreen/`), but it was NOT copied into the Nuxel
  Home PWA (`pwa/nuxel-home/js/`) and therefore never deployed to
  `/usr/share/nuxel/pwa/nuxel-home/js/`.  `index.html` never referenced it.
- Result: no MPRIS media/visualization consumer inside the lockscreen.

## 2. Bridge namespace never wired
- `services/nuxel-bridge/src/lock_controls.py` existed (from the USB-C audio
  mission) and already read MPRIS status/play/pause, but it was NOT imported in
  `api.py` and had NO dispatch branch in `_handle_rpc`.  `bridge.call('lock-controls', …)`
  returned `{"error": "Unknown RPC: lock-controls.*"}`.
- Result: the play/pause card and visualization could not discover the player.

## 3. No visualization frame path in the bridge
- `lock_controls.py` had no `frame` verb; MPRIS `org.nuxel.Amp.Visualizer1.GetFrame`
  was defined by Amp but nothing on the shell side requested it.

## 4. Local source was stale vs. the deployed 0.2.8 RPM
- The repo's `apps/nuxel-amp/nuxelamp/` predated the 0.2.8 RPM.  The RPM already
  carried `analysis_pcm.py` (pure-Python 24-band FFT) and `codec_probe.py`, and a
  rewritten `engine.py` that replaced the spectrum-element messages with the PCM
  analyzer.  Editing the stale source would have reintroduced the frozen
  visualizer regression 0.2.8 already fixed.

## 5. Low headphone volume: documented -24 dB digital attenuation
- `nuxel_analogue_audio.py::HEADPHONE_ROUTE` sets `HPOUT2 Digital Volume` = 80,80.
  Live TLV: min=0,max=191,step=0.5dB,dBmin=-64dB.  80 => -24.0 dB; max 191 =>
  +31.5 dB.  This is a large, documentable digital attenuation with safe headroom
  to raise, but raising it changes absolute output level and must be owner-validated.
- Sink volume was also at 80% at audit time, not 100% — a secondary attenuation.

## 6. Physical volume buttons used a second authority
- `nuxel-button-manager.c` drives `wpctl set-volume @DEFAULT_AUDIO_SINK@` in 5%
  steps clamped to 0..100 (via `vol_cap_pct`), separate from soundd's
  `pactl set-sink-volume`.  Both target the same PipeWire sink, but there was no
  shared 0..200% logical range or consent gate.

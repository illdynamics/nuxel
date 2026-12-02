# ARCHITECTURE — shared visualization, 0-200% volume, persistent media card

## Visualization (single analysis pipeline)
```
Nuxel Amp playbin3 (audio only)
        |
   amp-dsp bin (F32)
        |  audioconvert -> EQ -> panorama -> [gain 1..2 + soft-knee limiter]
        |  -> tee -- main queue (sink)
        |         \-- tap queue -> valve -> PCM appsink (F32 mono 48k)
        |
   PCMAnalyzer (analysis_pcm.py, pure-python FFT, 24 bands + 128 waveform)
        |
   lock_frame() -> org.nuxel.Amp.Visualizer1.GetFrame  (opt-in, leased 1.2s)
        |                        \-> shared VisualState (in-app UI + Studio)
   lock_controls.py (bridge)  ->  JSON  ->  amp-lockscreen.js (lockscreen canvas)
                                      \-> qs-media.js (QS compact spectrum)
```
MPRIS remains the authoritative playback/metadata/control interface.  The
visualization frame is a bounded 24xbyte levels + 128xbyte waveform; no raw PCM,
no metadata paths, no arbitrary D-Bus forwarding.

## Volume (single logical authority, no double amplification)
- Logical media volume 0..200%.
- PipeWire sink stays 0..100% (normalised); soundd clamps the sink to
  min(logical,100).
- 100..200% (boost) is the *logical* portion applied as the player's F32
  `volume` gain (1.0..2.0) followed by a soft-knee `audiodynamic` limiter
  (ratio 20, threshold 0.85).
- Consent (one-time) is persisted by `nuxel_volume_policy.py` at
  `/var/lib/nuxel/audio/volume-consent.json`, surviving restart/reboot.
- There is exactly one boost stage; playbin3 `volume` carries 0..100% and the
  `boost` element carries 100..200%.  No stacked 200%×200%.

## Persistent Quick Settings media card
- `#qs-media` (a dedicated section, NOT `.qs-notification-card`) renders a
  non-dismissible card driven by MPRIS via `lock-controls` status/frame/transport.
- Because it is not a `.qs-notification-card`, the swipe-to-archive/read handler
  and any future Clear All never touch it.
- Show/hide is controlled by Amp's `show_quick_settings_player` preference,
  surfaced via MPRIS `org.nuxel.Amp.Media1.ShowQuickSettingsPlayer` and returned
  by `lock-controls/status` as `persistent_card_enabled`.

## Sync
- Every transport action goes through MPRIS; every consumer subscribes to the
  same MPRIS `PropertiesChanged` state (via the bridge status poll bounded to
  10 Hz while visible/playing).  No per-frame subprocess spawning.

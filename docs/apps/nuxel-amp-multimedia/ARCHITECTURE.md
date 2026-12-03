# Architecture — one audio stack, one volume authority

```
 Nuxel Amp (GTK4, uid 1000)
   playbin3 ─ audioconvert ─ volume(EQ pre) ─ equalizer ─ audiopanorama
            ─ volume(BOOST, 1.0..2.0) ─ audioecho(look-ahead) ─ audiodynamic(LIMITER)
            ─ spectrum ─ tee ─ queue(audible → playbin sink)
                         └─ queue ─ valve ─ convert ─ resample ─ appsink (visual analysis)
   MPRIS2 : org.mpris.MediaPlayer2.NuxelAmp  (+ Visualizer1, Media1, Volume1, Hooks1)
   Volume state ── /var/lib/nuxel/audio/media-volume.json (atomic, single owner)
                        ▲                      ▲                        ▲
   physical keys ─ /usr/bin/nuxel-media-volume │   bridge lock-controls  │   QS / lockscreen
   (nuxel-button-manager)                      │   (volume-set/step)     │   via lock-controls
```

- **One analysis pipeline**: only Nuxel Amp decodes. Lockscreen and QS read the
  compact 24-band + 128-sample frame from `Visualizer1.GetFrame`. No recorder,
  no second decode, no raw PCM on D-Bus.
- **One volume authority**: `services/nuxel-sound/nuxel_media_volume.py`
  (stdlib only). Consumers: player (`nuxelamp/media_volume.py`), the hardware
  key manager (`/usr/bin/nuxel-media-volume` CLI), the bridge's restricted
  `lock-controls` namespace (QS slider + lockscreen), and MPRIS `Volume1`.
- **One gain stage**: the player software `volume` element is the only boost
  (1.0 at ≤100%). PipeWire sink stays at the 0..100% part. The old
  `postboost` (a second always-1.0 volume) was removed.
- **Shell surfaces are the existing PWA**: `qs-media.js` in the canonical
  Quick Settings section `#qs-media`, `amp-lockscreen.js` in the canonical
  lockscreen (`#lockscreen .lockscreen-meta`). No new topbar, lockscreen or
  notification service.

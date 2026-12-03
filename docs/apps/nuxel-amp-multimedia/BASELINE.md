# Baseline — APP-AMP-MULTIMEDIA-05 (v0.9.9-beta)

Audited 2026-12-03 on the live beyond2lte handset (`root@10.11.12.99`) and the
`cs/nuxel-amp-stuff` branch.

## Installed state (before this mission)

| Thing | Value |
|---|---|
| Installed RPM | `nuxel-amp-0.2.9-1.fc43.noarch` |
| Player | GTK4 + GStreamer `playbin3`, Python (`/usr/bin/nuxel-amp` → `python3 -m nuxelamp.app`) |
| Volume authority | per-app `volume` in the player; `wpctl` sink 0..100 in the button manager |
| DSP | single `audioconvert`, `volume` boost, `audiodynamic mode=0` (an **expander**, not a limiter) |
| Visualization source | `spectrum` element + PCM `appsink` tap in the player DSP |
| MPRIS | `org.mpris.MediaPlayer2.NuxelAmp` on `/run/user/1000/bus`, interfaces Player + `Visualizer1` + `Media1` |
| Lockscreen shell | PWA `pwa/nuxel-home` in `nuxel-pwa-host` (WebKit), files at `/usr/share/nuxel/pwa/nuxel-home` |
| Quick Settings | PWA `qs.js` / `qs-media.js` in the existing QS panel |
| Notification hub | `org.nuxel.Notifications` (D-Bus), PWA renders `qs-notifications` |
| Volume keys | `nuxel-button-manager` (gpio_keys, `/run/nuxel-buttons.cmd`), `wpctl` 5% steps, ALSA fallback |
| Audio server | PipeWire 1.4.11 + WirePlumber (root-owned), sink `S10+ speaker (RDMA1)`, mic `S10+ microphone (WDMA1)` |
| Headphones | 3.5 mm male plug on beyond-madera; `madera-extcon HEADPHONE` reported 0 at audit time (owner reports plugged) |

## Findings that were NOT "complete" despite the previous mission's notes

1. **Lockscreen visualizations** existed in source but the player's
   `lock_visual_enabled` defaulted to **false**, so `GetFrame` always returned
   `available=false`. The card also only rendered when that flag was on.
2. **Extended volume** existed only as an *independent player-local* toggle
   with no shared authority, no hardware-key integration, and a non-limiter
   `audiodynamic` expander as "clipping protection".
3. **Persistent QS card** code shipped, but the card was limited (no artwork,
   duration, progress) and the disable preference was only relayed via one MPRIS
   property.
4. **Desktop visibility**: the live layout puts `org.nuxel.Amp` on desktop page
   2 while Home opens page 1, so the icon was not on the visible desktop.
5. **Bridge `lock-controls`** could not see the player when a second renderer
   held frames; there was no consent/volume namespace at all.

## Environment quirks measured on this handset (kept as evidence)

- `Gst.init(None)` **must** run before element creation; removing it segfaults.
- `playbin3`'s `audio-filter` only links its **sink**; the bin's own `src` pad
  (`audio_filter_src`) is what crosses the DSP. A tee in the forward chain
  splits audio unless the sink is left for playbin.
- `audiomixmatrix` does not link inside a `Gst.Bin` here; a custom
  `GstBase.BaseTransform` limiter **segfaulted** in this GStreamer 1.26 build.
- A *second* `autoaudiosink` inside the bin splits the stream (two python3
  streams at ~-50 dB each).

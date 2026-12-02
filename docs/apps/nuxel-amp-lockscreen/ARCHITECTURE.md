# Nuxel Amp lockscreen — architecture

## Components

| Layer | Path (repo) | Path (phone) | Role |
|---|---|---|---|
| Player | `apps/nuxel-amp/nuxelamp/` | `/usr/share/nuxel-amp/nuxelamp/` | Native GTK4 + GStreamer player |
| MPRIS + visualizer | `apps/nuxel-amp/nuxelamp/mpris.py` | same | `org.mpris.MediaPlayer2.NuxelAmp` + `org.nuxel.Amp.Visualizer` |
| Bridge | `services/nuxel-bridge/src/lock_controls.py` | `/usr/lib/nuxel/nuxel-bridge/lock_controls.py` | Restricted lockscreen RPC |
| Lockscreen UI | `pwa/nuxel-home/js/lockscreen-controls.js` | `/usr/share/nuxel/pwa/nuxel-home/js/lockscreen-controls.js` | Media widget + visualizer |
| Styles | `pwa/nuxel-home/css/lockscreen.css` | same | Widget/visualizer styling |
| Markup | `pwa/nuxel-home/index.html` | same | Lockscreen subtree |

## Buses

- `RADIO_BUS = unix:path=/run/nuxel-wayland/bus` — radio call state (nl.nuxel.Radio1).
- `USER_BUS = unix:path=/run/user/1000/bus` — Nuxel Amp MPRIS + visualizer (uid 1000).

## Data flow

```
GStreamer spectrum (24 bands, 50 ms, -60 dB)
  -> engine.py message("spectrum")
  -> app.py event("spectrum") -> VisualState.levels
  -> mpris.emit_spectrum(levels)  [only when lockscreen_viz enabled]
  -> D-Bus "org.nuxel.Amp.Visualizer" (session bus)
The bridge polls GetLevels() on the same object as part of the `status` RPC,
and the lockscreen renders bars client-side. No spectrum data leaves the phone.

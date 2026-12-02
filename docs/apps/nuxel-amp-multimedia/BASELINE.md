# BASELINE — Nuxel Amp Multimedia (APP-AMP-MULTIMEDIA-05)

Audited 2026-12-02 on live beyond2lte (Samsung S10+ / beyond-madera).

## Installed / source state
- Installed RPM: `nuxel-amp-0.2.7-1.noarch` (`rpm -q nuxel-amp`).
- Source app ID/version in `apps/nuxel-amp/nuxel.json.in`: `0.2.7`.
- Built RPM present in cwd: `nuxel-amp-0.2.8-1.fc43.noarch.rpm` (but source
  metadata still says 0.2.7; the 0.2.8 RPM was produced earlier and is the
  requested baseline to install).
- App implementation: Python + PyGObject (GTK4 + GStreamer), no Android
  userspace deps, no browser runtime.

## Playback backend
- `apps/nuxel-amp/nuxelamp/engine.py`: GStreamer `playbin3` (audio only),
  custom bin `amp-dsp` chain:
  audioconvert -> volume(pre) -> equalizer-nbands(10) -> audiopanorama
  -> spectrum(24 bands) -> tee -> queue(main) | queue(tap)->valve
  ->audioconvert->audioresample->capsfilter(F32LE mono 8k)->appsink.
- Volume: playbin3 `volume` property (linear 0..1). EQ preamp via `volume` pre
  element gain (10^(dB/20)). Balance via audiopanorama.

## Audio server / codec
- Server: PipeWire (`pipewire`, `pipewire-pulse`, `wireplumber`), runtime
  `/run/nuxel-wayland`, user uid 1000 session bus `/run/user/1000/bus`,
  compositor bus `/run/nuxel-wayland/bus`.
- Codec: Cirrus/Madera `beyondmadera` (CS47L93 family). Headphone path
  RDMA1/SIFS1 -> UAIF0/AIF1 -> HPOUT2L/R.
- Canonical volume authority: `services/nuxel-sound/nuxel-soundd.py` ->
  `nuxel_audio_outputs.py::AudioOutputManager.set_volume()` ->
  `PactlBackend.set_volume()` -> `pactl set-sink-volume <name> N%`
  **clamped to 0..100**.

## ROOT CAUSE — low headphone volume
- `nuxel_analogue_audio.py::HEADPHONE_ROUTE` sets `HPOUT2 Digital Volume` to
  `'80,80'`.
- Live `amixer -c beyondmadera cget name='HPOUT2 Digital Volume'`:
  `min=0,max=191,step=0 (0.5dB), dBscale-min=-64.00dB`; current `80,80`
  = 80*0.5 - 64 = **-24.0 dB**. max 191 = **+31.5 dB**.
- This is a large documented digital attenuation with substantial safe
  headroom to raise, but raising it must be validated because it changes the
  absolute output level (and the note says the value was chosen deliberately).
- Sink volume was also 80% at audit time (not 100%).

## Existing visualization pipeline
- Nuxel Amp in-app: `visuals.py` (24-band FFT `VisualState`, MODES:
  Classic bars/Peak hold/Mirror/Waterfall/Radial/Off), `studio.py` + 14 Studio
  presets (`studio_extra.py`), PCM waveform 128-sample tap.
- Lockscreen: documented D-Bus `org.nuxel.Amp.Visualizer1.GetFrame` (returns
  `(b available, s preset, ay levels, ay wave)`), lease via `lockvisual.py`
  (1.2s), opt-in `lock_visual_enabled` setting.
- Companion JS: `apps/nuxel-amp/lockscreen/amp-lockscreen.js` calls
  `NuxelHost.call('amp-lock.status'/'amp-lock.frame'/'amp-lock.play'/'amp-lock.pause')`.

## Lockscreen / shell
- Canonical shell: `pwa/nuxel-home/` (WebKit PWA wrapped by native
  `nuxel-pwa-host`); deployed live at `/usr/share/nuxel/pwa/nuxel-home/`.
- Lockscreen: `lockscreen.js`, `lockscreen-auth.js`,
  `lockscreen-controls.js` (play/pause/call card). Deployed on device.
- `lockscreen-controls.js` calls `bridge.call('lock-controls', verb)` which
  routes through the **nuxel-bridge HTTP service** ->
  `services/nuxel-bridge/src/lock_controls.py` (reads MPRIS from
  `/run/user/1000/bus`, radio from `/run/nuxel-wayland/bus`).

## GAPS found (why lockscreen visuals are NOT live)
1. `lock_controls.py` exists but is **not imported nor dispatched** in
   `services/nuxel-bridge/src/api.py` (`_handle_rpc`) nor registered in
   `RPC_METHODS`. The `lock-controls` namespace returns "Unknown RPC".
2. `amp-lockscreen.js` is **not deployed** to the device and **not referenced**
   by `pwa/nuxel-home/index.html`.
3. The native `nuxel-pwa-host.c` implements `config.*/status.*/system.action`
   but **does not** implement `amp-lock.*` methods; `host-bridge.js` has no
   `amp-lock` client either. The `amp-lockscreen.js` companion expects the
   host-side `amp-lock.*` verbs, which do not exist.
4. `lockscreen.js` has no MPRIS/visualization consumer hookup; only the
   play/pause card (`lockscreen-controls.js`) is present.

## Persistent QS media card
- Quick Settings: `pwa/nuxel-home/js/qs.js` (110 KB) + `status-bar.js`.
- No persistent media-session card exists for MPRIS players.
- Notification backend: `nuxel-bridge` `notifications` namespace (list/send).
  Notification store persisted at `/var/lib/nuxel/notifications.json`.
- No `persistent`/`resident` media-session semantics exist yet.

## Volume buttons / overlay
- Physical volume: native host writes `volume-up/down/mute` to
  `/run/nuxel-buttons.cmd` FIFO; a button manager consumes it.
- OSD: `pwa/nuxel-home/js/osd.js` (transient volume indicator).
- Canonical volume setter is `soundd` socket `set-output-volume` (0..100).

## Settings persistence
- Amp: `~/.local/share/nuxel-amp/state.json` (atomic write; volume, queue,
  visual_mode, lock_visual_enabled, keep_awake_playing, etc.).
- Shell: nuxel-bridge settings store + `settings-store.js`.

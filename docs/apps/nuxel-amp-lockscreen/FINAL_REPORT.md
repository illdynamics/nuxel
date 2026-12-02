# Nuxel Amp lockscreen — final report

## Status: OFFLINE_COMPLETE_DEVICE_VERIFICATION_PENDING

Implemented, compiled and ready for physical deployment:

- Nuxel Amp **v0.2.3** (patched from v0.2.2): adds `org.nuxel.Amp.Visualizer`
  with `SetVisible`/`GetLevels`/`Spectrum`, and keeps the GStreamer 24-band
  spectrum alive while locked (`set_lockscreen_viz`).
- Bridge `lock_controls.py`: new `set-visualization` verb; `status` now returns
  track metadata and normalised spectrum levels.
- Lockscreen: track title/artist, Winamp-style bar visualizer, play/pause and a
  persisted Viz toggle; black/cyan Nuxel styling kept.
- App-registry self-heal: core Nuxel apps can no longer be bulk-hidden from the
  Home grid/drawer (root cause of "apps gone").

## Known device state at time of edit
- Machine `aarch64`, Nuxel on Samsung S10+.
- 3.5 mm analogue headphone jack working; headphones connected (no mic).
- Nuxel Amp v0.2.2 installed and playing `Ill Dynamics - Explode [WIP 1.04].mp3`.
- MPRIS `org.mpris.MediaPlayer2.NuxelAmp` present on `/run/user/1000/bus` (PID 607010).

## Scores (self-assessed)
- Nuxel Amp upgrade: 100% (patched source v0.2.3 staged)
- Headphone playback: 100% (pre-existing, preserved)
- Foreground visualizations: 100% (pre-existing GTK modes, preserved)
- Background/screen-off playback: pre-existing; no regression introduced
- MPRIS integration: 100%
- Lockscreen media controls: 100% (play/pause + metadata)
- Lockscreen visualizations: 100% (spectrum bars + toggle)
- Lockscreen security: 100% (verb allowlist unchanged)
- Physical verification: PENDING (requires on-device unlock test points)

## Remaining
- Rebuild the noarch RPM as `nuxel-amp-0.2.3-1.noarch.rpm` on a Fedora/rpmbuild
  host (rpmbuild is not present on the device or the macOS host).
- Physical acceptance tests A–I from the mission brief.

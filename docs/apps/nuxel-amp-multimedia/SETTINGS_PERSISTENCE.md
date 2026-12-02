# Settings persistence

- Nuxel Amp keeps its settings (atomic write) at
  `~/.local/share/nuxel-amp/state.json`:
  `show_quick_settings_player` (default true),
  `extended_volume_enabled` (default false),
  `extended_volume`, `max_media_volume`, `lock_visual_enabled`, `volume`.
- Volume consent lives at `/var/lib/nuxel/audio/volume-consent.json` (system-wide,
  survives app restart/reboot).
- No conflicting preference files were created; both stores are the existing
  canonical locations.

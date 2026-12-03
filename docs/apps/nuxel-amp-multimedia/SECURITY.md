# Security

- Lockscreen controls are fixed operations only: play/pause/next/previous,
  frame, volume-set/step, consent-cancel. No unlock, launch, URI, arbitrary
  D-Bus forward, filesystem or settings write.
- `authorize-boost` requires `source=org.nuxel.Home` **and** `authed=true`; the
  volume namespace can never grant the permanent permission by itself, and the
  OSD/key manager refuses while the device is locked.
- Volume input is validated in the authority (finite 0..200) and clamped to the
  consent ceiling; enforcement is in the provider, not the UI.
- Metadata is scalar-validated; artwork must be an embedded PNG/JPEG under the
  player's own data dir, exposed only as `file://` for display.
- A single visualization lease stops unrelated foreground apps from keeping
  analysis armed; `release-display` clears it.
- Ordinary notification dismissal is untouched; only the designated media card
  is protected.
- SELinux/system security untouched; no codec register writes; no kernel/boot
  partitions changed.

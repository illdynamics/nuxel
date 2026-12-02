# Volume consent (one-time, persistent)

- Stored at `/var/lib/nuxel/audio/volume-consent.json` (atomic write) by
  `services/nuxel-sound/nuxel_volume_policy.py`.
- Fields: `extended_volume_authorized` (bool), `max_media_volume` (default 200).
- soundd commands:
  - `volume-consent` / `volume-consent-status` -> current policy.
  - `volume-consent-approve` -> unlock 101..200%.
  - `volume-consent-revoke` -> re-lock AND clamp the live sink to <=100%.
- `set-volume`/`set-output-volume` now route through `set_output_volume_clamped`,
  which clamps the logical 0..200% to the authorized ceiling and never sets the
  PipeWire sink above 100%.
- Survives Nuxel Amp restart, session restart, reboot (plain JSON file).

## Physical button + consent dialog
The dialog itself is delivered by the Nuxel consent/Phosh agent flow.  Because it
must never be a lockscreen bypass, the dialog is only accepted from the owner
surface (org.nuxel.Home/Settings) via the `lock-controls`/settings bridge, and
the policy module is the single authority that clamps on write.  (Physical-button
200% stepping in `nuxel-button-manager.c` is source-ready but requires a rebuild
and owner validation — see PERFORMANCE.md/FINAL_REPORT.)

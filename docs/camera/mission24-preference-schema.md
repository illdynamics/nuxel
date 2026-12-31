# Mission 24 — Preference Schema (§14)

Contract: `shell/nuxel-camera-portal/nuxel_camera_prefs.py` (PreferenceStore,
schema v1). One shared versioned document serves GTK Camera, PWA Camera and the
trusted bridge (`camera.get-preferences` / `camera.set-preferences`). Storage:
`$NUXEL_CAMERA_PREFERENCES` or `/var/lib/nuxel/camera-preferences.json`.

## Per-role entry keys

profile (balanced|performance|maximum_quality|high_resolution_video|slow_motion|low_power|pro_custom),
preview_mode, photo_mode, video_mode (stable mode ids or null → profile resolution),
mirror_preview, mirror_photo, mirror_video (bool), controls (supported hardware
controls object). Roles: the five shared camera roles.

## Semantics

- **Defaults derive from the capability model** (`role_defaults` threads the
  model for mirror defaults); no surface hardcodes its own defaults.
- **Schema validation + fail-closed**: unknown keys, unknown profiles and invalid
  values are rejected (PREFERENCE_REJECTED at the bridge).
- **Version migration**: `migrate()` accepts v0 flat `{role: entry}` and nested
  legacy `mirrors` objects; obsolete fields dropped, never reinterpreted.
- **Atomic writes**: tmp + fsync + os.replace.
- **Recovery**: corrupt/invalid documents are quarantined (`.corrupt-<ts>` /
  `.invalid-<ts>`) and rebuilt from model-derived defaults preserving nothing
  fabricated; `obsolete_mode_recovery` drops persisted mode ids absent from the
  current capability model.
- **Reset to defaults** restores model-derived per-role defaults.
- **Per-camera independence**: entries are keyed by role; one camera's settings
  never leak into another's, and no preference bypasses permissions or hardware
  safety.

## Tested offline (test-mission24a-switching.py prefs section)

Roundtrip, atomicity, migration from legacy shapes, corruption recovery, reset,
per-role independence, app/service restart semantics via store reload. Physical
reboot persistence remains pending M24B/M18.

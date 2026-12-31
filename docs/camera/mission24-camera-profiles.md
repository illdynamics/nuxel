# Mission 24 — Seven Camera Profiles

Resolver: `shell/nuxel-camera-native/nuxel_camera_caps.py` (`resolve_profile`,
JS mirror in `pwa/nuxel-apps/camera-gallery/js/capability-model.js`). Both load
the SAME schema v2 document; parity is regression-tested via the node harness.

## Profiles

balanced · performance · maximum_quality · high_resolution_video · slow_motion · low_power · pro_custom

- Resolution is dynamic from the capability model — no fabricated native modes
  to satisfy profile names. Each profile declares per-role preview/photo/video
  mode ids plus optional fallbacks; unavailable profiles are disabled with a
  meaningful reason (`ProfileUnavailable`), never silently substituted.
- `pro_custom` resolves to explicit user overrides (preview_mode/photo_mode/
  video_mode prefs); null entries fall back to balanced resolution.
- Per-camera independence: profile selection is stored per role; switching a
  lens reloads that role's preferences and never alters another camera's state.

## Slow-motion floor

slow_motion requires a native sensor mode ≥60 fps for preview/video on the
role; if none is available/exposed it raises ProfileUnavailable with the best
fallback named (e.g. rear_main gated rows need `rear_main_60` arming + M24B
qualification). No fake FPS: 3P9-A10's native readout is recorded as the exact
source-backed 60.04 fps, processed output 60.

## Owner-pinned everyday configuration (preserved)

rear_wide (S5K3P9 ultrawide): **3P9-A10 — 2304×1728 @ 60 FPS**,
PHYSICALLY_VERIFIED_HISTORICAL, production-exposed by default. Native sensor
readout / processed output / live preview / saved photo / encoded video remain
distinct fields in the model; no physically unqualified configuration is
advertised as qualified.

## Fallback chains (default gates OFF)

Example: rear_main slow_motion preview falls back through the gated chain only
when `rear_main_60`/`maximum_modes` are armed; with default gates the profile
either resolves to an exposed mode or reports unavailable — deterministically,
identically on GTK and PWA. Tests: test-mission24a-capability.py (11 tests),
test-mission24a-switching.py (profile gating + per-camera independence).

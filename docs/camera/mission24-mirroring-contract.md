# Mission 24 — Mirroring Contract (§13)

Three independent per-camera controls: mirror live preview, mirror saved photos,
mirror recorded videos. All eight combinations supported across all five cameras
(rear_main, rear_wide, rear_tele, front_main, front_aux). Tests:
test-mission24a-switching.py (all 8 combos × 5 cameras), test-mission24a-gtk.py
(pipeline topology per combination), test-mission24a-pwa.py (PWA wiring).

## Canonical vs user mirroring

- Canonical mounting correction is a hardware fact applied at the provider
  boundary: front sensors arrive pre-mirrored (Mission 12 behaviour preserved).
- User mirroring applies on top, in final upright image coordinates. The PWA
  computes `flip = want !== canonicalMirrored(role)` so front cameras with the
  default ON preference get NO extra CSS flip (no double mirroring), while an
  explicit OFF flips back to the what-others-see orientation. Rear cameras flip
  only when the user enables it.
- Saved-photo/video mirroring is applied by the native pipeline reading the same
  PreferenceStore: GTK `build_preview_pipeline` uses two tee branches — "frames"
  (display + conditional videoflip) and "still" (independent photo-mirror flip,
  jpegenc q92); `build_record_pipeline` applies a conditional videoflip before
  vp8enc. Viewer-only transforms never masquerade as saved-media transforms.

## Path selection

GPU path preferred where supported (nuxel-isp --mirror DMA-BUF → GPU per model
`mirroring.gpu_path`), CPU fallback always available (`cpu_fallback: true`).
Bayer interpretation and rotation are handled before the flip so no incorrect
Bayer read or double mirror occurs. Asymmetric synthetic fixtures verify actual
transformed output (batch 3 fixture tests); encoded-video transformation uses
the native host software codec path (VP8) — MFC/hardware decode remain deferred.

## Defaults (new preferences only; existing explicit prefs preserved)

- Rear roles: OFF / OFF / OFF. front_main, front_aux: ON / OFF / OFF.
- Personal Nuxel Camera preferences never alter third-party camera output or
  another application's active recording (§19).

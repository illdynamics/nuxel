# Mission 24 — Mirroring Contract (§13)

Three independent per-camera controls: mirror live preview, mirror saved photos,
mirror recorded videos. All eight combinations supported across all five cameras
(rear_main, rear_wide, rear_tele, front_main, front_aux). Tests:
test-mission24a-switching.py (all 8 combos × 5 cameras), test-mission24a-gtk.py
(pipeline topology per combination), test-mission24a-pwa.py (PWA wiring).

## Canonical vs user mirroring

- M23B R12 verified that Snapshot and COSMIC mirror their own viewfinders.
  The provider rotates all roles upright and supplies unmirrored pixels.
  Front mirror defaults apply only in the viewfinder. The camera provider
  profiles leave the ISP mirror flag off on both fronts.
- Camera Web applies mirror_preview via CSS and mirror_photo on the JPEG
  canvas. The HTTP recorder uses mirror_video only on the VP8 branch.
- Saved-photo/video mirroring is applied by the native pipeline reading the same
  PreferenceStore: GTK `build_preview_pipeline` uses two tee branches — "frames"
  (display + conditional videoflip) and "still" (independent photo-mirror flip,
  jpegenc q92); `build_record_pipeline` applies a conditional videoflip before
  vp8enc. Viewer-only transforms never masquerade as saved-media transforms.

## Path selection

GPU and CPU paths share the same crop and rotation axes. Both leave
viewfinder mirroring to the consumer. Asymmetric synthetic fixtures verify actual
transformed output (batch 3 fixture tests); encoded-video transformation uses
the native host software codec path (VP8) — MFC/hardware decode remain deferred.

## Defaults (new preferences only; existing explicit prefs preserved)

- Rear roles: OFF / OFF / OFF. front_main, front_aux: ON / OFF / OFF.
- Personal Nuxel Camera preferences never alter third-party camera output or
  another application's active recording (§19).

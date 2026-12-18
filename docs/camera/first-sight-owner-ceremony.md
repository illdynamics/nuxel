# FIRST SIGHT — Owner BAM-A-LAM Ceremony (2026-12-18)

## What is already verified (no owner needed)

The two hardest blockers are solved and proven live on the device:

1. **The rear-main camera produces a genuine color pipeline.** A native provider
   (`shell/nuxel-camera-portal/nuxel_camera_provider.py`) captures the physical
   S5K2L4 RAW10 (2016x1512 GRBG), demosaics and colour-converts it to NV12
   (software ISP), and publishes a real PipeWire camera node
   (`org.nuxel.Camera.main`, `media.class=Video/Source`, `media.role=Camera`).
   Measured: 120 RAW frames gaps=0, dma/receiver errors=0, 24 FPS sensor rate,
   ~15 FPS processed preview, genuine 1512x2016 JPEG still.

2. **The Software 401 is dead.** The bridge now mints a scoped `native-software`
   bearer (via `LoadCredential`) when the real Software app launches; Software
   sends it; Flatpak mutation endpoints accept it. Unauthenticated = 401,
   self-bootstrap = 403, Security G0 ALL PASS. TLS/GPG untouched.

## What the owner must do (requires an unlocked phone)

The device graphical session is locked, so GUI launches correctly refuse until the
owner unlocks. Please unlock the phone and run this sequence while I monitor the
backend logs:

### Sequence

1. Unlock the phone (screen on, PIN/pattern/whatever).
2. Open the **Nuxel Home** app grid.
3. Open **Software**, search "Camera" (or "Snapshot"), tap **GNOME Camera
   (org.gnome.Snapshot)** and **Install**. Confirm the install completes (it is
   authorised end-to-end now; the backend will log the queued→downloading→installed
   job).
4. Confirm a **Camera** icon (GNOME Camera / Snapshot) appears in the app grid.
5. Open **Nuxel Camera**; point the rear lens at a recognizable, moving, lit
   object (e.g. your hand or a printed target).
   - Expect a **moving colour preview** (not black/frozen).
   - If the preview is upside down or rotated, tell me which way — I will flip the
     rotation (`videoflip method=`) and re-test.
6. Tap the shutter (once wired — see "Known gaps" below); confirm a photo is saved
   and appears in **Gallery** with a correct thumbnail.
7. Open **GNOME Camera** (Snapshot); confirm the same live preview + a photo.
8. Verify both photos in **Gallery**.
9. If video recording is offered, record a few seconds and play it back.
10. Reboot the phone once and confirm both camera apps + Flathub still work without
    any manual SSH step.

## Known gaps (not yet finished — do not claim these)

- The Nuxel Camera shutter button is not yet wired to capture (the provider's
  `capture_photo()` is verified standalone, but the app's save-to-Gallery path is
  pending).
- The provider is not yet started automatically as a session service; for the
  owner test I can start it via SSH on demand (`python3 nuxel_camera_provider.py`).
- GNOME Camera is not yet installed (install is the owner step 3 above).
- Launcher icons + stale GNOME Calls removal are pending.
- Optical colour/white-balance tuning has not been owner-reviewed (headless test
  shows non-flat pixels but not scene fidelity).

## What I will monitor during the ceremony

- `systemctl status nuxel-camera-runtime` (sensor binding)
- `/sys/kernel/debug/17030000.camera-csis/regs` (dma/receiver errors, sequence)
- PipeWire `pw-dump | grep org.nuxel.Camera` (node present while streaming)
- `journalctl -u nuxel-http-bridge` (Software auth + flatpak job progress)
- `journalctl -u nuxel-camera-runtime`

## Success markers

The following are NOT yet emitted (waiting on the owner-visible steps):
`GNOME_CAMERA_INSTALLED_VIA_SOFTWARE`, `NUXEL_CAMERA_REAL_PREVIEW_VERIFIED`,
`GNOME_CAMERA_REAL_PREVIEW_VERIFIED`, `*_PHOTO_GALLERY_VERIFIED`,
`FIRST_SIGHT_REBOOT_PERSISTENCE_VERIFIED`, `FIRST_SIGHT_BAM_A_LAM`.

Already emitted at the mechanism level (see ledger):
- rear-main RAW restored + colour pipeline + 401 fix + portal detection.

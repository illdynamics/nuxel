# ONYX MISSION 14 — FINAL CAMERA AND GALLERY BAMAGEDDON

ACTION ONLY. REMAINING WORK ONLY.

Worktree: ~/x/nuxel-cam-final
Branch: cs/pwn-cam-final
PR: #126
Device: beyond2lte SM-G975F rev26
SSH: nuxel-s10

## 00 — PREREQUISITE OVERRIDE

Mission 13 is previously qualified PASS. Verify its evidence.

Mission 12 daylight optical qualification is temporarily deferred until tomorrow.

It is NIGHTTIME. Do not perform daylight calibration.

Preserve all latest Mission 12 ISP, orientation, AE/AWB and sensor-specific exposure changes.

Proceed with Mission 14 independently of outstanding daylight calibration.

## 01 — RESUME EXISTING IMPLEMENTATION

Read the latest ledger, current-state and Mission 14 acceptance documentation.

Reconcile Git HEAD, dirty changes, deployed binaries and physical device state.

Preserve existing work, including:

- Native GTK Camera preview and JPEG capture.
- Camera Web/PWA implementation.
- Shared CameraRoles and CameraSelectRole interfaces.
- Five physical camera roles.
- Authenticated Gallery media retrieval.
- Existing 155-image decoding qualification.
- Camera media storage integration.
- Mission 13 permissions and privacy enforcement.
- Latest Mission 12 improvements.
- Existing Mission 16 Snapshot functionality.

Do not restart completed hardware investigations.

Check for orphaned Mission 12 processes, stale camera leases and inactive PipeWire publishers. Recover safely before testing.

## 02 — FINISH GTK CAMERA AND CAMERA WEB

Inspect and complete the existing implementations in:

- shell/nuxel-camera-native
- pwa/nuxel-apps/camera-gallery
- services/nuxel-bridge
- configs/nuxel/camera

Finish both graphical frontends:

- Real moving camera preview.
- All five physical lens selections.
- Correct lens labels and active-lens indication.
- Reliable preview startup.
- Reliable switching and readiness handling.
- Shutter availability only when ready.
- Correct aspect ratio.
- Correct application-level orientation handling.
- Front preview mirroring without double transformations.
- Supported camera controls.
- Permission and error UI.
- Mobile layout.
- Camera privacy indicator.
- Clean application closure.

Do not recalibrate optical profiles tonight.

Fix application-level rotation defects where objectively verifiable. Preserve unresolved sensor calibration dependencies for Mission 12.

## 03 — FINISH PHYSICAL LENS SWITCHING

Qualify all five physical cameras in both GTK and Camera Web:

- rear_main
- rear_wide
- rear_tele
- front_main
- front_aux

Complete the outstanding 20 directed lens transitions per frontend.

Verify actual sensor identity, new moving frames, correct role selection, profile loading and previous sensor release.

No stale previews, incorrect lens labels or leaked leases.

Reuse matching valid evidence rather than repeating already qualified transitions.

## 04 — FINISH PHOTOGRAPHY AND GALLERY

Capture at least one genuine JPEG per physical camera per frontend, reaching ten verified new photographs.

Verify independent JPEG decoding, dimensions, orientation, hashes and genuine image content.

Finish the actual graphical Gallery acceptance.

Resolve any remaining:

- Cannot be decoded errors.
- Unauthorized media requests.
- Broken thumbnails.
- Missing camera photographs.
- Incorrect storage roots.
- Gallery launch failures.
- GTK-to-Gallery navigation failures.
- Incorrect application identity.
- Broken image viewing.
- Persistence after closing and reopening.

Verify existing valid images and all newly captured photographs through the actual Gallery application.

Preserve authenticated application-bound media access.

Never solve Gallery problems by making private media anonymously accessible.

Verify deletion, where applicable, using dedicated test photographs only.

## 05 — PERMISSIONS AND LIFECYCLE

Complete outstanding acceptance for:

- Camera permission allowed.
- Camera permission denied.
- Permission restoration.
- Live permission revocation.
- Global camera disable.
- Privacy indication.
- 20 open/close cycles.
- 10 forced application termination recovery cycles.
- Camera STREAMOFF when idle.
- Successful subsequent reacquisition.

Distinguish raw sensor capture from actual processed PipeWire frame delivery.

Investigate inactive publishing or zero converted frames if encountered during an active consumer session.

Preserve Mission 13 security qualification.

## 06 — DEPLOY AND FINALIZE

Build and deploy only affected canonical artifacts.

Verify installed hashes and actual running binaries, including the PWA host if modified.

You are authorized to gracefully close, relaunch and restart camera applications and relevant camera services within the exclusive camera testing window.

Preserve rollback artifacts.

No unnecessary reboot, TWRP flash or unrelated service interruption.

Native Linux only. No Android HAL, Bionic, libhybris, fake frames or permission bypasses.

After three distinct failed approaches to one blocker, document and escalate that blocker while continuing independent outstanding work.

Update Mission 14 acceptance documentation, current-state, implementation-plan and run-ledger.

Commit and push verified changes normally.

Keep PR #126 open and unmerged.

Report PASS only for genuinely satisfied gates. If an optical dependency remains, explicitly report the deferred gate separately from completed application functionality.

Provide final GTK/PWA/Gallery acceptance matrix, remaining blockers, artifact hashes, commit SHA, reboot/flash count and BAM-O-METER.

STOP AT MISSION 14 BOUNDARY.

FINISH THE CAMBAM. NO UNNECESSARY REPETITION.

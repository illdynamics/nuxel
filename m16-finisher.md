# ONYX MISSION 16 — FINAL INDEPENDENT LINUX CAMERA BAMAGEDDON

ACTION ONLY. REMAINING WORK ONLY.

Worktree: ~/x/nuxel-cam-final
Branch: cs/pwn-cam-final
PR: #126
Device: beyond2lte SM-G975F rev26
SSH: nuxel-s10

## 00 — PREREQUISITES

Verify Mission 15 functional PASS and existing Mission 13–14 qualification.

Mission 12 daylight optical qualification is temporarily deferred until tomorrow.

Do not block independent application engineering solely on documented daylight optical dependencies.

It is NIGHTTIME. Do not perform daylight calibration.

Preserve all latest Mission 12–15 improvements.

## 01 — RECOVER EXISTING MISSION 16 BAMs

Read latest Mission 16 acceptance documentation, current-state, implementation-plan and run-ledger.

Inspect actual installed application, runtime, deployed artifacts and Git state.

Previous Mission 16 work demonstrated:

- org.gnome.Snapshot 51.0.
- Native aarch64 Flatpak runtime.
- GNOME platform aarch64/51.
- Actual graphical application launch.
- Standard camera portal access.
- Genuine 1920x1080 JPEG photography.
- Genuine H264 video recording.
- Real microphone audio.
- Corrected XDG media directory handling.
- Corrected user session environment.
- WirePlumber session-bus recovery.

Verify and preserve this evidence and implementation.

Do not reinstall historical artifacts over newer compatible implementations.

Do not replace Snapshot unless a genuine unresolved compatibility blocker requires an alternative maintained application.

## 02 — FINISH NUXEL SOFTWARE INTEGRATION

Inspect Nuxel Software and nuxtore-flatpak.js.

Complete outstanding supported graphical installation workflow:

- Trusted Flathub remote.
- Application catalog discovery.
- Search for Snapshot.
- Correct AppStream metadata.
- Application description and icon.
- Architecture compatibility.
- Runtime dependency resolution.
- Authentication.
- Installation progress.
- Successful installation.
- Installed-state detection.
- Application drawer refresh.
- Correct launcher icon.
- Normal graphical session launch.
- Removal.
- Reinstallation.

Verify through the actual Nuxel Software graphical application.

Command-line Flatpak installation alone is not sufficient acceptance.

Preserve user photographs and recordings during removal/reinstallation tests.

No sideload-only solution.

## 03 — STANDARD LINUX CAMERA COMPATIBILITY

Validate independent Snapshot operation through standard native Linux interfaces:

- XDG desktop portal.
- PipeWire camera stream.
- WirePlumber session management.
- GStreamer multimedia stack.
- Standard microphone access.
- Normal Flatpak sandbox.
- Correct application identity.

Do not introduce a Nuxel-specific fork of Snapshot merely to bypass standard interfaces.

Ensure the independent application uses genuine physical camera frames.

Verify correct camera discovery and all five physical camera roles through supported selection mechanisms.

If Snapshot does not expose a native five-lens selector, investigate standard camera selection compatibility or the existing Nuxel system-level role selection mechanism.

Document the actual selection interface. Do not pretend Snapshot exposes controls it does not have.

## 04 — COMPLETE PHYSICAL MEDIA ACCEPTANCE

Reuse previously qualified Snapshot photographs and recordings where compatible.

Complete outstanding physical tests:

- Real moving preview from each of the five sensors.
- At least one genuine JPEG per physical sensor.
- At least one genuine audiovisual recording per physical sensor.
- Minimum 15-second recordings.
- Representative 30-second recording.
- Representative 60-second recording.
- Actual recorded microphone sound.
- Measured audiovisual synchronization.
- Independent decoding.
- Correct orientation and aspect ratio.
- Clean media finalization.

Use real physical movement and consented audible test sound.

Measure A/V synchronization with correlated physical events.

Do not claim synchronization solely from stream metadata.

Record unresolved daylight-dependent optical quality separately.

## 05 — GALLERY AND STORAGE

Verify Snapshot photographs and videos are saved to correct user-owned media directories.

Verify they appear in Nuxel Gallery.

Test actual graphical photo viewing and video playback with audible sound.

Preserve authenticated media access.

Verify:

- Correct XDG Pictures and Videos directories.
- Correct ownership and permissions.
- Persistent media after application restart.
- No incorrect root HOME paths.
- No inaccessible media.
- No duplicate or corrupted entries.

## 06 — PERMISSIONS AND LIFECYCLE

Complete outstanding independent application qualification:

- Camera permission granted.
- Camera permission denied.
- Microphone permission granted.
- Microphone permission denied.
- Permission restoration.
- Live permission revocation.
- Application identity isolation.
- Global camera disable.
- Privacy indication.
- 20 graphical launch/close cycles.
- 10 forced termination recovery cycles.
- Successful camera reacquisition.
- Clean microphone release.
- No leaked camera leases.
- No stale ISP workers.

Use the existing qualified graphical testing mechanism.

Do not treat a persistent touch-injection workaround as proof that any underlying kernel defect has been fixed.

## 07 — PERSISTENCE AND NON-REGRESSION

Persist all required corrections in canonical repository source and packaging.

Preserve and verify the existing XDG media directory and WirePlumber session recovery fixes.

Verify normal application launch after supported installation and session lifecycle events.

Run affected Mission 13 permission, Mission 14 photography/Gallery and Mission 15 recording regressions.

Build and deploy only affected artifacts.

Verify installed hashes and running processes.

No unnecessary reboot or TWRP flash.

Native Linux only. No Android HAL, Bionic, libhybris, fake frames, sandbox weakening or permission bypasses.

Boot-critical changes require exact artifact qualification, verified backup, rollback and explicit owner approval.

After three distinct failed approaches to one blocker, document and escalate it while completing independent remaining work.

## 08 — FINALIZE

Update Mission 16 acceptance documentation, current-state, implementation-plan and run-ledger.

Record:

- Application and runtime versions.
- Supported installation workflow evidence.
- Physical five-sensor acceptance matrix.
- Photograph and video evidence.
- Audio and synchronization measurements.
- Permission and lifecycle results.
- Artifact hashes.
- Remaining limitations.
- Commit SHA.
- Reboot and flash count.

Provide SCP commands for representative photographs and recordings.

Keep private media outside Git.

Commit and push verified changes normally.

Keep PR #126 open and unmerged.

Declare MISSION_16_PASS only with genuine supported Software installation, independent graphical photography, audiovisual recording and applicable acceptance evidence.

Record inherited Mission 12 optical dependencies separately.

STOP AT MISSION 16 BOUNDARY.

NO ANDROID. NO FAKE CAMERA. NO SHORTCUTS.

NATIVE LINUX FLATPAKBAM.

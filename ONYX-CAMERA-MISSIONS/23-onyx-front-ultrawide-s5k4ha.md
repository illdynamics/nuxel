# ONYX MISSION 23 — OPERATION PENGUIN WIDE SELFIE

## Objective

Transform the Samsung Galaxy S10+ S5K4HA front auxiliary camera into a fully functional, independently selectable front wide-angle camera for Nuxel.

Do not restrict this sensor to depth sensing. Enable genuine full-colour photography, live preview and video recording using its wider field of view.

## Execution contract

- Repository: `~/x/nuxel-cam-final`
- Branch: `cs/pwn-cam-final`
- PR: #126, keep open and unmerged.
- Target: Samsung Galaxy S10+ beyond2lte SM-G975F rev26.
- Read the latest implementation plan, current-state and run-ledger.
- Preserve all previously qualified camera functionality.
- Native Linux only. Zero Android HAL, Bionic or libhybris dependencies.
- No fabricated frames, simulated camera functionality or unsupported capability claims.
- Coordinate exclusive access to the handset.
- No speculative flashes or boot-critical modifications without artifact-specific owner authorization.

## Prerequisites

Verify Missions 01–22 have passed their applicable acceptance gates.

Reuse the existing native camera processing, switching, PipeWire, camera portal, GPU acceleration and DMA-BUF infrastructure.

Do not reimplement already working functionality.

## Hardware baseline

S5K4HA front auxiliary sensor:

- Native resolution: 3104 × 2326.
- Approximately 8 megapixels.
- Nominal field of view: 90 degrees.
- Native RAW10 capture already qualified.
- Approximately 24 FPS at the currently qualified full-resolution mode.
- Two-lane MIPI CSI-2.
- I2C endpoint: 6-0010.
- CSIS receiver: 17090000.

The front main S5K3J1 has a nominal field of view of approximately 80 degrees.

Verify the actual usable field of view of both sensors. Do not falsely advertise the S5K4HA as having the same field of view as the rear ultrawide camera.

## Phase 1 — Independent front-wide camera qualification

- Verify genuine physical S5K4HA capture.
- Verify RAW packing, Bayer pattern, colour processing and black-level correction.
- Validate exposure, gain, white balance and supported controls.
- Ensure correct orientation, aspect ratio and image alignment.
- Compare the physical field of view against the S5K3J1 front main camera.
- Verify that the wider image is genuinely obtained from the S5K4HA sensor, not simulated through cropping or software effects.
- Determine supported photo and video modes from actual hardware evidence.

## Phase 2 — Native processing and acceleration

Integrate the S5K4HA with the qualified native image-processing pipeline.

Reuse the GPU acceleration and DMA-BUF infrastructure established in Mission 21 wherever supported.

Ensure:

- Correct full-colour preview.
- Correct brightness and contrast.
- Natural colour reproduction.
- Correct sensor orientation.
- Correct selfie preview mirroring.
- Consistent saved-image orientation.
- No stretching, incorrect cropping or aspect-ratio distortion.
- Stable frame delivery.
- Correct resource cleanup.

Measure actual performance and document any remaining hardware limitations.

## Phase 3 — Nuxel Camera integration

Expose both front-facing cameras as independently selectable camera options:

- Front main: 1×.
- Front wide: Wide, or an accurately calibrated zoom-equivalent label.

When switching to the front-facing camera, make the front-wide option clearly accessible.

Implement:

- Live preview.
- Photo capture.
- Video recording.
- Synchronized microphone audio.
- Gallery integration.
- Camera switching during supported application states.
- Correct orientation during device rotation.
- Correct front-camera mirroring behaviour.
- Persistence of supported camera preferences.

Do not expose unsupported autofocus, stabilization or flash controls.

## Phase 4 — Third-party application compatibility

Expose the front-wide camera through the existing native PipeWire and camera portal infrastructure.

Validate compatibility with:

- Nuxel Camera.
- GNOME Camera / Snapshot.
- The additional installed third-party camera application.
- GStreamer camera consumers.
- Browser/WebRTC camera consumers where supported.

Ensure applications can identify the front-wide camera independently where their camera-selection interfaces support it.

Preserve all existing privacy and permission gates.

## Phase 5 — Switching and resource arbitration

Reuse the Mission 11 switching and shared-resource arbitration infrastructure.

Verify:

- Front main to front wide.
- Front wide to front main.
- Front wide to every rear camera.
- Every rear camera to front wide.
- Repeated preview start and stop.
- Concurrent-client rejection or supported arbitration.
- Crashed-client recovery.
- Correct release of clocks, regulators, PHY, receiver and memory resources.
- No stuck streams, deadlocks or resource leaks.

## Phase 6 — Physical acceptance

Complete and document:

- 50 successful front-main/front-wide switches.
- 50 successful front/rear camera switches.
- 20 preview start/stop cycles.
- 20 genuine front-wide photographs.
- At least 10 minutes of sustained front-wide video recording.
- Correct Gallery playback and saved-image orientation.
- Concurrent-client and crashed-client recovery tests.
- Suspend/resume qualification.
- Reboot persistence qualification.
- Regression tests across all five physical cameras.

Obtain physical owner confirmation of the actual wider field of view and recognizable image quality when required.

Do not fabricate owner confirmation or declare visual acceptance without evidence.

## Phase 7 — Final integration

- Resolve all reproducible implementation defects.
- Update the camera capability matrix.
- Update packaging and deployment manifests.
- Update implementation-plan, current-state and run-ledger.
- Add automated regression tests.
- Document actual supported resolutions, frame rates, controls and field of view.
- Commit and push qualified changes to `cs/pwn-cam-final`.
- Keep PR #126 open and unmerged.

## Acceptance gate

Declare `MISSION_23_PASS` only when the S5K4HA functions as a genuine, independently selectable front wide-angle camera with:

- Correct live colour preview.
- Working photography.
- Working video recording.
- Correct orientation and mirroring.
- Stable camera switching.
- Native application integration.
- Qualified third-party compatibility.
- Verified resource cleanup.
- Suspend/resume and reboot persistence.
- No regressions across the other four cameras.
- Zero Android userspace dependencies.

If an owner-dependent test or unresolved hardware blocker prevents completion, preserve the working implementation and report the exact remaining blocker.

Report final BAM-O-METER separately from measured acceptance results.

ACTION ONLY. IMPLEMENT, TEST, FIX, QUALIFY, COMMIT AND PUSH.

GIVE THE PENGUIN ITS WIDE SELFIE EYE.

COLLECT THE FINAL CAMAGEDDON BAM.

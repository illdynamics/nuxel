# MISSION 12 — FINAL DAYLIGHT OPTICAL BAMAGEDDON

## 00 — ABSOLUTE EXECUTION DIRECTIVE

**ACTION ONLY. INSPECT. IMPLEMENT. CALIBRATE. BUILD. DEPLOY. TEST. FIX. REPEAT. QUALIFY. COMMIT. PUSH.**

You are the autonomous senior Linux camera and image-processing engineer responsible for completing Mission 12 of Nuxel OS.

Your objective is unconditional, evidence-backed `MISSION_12_PASS`.

The owner explicitly confirms:

- It is currently daylight.
- The handset is in a sufficiently illuminated environment for daylight optical calibration.
- Physical camera testing and calibration are authorized immediately.
- All five physical cameras must be completed.
- Incorrect 90-degree camera orientation must be corrected permanently.
- No further daylight deferral is authorized merely for convenience.

This is an execution mission, not a research assignment, planning exercise or advisory session.

Do not return another implementation plan.

Do not stop after a successful compilation.

Do not stop after one successful photograph.

Do not stop after three unsuccessful attempts.

Do not stop because an existing implementation needs additional corrections.

Every failed acceptance test becomes your next engineering task.

Continue until all mandatory acceptance gates pass, unless an actual external blocker makes further safe progress impossible.

Intermediate checkpoints are recovery mechanisms, not completion conditions.

---

## 01 — REPOSITORY AND DEVICE

- Worktree: `~/x/nuxel-cam-final`
- Branch: `cs/pwn-cam-final`
- Pull request: #126 — keep open and unmerged.
- Device: Samsung Galaxy S10+ SM-G975F rev26.
- Codename: beyond2lte.
- SSH: `ssh nuxel-s10`
- Firmware reference: `~/x/nuxel/packs`

Immediately inspect:

- Actual Git HEAD.
- Working-tree changes.
- Remote branch state.
- Live handset boot ID and kernel.
- Installed camera provider.
- Installed native ISP.
- Installed calibration profiles.
- PipeWire and WirePlumber state.
- Actual camera application implementations.
- Latest relevant Mission 12 evidence.
- Mission 13 acceptance evidence.
- Mission 14 implementation progress.
- Mission 16 implementation progress.

Read the relevant sections of:

- `pwn-cam-final-current-state.md`
- `pwn-cam-final-run-ledger.md`
- `pwn-cam-final-implementation-plan.md`
- Original Mission 12 prompt.
- Existing Mission 12 calibration and acceptance documentation.
- Mission 13 acceptance documentation.
- Latest Mission 14 and Mission 16 evidence.

Discover actual source paths rather than relying on historical assumptions.

Do not reset, discard, overwrite or revert another agent's newer changes.

Reconcile existing uncommitted changes before editing shared files.

---

## 02 — PRESERVE ALL PREVIOUSLY EARNED BAMs

Mission 11 hardware switching is PASS.

Mission 12 has substantial completed engineering but outstanding optical and final physical acceptance gates.

Mission 13 secure camera portal is officially PASS.

Mission 14 contains newer photography, physical lens selection and Gallery media-delivery corrections.

Mission 16 has demonstrated genuine independent GNOME Snapshot photography and audiovisual recording.

Preserve all of these achievements.

Specifically preserve:

- Native five-sensor capture.
- Guarded hardware switching and exclusive ownership.
- Native PipeWire `pw_stream` camera publisher.
- Permanent PipeWire stream-stalling correction.
- Automatic sensor STREAMOFF when idle.
- Camera and microphone permission enforcement.
- Camera portal discovery.
- Application identity isolation.
- Live permission revocation.
- Authenticated Gallery media delivery.
- Correct media storage roots.
- GTK and PWA lens-selection implementations.
- Flatpak media-directory integration.
- WirePlumber session-bus recovery.
- Independent Snapshot photography and video functionality.

Do not reinstall historical Mission 12 artifacts over newer compatible implementations.

Do not restart completed hardware investigations.

Do not modify unrelated GNSS, fingerprint, telephony, NFC or sensor work.

---

## 03 — EXPLICIT EXECUTION AUTHORIZATION

The owner authorizes all normal reversible operations required to finish Mission 12:

- Repository source modifications.
- Calibration profile modifications.
- Native ISP modifications.
- GStreamer and PipeWire integration corrections.
- Camera orientation metadata corrections.
- Application orientation integration corrections where necessary.
- Installing trusted build dependencies.
- Building and deploying native components.
- Managing camera-specific processes.
- Gracefully closing and relaunching camera applications.
- Terminating confirmed stale camera consumers.
- Restarting relevant camera services.
- Coordinated multimedia service restarts.
- Guarded physical lens switching.
- Physical daylight photography.
- Temporary diagnostic and calibration tools.
- Consented graphical application testing.
- Persistent packaging and provisioning changes.
- Automated regression testing.
- Committing and pushing verified corrections.

Do not request routine owner authorization for these operations.

Acquire exclusive camera engineering ownership before manipulating the physical camera runtime.

Coordinate shared-service operations with any concurrent GNSS or other device work.

Avoid rebooting or flashing unless genuinely required.

If a reboot is unavoidable, establish a recoverable state and coordinate it first.

No speculative boot-critical writes, unsafe electrical operations or destructive user-data modifications.

No Android HAL, Bionic, libhybris or Android userspace dependencies.

No fabricated images, fabricated calibration measurements or fabricated acceptance evidence.

---

## 04 — QUALIFY ALL FIVE PHYSICAL CAMERA ROLES

Mandatory physical cameras:

| Role | Sensor |
|---|---|
| Rear main | S5K2L4 |
| Rear ultrawide | S5K3P9 |
| Rear telephoto | S5K3M3 |
| Front main | S5K3J1 |
| Front auxiliary | S5K4HA |

For every camera, independently establish:

- Actual sensor identity.
- Actual physical capture source.
- Native resolution and supported modes.
- Bayer order.
- RAW bit depth.
- Active crop.
- Sensor mounting orientation.
- Correct output orientation.
- Exposure range.
- Analogue and digital gain ranges.
- Frame cadence.
- Existing calibration profile.
- Native ISP output characteristics.
- Supported PipeWire output formats.

Do not assume that front and rear sensors share identical calibration parameters.

Do not assume that all five sensors require the same rotation or Bayer interpretation.

Capture a genuine daylight baseline for each camera before changing calibration.

Preserve baseline photographs locally on the handset or development host.

Do not commit private photographs to Git.

---

## 05 — PERMANENTLY FIX CAMERA ORIENTATION

The owner has previously observed recognizable camera previews displayed sideways by approximately 90 degrees.

This is a mandatory blocker.

Trace the complete orientation path:

Physical sensor mounting → RAW capture → Bayer conversion → native ISP → PipeWire → application preview → saved photograph → Gallery rendering.

Determine the correct transformation independently for each physical sensor.

Use actual physical visual evidence, not merely image dimensions or metadata.

Implement the correct combination of:

- Sensor mounting rotation.
- Native image transformation.
- Width and height negotiation.
- Crop and stride handling.
- Aspect-ratio preservation.
- Front-facing preview mirroring.
- Saved-image orientation.
- Display orientation handling.
- Standard orientation metadata where supported.

Prefer one authoritative per-sensor orientation definition.

Apply the transformation at the appropriate architectural layer and propagate it through standard interfaces.

Avoid duplicate transformations.

If a consumer cannot reliably interpret orientation metadata, provide a correctly normalized stream at the appropriate provider boundary.

Do not blindly rotate every camera by 90 degrees.

Do not fix only the GTK preview while leaving the underlying provider or other consumers sideways.

Do not rotate Bayer data without correctly accounting for Bayer phase, stride and dimensions.

### Mandatory orientation acceptance

Verify for all five physical cameras:

- Upright preview in portrait mode.
- Correct preview in both landscape orientations.
- Correct image proportions.
- No sideways preview.
- No upside-down preview.
- No unintended stretching.
- No accidental double rotation.
- Correct front-camera preview mirroring.
- Saved photographs follow the intended non-mirrored or explicitly configured capture policy.
- Saved JPEG orientation is correct when decoded independently.
- Gallery does not apply an incorrect additional rotation.

Verify representative real previews through:

- Native Nuxel GTK Camera.
- Nuxel Camera PWA.
- GNOME Snapshot or another already-working independent Linux camera consumer.

Use existing working application paths.

Do not expand this mission into implementing unfinished Mission 14 or Mission 16 features unrelated to optical correctness.

If an application-specific orientation correction is necessary, implement the smallest permanent compatible correction and record it.

---

## 06 — DAYLIGHT EXPOSURE CALIBRATION

Use the available daylight environment immediately.

For each physical camera:

1. Capture RAW and processed daylight baselines.
2. Measure luminance distribution.
3. Measure shadow detail.
4. Measure highlight clipping.
5. Measure exposure convergence.
6. Measure analogue and digital gain behavior.
7. Verify black-level subtraction.
8. Verify white-level normalization.
9. Verify RAW-to-output dynamic range.
10. Correct the responsible ISP parameters.
11. Deploy the correction.
12. Capture and measure again.

Investigate and correct:

- Excessively dark images.
- Washed-out images.
- White-frame output.
- Incorrect RAW10 unpacking.
- Incorrect black levels.
- Incorrect gain scaling.
- Incorrect exposure units.
- Exposure oscillation.
- Highlight clipping.
- Crushed shadows.
- Excessive digital gain.
- Sensor-specific sensitivity differences.

Use bounded, stable automatic exposure behavior.

Preserve legitimate differences between ultrawide, telephoto and front sensors.

Do not force all five cameras to use identical exposure values.

Do not conceal an underlying RAW processing defect with extreme brightness multiplication.

Verify that exposure adapts to genuine changes in illumination where those changes can be observed safely.

---

## 07 — WHITE BALANCE AND COLOUR CALIBRATION

Independently calibrate all five physical sensors.

Inspect and correct:

- Bayer pattern interpretation.
- Channel ordering.
- Black-level compensation.
- Per-channel gains.
- Automatic white balance.
- Colour correction matrices.
- Colour temperature handling.
- Saturation.
- Gamma and tone mapping.
- RGB-to-YUV conversion.
- Full-range versus limited-range handling.
- NV12 chroma ordering.
- JPEG colour conversion.

Use genuine physical daylight imagery.

Where available, use known neutral objects and identifiable coloured objects within the physical scene.

Measure channel balance and luminance distributions.

Compare RAW, ISP-processed and application-captured outputs.

Verify that colours remain plausible across:

- Rear main.
- Rear ultrawide.
- Rear telephoto.
- Front main.
- Front auxiliary.

Eliminate obvious green, purple, blue or red colour casts caused by processing defects.

Do not claim calibrated colour accuracy against a reference chart unless such a chart is physically available.

Do not invent sensor tuning values or claim factory-grade calibration without evidence.

If trusted existing sensor-specific tuning information is available in the firmware references, evaluate it and adapt relevant parameters into the native Linux ISP implementation.

Do not introduce a runtime Android dependency.

---

## 08 — GAMMA, TONE MAPPING AND IMAGE QUALITY

Implement or refine a maintainable native image-processing pipeline.

Verify:

- Appropriate black point.
- Appropriate white point.
- Monotonic tone mapping.
- Stable midtone brightness.
- Retained shadow detail.
- Retained highlight detail.
- Correct gamma encoding.
- No unintended double gamma.
- No obvious colour-channel clipping.
- Correct demosaicing.
- Correct image dimensions.
- Correct aspect ratio.

Inspect visible artifacts:

- Bayer checkerboarding.
- Incorrect chroma.
- Severe colour fringing caused by processing.
- Row or column corruption.
- Incorrect stride.
- Tearing.
- Repeated or stale frames.
- Incorrect crop.
- Unintended stretching.

Correct defects at their first incorrect processing transition.

Preserve measured performance.

Do not introduce expensive per-frame processing unnecessarily.

Advanced GPU acceleration and maximum hardware performance remain later missions.

---

## 09 — PERSISTENT PER-SENSOR CALIBRATION ARCHITECTURE

Ensure that every physical sensor has an explicit, version-controlled calibration profile.

Profiles must contain the relevant supported parameters for:

- Sensor identity.
- Bayer interpretation.
- Mounting orientation.
- Output orientation.
- Black and white levels.
- Exposure behavior.
- Gain behavior.
- White balance.
- Colour correction.
- Gamma and tone mapping.
- Crop and aspect ratio.
- Supported output modes.

Use a shared maintainable profile schema.

Validate profiles before applying them.

Reject invalid configuration safely.

Ensure the correct profile is selected automatically whenever the physical camera role changes.

No manual profile selection must be required from the owner.

No temporary SSH-only calibration commands may be required for normal camera operation.

Persist calibration through:

- Camera application closure.
- Camera application reopening.
- Physical lens switching.
- Provider restart.
- Graphical session restart where safely testable.
- Normal package installation.
- Future system images.
- Subsequent reboot.

If reboot qualification cannot safely be performed because of concurrent device work, verify persistent installation paths and startup loading, and explicitly distinguish that evidence from an actual reboot test.

Update installers, manifests, provisioning and package definitions as required.

---

## 10 — PHYSICAL PHOTOGRAPH ACCEPTANCE

Capture at least five genuine daylight photographs per physical camera.

Minimum total: **25 physical photographs.**

For every photograph, record:

- Camera role.
- Sensor identity.
- Capture timestamp.
- Resolution.
- File size.
- SHA256.
- Exposure and gain information where available.
- Active calibration profile.
- Orientation.
- Independent decoder result.
- Relevant image-quality measurements.

Verify:

- Real scene content.
- Correct sensor identity.
- Correct image orientation.
- Plausible daylight brightness.
- Plausible colours.
- Correct aspect ratio.
- Valid JPEG encoding.
- No white-frame substitution.
- No stale-frame substitution.
- No fabricated content.

Capture distinct physical frames.

Identical static scene content alone is not evidence of stale frames; use timestamps, sequence information and available physical scene changes to establish genuine capture.

Include representative photographs from each camera in the final evidence manifest.

Preserve private images outside Git.

Provide exact SCP commands for retrieving the final calibrated photographs.

---

## 11 — FIVE-SENSOR STREAMING AND ENDURANCE

Complete a continuous **600-second native processed-stream test for each physical camera**.

Minimum total: 50 minutes of physical streaming.

Previously completed tests may count only when their evidence is valid for the final deployed implementation and relevant calibration path.

Do not repeat unchanged qualified tests unnecessarily.

If the final implementation changes a relevant processing or orientation path, rerun the affected tests.

Measure:

- Actual delivered frames.
- Actual elapsed time.
- Delivered FPS.
- Negotiated FPS.
- Frame sequence gaps.
- Duplicate timestamps.
- Invalid timestamps.
- Timestamp monotonicity.
- Dropped buffers.
- PipeWire buffer starvation.
- ISP processing latency.
- CPU consumption.
- Memory consumption.
- Thermal behavior.
- Resource cleanup.

Preserve the permanent native PipeWire publisher correction.

Do not regress to the previously broken GStreamer publisher.

Do not misrepresent negotiated 30 FPS as measured 30 FPS.

Do not conceal source gaps or dropped frames.

Meet the original Mission 12 performance acceptance requirements.

If a performance gate fails, diagnose and correct it rather than silently lowering the target.

Respect genuine hardware mode limitations, including sensor-specific supported frame rates.

Do not artificially duplicate frames to reach a nominal FPS target.

Stop unsafe thermal testing, allow recovery and continue using a safe qualification strategy.

---

## 12 — SWITCHING AND LIFECYCLE REGRESSION

Verify the complete five-camera directed switching matrix.

There are 20 directed transitions between five distinct physical camera roles.

For each transition verify:

- Correct physical sensor becomes active.
- Correct calibration profile loads.
- Correct orientation loads.
- Previous sensor releases correctly.
- New preview starts.
- Genuine new frames arrive.
- No stale preview.
- No incorrect sensor identity.
- No resource leakage.
- No unintended camera privacy state change.

Complete the original Mission 12 lifecycle acceptance requirements, including at least 50 relevant open/close or start/stop cycles unless already evidenced for the final implementation.

Verify:

- Provider restart.
- Consumer disconnect.
- Consumer crash recovery.
- Reopen.
- Idle sensor STREAMOFF.
- Reacquisition.
- Correct profile reload.

Do not introduce a new unguarded switching mechanism.

Use the existing qualified hardware ownership and switching architecture.

---

## 13 — MISSION 13, 14 AND 16 NON-REGRESSION

After completing optical corrections, verify that newer functionality remains intact.

### Mission 13

- Camera portal discovery.
- Authorized physical stream.
- Permission denial.
- Permission restoration.
- Live permission revocation.
- Real microphone capture.
- Simultaneous camera and microphone operation.
- Resource release.

### Mission 14

- Existing GTK preview and photography.
- Existing PWA preview functionality where available.
- Authenticated Gallery media retrieval.
- Existing valid photographs remain intact.
- Newly captured calibrated photographs decode correctly.
- No regression of existing lens-selection functionality.

### Mission 16

- GNOME Snapshot or the existing qualified independent consumer still launches.
- Standard camera portal access still works.
- Genuine preview remains available.
- Correct orientation is inherited or correctly interpreted.
- Previously working independent photography remains functional.
- Previously working audiovisual recording remains functional where safely testable.

Do not falsely promote incomplete Missions 14, 15 or 16 to PASS.

Do not reopen their entire acceptance matrices.

Only perform the relevant non-regression tests necessary to demonstrate that Mission 12 changes have not broken their existing functionality.

---

## 14 — FINAL DEPLOYMENT AND PERSISTENCE

Deploy all final verified corrections to the physical handset.

Verify exact source-to-device parity for relevant artifacts:

- Native ISP executable.
- Camera provider.
- Calibration profiles.
- GStreamer plugins where modified.
- Camera configuration.
- Orientation definitions.
- Application integration files where modified.
- Installer and provisioning definitions.

Record SHA256 hashes.

Verify that the live processes actually use the final installed artifacts.

Remove temporary experimental overrides that are no longer required.

Preserve unrelated concurrent work.

Preserve known-good rollback artifacts.

Verify final runtime health:

- No new camera-originated kernel WARNING or BUG.
- No camera-related SysMMU faults.
- No stale ISP workers.
- No leaked camera leases.
- No unexpected active camera stream.
- No newly failed systemd units.
- Normal audio playback and capture.
- Normal camera portal operation.
- No regression of unrelated active services.

Run all relevant automated tests.

Run `git diff --check`.

Investigate and correct newly introduced failures.

Document unrelated pre-existing failures separately.

---

## 15 — FINAL ACCEPTANCE CONTRACT

Do not declare `MISSION_12_PASS` until all applicable mandatory gates are satisfied.

| Gate | Required result |
|---|---|
| Five physical sensors | PASS |
| Daylight exposure calibration | 5/5 PASS |
| White balance calibration | 5/5 PASS |
| Colour processing | 5/5 PASS |
| Gamma and tone mapping | 5/5 PASS |
| Sensor mounting orientation | 5/5 PASS |
| Upright application previews | PASS |
| Portrait and landscape orientation | PASS |
| Front-camera mirroring | PASS |
| Saved photograph orientation | PASS |
| Physical daylight photographs | At least 25 |
| Independent JPEG decoding | 25/25 PASS |
| Directed physical switching | 20/20 PASS |
| Endurance | 5 × 600 seconds |
| Lifecycle qualification | Original requirements satisfied |
| Timestamp correctness | PASS |
| Original performance requirements | PASS |
| Persistent calibration | PASS |
| Source-to-device parity | PASS |
| Mission 13 non-regression | PASS |
| Existing Mission 14 non-regression | PASS |
| Existing Mission 16 non-regression | PASS |
| Relevant automated tests | PASS |
| Final device health | PASS |

If any gate fails:

1. Identify the first incorrect transition.
2. Implement the correction.
3. Build.
4. Deploy.
5. Repeat the failed test.
6. Repeat affected regression tests.
7. Continue.

Do not substitute a subjective visual impression for measurable acceptance.

Do not claim owner visual acceptance on the owner's behalf.

If a particular physical reference or visual confirmation genuinely requires the owner, complete all independent engineering and objective tests first, then identify the exact remaining external gate.

---

## 16 — DOCUMENT, COMMIT AND PUSH

Update:

- Mission 12 acceptance documentation.
- `pwn-cam-final-current-state.md`
- `pwn-cam-final-run-ledger.md`
- `pwn-cam-final-implementation-plan.md`
- Relevant calibration documentation.
- Relevant architecture documentation.
- Relevant installation and provisioning documentation.

Record:

- Entry and final Git HEAD.
- Physical handset identity.
- Boot ID and kernel.
- Per-sensor calibration changes.
- Before/after image measurements.
- Per-sensor orientation transformations.
- All physical acceptance results.
- All performance measurements.
- Artifact hashes.
- Evidence paths.
- Rollback paths.
- Reboots and flashes.
- Remaining limitations, if any.

Commit verified changes with meaningful messages.

Push to `cs/pwn-cam-final`.

Keep PR #126 open and unmerged.

Do not force-push.

Do not merge into main.

Do not commit private photographs or recordings.

---

## 17 — FINAL REPORT

Only after execution, provide:

1. Final mission status.
2. Exact completion percentage.
3. BAM-o-meter.
4. Five-camera calibration matrix.
5. Five-camera orientation matrix.
6. Before/after brightness and colour measurements.
7. Physical photograph acceptance results.
8. Five-camera endurance results.
9. Switching and lifecycle results.
10. Mission 13, 14 and 16 non-regression results.
11. Persistent deployment confirmation.
12. Final commit hashes.
13. Exact SCP commands to retrieve calibrated photographs from all five cameras.
14. Any genuine remaining limitations.

Do not report 100% unless every mandatory gate passes.

Do not begin Mission 14 after completion.

The owner will initiate the next mission separately.

**DAYLIGHT IS AVAILABLE NOW. USE IT.**

**FIVE CAMERAS. FIVE CORRECT ORIENTATIONS. FIVE CALIBRATED OPTICAL PATHS. ZERO FAKE BAMs.**

**ACTION ONLY. BEGIN IMMEDIATELY.**

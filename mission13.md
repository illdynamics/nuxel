# MISSION 13 — OPERATION NIGHT PORTAL BAMAGEDDON

## 00 — OWNER AUTHORIZATION AND PREREQUISITE OVERRIDE

ACTION ONLY. IMPLEMENT, BUILD, DEPLOY, TEST, FIX, QUALIFY, COMMIT AND PUSH.

The owner explicitly authorizes Mission 13 to proceed without unconditional MISSION_12_PASS.

Mission 12 engineering qualification is complete. Daylight optical calibration is temporarily deferred because it is dark outside.

Record the following:

- MISSION_12_ENGINEERING_PASS=YES
- OPTICAL_DAYLIGHT_QUALIFICATION=DEFERRED_BY_OWNER
- MISSION_12_DOWNSTREAM_ENGINEERING_AUTHORIZED=YES
- MISSION_13_EXECUTION_AUTHORIZED=YES

This authorization explicitly supersedes the original Mission 13 prerequisite requiring unconditional MISSION_12_PASS.

DO NOT STOP because daylight calibration is pending.

DO NOT attempt to complete daylight calibration tonight.

DO NOT fabricate optical acceptance or mark Mission 12 fully passed.

Mission 13 may achieve its own unconditional PASS when all Mission 13-specific engineering and physical acceptance gates are satisfied.

The outstanding Mission 12 optical gate remains recorded separately and will be completed later under sufficient lighting.

## 01 — Repository and target

- Worktree: `~/x/nuxel-cam-final`
- Branch: `cs/pwn-cam-final`
- PR: #126, keep open and unmerged.
- Device: Samsung Galaxy S10+ beyond2lte SM-G975F rev26.
- Last qualified baseline commit: `91c9ef47af495c8006ec510241e5195ea33d7d50`
- Last qualified kernel: `4.14.253-g73727632c863-dirty #18`
- Firmware reference: `~/x/nuxel/packs`
- SSH: `ssh nuxel-s10`

Read:

- `pwn-cam-final-current-state.md`
- `pwn-cam-final-implementation-plan.md`
- `pwn-cam-final-run-ledger.md`
- `docs/camera/mission12-mission13-handover.md`
- `docs/camera/mission12-daylight-follow-up.md`

Verify current HEAD and actual live device state. Do not assume the historical boot ID or artifact state remains unchanged.

Preserve unrelated work and coordinate with any concurrent GNSS or fingerprint agents.

## 02 — Preserve the Mission 12 breakthroughs

The following gates were qualified during Mission 12:

- Five physical camera sensors.
- Native V4L2 capture.
- Native ISP processing.
- PipeWire reconnect correction.
- Buffer ownership safety tests.
- Multi-consumer regression.
- Five-eye 60-second qualification.
- 50/50 strict and steady start/stop cycles.
- 5/5 ten-minute endurance tests.
- 3,000 seconds total endurance.
- 86,593 delivered endurance frames.
- 20/20 directed switching transitions.
- Production artifact integration.
- System regressions.

The qualified PipeWire client-node module is:

`/usr/lib64/pipewire-0.3/libpipewire-module-client-node.so`

Qualified SHA256:

`743dccca05d1747d8d1bdebb755799cf7e659b14c5c4c59806d1f78e08f3df1e`

Tracked correction:

`shell/nuxel-camera-portal/pipewire/0001-client-node-retire-dead-consumer-busy.patch`

Installer:

`shell/nuxel-camera-portal/install-pipewire-client-node.sh`

Preserve this correction and its tested ownership semantics.

Do not replace it with an unqualified stock module, experimental override or older candidate.

Do not restart the completed Mission 12 reconnect investigation unless a new reproducible regression requires it.

If changes affect previously qualified ownership or buffer-lifetime behavior, rerun the affected qualification gates.

## 03 — PRIMARY MISSION: restore secure application camera access

The owner reports that the currently installed graphical camera applications no longer work.

Mission 12 handover explicitly identifies camera portal integration as outstanding Mission 13 work.

Investigate the actual failure immediately.

Inspect:

- `shell/nuxel-camera-portal`
- Camera portal ownership changes in commit `47a0e660`
- Camera runtime services.
- Native ISP provider.
- PipeWire daemon and session configuration.
- WirePlumber.
- D-Bus service registration and activation.
- XDG Desktop Portal.
- Camera portal backend selection.
- Permission store.
- Application identities.
- Flatpak sandbox integration.
- Normal graphical user session.
- Camera node publication and discovery.
- Runtime lease acquisition and release.

Determine why the existing applications cannot obtain a working preview.

Do not assume the disabled system-level camera portal is itself the complete root cause.

Fix the actual integration defects.

## 04 — Production camera portal architecture

Implement and deploy one authoritative, standards-compatible camera access architecture.

Ensure:

- Correct session-scoped service activation.
- Correct D-Bus service ownership.
- No competing or duplicate portal implementations.
- Correct public camera portal interfaces.
- Correct PipeWire remote FD transport.
- Correct application identity propagation.
- Per-application authorization.
- Correct permission persistence.
- Correct permission denial.
- Correct permission revocation.
- Correct session ownership.
- Correct camera node discovery.
- Correct provider activation on authorized demand.
- Correct provider shutdown when no longer needed.
- Correct privacy indicators.
- Correct error propagation.
- Correct resource cleanup.

Use standard XDG Desktop Portal camera interfaces wherever applicable.

Verify actual AccessCamera and OpenPipeWireRemote behavior, including the returned remote connection and authorized node visibility.

Do not expose unrestricted physical camera devices or unrelated PipeWire nodes to sandboxed applications.

Do not use:

- Global chmod workarounds.
- Root GUI applications.
- Broad Flatpak device grants.
- Permission bypasses.
- Fabricated authorization.
- Fake camera nodes or frames.
- Android HAL.
- Bionic.
- libhybris.
- Android userspace dependencies.

The Nuxel camera stack must remain genuinely native Linux.

## 05 — All five physical cameras

Integrate the existing qualified camera runtime and switching infrastructure.

Required sensors:

1. Rear main — S5K2L4.
2. Rear ultrawide — S5K3P9.
3. Rear telephoto — S5K3M3.
4. Front main — S5K3J1.
5. Front auxiliary — S5K4HA.

Ensure each sensor can be reached through the authorized shared camera architecture where supported.

Preserve guarded switching leases and shared hardware arbitration.

Never force unsupported simultaneous physical sensor combinations.

Maintain the currently qualified processed output targets:

- Rear main: approximately 30 FPS.
- Rear ultrawide: approximately 30 FPS processed.
- Rear telephoto: approximately 30 FPS.
- Front main: approximately 30 FPS.
- Front auxiliary: approximately 24 FPS.

Higher processed frame rates, GPU acceleration and maximum sensor modes belong to Missions 21 and 22.

Do not unnecessarily expand Mission 13 into those missions.

## 06 — RESTORE ALL THREE GRAPHICAL CAMERA APPLICATIONS

Discover the exact installed application identities and launch mechanisms for:

- Nuxel Camera.
- GNOME Camera / Snapshot.
- The additional installed independent camera application.

Use the actual normal graphical user session.

Do not substitute a root-only GStreamer test for application functionality.

For every application:

1. Launch the real graphical application on the handset.
2. Observe the actual application startup.
3. Diagnose permission, provider or portal failures.
4. Resolve shared backend integration defects.
5. Request camera access through the correct authorization path.
6. Verify genuine moving live preview wherever supported.
7. Verify that displayed frames originate from a physical camera.
8. Close the application normally.
9. Verify release of camera resources.
10. Reopen the application and verify recovery.

The owner wants to see the actual applications opening and working on the phone.

Restore their shared camera-access foundation during Mission 13.

Full application-specific photography, Gallery, UI, recording and independent Software installation qualification remain assigned to Missions 14–16.

If an application requires a larger application-specific implementation, record that dependency precisely and complete all shared portal-side work now.

Do not declare an application working merely because its backend publishes a node.

## 07 — Permissions and privacy qualification

Physically test:

- First-time camera authorization.
- Authorized camera access.
- Explicit camera denial.
- Permission revocation.
- Access after revocation.
- Reauthorization.
- Application identity isolation.
- Unauthorized client rejection.
- Application close.
- Session disconnect.
- Application crash.
- Provider crash recovery.
- Repeated reconnect.
- Concurrent-client arbitration.
- Lock/unlock behavior.
- Camera privacy indicator behavior.

Verify that revoked or unauthorized clients cannot continue receiving camera frames.

Verify that closing or killing a consumer does not leave an orphaned camera lease or permanently busy PipeWire buffer.

Preserve the Mission 12 CAS-hardened ownership correction.

Test multiple consumers without violating the physical sensor resource constraints.

No privacy or security gate may be weakened to achieve a preview.

## 08 — Microphone and audio integration

Mission 15 owns complete synchronized video recording, but Mission 13 must ensure the shared access architecture supports the necessary authorized microphone path.

Verify:

- Existing PipeWire audio services.
- WirePlumber session management.
- Authorized microphone discovery.
- Application microphone access.
- Microphone permission denial.
- Camera and microphone access together.
- Correct cleanup after client termination.
- No audio service regression.

Preserve working speaker, microphone, earpiece and telephony audio functionality.

Do not disrupt ongoing calls or unrelated audio clients.

## 09 — Physical acceptance without daylight

Daylight optical calibration is explicitly deferred.

Use available artificial lighting or an illuminated consented test scene to verify:

- Genuine physical image delivery.
- Moving preview.
- Non-frozen frames.
- Correct sensor identity.
- Frame dimensions.
- Frame cadence.
- Monotonic timestamps.
- No invalid or duplicate timestamps.
- Stable reconnect.
- Permission behavior.
- Resource cleanup.

Do not require final color accuracy, daylight white balance or calibrated exposure to complete Mission 13.

Keep all five calibration profiles honestly marked according to their actual qualification state.

If preview remains unexpectedly dark under adequate artificial lighting, investigate whether the problem is caused by application format negotiation, incorrect buffer interpretation or another Mission 13 integration defect.

Do not dismiss every black preview as deferred optical calibration.

A working camera stream and a calibrated camera image are different acceptance gates.

## 10 — Qualification matrix

Complete and document:

- Five physical sensor paths through the authorized architecture.
- Real independent authorized portal client.
- Permission denial and revocation.
- Correct D-Bus and PipeWire session ownership.
- At least 60 seconds of representative authorized streaming per sensor.
- At least 20 application open/close cycles.
- At least 10 forced consumer termination/reconnect cycles.
- Multi-consumer regression.
- Correct resource arbitration.
- No orphaned leases.
- No permanent EBUSY stalls.
- No unexplained sustained frame-rate degradation.
- No camera-originated kernel faults.
- Actual graphical application recovery tests.
- Authorized microphone access and audio regression tests.

If an application-specific limitation belongs to Mission 14, 15 or 16, distinguish it from a Mission 13 portal defect.

Do not claim universal application compatibility without actual evidence.

## 11 — Live deployment and persistent integration

The owner authorizes all necessary safe runtime implementation and deployment work, including:

- Source modifications.
- Incremental builds.
- Required package installation.
- Guarded runtime artifact deployment.
- Camera service configuration.
- Session service configuration.
- D-Bus activation configuration.
- Portal configuration.
- Appropriate service restarts.
- Application launches.
- Consented physical camera and microphone tests.
- Normal Git commits and pushes.

Deploy the final implementation to the actual handset.

Do not leave the solution as an uninstalled patch or temporary test harness.

Integrate the appropriate service files, configuration, activation mechanisms and installation logic into the repository.

Ensure normal session startup is configured correctly.

Full reboot and cold-boot persistence qualification remains Mission 18, but do not knowingly introduce temporary-only dependencies that Mission 18 must unnecessarily replace.

Preserve backups and rollback paths.

Boot-critical changes, partition writes, flashes and disruptive reboots require separate owner authorization and exact artifact qualification.

Avoid unnecessary reboots.

Keep SSH connectivity available.

## 12 — System regression protection

Verify relevant system health before and after deployment:

- Camera runtime.
- PipeWire.
- WirePlumber.
- Audio playback and capture.
- Graphical session.
- Touchscreen.
- GPU/display.
- Wi-Fi and mobile networking.
- GNSS/SSP services.
- Fingerprint services.
- Telephony services.
- Failed systemd units.
- Kernel warnings.
- SysMMU faults.
- Camera resource release.
- Idle camera behavior.

Preserve other agents' work.

Do not overwrite unrelated changes or modify unrelated subsystems merely to simplify camera integration.

## 13 — STRICT EXECUTION CONTRACT

This is an implementation mission, not a research mission.

Do not stop after:

- Reading documentation.
- Identifying a root cause.
- Writing a patch.
- Building a candidate.
- Installing a candidate.
- Publishing a PipeWire node.
- Obtaining the first frame.
- Passing a single command-line test.
- Opening one graphical application.
- Encountering an ordinary implementation error.

When a test fails:

1. Capture the actual evidence.
2. Identify the failing layer.
3. Implement a source-backed correction.
4. Build and deploy safely.
5. Repeat the affected test.
6. Continue toward the complete acceptance gate.

Do not repeat identical unsuccessful experiments.

The original three-attempt rule must not become an excuse to abandon the entire mission. After three distinct evidence-backed failures, reassess the approach, record the blocker and continue independent work. Pursue further safe, technically justified approaches where available.

Only stop incomplete for a genuine safety boundary, unavailable required owner interaction, inaccessible hardware, exhausted execution resources or an unresolved blocker with no remaining justified safe approach.

Daylight calibration is explicitly NOT a reason to stop Mission 13.

No premature victory reports.

No fake BAM.

## 14 — Final deliverables

Update:

- `pwn-cam-final-current-state.md`
- `pwn-cam-final-implementation-plan.md`
- `pwn-cam-final-run-ledger.md`
- Canonical camera acceptance documentation.

Create:

`docs/camera/mission13-camera-portal-acceptance.md`

Include:

- Actual root cause of the broken camera applications.
- Final portal architecture.
- D-Bus interfaces and service ownership.
- Permission model.
- PipeWire integration.
- Five-sensor qualification matrix.
- Three-application recovery matrix.
- Microphone access results.
- Denial and revocation results.
- Crash and reconnect results.
- Installed artifact hashes.
- Service activation configuration.
- Rollback instructions.
- System regression results.
- Remaining application-specific work.
- Explicit deferred daylight optical qualification.
- Mission 14 handover.

Keep private photographs, recordings, credentials and backups out of Git.

Run relevant automated tests, security gates and `git diff --check`.

Commit verified implementation and push normally to `cs/pwn-cam-final`.

Never force-push.

Never merge PR #126.

## 15 — Final acceptance gate

Declare MISSION_13_PASS only when the actual Mission 13 portal, authorization, streaming, recovery and cleanup requirements have been physically demonstrated.

Report:

- MISSION_12_ENGINEERING_PASS=YES
- OPTICAL_DAYLIGHT_QUALIFICATION=DEFERRED_BY_OWNER
- CAMERA_PORTAL_INTEGRATION=PASS/BLOCKED
- AUTHORIZED_PORTAL_STREAM=PASS/BLOCKED
- CAMERA_PERMISSION_DENIAL=PASS/BLOCKED
- CAMERA_PERMISSION_REVOCATION=PASS/BLOCKED
- CAMERA_SESSION_OWNERSHIP=PASS/BLOCKED
- CAMERA_CRASH_RECOVERY=PASS/BLOCKED
- CAMERA_RESOURCE_CLEANUP=PASS/BLOCKED
- FIVE_SENSOR_PORTAL_ACCESS=PASS/BLOCKED
- NUXEL_CAMERA_PREVIEW=PASS/BLOCKED
- GNOME_CAMERA_PREVIEW=PASS/BLOCKED
- THIRD_CAMERA_APP_PREVIEW=PASS/BLOCKED
- MICROPHONE_ACCESS=PASS/BLOCKED
- LIVE_DEPLOYMENT=PASS/BLOCKED
- SYSTEM_REGRESSIONS=PASS/BLOCKED
- MISSION_13_PASS or MISSION_13_BLOCKED
- READY_FOR_MISSION_14=YES/NO

Report exact final commit SHA, installed artifact hashes, reboot/flash count, remaining limitations and subjective BAM-O-METER separately.

Mission 12 daylight calibration remains deferred and must not prevent Mission 13 PASS when Mission 13's own gates are satisfied.

Stop only at the completed Mission 13 boundary or a genuine unavoidable blocker.

Do not start Mission 14 automatically.

BEGIN EXECUTION NOW.

RESTORE THE PENGUIN'S FIVE EYES TO THE GRAPHICAL APPLICATIONS.

NO DAYLIGHT EXCUSES.

NO HALF-FINISHED PORTAL.

REAL NATIVE CAMERA ACCESS.

OPERATION NIGHT PORTAL BAMAGEDDON.

COLLECT THE MISSION 13 BAM.

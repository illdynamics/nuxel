# MISSION 13 — THE LAST PORTAL: CAMAGEDDON

## 00 — ABSOLUTE EXECUTION CONTRACT

ACTION ONLY. IMPLEMENT. BUILD. DEPLOY. TEST. FIX. REPEAT. QUALIFY. COMMIT. PUSH.

Your assignment is to finish the entire remaining Mission 13 implementation on the physical Samsung Galaxy S10+.

You are continuing an advanced working implementation.

Do not restart Mission 13 from scratch.

Do not stop after another partial breakthrough.

Do not deliver another research-only report.

Do not voluntarily finish until all mandatory Mission 13 acceptance gates pass.

NO FAKE BAM. NO PERMISSION BYPASSES. NO HALF-FINISHED CAMERA PORTAL.

## 01 — Continuation checkpoint

- Worktree: `~/x/nuxel-cam-final`
- Branch: `cs/pwn-cam-final`
- Latest reported commit: `39ef8ba8`
- PR: #126
- Device: Samsung Galaxy S10+ beyond2lte
- SSH: `ssh nuxel-s10`

Read and reconcile:

- Original Mission 13 prompt.
- Latest `pwn-cam-run` log.
- Current implementation plan.
- Current state document.
- Run ledger.
- `docs/camera/mission13-camera-portal-acceptance.md`
- Current Git history and working tree.
- Actual installed handset artifacts and service configurations.

Preserve all newer work.

The handset was left in an intermediate diagnostic state. Reconcile deployed configurations before proceeding.

Do not hard reset the worktree.

Do not overwrite unrelated concurrent development.

## 02 — Preserve all newly earned BAMs

The previous run reported:

- `ProtectHome=yes` replaced with `ProtectHome=read-only`.
- Correct per-user runtime directory access.
- 10/10 portal service restart socket inode matches.
- Genuine PhoshAgent microphone authorization.
- Persistent microphone grant returned.
- 116 genuine NV12 frames over five seconds.
- 1920×1080 negotiated camera resolution.
- 30/1 negotiated frame rate.
- Zero invalid timestamps.
- Zero duplicate timestamps.
- Zero backward timestamps.
- Camera role-switching helper.
- Five-sensor provider changes.
- WirePlumber camera hooks.
- Camera ISP integration.
- Successful policy tests.
- Zero reboots.
- Zero flashes.

Do not regress these achievements.

Verify the exact final deployed artifacts rather than relying exclusively on historical reports.

The measured five-second camera throughput was 23.2 FPS. Investigate sustained throughput after startup and do not misrepresent negotiated FPS as actual delivered FPS.

## 03 — P0: FIX THE REAL XDG CAMERA ARCHITECTURE

The current primary failure is:

`org.freedesktop.portal.Camera.IsCameraPresent=false`

The custom Nuxel backend reports camera availability, but the public XDG Desktop Portal frontend does not.

STOP repeating arbitrary environment-variable combinations, descriptor modifications and uncontrolled frontend restarts.

First establish the exact architecture of the installed XDG Desktop Portal version.

Obtain its matching upstream source, downstream packaging patches and compile configuration.

Inspect:

- Camera frontend implementation.
- PipeWire connection implementation.
- Camera registry discovery.
- Access portal delegation.
- PermissionStore integration.
- `AccessCamera` implementation.
- `OpenPipeWireRemote` implementation.
- Camera availability property updates.
- PipeWire access module integration.
- WirePlumber portal policy.

Determine whether the installed frontend actually invokes `org.freedesktop.impl.portal.Camera` or implements the public camera interface internally.

Do not assume the existence of a supported upstream camera backend interface.

If the custom backend is architecturally incorrect or unused, repair the native frontend integration instead of expanding an unused backend.

Reference upstream documentation:

- https://flatpak.github.io/xdg-desktop-portal/docs/pipewire.html
- https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.Camera.html

Trace the complete source-backed availability decision from the physical camera provider to the public frontend property.

Correct the actual broken state transition.

Do not hardcode `IsCameraPresent=true`.

Do not fabricate camera availability.

## 04 — P0: PIPEWIRE REGISTRY AND CAMERA DISCOVERY

Inspect the live production PipeWire graph from the actual XDG frontend execution context.

Do not rely only on a root-level `pw-dump`.

Compare the graph seen by:

1. Root diagnostic client.
2. Normal graphical user.
3. Actual XDG Desktop Portal process.
4. Authorized portal-connected client.
5. Unauthorized application.

Verify actual node properties:

- `media.class=Video/Source`
- `media.role=Camera`
- Stable node identity.
- Correct device identity.
- Appropriate stream format.
- Genuine physical camera backing.
- Correct node permissions.

Inspect:

- PipeWire version and ABI.
- WirePlumber version and supported configuration layout.
- PipeWire socket ownership.
- `/run/nuxel-wayland/pipewire-0`
- `/run/user/1000/pipewire-0`
- Session runtime directories.
- PipeWire connection properties.
- Camera node visibility.
- Registry event delivery.
- Portal-specific PipeWire access modules.
- Portal-specific WirePlumber policy.
- `pipewire.access.portal.app_id`
- `pipewire.access.portal.media_roles`

Determine whether the public camera frontend sees the same graph as the camera provider.

Determine whether the camera node is published but filtered, misclassified, inaccessible or removed before discovery completes.

Resolve any lazy provider activation deadlock where camera discovery requires a provider that is not started until permission is granted.

Use correct lifecycle and availability semantics.

Do not keep physical camera capture active unnecessarily just to report camera availability.

Do not expose unrestricted physical camera access to arbitrary applications.

## 05 — P0: RESOLVE PORTAL SERVICE OWNERSHIP CONFLICTS

The previous log shows both:

- `nuxel.portal`
- `nuxel-camera.portal`

Both reference:

`org.freedesktop.impl.portal.desktop.nuxel`

The existing Nuxel file chooser also uses the Nuxel portal infrastructure.

Investigate whether these descriptors and activation files conflict.

Inspect all D-Bus service files, user units, system units, portal descriptors and desktop-specific overrides.

Establish:

- One authoritative public frontend.
- Correct ownership of each backend bus name.
- Correct file chooser backend.
- Correct camera architecture.
- Correct permission dialogue backend.
- Deterministic service activation.
- No competing ownership.
- No duplicate processes.

Preserve the working Nuxel file chooser.

Preserve screenshots, notifications, screen sharing and other unrelated portal functionality.

Remove obsolete diagnostic descriptors only after determining their real role and providing rollback.

Do not replace unrelated portal services to fix camera discovery.

## 06 — P0: FRONTEND EXIT INVESTIGATION

The previous run observed the frontend disappearing or exiting during diagnosis.

A Python ctypes probe also produced a SIGSEGV.

These are not necessarily the same failure.

Establish the actual XDG frontend exit reason with evidence:

- Exact process executable.
- PID and D-Bus unique name.
- systemd invocation ID.
- Exit status.
- Termination signal.
- Service journal.
- Core dump metadata, if applicable.
- Debug symbols and backtrace, if applicable.
- D-Bus ownership changes.
- PipeWire error events.
- Activation and shutdown lifecycle.

Do not attribute the Python diagnostic crash to XDG Desktop Portal without proof.

Do not use broad `pkill -9 -f` commands.

Use precise service management.

If a genuine native crash exists, develop a minimal reproducible test and fix the root cause.

Preserve the qualified PipeWire client-node buffer ownership patch.

Do not replace the patched module with an unqualified stock version.

## 07 — P1: REAL STANDARD PORTAL ACCEPTANCE

After fixing discovery, prove the complete public frontend interface works:

`org.freedesktop.portal.Desktop`

Object:

`/org/freedesktop/portal/desktop`

Interface:

`org.freedesktop.portal.Camera`

Demonstrate:

1. Genuine camera availability.
2. Valid `AccessCamera` request.
3. Correct application identity.
4. Real permission consent or a previously valid grant.
5. Correct asynchronous Request.Response.
6. Successful authorized `OpenPipeWireRemote`.
7. Genuine Unix FD handoff.
8. Correct restricted PipeWire connection.
9. Camera node discovery through that FD.
10. Genuine physical frames through that connection.
11. Correct disconnection and cleanup.

Use an independent normal application client.

A custom backend returning success is not sufficient.

A direct unrestricted PipeWire connection is not sufficient.

A root-only GStreamer pipeline is not sufficient.

Qualify the standard application-facing interface.

## 08 — P1: FINISH MICROPHONE INTEGRATION

The genuine PhoshAgent grant has now succeeded.

Do not spend another session rediscovering the already working consent infrastructure.

Continue from authorization to actual microphone access.

Verify:

- Real application identity.
- Valid microphone grant.
- Correct global microphone policy.
- Correct per-application permission.
- Authorized source discovery.
- Actual physical microphone samples.
- Correct microphone privacy indicator.
- Explicit microphone denial.
- Active microphone revocation.
- Reauthorization.
- Correct stream termination and resource release.

Test microphone access simultaneously with camera preview.

A successful `RequestMicrophone` response does not constitute successful microphone capture.

Do not use prerecorded audio or synthetic samples.

Do not inject grants or bypass PhoshAgent.

Full synchronized video recording remains Mission 15, but authorized simultaneous camera and physical microphone access must work now.

## 09 — P1: RESTORE ALL FIVE PENGUIN EYES

Qualify all physical sensors through the final authorized camera architecture.

- Rear main — S5K2L4.
- Rear ultrawide — S5K3P9.
- Rear telephoto — S5K3M3.
- Front main — S5K3J1.
- Front auxiliary — S5K4HA.

For every sensor:

- Select through the guarded production runtime.
- Verify physical sensor identity.
- Start authorized preview.
- Verify genuine image frames.
- Verify resolution and negotiated format.
- Measure actual delivered FPS.
- Verify frame timestamps.
- Verify moving scene content or appropriate live optical evidence.
- Sustain streaming for at least 60 seconds.
- Close and release all capture resources.
- Reopen and verify recovery.

Preserve existing shared-resource arbitration.

Never force incompatible simultaneous sensor combinations.

Ensure role switching does not leave stale nodes, stale leases, invalid links or inaccessible devices.

Mission 12 optical calibration remains a separate acceptance gate.

Do not block Mission 13 solely because daylight calibration is unavailable.

Do not falsify Mission 12 optical acceptance.

Correct shared application-side orientation, mirroring, stride and geometry defects within Mission 13 scope.

## 10 — P1: THREE REAL CAMERA APPLICATIONS

Qualify:

1. Nuxel Camera.
2. GNOME Snapshot.
3. COSMIC Camera, or the actual third installed camera application if different.

Run through their normal launchers and actual graphical session.

For every application:

- Correct startup.
- Correct camera discovery.
- Permission request.
- Genuine moving camera preview.
- Usable image resolution.
- Correct aspect ratio.
- Correct preview orientation within Mission 13 scope.
- Normal close.
- Camera resource release.
- Successful reopening.

Determine whether each application uses the public XDG portal, a native authorized Nuxel API or another supported camera integration.

All access paths must enforce the same security policy.

Do not patch each camera application merely to conceal a broken shared portal.

Prefer fixing the common architecture.

Do not count a single recognizable screenshot as final application acceptance.

Complete at least 20 combined application open/close cycles, covering all three applications and all supported camera roles.

## 11 — P1: SECURITY AND PRIVACY QUALIFICATION

Demonstrate actual enforcement of:

- Authorized camera access.
- Unauthorized camera rejection.
- Authorized microphone access.
- Unauthorized microphone rejection.
- Camera permission denial.
- Microphone permission denial.
- Active camera permission revocation.
- Active microphone permission revocation.
- Global camera disable.
- Global microphone disable.
- Correct privacy indicators.
- Application identity isolation.
- Session isolation.
- Lock/unlock behavior.
- Client crash recovery.
- Provider crash recovery.
- Concurrent-client arbitration.
- Resource cleanup.

Inspect previously issued remote FDs and cached permissions.

Ensure policy changes prevent continued unauthorized physical capture.

Do not treat a changed permission database record as sufficient proof.

Do not grant all applications unrestricted PipeWire access.

Do not disable security hardening globally.

Do not chmod runtime sockets to world-accessible permissions.

No Android HAL.
No Bionic.
No libhybris.
No Android userspace dependencies.

## 12 — P1: PRODUCTION RESTART AND RECOVERY MATRIX

Run against the final artifact set:

- Portal service restart: 10/10.
- Real consent path after restart: 10/10.
- XDG frontend restart and recovery: 10/10.
- Forced camera consumer termination/reconnect: 10/10.
- Graphical app open/close: 20/20.
- Five physical sensors: 5/5.
- Sustained per-sensor preview: 60 seconds minimum.
- All three graphical applications: 3/3.
- Independent authorized standard portal client: PASS.
- Camera and microphone simultaneously: PASS.
- Permission denial and revocation: PASS.
- Multi-consumer regression: PASS.
- Orphaned leases: 0.
- Permanent EBUSY stalls: 0.
- New camera-originated kernel faults: 0.

The earlier 10/10 session socket checks were a valid milestone but did not prove genuine consent after every restart.

Complete the missing end-to-end recovery qualification now.

Every failed test must enter the implementation and retesting loop.

## 13 — PERSISTENT INSTALLATION

Integrate all successful corrections into canonical Nuxel installation paths.

Verify:

- Production packages.
- Service units.
- D-Bus activation descriptors.
- Portal configuration.
- PipeWire modules.
- WirePlumber policy.
- Runtime directory setup.
- Launcher configuration.
- Privacy configuration.
- Camera provider installation.
- Upgrade and reinstall behavior.
- Installed artifact hashes.
- Repository-to-device parity.

Remove temporary diagnostic dependencies.

Preserve rollback artifacts.

No undocumented manually installed production components.

No temporary environment variables required for normal application operation.

No manual intervention required to make the camera frontend discover cameras after normal service initialization.

Full cold-boot qualification remains Mission 18, but all installed changes must be persistent now.

## 14 — EXECUTION AUTHORIZATION AND SAFETY

Authorized:

- Source implementation.
- Incremental compilation.
- Package installation.
- Targeted service restarts.
- Session portal corrections.
- Guarded runtime deployments.
- Camera and consented microphone tests.
- Reversible configuration changes.
- Normal Git commits and pushes.

Avoid unnecessary reboots.

Boot-critical changes, partition writes, kernel flashes and disruptive reboots require separate owner authorization.

Other agents may be working on GNSS, fingerprint and additional subsystems.

Do not interrupt unrelated hardware investigations.

Do not restart GNSS/SSP firmware.

Do not modify secure fingerprint storage.

Preserve networking and SSH connectivity.

Preserve active telephony.

Coordinate any shared PipeWire or graphical session changes that could disrupt other work.

Baseline and verify unrelated service health before and after deployment.

## 15 — BLOCKER EXTERMINATION LOOP

For each remaining defect:

1. Capture the precise failure.
2. Locate the first incorrect state.
3. Inspect the responsible version-matched source.
4. Form a falsifiable hypothesis.
5. Implement the smallest justified correction.
6. Build incrementally.
7. Deploy safely.
8. Retest the original failure.
9. Run affected regressions.
10. Proceed to the next unresolved acceptance gate.

Do not repeat failed experiments without new evidence.

Do not issue dozens of equivalent service restarts.

Do not spend the entire execution budget on arbitrary portal descriptor permutations.

If the current implementation disagrees with upstream architecture, correct the architecture.

If a particular test requires owner consent, request only that interaction and continue independent work while awaiting it.

Do not end execution simply because another partial BAM was earned.

Stop incomplete only for a genuine safety boundary, unavailable required hardware or owner interaction, exhausted execution resources, or an evidenced blocker with no remaining justified safe approach.

## 16 — FINAL DELIVERABLES

Update:

- `pwn-cam-final-current-state.md`
- `pwn-cam-final-implementation-plan.md`
- `pwn-cam-final-run-ledger.md`
- `docs/camera/mission13-camera-portal-acceptance.md`

Document:

- Root cause of the public frontend camera discovery failure.
- Correct upstream XDG camera architecture.
- Final PipeWire and WirePlumber integration.
- D-Bus ownership and activation architecture.
- Five-sensor qualification.
- Three-application qualification.
- Microphone sample delivery.
- Privacy and permission enforcement.
- Crash and restart recovery.
- Performance measurements.
- Installed artifact hashes.
- Persistent deployment.
- Rollback instructions.
- Separate Mission 12 optical acceptance status.
- Mission 14 handover.

Run relevant automated tests and `git diff --check`.

Commit and push to `cs/pwn-cam-final`.

Keep PR #126 open.

Never force-push.

Never merge without owner authorization.

## 17 — FINAL BAM ACCEPTANCE MATRIX

Report each independently:

```text
PORTAL_SESSION_BUS_ACCESS=PASS/BLOCKED
PORTAL_SERVICE_RESTART_RECOVERY=PASS/BLOCKED
PHOSHAGENT_CONSENT_FLOW=PASS/BLOCKED
XDG_FRONTEND_CAMERA_DISCOVERY=PASS/BLOCKED
XDG_FRONTEND_STABILITY=PASS/BLOCKED
PIPEWIRE_PORTAL_ACCESS_CONTROL=PASS/BLOCKED
STANDARD_ACCESS_CAMERA=PASS/BLOCKED
STANDARD_OPEN_PIPEWIRE_REMOTE=PASS/BLOCKED
AUTHORIZED_PHYSICAL_CAMERA_STREAM=PASS/BLOCKED
INDEPENDENT_PORTAL_CLIENT=PASS/BLOCKED
FIVE_SENSOR_PORTAL_ACCESS=PASS/BLOCKED
NUXEL_CAMERA_PREVIEW=PASS/BLOCKED
GNOME_SNAPSHOT_PREVIEW=PASS/BLOCKED
THIRD_CAMERA_APP_PREVIEW=PASS/BLOCKED
MICROPHONE_PHYSICAL_SAMPLES=PASS/BLOCKED
SIMULTANEOUS_CAMERA_MICROPHONE=PASS/BLOCKED
CAMERA_PERMISSION_DENIAL=PASS/BLOCKED
CAMERA_PERMISSION_REVOCATION=PASS/BLOCKED
MICROPHONE_PERMISSION_DENIAL=PASS/BLOCKED
MICROPHONE_PERMISSION_REVOCATION=PASS/BLOCKED
APPLICATION_IDENTITY_ISOLATION=PASS/BLOCKED
SESSION_OWNERSHIP=PASS/BLOCKED
PRIVACY_INDICATORS=PASS/BLOCKED
LOCK_UNLOCK_BEHAVIOR=PASS/BLOCKED
MULTI_CONSUMER_REGRESSION=PASS/BLOCKED
CONSUMER_CRASH_RECOVERY=PASS/BLOCKED
PROVIDER_CRASH_RECOVERY=PASS/BLOCKED
RESOURCE_CLEANUP=PASS/BLOCKED
FILE_CHOOSER_REGRESSION=PASS/BLOCKED
LIVE_DEPLOYMENT=PASS/BLOCKED
PERSISTENT_INSTALLATION=PASS/BLOCKED
SYSTEM_REGRESSIONS=PASS/BLOCKED

MISSION_13_PASS or MISSION_13_BLOCKED
READY_FOR_MISSION_14=YES/NO
```

Include:

- Final commit SHA.
- Exact deployed artifact hashes.
- Physical test counts.
- Automated test counts.
- Actual measured FPS.
- Reboot count.
- Flash count.
- Outstanding limitations.
- Subjective BAM-O-METER separately from measured acceptance.

Only declare MISSION_13_PASS when all mandatory gates genuinely pass.

Do not automatically start Mission 14.

## 18 — BEGIN IMMEDIATE EXECUTION

Recover the current implementation.

Preserve the session bus BAM.

Preserve the PhoshAgent BAM.

Investigate the actual upstream XDG Camera implementation.

Exterminate the public frontend discovery blocker.

Finish all five eyes.

Finish all three camera applications.

Finish genuine microphone access.

Finish security and privacy.

Finish persistent deployment.

Test everything.

Fix everything that fails.

Commit. Push. Qualify.

FIVE EYES. THREE APPS. ONE SECURE NATIVE LINUX CAMERA ARCHITECTURE.

THE LAST PORTAL SHALL FALL.

VIVA LA CAMAGEDDON.

BEGIN EXECUTION NOW.

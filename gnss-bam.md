# OPERATION XXX — GNSS FINAL BAMAGEDDON: NO MORE DETOURS

ACTION ONLY. AUTONOMOUS IMPLEMENTATION. REMAINING WORK ONLY. FULL COMPLETION MISSION.

Repository: `illdynamics/nuxel`

Branch: `cs/pwn-gnss-final`

PR: #127

Worktree: `~/x/nuxel-pwn-gnss-final`

Last reported pushed checkpoint: `3691ad5c`

Target: Samsung Galaxy S10+ (beyond2lte, SM-G975F).

## 1. PRIMARY OBJECTIVE

Continue directly from the latest recovered and operational Nuxel baseline.

Complete every remaining GNSS implementation, hardware qualification, location-provider integration, privacy configuration, Settings, Quick Settings and application integration requirement.

Do not repeat completed implementation work or previous firmware reverse-engineering missions.

Do not stop after compilation, successful flashing, protocol discovery, synthetic tests or intermediate breakthroughs.

The final objective is fully functional native Linux location services, including genuine satellite positioning, with zero Android userspace dependencies.

## 2. CURRENT CHECKPOINT — PRESERVE COMPLETED WORK

The previous operations established:

- Genuine BCM47752 firmware GetVersion communication.
- ASIC identification `0x004775b0`.
- ROM version `0x0004527c`.
- Application firmware version `0x0006431f`.
- 479/479 acknowledged firmware MemoryWrites.
- Successful native firmware RAM initialization.
- Native RPC-30 request serialization and transmission.
- Shared-owner userspace GNSS receive demultiplexing.
- Native GNSS version IPC.
- Kernel receive-routing defect identified.
- Candidate kernel RX demultiplexing patch implemented.
- Candidate kernel successfully compiled.
- Candidate BOOT image generated and flashed.
- Candidate kernel failed normal boot.
- Subsequent recovery through TWRP completed.
- Working Nuxel BOOT baseline restored.
- SSH connectivity restored.
- CMA256 configuration restored.
- Display and GPU functionality restored.
- Sensor streaming and MCU firmware functionality restored.
- Recovery changes reportedly committed and pushed as `3691ad5c`.

Reconcile these checkpoints against the actual repository, execution ledger and running handset.

Do not assume the failed candidate kernel is currently running.

The handset should now be running normal Nuxel, not TWRP or Download Mode.

The firmware-loader RPC-0 → RPC-3 response is already proven and must not be confused with the outstanding GNSS application-level RPC-30 response.

## 3. OWNER AUTHORIZATION

The owner explicitly authorizes all necessary:

- Native kernel and userspace implementation changes.
- Kernel compilation and BOOT packaging.
- Controlled TWRP recovery operations.
- Verified BOOT-only flashing through TWRP.
- Rebooting into normal Nuxel.
- Safe rollback and recovery.
- Native firmware RAM loading.
- Service restarts and deployments.
- GNSS protocol implementation and qualification.
- Bounded genuine satellite acquisition.
- Location infrastructure, privacy policy and permission changes.
- Settings and Quick Settings implementation.
- Application installation, repair and live testing.
- Production packaging.
- Git commits, pushes and PR updates.

Do not request routine confirmation for authorized operations.

STRICTLY FORBIDDEN:

- Download Mode.
- `reboot bootloader`.
- Heimdall or Odin.
- Flashing BOOT directly from running Nuxel.
- Factory resets or filesystem wipes.
- Bootloader modification.
- Unrelated partition flashing.
- Persistent calibration mutation.
- Overwriting another agent's newer kernel or hardware work.
- Android HAL, Bionic or Android userspace dependencies.
- Fabricated hardware results, coordinates or protocol responses.

Preserve all existing camera, fingerprint, networking, telephony, GPU, display, audio and sensor functionality.

## 4. PHASE A — RECONCILE THE RECOVERED BASELINE

Immediately:

1. Fetch the latest feature branch without discarding local work.
2. Inspect the latest execution ledger, recovery report, implementation plan and current-state document.
3. Identify the running kernel, BOOT SHA256 and effective CMA configuration.
4. Verify SSH connectivity and actual handset operating mode.
5. Verify the recovered display, GPU, sensors and MCU state.
6. Coordinate with other active hardware agents.
7. Locate the previously implemented GNSS kernel patch.
8. Locate the failed candidate BOOT image, build artifacts and captured crash diagnostics.
9. Preserve a verified, currently bootable rollback image on both the host and a recovery-accessible location.

Do not repeat completed firmware discovery, full protocol reverse engineering or unrelated recovery work.

Do not rebuild an outdated kernel baseline.

## 5. PHASE B — FIX THE FAILED GNSS KERNEL DEPLOYMENT

This is the first major outstanding blocker.

Investigate the actual reason the previous GNSS candidate failed to boot.

Compare the failed candidate with the currently working BOOT image.

Inspect:

- Captured pstore and last-kernel diagnostics.
- Kernel configuration differences.
- Kernel source revision and applied patches.
- Compiler, linker and binutils compatibility.
- Kernel compression and image format.
- BOOT header and version.
- Kernel and ramdisk offsets.
- Page alignment.
- DTB and DTBO compatibility.
- Kernel command line.
- Existing camera and sensor modifications.
- CMA configuration.
- Kernel modules and symbol compatibility.
- Display and GPU initialization dependencies.
- Changes made to compiler warning enforcement during the previous build.

Do not blindly reflash the previous failed candidate.

Review the broad compiler warning relaxations introduced during the previous compilation. Correct actual incompatibilities and use a compatible toolchain wherever possible.

Preserve the working kernel's configuration and BOOT packaging contract.

Integrate the smallest correct GNSS RX routing change into the latest working kernel baseline.

Review the existing patch for:

- Correct RPC routing.
- Sensor traffic preservation.
- Fragmented and concatenated transport packets.
- Multiple RPC records per packet.
- Reliable ACK/NACK handling.
- Correct locking and concurrency.
- Bounded receive queues.
- Duplicate prevention.
- Overflow diagnostics.
- Firmware-generation tracking.
- Exactly one authoritative ttyBCM owner.

Do not rewrite the entire transport implementation unnecessarily.

Ensure the kernel patch is maintained in the repository and production build system, not only in a temporary handset source tree.

Compile using existing compatible build artifacts wherever safe.

Require an actual successful build exit code and newly generated kernel artifacts.

Verify `CONFIG_CMA_SIZE_MBYTES=256` and the effective reserved-memory/CMA configuration. Explain any discrepancy rather than silently accepting it.

## 6. PHASE C — CONTROLLED TWRP DEPLOYMENT

Only proceed after the corrected BOOT candidate is fully prepared and verified.

Before rebooting:

- Verify device compatibility.
- Verify BOOT image structure and partition capacity.
- Record candidate SHA256.
- Verify the known-working rollback image SHA256.
- Ensure both images are accessible from the host during recovery.
- Verify battery and power conditions.
- Confirm exclusive hardware coordination.

Enter TWRP using a verified recovery mechanism.

Never enter Download Mode.

Verify actual TWRP mode through ADB, recovery properties and partition mapping.

If automatic recovery entry fails, request only the necessary physical interaction from the owner.

Flash exclusively through TWRP to the confirmed BOOT partition.

The historical mapping is `/dev/block/sda14`, but verify it before writing.

Read back and verify the flashed bytes and SHA256.

Reboot into normal Nuxel.

Require:

- Successful normal boot.
- Restored SSH connectivity.
- Expected patched kernel version.
- Verified GNSS kernel patch presence.
- Effective CMA256 configuration.
- Working GPU and display.
- Working camera baseline.
- Working sensors and auto-rotation.
- Working networking and telephony baseline.
- No new critical kernel errors.

If the candidate fails to boot:

1. Return to TWRP.
2. Capture failure evidence.
3. Restore the verified working BOOT image.
4. Diagnose the actual failure.
5. Correct the candidate before another attempt.

Do not repeat identical failed flashes.

Do not stop after merely restoring the old kernel again.

When the corrected GNSS kernel successfully boots, emit:

**BAM-KERNEL-FINAL: THE BLOODY PENGUIN IS AIRBORNE.**

Immediately continue.

## 7. PHASE D — NAIL GENUINE GNSS APPLICATION COMMUNICATION

The firmware-loader communication milestone is already completed.

The outstanding milestone is genuine, correlated GNSS application communication while the native sensor peer remains operational.

Finish the existing shared-owner transport implementation.

Resolve and qualify:

- `GPSD:CORE_ON` initialization semantics.
- GNSS firmware and service readiness.
- MCU rail ownership.
- Firmware-generation synchronization.
- RPC-30/RPC-31 application transport.
- MEIF transaction correlation.
- Reliable ACK/NACK processing.
- Receive routing and dispatch.
- Timeout, cancellation and recovery.

Send the verified GNSS application version request.

Capture genuine hardware-originated response bytes.

Record:

- Request bytes.
- Actual transport acknowledgement.
- Response bytes.
- RPC and MEIF identifiers.
- Transaction correlation.
- Decoded application version.
- Firmware generation.
- Kernel and userspace RX counters.
- Concurrent sensor health.

Do not substitute the previously proven firmware GetVersion response.

Do not classify successful transmission alone as bidirectional communication.

If the request still times out, determine whether the receiver failed to generate a response, initialization is incomplete, or the receive path is still defective.

Fix the actual cause.

When genuine application communication succeeds, emit:

**BAM-TRANSPORT-FINAL: THE BLOODY PENGUIN CAN TALK GNSS.**

Immediately continue.

## 8. PHASE E — DESTROY THE REMAINING PROTOCOL BLOCKERS

Complete all outstanding production initialization requirements.

### RF configuration

Recover and verify the actual runtime RF subtype.

Select the correct production RF configuration from matched reference evidence.

Verify serialization and capture genuine receiver acceptance.

Do not assume ASIC identity alone establishes RF subtype.

### CNTIN configuration

Complete the production CNTIN serializer.

Verify clock inputs, timing, field widths, signedness, units and ordering against the matched reference implementation.

Capture genuine receiver acceptance.

### Production receiver lifecycle

Complete all remaining initialization dependencies and command ordering.

Implement and qualify:

- Acquisition readiness.
- Start and stop.
- Restart and cancellation.
- Transport interruption recovery.
- Firmware lifecycle recovery.
- Concurrent sensor operation.
- Correct rail and power ownership.

Do not stop after resolving only one blocker.

## 9. PHASE F — FIRST GENUINE SATELLITE FIX

Complete the native satellite acquisition and positioning pipeline.

Use existing recovered decoders, serializers and navigation components wherever possible.

Execute a bounded indoor acquisition attempt first.

Capture genuine supported observations:

- Satellite and constellation identifiers.
- C/N0 and tracking status.
- Elevation and azimuth.
- Pseudorange.
- Doppler.
- Receiver clock information.
- Navigation data.
- Acquisition state.
- Position validity and uncertainty.

Complete any missing navigation solution integration.

Validate genuine position, timestamp, accuracy and fix freshness.

Do not fabricate observations or coordinates.

Do not substitute network positioning for satellite positioning.

When genuine satellite observations are captured, emit:

**BAM-SATELLITES: THE PENGUIN CAN SEE SPACE.**

When the first genuine validated satellite position is obtained, emit:

**BAM-GNSS-FIRST-FIX: NUXEL KNOWS WHERE THE BLOODY HELL IT IS.**

If reception is insufficient indoors, prove that the receiver is genuinely initialized and acquiring before requesting an outdoor test.

Complete all independent implementation and configuration work before waiting for outdoor testing.

## 10. PHASE G — AUDIT AND COMPLETE ALL LOCATION SETTINGS

Perform a comprehensive audit of the existing Nuxel location architecture and every GrapheneOS-inspired location feature previously introduced, planned or partially implemented.

Search the actual repository, existing Settings implementation, configuration files, design documents, previous feature branches and implementation ledgers.

Do not limit the audit to the currently visible Settings controls.

Create an internal inventory of every relevant feature and classify it as:

- Fully implemented and live verified.
- Implemented but unverified.
- Partially implemented.
- Missing.
- Not applicable to this hardware or native Linux architecture.

Implement and repair every applicable missing or incomplete feature.

### Required Settings controls

Provide functional, persistent controls for:

- Global Location Services master switch.
- Standalone GNSS / satellite positioning.
- Assisted GNSS (A-GNSS).
- Internet / network-based positioning.
- Wi-Fi-based positioning where supported.
- Mobile-network-based positioning where supported.
- IP-based positioning where supported.
- Application location permissions.
- Precise versus approximate location where supported.
- Applicable location privacy and assistance-service configuration.

Independent network-provider controls must reflect actual backend capabilities.

Do not expose unsupported options as functional.

### GrapheneOS-inspired privacy and assistance configuration

Audit all previously borrowed or planned GrapheneOS-inspired location features.

Specifically investigate the applicability and implementation status of:

- SUPL assistance configuration.
- SUPL server selection.
- PSDS/XTRA or equivalent satellite assistance-data configuration.
- Assistance-data server selection.
- Assistance-data download enable/disable.
- Network-assisted GNSS privacy controls.
- Direct versus privacy-preserving assistance endpoints where implemented.
- Network-location provider selection.
- Independent Wi-Fi, mobile-network and IP location preferences.
- Location permission enforcement.
- Precise and approximate location handling.
- Any additional GrapheneOS-inspired configuration already present in Nuxel.

Do not assume the BCM47752 supports Qualcomm-specific assistance mechanisms.

Implement native equivalents where technically applicable.

Do not introduce Android dependencies to imitate Android-specific settings.

Do not silently contact Google, Samsung or other third-party assistance endpoints when the selected policy forbids them.

Make the effective assistance provider and relevant privacy implications clear in Settings.

If an option cannot be supported by this hardware, explain the technical limitation and hide or clearly disable it.

Every visible configurable option must have a real backend effect.

### A-GNSS semantics

A-GNSS is assistance for satellite positioning, not a substitute for standalone network positioning.

When GNSS is enabled and A-GNSS is disabled:

- Genuine standalone satellite acquisition must remain possible.
- No GNSS assistance downloads or assistance-specific network requests may occur.

When GNSS and A-GNSS are enabled:

- Only explicitly permitted assistance mechanisms may operate.
- Assistance requests must respect the configured endpoints and privacy policy.
- Position results must remain correctly classified.

When GNSS is disabled:

- A-GNSS must not independently activate satellite acquisition.
- Preserve the saved A-GNSS preference for later use.
- Clearly communicate its effective inactive state.

Internet positioning must be independently configurable from GNSS assistance.

Disabling internet positioning must not implicitly disable explicitly authorized A-GNSS assistance.

## 11. PHASE H — GLOBAL QUICK SETTINGS LOCATION KILL SWITCH

THIS IS A HARD OWNER REQUIREMENT.

The Quick Settings GPS/Location tile is the global master switch for ALL system location services.

It is NOT a satellite-only toggle.

The Settings master switch and Quick Settings tile must control the same authoritative persisted backend policy.

The individual location settings determine HOW location is obtained when the master switch is ON.

### Master OFF behavior

When the Quick Settings tile is switched OFF:

- Disable standalone GNSS acquisition.
- Disable A-GNSS assistance.
- Disable Wi-Fi positioning.
- Disable mobile-network positioning.
- Disable IP/internet positioning.
- Disable all other system location providers.
- Cancel outstanding acquisition requests.
- Revoke active location leases.
- Stop ongoing location updates.
- Cancel location-specific network requests.
- Prevent new location-specific network requests.
- Block cached and stale fix delivery.
- Invalidate previously authorized location request generations.
- Prevent late asynchronous responses from publishing coordinates.
- Deny new application location requests.
- Enforce the disabled state through GeoClue, D-Bus, the native bridge and application-facing APIs.

An application with previously granted location permission must still receive no system location while the master switch is OFF.

No provider may bypass the master switch.

No network fallback may occur.

No cached fix may be returned as a workaround.

Do not disable ordinary internet connectivity, Wi-Fi networking, mobile data, telephony or unrelated network traffic.

Do not disable accelerometer, gyroscope, auto-rotation or other shared MCU consumers.

Preserve the MCU rail when unrelated sensors require it.

### Master ON behavior

When the Quick Settings tile is switched ON:

- Restore the previously saved provider preferences.
- Enable only the providers explicitly selected in Settings.
- Respect per-application permissions.
- Respect configured assistance endpoints.
- Respect privacy restrictions.
- Start acquisition when an authorized application or system client requests it.
- Publish only fresh, valid and authorized location results.

Do not automatically enable every provider.

Do not overwrite saved provider preferences.

Do not silently enable internet positioning when only standalone GNSS was selected.

If no provider is selected, report that location is enabled but no provider is available.

### Authoritative policy model

Maintain a single authoritative persisted policy containing the global master state and individual provider preferences.

Conceptually:

```text
effective_gnss =
    master_enabled AND gnss_enabled

effective_agnss =
    master_enabled AND gnss_enabled AND agnss_enabled

effective_network_location =
    master_enabled AND network_enabled

effective_application_location =
    master_enabled AND application_permission
    AND permitted_provider_available
```

Adapt this model to the existing policy schema without creating duplicate competing configuration files.

All location consumers must use the effective policy, not raw provider preferences.

### Synchronization requirements

- Quick Settings reflects actual backend master state.
- Settings reflects actual backend master state.
- Changing either interface updates the other immediately.
- Provider preferences remain persistent across master toggles.
- Configuration survives service restarts and reboot.
- Backend failures must not produce misleading enabled indicators.
- Master OFF must remain enforced during boot, service startup and recovery.

The Quick Settings tile may retain the existing GPS icon, but its label and semantics must clearly communicate global location control.

No cosmetic-only implementation.

### Privacy scope

The master switch must block all Nuxel-managed system location acquisition and delivery.

Do not falsely claim it can prevent arbitrary third-party websites or applications from independently estimating location using their own external services, public IP address or previously stored data.

Enforce the strongest applicable sandbox and permission restrictions without disabling ordinary internet connectivity.

## 12. PHASE I — COMPLETE NATIVE LOCATION INFRASTRUCTURE

Finish any remaining native daemon, GeoClue and D-Bus integration.

Reuse existing verified infrastructure rather than replacing it unnecessarily.

Verify:

- Native GNSS provider registration.
- Genuine satellite fix publication.
- Correct source attribution.
- Network provider integration.
- Multiple concurrent clients.
- Application permissions.
- Accurate uncertainty reporting.
- Freshness and stale-fix rejection.
- Correct timestamps.
- Provider availability reporting.
- Acquisition cancellation.
- Service interruption recovery.
- Suspend/resume.
- Power management.
- Master-switch enforcement.
- Provider-specific policy enforcement.

Ensure GNSS-only mode cannot return network coordinates.

Ensure network-only mode cannot activate GNSS.

Ensure assisted GNSS results remain correctly distinguished from network-only positioning.

## 13. PHASE J — GNOME MAPS AND NUXEL MAPS

Install, repair or configure both applications as necessary.

Both must appear correctly in the application launcher.

Launch both visibly on the handset and demonstrate actual location behavior.

Verify:

- Genuine satellite positioning.
- Network positioning when explicitly enabled.
- Accurate location source and uncertainty.
- Position updates.
- Acquisition delay handling.
- Permission grant and denial.
- Master-switch OFF behavior.
- Master-switch ON recovery.
- Provider selection changes.
- Simultaneous application location requests.

When the master switch is OFF, neither application may obtain a new system location or receive a cached fix through the location service.

Existing map tiles and ordinary map browsing must remain usable.

Previously displayed location markers must not be presented as current live positions after location is disabled.

Verify Nuxel Weather and other existing system location consumers follow the same policy.

Do not merely inspect desktop files or package installation.

Test actual application behavior.

## 14. PHASE K — MANDATORY LOCATION POLICY TEST MATRIX

Execute automated tests AND live handset qualification for the following configurations:

| Master | GNSS | A-GNSS | Internet | Required result |
|---|---|---|---|---|
| OFF | ON | ON | ON | No system location or assistance |
| OFF | OFF | OFF | ON | No internet positioning |
| OFF | ON | OFF | OFF | No satellite acquisition |
| ON | ON | OFF | OFF | Standalone GNSS only |
| ON | ON | ON | OFF | Assisted GNSS only |
| ON | OFF | OFF | ON | Internet positioning only |
| ON | OFF | ON | ON | Internet positioning; A-GNSS inactive |
| ON | ON | ON | ON | All selected supported providers |
| ON | OFF | OFF | OFF | No available location provider |

For each applicable configuration verify:

- Effective backend policy.
- Settings state.
- Quick Settings state.
- GeoClue provider state.
- Native GNSS acquisition state.
- Location-specific network activity.
- Assistance requests.
- Application permission behavior.
- Actual delivered location source.
- Absence of unauthorized location delivery.

Specifically test turning the master OFF while:

- GNSS acquisition is active.
- A-GNSS assistance is downloading.
- Network positioning is active.
- Both Maps applications have active requests.
- A cached fix exists.
- A provider response is pending.

Prove that no late response escapes the disabled policy.

Turn the master ON again and verify the previous provider preferences are restored exactly.

When the complete privacy and provider matrix passes, emit:

**BAM-PRIVACY-FINAL: LOCATION OFF MEANS BLOODY OFF.**

## 15. PHASE L — PRODUCTION QUALIFICATION AND PERSISTENCE

Complete all remaining regression and lifecycle qualification.

Test:

- Repeated global location ON/OFF cycles.
- Independent provider preference changes.
- Standalone GNSS with network positioning disabled.
- A-GNSS assistance policy enforcement.
- Concurrent GNSS and sensor operation.
- Auto-rotation.
- Camera baseline.
- GPU and display baseline.
- Networking and telephony.
- Screen lock and unlock.
- Suspend/resume.
- Native location service restart.
- Transport interruption recovery.
- Cold reboot.
- Persistent master-switch state.
- Persistent provider preferences.
- Persistent assistance configuration.
- Persistent application permissions.
- Genuine positioning after reboot.

Verify exactly one authoritative ttyBCM owner.

Verify no resource leaks, uncontrolled retries, excessive CPU usage or unnecessary rail resets.

Remove temporary diagnostic authorization gates, debug overrides and experimental configurations.

When both Maps applications and all location controls are fully qualified, emit:

**BAM-LOCATION-STACK: THE PENGUIN HAS A PROPER LOCATION SYSTEM.**

## 16. PHASE M — PACKAGING, GIT AND FINAL DELIVERY

Integrate all remaining changes into the actual Nuxel production build and deployment system.

Include:

- Corrected kernel patch.
- Compatible kernel build and BOOT packaging procedure.
- Native GNSS services and libraries.
- Location provider implementation.
- Assistance-service configuration.
- Privacy and permission policies.
- GeoClue configuration.
- D-Bus policies.
- Settings integration.
- Quick Settings integration.
- Application integration.
- Systemd units.
- Packaging manifests.
- Regression tests.
- Verified recovery instructions.

Do not leave essential functionality dependent on manually copied files, temporary artifacts or uncommitted handset modifications.

Update the existing:

- Current-state document.
- Implementation plan.
- Execution ledger.
- GNSS hardware qualification report.
- Location privacy and configuration documentation.

Commit and push all meaningful changes to:

`origin/cs/pwn-gnss-final`

Update PR #127 with verified implementation and live qualification results.

Do not merge into main without owner authorization.

## 17. MANDATORY FINAL COMPLETION GATES

Do not declare completion until all applicable gates pass:

- Corrected GNSS kernel boots successfully.
- CMA256 and unrelated hardware functionality preserved.
- Genuine bidirectional GNSS application communication.
- Verified production RF configuration.
- Verified CNTIN configuration.
- Complete receiver initialization.
- Genuine satellite observations.
- Genuine validated satellite position.
- Working standalone GNSS.
- Working supported A-GNSS mechanisms.
- Working internet positioning.
- Complete applicable GrapheneOS-inspired configuration audit.
- Functional location privacy settings.
- Global Quick Settings location master switch.
- No system location acquisition or delivery while master OFF.
- No unauthorized location-specific network requests while master OFF.
- Provider preferences restored when master ON.
- Correct application permission enforcement.
- Working native GNSS provider and GeoClue.
- Working GNOME Maps.
- Working Nuxel Maps.
- Concurrent sensor and GNSS operation.
- Correct power management.
- Suspend/resume recovery.
- Reboot persistence.
- Production packaging.
- Regression tests.
- Committed and pushed implementation.

Unsupported hardware-specific options must be explicitly identified and must not be falsely marked as working.

## 18. EXECUTION RULES

ACTION ONLY.

REMAINING WORK ONLY.

Do not rediscover previously documented blockers.

Do not repeat completed firmware qualification.

Do not spend millions of tokens rewriting the implementation plan.

Do not stop after another successful recovery.

Do not stop after successful kernel compilation.

Do not stop after successful kernel flashing.

Do not stop after the first RPC response.

Do not stop after the first satellite observation.

Do not stop after the first position fix.

When a blocker is discovered, implement its solution.

When a test fails, fix the implementation.

When an applicable setting is missing, implement it.

When a setting is cosmetic, connect it to the real backend.

When a provider violates the master policy, fix the enforcement.

Continue autonomously until every applicable completion gate passes or a concrete physical, safety or external dependency prevents further progress.

If a physical dependency exists, complete every independent remaining task before requesting owner interaction.

## 19. FINAL REPORT

Report:

- Overall engineering completion percentage.
- Separately measured live qualification status.
- Corrected kernel boot evidence.
- BOOT SHA256 and rollback information.
- Effective CMA configuration.
- Genuine RPC-30 communication evidence.
- RF and CNTIN acceptance.
- Genuine satellite observations and fix.
- Standalone GNSS qualification.
- A-GNSS qualification.
- Internet positioning qualification.
- Complete GrapheneOS-inspired configuration inventory.
- Settings and Quick Settings qualification.
- Global master-switch privacy test results.
- GNOME Maps and Nuxel Maps results.
- Permission enforcement.
- Sensor and camera coexistence.
- Suspend/resume and reboot persistence.
- Regression test results.
- Final commits and PR status.
- Remaining limitations, if any.

Only when all applicable mandatory completion gates have genuinely passed, emit:

**BAMAGEDDON COMPLETE — NUXEL NATIVE GNSS 100% OPERATIONAL.**

**REAL SATELLITES. REAL POSITION. REAL PRIVACY. REAL LINUX.**

**LOCATION OFF MEANS BLOODY OFF.**

**ZERO ANDROID USERSPACE.**

START WITH A TOOL CALL.

EXECUTE NOW.

NO HALF-ASSING.

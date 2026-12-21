# OPERATION XXIX — GNSS BAMAGEDDON: THE FINAL FIX

ACTION ONLY. AUTONOMOUS IMPLEMENTATION. FULL COMPLETION MISSION.

Repository: `illdynamics/nuxel`

Branch: `cs/pwn-gnss-final`

PR: #127

Worktree: `~/x/nuxel-pwn-gnss-final`

Last verified pushed commit: `042dcd8d`

Target: Samsung Galaxy S10+ (beyond2lte, SM-G975F).

## 1. PRIMARY OBJECTIVE

Complete the entire native Nuxel GNSS implementation, from the current kernel transport blocker to genuine satellite positioning, production-ready application integration, configuration, power management and persistence.

Do not stop at firmware communication, protocol discovery, successful compilation, synthetic tests or intermediate milestones.

The final deliverable is a fully functional native Linux GNSS implementation with zero Android userspace dependencies.

## 2. OWNER AUTHORIZATION

The owner explicitly authorizes:

- All necessary native kernel and userspace modifications.
- Kernel driver development and device-tree modifications where genuinely required.
- Kernel compilation, boot image preparation and packaging.
- Rebooting into TWRP recovery when required.
- Flashing a verified compatible BOOT image.
- Rebooting back into Nuxel.
- Targeted service restarts and firmware RAM loading.
- Deployment of native GNSS services, libraries and configuration.
- Installation, modification and testing of applications.
- Settings, Quick Settings and location-provider integration.
- Bounded genuine satellite acquisition attempts.
- Safe rollback and recovery operations.
- Git commits and pushes to the existing feature branch and PR.

Do not request routine confirmation for authorized operations.

Do not perform destructive partition operations, factory resets, persistent calibration mutation, bootloader modifications or unrelated firmware replacement.

Preserve the existing camera implementation, CMA256 configuration, telephony, networking, sensors, fingerprint implementation and all other unrelated working functionality.

Coordinate with other active agents before modifying shared hardware or kernel state. Never overwrite another agent's newer work.

## 3. CURRENT VERIFIED BASELINE

Operation XXVIII established:

- Genuine BCM47752 firmware GetVersion communication through RPC-0 → RPC-3.
- ASIC identification: `0x004775b0`.
- ROM image version: `0x0004527c`.
- Application firmware image version: `0x0006431f`.
- 479/479 firmware MemoryWrites acknowledged.
- Successful firmware RAM initialization.
- Native RPC-30 GNSS application request serialization.
- Live RPC-30 request emission through ttyBCM.
- Native GNSS transport implementation and regression tests.
- Exactly one authoritative ttyBCM owner.
- Restored sensor functionality following firmware diagnostics.

Relevant commits:

- `84bb26ba`
- `8d5f7d2f`
- `08f8ab92`
- `e569bff4`
- `042dcd8d`

IMPORTANT:

The genuine RPC-0 → RPC-3 firmware response is NOT equivalent to a successful RPC-30 GNSS application response.

Do not falsely classify the GNSS application transport as fully operational.

The previous session identified a kernel receive-routing problem in `bcm_on_packet_received()` and `bbd_nuxel_peer_rx()`.

When the native SSP peer is attached, incoming MCU data is routed into the kernel SSP processing path rather than being made available to the GNSS userspace owner.

Additionally, GNSS application initialization may require the verified `GPSD:CORE_ON` sequence and appropriate firmware lifecycle.

These are implementation targets, not excuses to stop.

## 4. PHASE A — SYNCHRONIZE AND PRESERVE

Immediately:

1. Fetch the latest feature branch and inspect the current worktree.
2. Preserve all newer commits and existing local work.
3. Inspect the current execution ledger, implementation plan and reference artifacts.
4. Establish the exact running kernel, device revision, boot image identity and configuration.
5. Check whether other camera, fingerprint or sensor agents have deployed newer kernel changes.
6. Establish exclusive hardware coordination.
7. Verify SSH connectivity and available recovery mechanisms.
8. Preserve a verified rollback BOOT image and record its SHA256.
9. Record baseline camera, sensor, GNSS, networking and kernel health.

Do not rebuild an outdated kernel baseline.

Do not regress CMA256.

## 5. PHASE B — FIX THE BLOODY KERNEL TRANSPORT

Inspect the actual running kernel's corresponding source tree, including:

- `drivers/sensorhub/brcm/`
- `bcm_on_packet_received()`
- `bbd_nuxel_peer_rx()`
- `bbd_rpc_lh.c`
- SSP peer lifecycle
- ttyBCM receive and transmit queues
- TL framing and RPC dispatch
- Reliable transport acknowledgements
- MCU firmware lifecycle and power management

Determine the smallest correct architectural solution.

If a verified userspace-only solution can preserve concurrent sensors and GNSS, implement and qualify it.

Otherwise, implement the necessary kernel receive-demultiplexing changes.

The resulting architecture MUST:

- Preserve exactly one authoritative ttyBCM owner.
- Preserve normal SSP sensor request/reply processing.
- Deliver GNSS application traffic to the native GNSS owner.
- Correctly handle RPC-30 and all other independently verified required GNSS RPC types.
- Preserve reliable transport ACK/NACK handling.
- Handle fragmented and concatenated TL packets.
- Correctly process packets containing multiple RPC records.
- Prevent duplicate delivery.
- Prevent sensor traffic from being incorrectly consumed as GNSS traffic.
- Prevent GNSS traffic from disappearing into the SSP state machine.
- Provide bounded queues and observable overflow handling.
- Preserve correct locking, concurrency and shutdown semantics.
- Preserve firmware-generation tracking and stale-response rejection.
- Support concurrent GNSS and sensor consumers without destructive resets.

Do not implement naive packet classification based on arbitrary byte signatures.

Use verified protocol framing and dispatch semantics.

Add focused regression tests and diagnostic counters proving the receive path works correctly.

Implement the solution. Do not merely document it.

## 6. PHASE C — BUILD, FLASH AND DEPLOY IF REQUIRED

If kernel modifications are required, proceed autonomously.

1. Integrate the patch into the latest compatible Nuxel kernel source.
2. Preserve all existing camera, sensor, telephony and unrelated kernel patches.
3. Verify `CONFIG_CMA_SIZE_MBYTES=256` and the actual effective CMA configuration.
4. Reuse existing build artifacts and incremental compilation where safe.
5. Avoid unnecessary full multi-hour rebuilds.
6. Build the kernel and compatible BOOT image.
7. Verify image structure, device compatibility, partition capacity and SHA256.
8. Preserve a verified bootable rollback image.
9. Verify the actual BOOT partition mapping. The previously used mapping was `sda14`; do not assume it without checking.
10. Transfer the verified image to a recovery-accessible location.
11. Confirm sufficient battery, reliable power and a working recovery control path.
12. Reboot into TWRP.
13. Flash only the verified BOOT image to the confirmed BOOT partition.
14. Verify the flashed image.
15. Reboot into Nuxel.
16. Re-establish SSH and confirm the expected kernel is running.
17. Verify effective CMA256, kernel health, sensors, networking and previously working camera functionality.

Do not flash DTB, DTBO, vendor, modem, userdata or unrelated partitions unless separately authorized and genuinely necessary.

If the new kernel fails to boot or causes a serious regression, execute the prepared rollback.

If physical interaction is unavoidable because recovery cannot be controlled remotely, request only the exact physical action required and continue immediately afterward.

## 7. PHASE D — GENUINE GNSS APPLICATION COMMUNICATION

Implement and qualify the complete native GNSS application transport.

Recover the exact GNSS application initialization sequence from the matched reference artifacts.

Resolve:

- `GPSD:CORE_ON` semantics.
- GNSS firmware and service startup requirements.
- MCU rail ownership.
- Firmware generation.
- Application readiness.
- RPC-30 request and response framing.
- MEIF transaction correlation.
- Reliable ACK/NACK handling.
- Cancellation and timeout.
- Transport synchronization.
- Application response dispatch.

Deploy the corrected native implementation.

Send the verified GNSS application version request.

Capture a genuine correlated response from the physical BCM47752.

Record:

- Request bytes.
- Transport acknowledgement.
- Response bytes.
- RPC and MEIF identifiers.
- Transaction correlation.
- Decoded application version fields.
- Firmware generation.
- Actual receive-routing evidence.

Do not substitute firmware-loader GetVersion responses for GNSS application responses.

Only after genuine application-level communication succeeds, emit:

**BAM-TRANSPORT-FINAL: THE BLOODY PENGUIN CAN TALK GNSS.**

Immediately continue.

## 8. PHASE E — DESTROY THE REMAINING PROTOCOL BLOCKERS

Resolve all remaining production initialization blockers.

### RF configuration

- Recover the actual runtime RF subtype.
- Verify its relationship to ASIC identification, firmware version and reference configuration.
- Select the correct production RF configuration.
- Verify serialized configuration against the matched reference implementation.
- Send only qualified configuration commands.
- Capture genuine receiver acceptance.

Do not assume that ASIC identification alone establishes the RF subtype.

### CNTIN

- Recover the complete CNTIN serialization.
- Resolve clock, timing and input semantics.
- Verify field ordering, units, widths and signedness.
- Verify against reference execution.
- Implement the production serializer.
- Capture genuine receiver acceptance.

### Production initialization

- Resolve all remaining command dependencies and initialization ordering.
- Implement the complete receiver lifecycle.
- Establish acquisition readiness.
- Implement start, stop, restart and cancellation.
- Ensure recovery after transport interruption.
- Preserve sensor functionality throughout.

Do not stop after resolving only one of these blockers.

## 9. PHASE F — FIRST GENUINE SATELLITE ACQUISITION

The handset remains indoors initially.

The owner reports adequate GPS reception at its current placement.

Execute a bounded genuine acquisition attempt.

Capture and decode all supported receiver observations, including where available:

- Satellite identifiers.
- Constellation identifiers.
- Signal strength and C/N0.
- Satellite elevation and azimuth.
- Pseudorange.
- Doppler.
- Receiver clock information.
- Navigation data.
- Satellite tracking status.
- Acquisition state.
- Positioning accuracy.
- Genuine fix validity.

Complete the native navigation solution and receiver observation pipeline.

Use genuine receiver measurements only.

Validate the position solution, timestamps, uncertainty and fix quality.

Verify cold start, warm start and repeated acquisition where supported.

Do not fabricate observations, coordinates, accuracy or fix status.

Do not substitute Wi-Fi positioning for a GNSS fix.

When the first genuine satellite observations are captured, emit:

**BAM-SATELLITES: THE PENGUIN CAN SEE SPACE.**

When the first genuine validated satellite position fix is obtained, emit:

**BAM-GNSS-FIRST-FIX: NUXEL KNOWS WHERE THE BLOODY HELL IT IS.**

If indoor reception is insufficient, prove the receiver is genuinely acquiring and tracking before attributing the remaining problem to reception.

Only request an outdoor test when hardware and software readiness are demonstrated and additional physical reception is genuinely necessary.

## 10. PHASE G — COMPLETE NATIVE LOCATION INFRASTRUCTURE

Finish the production GNSS daemon and system location integration.

Implement or complete:

- Native receiver lifecycle management.
- GNSS location provider.
- GeoClue integration.
- Appropriate D-Bus interfaces.
- Location permission enforcement.
- Application location requests.
- Multiple concurrent location clients.
- Location accuracy reporting.
- Provider availability reporting.
- Fix freshness and stale-position rejection.
- Correct timestamps.
- Cancellation and timeout.
- Automatic recovery following service interruption.
- Logging and bounded diagnostics.
- Appropriate power management.
- Suspend/resume handling.

Keep satellite positioning and network-assisted positioning distinguishable.

Do not publish a fake GNSS fix when only network location is available.

Do not introduce Android HAL, Bionic, Android services or Android userspace dependencies.

## 11. PHASE H — SETTINGS AND QUICK SETTINGS

Complete the Nuxel Settings Location page.

Provide functional controls for:

- Master Location Services toggle.
- GNSS / Satellite Location.
- Wi-Fi / Mobile Network / Internet Location.
- Other independently supported location providers where applicable.
- Application location permissions.

Every exposed control must affect the real underlying service.

Unsupported providers must not be presented as working.

Ensure:

- Independent provider selection.
- Correct provider status.
- Accurate availability and acquisition status.
- Persistent configuration.
- Immediate application of configuration changes.
- Correct behavior after reboot.
- Correct permission enforcement.

Complete the Quick Settings GPS toggle.

The GPS toggle must:

- Enable and disable the actual GNSS provider.
- Reflect the actual underlying provider state.
- Start or stop acquisition as appropriate.
- Release GNSS resources when disabled.
- Preserve the MCU rail when sensors still require it.
- Remain synchronized with Settings.
- Persist correctly across reboot.

Do not disable accelerometer, gyroscope or auto-rotation when GNSS is disabled.

No cosmetic-only toggles.

## 12. PHASE I — GNOME MAPS AND NUXEL MAPS

Install, repair or configure both applications as necessary:

- GNOME Maps.
- Nuxel Maps.

Ensure both applications:

- Appear correctly in the application launcher.
- Request location through the native system location infrastructure.
- Respect application location permissions.
- Obtain genuine GNSS positions when the GNSS provider is selected.
- Display the current position correctly.
- Update the position when the receiver provides new valid fixes.
- Reflect location accuracy where supported.
- Handle acquisition delays gracefully.
- Handle GNSS being disabled.
- Recover when GNSS is re-enabled.
- Do not require Android services.

Launch both applications visibly on the handset and demonstrate working location functionality.

Do not merely inspect package installation or desktop files.

Verify actual application behavior.

## 13. PHASE J — POWER, CONCURRENCY AND PERSISTENCE

Perform complete production qualification.

Test:

- GNSS enabled with sensors active.
- GNSS disabled with sensors active.
- Repeated GNSS enable/disable cycles.
- Simultaneous GNOME Maps and Nuxel Maps location requests.
- Application permission grant and denial.
- Location-provider selection.
- Screen lock and unlock.
- Suspend and resume.
- Service restart.
- Transport interruption and recovery.
- Firmware lifecycle recovery.
- Cold reboot.
- Persistent Settings configuration.
- Persistent Quick Settings configuration.
- Genuine positioning after reboot.
- Auto-rotation in supported orientations.
- Previously working camera functionality.
- Networking and SSH connectivity.

Verify exactly one authoritative ttyBCM owner throughout normal operation.

Verify there are no resource leaks, uncontrolled retry loops, excessive CPU usage, unnecessary rail resets or avoidable battery drain.

Ensure temporary diagnostic authorization gates, debug overrides and experimental configurations are removed or safely disabled.

## 14. PHASE K — PRODUCTION PACKAGING AND GIT

Integrate all changes into the actual Nuxel build and deployment system.

Ensure the implementation survives:

- Reboot.
- Package reinstall.
- Service restart.
- Normal system updates.
- Fresh installation using the supported Nuxel build process.

Include all necessary:

- Kernel patches.
- Native services.
- Libraries.
- Configuration files.
- Systemd units.
- D-Bus policies.
- GeoClue configuration.
- Settings integration.
- Quick Settings integration.
- Application integration.
- Packaging manifests.
- Regression tests.
- Recovery instructions.

Do not leave essential functionality dependent on manually copied files, `/tmp` artifacts or uncommitted handset modifications.

Update the existing implementation plan, current-state document and execution ledger with verified results.

Commit meaningful implementation changes.

Push to `origin/cs/pwn-gnss-final`.

Update PR #127 with the actual implementation and qualification results.

Do not merge the PR into main without owner authorization.

## 15. MANDATORY COMPLETION GATES

The mission is not complete until all applicable gates pass:

- Genuine bidirectional GNSS application transport.
- Correct production RF configuration.
- Correct CNTIN configuration.
- Complete receiver initialization.
- Genuine satellite observations.
- Genuine validated satellite position fix.
- Working native GNSS location provider.
- Working GeoClue integration.
- Working GNOME Maps.
- Working Nuxel Maps.
- Working Settings Location controls.
- Working Quick Settings GPS toggle.
- Correct permission enforcement.
- Concurrent sensor and GNSS operation.
- Correct power and resource management.
- Suspend/resume recovery.
- Reboot persistence.
- Production packaging.
- Regression tests.
- Committed and pushed implementation.

Do not mark an untested gate as passed.

Do not use synthetic test success as a substitute for live hardware qualification.

## 16. EXECUTION RULES

ACTION ONLY.

When a blocker is discovered, implement its solution.

When a test fails, fix the implementation.

When an approach fails, investigate and execute a qualified alternative.

When a kernel change is required, build and deploy it.

When TWRP is required, enter recovery and perform the authorized verified flash.

When an application fails, diagnose and repair it.

When configuration does not persist, fix persistence.

Do not repeatedly rediscover previously documented blockers.

Do not spend the mission producing another implementation plan instead of implementing it.

Do not stop at 96%, 98% or 99% and declare success.

Continue until the completion gates pass, or until a concrete physical, safety or external dependency makes further autonomous progress impossible.

If such a dependency exists, complete every independent remaining task before reporting it.

## 17. FINAL REPORT

Only after live qualification, provide:

- Actual completion percentage.
- Genuine satellite observations and fix evidence.
- GNSS application transport evidence.
- RF and CNTIN qualification results.
- Kernel version and patch details.
- Whether TWRP flashing was required.
- BOOT image SHA256 and rollback information.
- Effective CMA configuration.
- GNOME Maps result.
- Nuxel Maps result.
- Settings and Quick Settings results.
- Sensor coexistence results.
- Suspend/resume and reboot persistence results.
- Regression test results.
- Final commits and PR status.
- Any remaining limitations, explicitly identified.

Only when all mandatory gates have genuinely passed, emit:

**BAMAGEDDON COMPLETE — NUXEL NATIVE GNSS 100% OPERATIONAL.**

**ZERO ANDROID USERSPACE. REAL SATELLITES. REAL POSITION. REAL LINUX.**

START WITH A TOOL CALL.

EXECUTE NOW.

NO HALF-ASSING.


BUT FIRST it is in TWRP now as you just flashed something and rebooted and took us into a bootloop.
investigate and fix this and reflash and reboot plz. if you ewnd up in TWRP again, it means the reflash failed/crashed/bootlooping again. if we boot into nuxel you are good to continue with above mission.
The handset is back in TWRP. Verify ADB recovery connectivity and the current BOOT SHA256. Complete the bootloop repair and perform the corrected BOOT-only flash exclusively through TWRP. Do not enter Download Mode again. Verify the flashed image, reboot into Nuxel, confirm SSH connectivity and continue the original GNSS BAMAGEDDON mission. All previously authorized operations remain authorized. ACTION ONLY.

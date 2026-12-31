# OPERATION PWN GNSS FINAL XXII — BREAQ THE GRAPH

## FINAL IMPLEMENTATION, AUTHORIZED DEPLOYMENT AND OUTDOOR MISSION PREPARATION

Repository: https://github.com/illdynamics/nuxel

Branch: `cs/pwn-gnss-final`

PR: #127

Worktree: `~/x/nuxel-pwn-gnss-final`

Previous reported checkpoint: `b9beda23`

Device: Samsung Galaxy S10+ SM-G975F / beyond2lte / Exynos 9820.

GNSS silicon: BCM47752KUB1G.

ASIC ID: `0x004775B0`.

Model: DeepSeek V4 Pro Thinking, maximum reasoning effort.

SSH access:

```bash
ssh -i ~/.ssh/wicked_wqn_id_rsa -o IdentitiesOnly=yes root@10.11.12.99
```

## 0. ABSOLUTE MISSION OBJECTIVE

Complete ALL remaining implementation and deployment work required to perform the first genuine native GNSS outdoor satellite acquisition test.

The owner wants to go outside as soon as possible.

This is the FINAL pre-outdoor implementation mission.

Do not perform the outdoor acquisition test during this session.

Your objective is to:

1. Break through the remaining receiver parameter object graph.
2. Complete the production ASIC configuration.
3. Recover and implement the complete minimum standalone acquisition transaction.
4. Implement and verify acquisition start, stop, cancellation and response handling.
5. Integrate the acquisition workflow with the existing native shared MCU owner.
6. Complete the outdoor acquisition and measurement capture runner.
7. Cross-build all required native components.
8. Deploy the updated components to the actual handset.
9. Verify deployment, MCU firmware, sensor health and shared ownership.
10. Prepare the complete executable outdoor testing handoff.
11. Commit and push everything to the feature branch.
12. Update PR #127.
13. Tell the owner exactly what they need to do outside.
14. TERMINATE THE SESSION.

The outdoor test will be performed in a separate agent session with a fresh context window.

Do not wait for the owner to go outside.

Do not poll indefinitely.

Do not begin satellite acquisition.

## 1. EXPLICIT OWNER DEPLOYMENT AUTHORIZATION

The owner explicitly authorizes this session to perform the necessary native GNSS userspace deployment on the Nuxel handset.

This includes:

- Cross-building the updated native SSP bridge.
- Installing the updated `nuxel-ssp-bridge`.
- Installing the updated GNSS provider and native helper components.
- Installing required GNSS configuration and service definitions.
- Installing the outdoor acquisition and capture runner.
- Installing required shared-owner queue and lease integration.
- Updating the relevant systemd units.
- Running systemctl daemon-reload where required.
- Performing necessary targeted service stops and restarts.
- Performing supported MCU initialization through the existing authoritative supervisor if genuinely required by the deployment.
- Performing read-only handset diagnostics.
- Verifying the deployed components.
- Restoring the previous working components if deployment fails.

You do NOT need to request another approval for these explicitly authorized deployment operations.

However, this authorization is conditional on ensuring exclusive coordination with other hardware agents.

Before any mutation:

- Verify that no concurrent agent is actively modifying the MCU, SSP, sensors, GNSS or shared service infrastructure.
- Verify that no conflicting hardware operation is underway.
- If exclusive coordination cannot be established, ask the owner to confirm that the conflicting agents have finished.
- Prepare backups and a tested rollback procedure.
- Record the current device state.

Do not terminate unrelated owner processes.

Do not assume that an absence of obvious SSH sessions proves that no other agent is active.

The following operations remain NOT authorized:

- Outdoor satellite acquisition.
- Indoor satellite acquisition.
- Creation of an acquisition authorization marker for a live acquisition.
- Independent shared power rail manipulation.
- Speculative MCU resets.
- Unnecessary firmware reloads.
- Full handset reboot.
- TWRP flash.
- Boot partition modification.
- Kernel replacement.
- Destructive filesystem operations.

If one of these becomes genuinely necessary, provide evidence and request separate authorization.

The owner has authorized deployment, NOT unrestricted hardware experimentation.

## 2. RECONCILE THE ACTUAL SESSION XXI STATE

Verify branch, HEAD, origin and repository state.

Read:

- `gnss-final5-run.log`
- `gnss-final5.md`
- `docs/hardware/gps/PWN-GNSS-SESSION-XXI-OUTDOOR-READINESS.md`, if present.
- `docs/hardware/gps/PWN-GNSS-FINAL-RESULTS.md`
- `docs/hardware/gps/PWN-GNSS-NEXT-GATES.md`
- `docs/hardware/gps/PWN-GNSS-TRANSACTION-SERIALIZER.md`
- `docs/hardware/gps/PWN-GNSS-MEIF-MEASUREMENT-MSG.md`
- `docs/hardware/gps/PWN-GNSS-NATIVE-NAVIGATION-ENGINE.md`

Inspect the actual implementation and changes from Session XXI.

Previous-session reported discoveries:

- Exact production Samsung RF enum `0x23` normalization to `0x22` identified at three locations in the matched vendor reference.
- Pike ASIC configuration selected correctly.
- ASIC identity `0x4775b0`.
- Maximum satellite capacity 70.
- Maximum carrier capacity 3.
- Receiver clock 49,152,000 Hz.
- Ten genuine transaction Add calls executing offline.
- Receiver parameter interface mapping substantially recovered.
- Concrete GlMeRxParams object construction remains unresolved.
- MCU firmware health verified.
- Fresh accelerometer and gyroscope samples verified.
- Exactly one ttyBCM owner verified.
- Currently installed SSP bridge reportedly predates the new GNSS lease functionality.
- Updated native components have not yet been deployed.

Reproduce or verify these claims against actual evidence.

Do not restart solved investigations.

Do not repeat the EXT_LNA normalization investigation unless a genuine contradiction is discovered.

Preserve owner-local files and all previous implementation progress.

## 3. PRIMARY MISSION — BREAQ THE RECEIVER OBJECT GRAPH

The main remaining reverse-engineering blocker is the concrete receiver parameter data model behind:

`GlMeReceiverParametersIfc`

and the actual:

`GlMeRxParams`

implementation.

Continue directly from the Session XXI execution boundary.

Recover the concrete object graph required by the real receiver parameter programmer.

Prioritize:

- Actual constructor execution.
- Required parent objects.
- Required configuration objects.
- Receiver parameter storage.
- Interface pointer adjustments.
- Concrete relocated vtables.
- Virtual method dispatch.
- Accessor return semantics.
- Field initialization.
- Object lifetime.
- Required initialization ordering.
- The previously unresolved interface dispatch at `vtable + 0x78`.

Verify all reported offsets against the matched reference artifact.

Use the existing corrected ARM64 execution harness.

Instrument the actual constructors and relevant configuration functions.

Trace real memory writes, object pointers, virtual dispatches, accessor results and transaction Add calls.

Do not fabricate an object graph that merely permits execution to continue.

Do not replace unknown accessors with arbitrary constants.

Do not mistake successful execution of a stubbed accessor for production-equivalent behavior.

If direct construction of the complete object graph becomes excessively difficult, use an evidence-driven alternative:

- Trace the original caller that creates the object.
- Recover individual accessor semantics independently.
- Reconstruct the minimum required receiver parameter structure from verified field writes.
- Compare multiple real reference configurations.
- Recover required serializers directly from their actual encoder implementations.
- Execute individual transaction builders independently.
- Reassemble the required acquisition sequence using independently established reference evidence.

A complete emulation of every vendor C++ object is not the ultimate objective.

The ultimate objective is a correct, independently verified native acquisition implementation.

Do not spend the entire session on one constructor if another evidence-driven route can establish the required behavior.

Emit only when genuinely established:

`BAM-GRAPH: PRODUCTION RECEIVER PARAMETER GRAPH RESOLVED`

## 4. COMPLETE THE PRODUCTION ASIC CONFIGURATION

Finish all required configuration for the exact beyond2lte hardware.

Reconcile:

- ASIC identity.
- Original RF enum `0x23`.
- Verified effective Pike RF enum `0x22`.
- External LNA behavior.
- Frequency plan `0x2f`.
- Receiver clock.
- Sample clock.
- Carrier configuration.
- Satellite capacity.
- Carrier capacity.
- CNTIN.
- RF initialization.
- RF calibration.
- Search parameters.
- Binning parameters.
- Acquisition channels.
- Tracking channels.
- Required timing configuration.
- Constellation selection.

Resolve the remaining CNTIN configuration through the actual reference initialization and serialization path.

Determine the exact role of `bri_wait4asic_ready`.

Establish which receiver configuration fields genuinely depend on live firmware information.

Do not assume that maximum satellite and carrier capacities are firmware-gated.

If a mandatory live-only dependency exists, first exhaust existing captures and passive evidence.

Do not initiate acquisition to obtain it during this session.

Emit:

`BAM-A: COMPLETE PRODUCTION ASIC CONFIGURATION VERIFIED`

## 5. COMPLETE THE MINIMUM STANDALONE ACQUISITION TRANSACTION

Build on the ten genuine Add calls already recovered.

The previous Add calls establish real transaction construction but do not yet establish complete wire-level acquisition readiness.

Recover the required transaction path from receiver configuration through actual MEIF transmission.

Relevant components include:

- GlReqSm.
- GlMeSrdCtrlSm.
- GlMeSrdAcqMgrSm.
- GlMeReceiverParametersIfc.
- GlMeRxParams.
- GlMeSrdAsicConfigIfc.
- GlMeSrdTransaction.
- GlMeSrdTransactionManager.
- TransactionBuilder.
- PacketManager.
- EswRpcEnc.
- MEIF transport.

Recover the exact mandatory sequence for standalone satellite acquisition.

Include all genuinely required:

- Receiver initialization.
- RF initialization.
- RF calibration.
- Frequency plan.
- Clock and CNTIN configuration.
- Satellite initialization.
- Common receiver parameters.
- Search parameters.
- Binning parameters.
- Acquisition start.
- Receiver response handling.
- Acquisition cancellation.
- Acquisition stop.

Determine ordering from evidence, not from the ordering of this checklist.

Reuse the previously verified `rf_set_frequency_plan` and `sat_init` serializers.

For every additional required serializer, establish:

- RPC method and submethod.
- Message identifier.
- Payload length.
- Field widths.
- Field ordering.
- Bit packing.
- Byte ordering.
- Transaction boundaries.
- Required flags.
- Sequence identifiers.
- Response semantics.

Capture independently generated reference wire buffers.

Implement corresponding native serializers.

Verify byte-for-byte equivalence against actual reference encoder output.

Where full reference transaction execution is unavailable, independently validate each mandatory serializer and establish the transaction ordering from the real reference state machine.

Do not declare success based only on raw Add arguments.

Do not implement speculative wire commands.

Do not transmit unverified commands to the actual handset.

Emit:

`BAM-SERIALIZERS: ALL REQUIRED NATIVE ACQUISITION SERIALIZERS VERIFIED`

`BAM-B: COMPLETE MINIMUM NATIVE ACQUISITION TRANSACTION VERIFIED`

## 6. FINISH START, STOP AND FAILURE HANDLING

Implement the complete acquisition lifecycle.

Include:

- Acquisition initialization.
- Start transaction.
- Expected ACK.
- NACK handling.
- Unexpected response handling.
- Response timeout.
- Receiver state tracking.
- Measurement reception.
- Acquisition cancellation.
- Stop transaction.
- Stop response handling.
- Partial transaction failure.
- Stale response rejection.
- Firmware-generation mismatch handling.
- Bounded retry policy.
- Lease release.
- Safe cleanup.

Verify these paths offline.

Use independently established response semantics.

Do not invent an ACK format.

Do not claim live receiver acknowledgement based on an offline fixture.

Ensure cancellation and cleanup remain effective if SSH disconnects or the initiating process terminates.

Use an appropriate device-side bounded execution and cleanup mechanism.

No unbounded acquisition process may remain running on the handset.

Emit:

`BAM-LIFECYCLE: START STOP ACK NACK AND CLEANUP VERIFIED OFFLINE`

## 7. COMPLETE NATIVE SHARED MCU OWNER INTEGRATION

The production implementation must have ZERO Android userspace dependencies.

Do not introduce a production dependency on Android gpsd, Android HAL, Bionic or proprietary Android userspace execution.

Vendor artifacts are permitted only for isolated offline research and comparison.

Integrate the verified acquisition transaction with the existing native MCU supervisor and shared SSP bridge.

Requirements:

- Exactly one `/dev/ttyBCM` owner.
- Existing supervisor remains authoritative.
- Existing sensor infrastructure remains functional.
- GNSS uses the supported shared-owner command queue.
- Exclusive GNSS lease enforcement.
- Firmware-generation validation.
- Stale command rejection.
- Deterministic response routing.
- GNSS measurement demultiplexing.
- Sensor traffic coexistence.
- Safe cancellation.
- Safe lease release.
- Bounded failure cleanup.

Preserve:

`/run/nuxel/ssp-06_01/gnss-owner-authorized`

The acquisition authorization gate must remain enforced.

Do not create the marker to bypass the gate.

Deployment authorization is not acquisition authorization.

Implement or complete the offline transaction dry-run mode.

Verify that dry-run and read-only preflight modes cannot transmit acquisition commands.

Emit:

`BAM-SHARED-OWNER: NATIVE GNSS ACQUISITION INTEGRATED`

## 8. PREPARE THE MEASUREMENT AND NATIVE NAVIGATION PIPELINE

Continue from the existing native MEIF measurement decoder and navigation engine.

Previously recovered reference locations include:

- Measurement listener `0x47ee28`.
- MEIF_DATA_MSG handler `0x47f6d0`.
- MEIF messages `0x000B` and `0x000C`.
- Measurement block types `0x2001`, `0x2002`, `0x2003`.

Verify these against the matched reference artifact.

Complete everything that can be independently established offline:

- Receiver epoch reconstruction.
- GPS week and time-of-week.
- Satellite transmit time.
- Receiver clock offset and drift.
- Absolute pseudorange reconstruction.
- Integer code-phase ambiguity.
- Doppler.
- Signal strength.
- Measurement uncertainty.
- Satellite and constellation mapping.
- Navigation data assembly.
- Ephemeris validity.
- Multi-epoch reconstruction.
- Native solver input validation.

The compact 17-bit residual is not an absolute pseudorange.

Do not fabricate absolute time, ephemeris, pseudoranges or position fixes.

Prepare the raw capture pipeline to preserve every relevant receiver frame during the outdoor session.

If remaining measurement semantics genuinely require outdoor observations, document exactly:

- Which fields remain unresolved.
- Which messages contain the relevant data.
- Which observations are required.
- How to capture those observations.
- How to validate their meaning.
- How to integrate them into the native solver.

Distinguish between outdoor acquisition readiness and first native position-fix readiness.

Outdoor acquisition and capture must be fully ready in this session.

Do not unnecessarily block the outdoor test on a measurement semantic that can only be resolved using genuine outdoor observations, provided acquisition, capture and cleanup are fully verified.

## 9. IMPLEMENT THE COMPLETE OUTDOOR TEST RUNNER

Create or complete one coordinated outdoor GNSS test runner.

Prefer extending existing project tools.

Provide three explicitly separated modes:

1. Read-only handset preflight.
2. Offline transaction dry-run.
3. Explicitly authorized outdoor acquisition.

The default mode must never transmit acquisition commands.

The outdoor acquisition mode must fail closed if authorization, firmware generation, component parity or shared ownership cannot be verified.

The runner must support:

- Device identity verification.
- Firmware health verification.
- Firmware-generation validation.
- ASIC and configuration validation.
- Explicit acquisition authorization.
- Exclusive GNSS lease acquisition.
- Verified native acquisition transaction.
- ACK/NACK monitoring.
- Receiver state monitoring.
- Raw MEIF capture.
- Measurement capture.
- Navigation data capture.
- Satellite visibility reporting where verified.
- Native solver execution where supported.
- Sensor health monitoring.
- Bounded acquisition duration.
- Safe cancellation.
- Safe acquisition stop.
- Lease release.
- Evidence preservation.
- Final diagnostic summary.

Prepare clear progress messages:

- MCU READY
- CONFIGURATION VERIFIED
- GNSS LEASE ACQUIRED
- ACQUISITION TRANSACTION SENT
- RECEIVER ACKNOWLEDGED
- SEARCHING FOR SATELLITES
- FIRST REAL MEASUREMENT
- NAVIGATION DATA RECEIVED
- SOLVER INPUT READY
- FIRST NATIVE FIX
- ACQUISITION STOPPED
- GNSS LEASE RELEASED

Only emit each message when its underlying event actually occurs.

Do not simulate live progress.

Prepare all capture directories, manifests and documentation.

Include raw frames, timestamps, decoded messages, transaction results, receiver state transitions and sensor health.

Preserve private coordinates locally and do not commit them.

DO NOT execute outdoor acquisition mode during this session.

Emit:

`BAM-RUNNER: OUTDOOR ACQUISITION AND CAPTURE RUNNER READY`

## 10. RUN ALL REGRESSION TESTS

Run all relevant existing tests and add missing coverage.

At minimum:

```bash
pytest -q \
  services/nuxel-orientation/tests \
  services/nuxel-gnss/tests \
  tests/pwnage42000/test_gnss_provider.py \
  tests/pwnage64000/test_gnss_completion.py \
  tests/a72/test_location_provider.py \
  tests/a72/test_location_source_policy.py \
  tests/a72/test_maps_location_integration.py \
  tests/pwnage42000/test_mcu_shared_ownership.py
```

```bash
make -C tools/s10plus/ssp-runtime \
  OUT=/tmp/nuxel-ssp-helpers check
```

```bash
make -C tools/s10plus/ssp-native \
  OUT=/tmp/ssp-offline all check
```

Run the matched hardware capture fixture tests.

Run relevant UI, Settings, Quick Settings and Maps integration tests.

Add regression coverage for:

- Exact production RF normalization.
- External LNA behavior.
- Concrete receiver parameter graph.
- Required ASIC configuration.
- CNTIN.
- RF calibration.
- Required native serializers.
- Independent reference byte equivalence.
- Acquisition transaction ordering.
- ACK/NACK.
- Timeouts.
- Cancellation.
- Acquisition stop.
- Shared-owner queue integration.
- Exclusive lease enforcement.
- Firmware-generation mismatch.
- Authorization enforcement.
- Measurement capture.
- Solver input validation.
- Sensor coexistence.
- SSH disconnection cleanup.
- Dry-run mode never transmitting acquisition commands.

Do not fabricate fixtures.

Do not suppress genuine failures.

Document unrelated pre-existing failures separately.

No unexplained critical GNSS, shared-owner or sensor regression may remain.

## 11. CROSS-BUILD AND PREPARE AUTHORIZED DEPLOYMENT

Cross-build all required native components for the actual handset architecture and runtime ABI.

Inspect the existing deployment architecture and use the established native build process.

The installed SSP bridge reportedly predates the new GNSS lease functionality.

Verify this explicitly.

Build the current feature branch implementation containing the required:

- GNSS shared-owner integration.
- Lease functionality.
- Firmware-generation validation.
- Acquisition transaction support.
- Response routing.
- Measurement capture.
- Native GNSS provider.
- Outdoor runner.

Prepare:

- Artifact checksums.
- Build manifest.
- Component versions.
- Dependency validation.
- Installation manifest.
- Service restart ordering.
- Rollback manifest.
- Previous working binaries and configuration backups.

Verify that the build is actually compatible with the handset.

Do not deploy host-architecture binaries.

Do not replace unrelated system components.

Do not perform a full operating system upgrade.

## 12. LIVE HANDSET PREFLIGHT

Perform read-only inspection of the actual handset.

Verify:

- Exact device identity.
- Running kernel.
- Boot ID.
- MCU supervisor state.
- Actual firmware health.
- Current firmware-generation token.
- Exactly one `/dev/ttyBCM` owner.
- Appropriate `/dev/bbd_sensor` ownership.
- Fresh accelerometer samples.
- Fresh gyroscope samples.
- Auto-rotation health.
- Shared-owner command queue availability.
- Existing installed component versions.
- Existing GNSS service state.
- Stable SSH connectivity.
- Rollback availability.
- Absence of active GNSS acquisition.
- Absence of stale acquisition authorization.

Confirm exclusive coordination before any mutation.

The owner has already authorized the necessary deployment and targeted service restarts.

Do not request redundant approval for those operations.

If concurrent hardware work cannot be ruled out, request only the necessary coordination confirmation.

## 13. EXECUTE THE AUTHORIZED DEPLOYMENT

After successful offline verification, cross-build and live preflight:

Deploy the updated native GNSS components to the handset.

Use the existing supported installation and service management architecture.

Install the updated SSP bridge containing the GNSS lease and shared-owner functionality.

Install the required GNSS provider, native helpers, configuration and outdoor test runner.

Perform the minimum necessary targeted service restarts.

Use the authoritative MCU supervisor for supported initialization if genuinely required.

Do not create a second ttyBCM owner.

Do not independently manipulate shared power rails.

Do not initiate satellite acquisition.

After deployment verify:

- Installed artifact checksums.
- Installed component versions.
- Correct service definitions.
- Actual running executable parity.
- Shared-owner queue availability.
- GNSS lease functionality available without initiating acquisition.
- Firmware health.
- Current firmware generation.
- Exactly one ttyBCM owner.
- Fresh accelerometer samples.
- Fresh gyroscope samples.
- Auto-rotation functionality.
- GNSS service availability.
- Read-only preflight functionality.
- Dry-run functionality.
- Acquisition authorization gate still enforced.
- No active GNSS acquisition.
- No GNSS acquisition lease held.
- No stale acquisition authorization.
- No unexpected service failures.

If deployment fails:

- Diagnose the actual failure.
- Restore the previous working components if necessary.
- Verify sensor and MCU health after rollback.
- Correct the implementation offline.
- Redeploy only when the failure is understood and corrected.

Do not leave the handset in a partially deployed or degraded state.

Emit:

`BAM-DEPLOY: UPDATED NATIVE GNSS STACK INSTALLED AND VERIFIED`

`BAM-PREFLIGHT: LIVE MCU SHARED OWNER AND SENSOR HEALTH VERIFIED`

## 14. STRICT OUTDOOR READINESS ACCEPTANCE MATRIX

Every mandatory gate must pass before declaring outdoor readiness.

### Production configuration

- Correct ASIC identity.
- Exact production RF normalization verified.
- External LNA behavior established.
- Required satellite and carrier capacities established.
- Required receiver parameter semantics established.
- Required clock and CNTIN configuration verified.
- Required RF initialization and calibration established.

### Acquisition implementation

- Complete minimum standalone acquisition transaction recovered.
- All mandatory serializers independently verified.
- Correct transaction ordering established.
- Start transaction verified offline.
- Stop transaction verified offline.
- Cancellation implemented and tested.
- ACK/NACK handling implemented and tested.
- Bounded timeout implemented.
- Partial failure cleanup implemented.

### Native integration

- Shared-owner queue integration complete.
- Firmware-generation validation complete.
- Exclusive lease enforcement complete.
- Response routing complete.
- Measurement capture integration complete.
- Zero Android userspace dependencies.
- Acquisition authorization enforcement complete.
- Read-only and dry-run modes cannot initiate acquisition.

### Actual handset

- Correct device verified.
- Actual firmware healthy.
- Current firmware generation verified.
- Exactly one ttyBCM owner.
- Fresh sensor samples verified.
- Updated components cross-built.
- Updated components deployed.
- Installed component parity verified.
- Running executable parity verified.
- Concurrent hardware agent coordination established.
- No active GNSS acquisition.
- No GNSS acquisition lease held.
- No stale acquisition authorization.
- Rollback ready.

### Outdoor test package

- Single documented acquisition workflow prepared.
- Raw measurement capture ready.
- Navigation message capture ready.
- Native solver ready for verified inputs.
- Remaining live-only measurement dependencies documented.
- Capture duration and timeout established.
- Safe cancellation and stop ready.
- Evidence preservation ready.
- Fresh-session handoff complete.

### Quality

- Applicable regression suites executed.
- No unexplained critical failures.
- Documentation updated.
- Feature branch committed and pushed.
- PR #127 updated.

Do not substitute estimated percentages for failed readiness gates.

If a gate fails, continue implementation or diagnosis.

If a genuine blocker cannot be resolved, report NOT READY, document the precise blocker, preserve all progress and terminate truthfully.

Do not emit the final readiness marker in that case.

## 15. PREPARE THE ULTIMATE OUTDOOR HANDOFF

Create or update:

`docs/hardware/gps/PWN-GNSS-SESSION-XXII-OUTDOOR-READINESS.md`

`docs/hardware/gps/PWN-GNSS-OUTDOOR-TEST-HANDOFF.md`

The readiness document must contain:

- Starting and ending commit SHAs.
- Exact Session XXII changes.
- Receiver parameter graph resolution.
- ASIC configuration resolution.
- CNTIN resolution.
- RF calibration resolution.
- Required acquisition transaction sequence.
- Independent serializer verification results.
- Lifecycle verification results.
- Regression test results.
- Native cross-build evidence.
- Deployment manifest.
- Installed checksums.
- Running executable parity.
- Firmware-generation state.
- Shared-owner state.
- Sensor health.
- Rollback procedure.
- Complete outdoor readiness acceptance matrix.
- Estimated overall GNSS completion.
- Actual BAM-o-meter.
- Remaining BAM potential.

The outdoor handoff must be executable by a fresh agent without repeating the previous reverse engineering.

Include:

- Exact branch and commit.
- Exact installed components.
- Exact test runner path.
- Exact preflight command.
- Exact dry-run command.
- Exact acquisition authorization procedure.
- Exact outdoor acquisition command.
- Expected receiver responses.
- Expected status transitions.
- Capture paths.
- Recommended acquisition duration.
- Maximum acquisition timeout.
- Safe cancellation procedure.
- Verified stop and cleanup procedure.
- Expected first-measurement evidence.
- Native solver invocation.
- Known remaining live-only measurement dependencies.
- How to diagnose ACK without measurements.
- How to diagnose measurements without a position fix.
- How to preserve evidence for subsequent offline analysis.

Also document the subsequent acceptance workflow for:

- First genuine satellite fix.
- Native GNSS provider.
- GeoClue.
- GNOME Maps.
- Nuxel Maps.
- GPS Quick Settings toggle.
- Independent GNSS and network location settings.
- Persistence across reboot.

Do not perform these live acquisition acceptance tests during this preparation mission.

Use actual implemented commands and paths.

Do not invent flags.

Do not leave TODO placeholders in the mandatory outdoor acquisition procedure.

## 16. COMMIT, PUSH AND UPDATE PR

Update the existing results, next-gates, serializer, measurement and navigation documentation.

Commit all relevant implementation, test and documentation changes.

Push to:

`origin/cs/pwn-gnss-final`

Update PR #127.

Verify that local HEAD and the remote feature branch agree.

Do not merge into main.

Do not bump the release version.

Do not commit owner-local mission prompts, execution logs, proprietary vendor artifacts, private coordinates or secrets.

## 17. FINAL OWNER-FACING SUMMARY

When every mandatory outdoor readiness gate passes, provide the following concise final summary.

### IMPLEMENTATION STATUS

- Overall GNSS completion percentage.
- Outdoor readiness percentage.
- Actual BAM-o-meter.
- Remaining BAM potential.
- What was fixed.
- Receiver graph resolution.
- Exact production configuration status.
- Number of mandatory serializers verified.
- Complete acquisition transaction status.
- Native position-fix pipeline status.
- Any remaining live-only measurement dependencies.

### HANDSET STATUS

- MCU firmware health.
- Shared-owner health.
- Sensor health.
- Updated SSP bridge installed.
- GNSS components installed.
- Installed and running executable parity.
- Acquisition authorization remains inactive.
- No active acquisition.
- Whether TWRP is required.
- Whether reboot is required.
- Whether any additional indoor action is required.

### OUTDOOR OWNER INSTRUCTIONS

Tell the owner exactly:

- Whether to keep the handset powered on.
- Whether to keep it unlocked.
- Whether GPS should be enabled or disabled through the UI.
- Whether network location should be enabled or disabled.
- How to maintain SSH connectivity outdoors.
- What sky visibility is needed.
- Whether the handset must remain stationary.
- Recommended acquisition duration.
- Maximum expected test duration.
- Which concurrent hardware agents must remain stopped.
- What to do if SSH connectivity is interrupted.
- Whether any additional physical interaction is required.

Derive these instructions from the actual implemented test workflow.

Do not invent requirements.

### NEXT SESSION HANDOFF

Provide:

- Final pushed commit SHA.
- PR status.
- Readiness document path.
- Outdoor handoff document path.
- Test runner path.
- Exact next-agent starting procedure.

Then emit:

`ULTIMATE PRE-ACQUISITION BAM-A-LAAAAAM: GNSS OUTDOOR TEST READY`

Followed by:

**THE PENGUIN IS READY TO GO OUTSIDE.**

**ALL REQUIRED NATIVE COMPONENTS ARE DEPLOYED AND VERIFIED.**

**THIS PREPARATION SESSION IS COMPLETE. START A NEW AGENT SESSION FOR THE OUTDOOR TEST.**

## 18. HARD STOP — TERMINATE

After delivering the final summary and saving the handoff:

STOP.

Do not continue into satellite acquisition.

Do not wait for the owner to go outside.

Do not wait for outdoor confirmation.

Do not poll the handset.

Do not leave an acquisition process running.

Do not leave an acquisition lease held.

Do not leave acquisition authorization active.

Leave the handset safely prepared and idle.

The owner will provide this session's log to another assistant and obtain a fresh outdoor acquisition prompt.

## 19. NON-NEGOTIABLE RESTRICTIONS

- ZERO Android userspace dependencies in production.
- Exactly one ttyBCM owner.
- Preserve sensors and auto-rotation.
- No concurrent hardware agent interference.
- No fabricated capability values.
- No fabricated configuration values.
- No arbitrary RF enum substitution.
- No fabricated measurements.
- No fabricated ACKs.
- No fabricated coordinates.
- No synthetic firmware readiness.
- No fake firmware-loaded marker.
- No authorization-gate bypass.
- No speculative hardware resets.
- No independent shared-rail manipulation.
- No reset-on-read factory sysfs probing.
- No unbounded hardware retries.
- No unauthorized reboot.
- No unauthorized TWRP flash.
- No proprietary vendor artifacts committed.
- No private coordinates committed.
- No destructive Git operations.
- No force pushes.
- No main merge.
- No release version bump.
- NO SATELLITE ACQUISITION DURING THIS SESSION.

## 20. PROGRESS MARKERS

Emit only when genuinely supported:

`BAM-GRAPH: PRODUCTION RECEIVER PARAMETER GRAPH RESOLVED`

`BAM-A: COMPLETE PRODUCTION ASIC CONFIGURATION VERIFIED`

`BAM-SERIALIZERS: ALL REQUIRED NATIVE ACQUISITION SERIALIZERS VERIFIED`

`BAM-B: COMPLETE MINIMUM NATIVE ACQUISITION TRANSACTION VERIFIED`

`BAM-LIFECYCLE: START STOP ACK NACK AND CLEANUP VERIFIED OFFLINE`

`BAM-SHARED-OWNER: NATIVE GNSS ACQUISITION INTEGRATED`

`BAM-RUNNER: OUTDOOR ACQUISITION AND CAPTURE RUNNER READY`

`BAM-DEPLOY: UPDATED NATIVE GNSS STACK INSTALLED AND VERIFIED`

`BAM-PREFLIGHT: LIVE MCU SHARED OWNER AND SENSOR HEALTH VERIFIED`

`BAM-HANDOFF: FRESH OUTDOOR AGENT SESSION FULLY PREPARED`

`ULTIMATE PRE-ACQUISITION BAM-A-LAAAAAM: GNSS OUTDOOR TEST READY`

The following milestones are reserved for the next session:

- Real receiver acquisition ACK.
- First genuine satellite observations.
- First genuine navigation data.
- First genuine native satellite fix.
- Live Maps acceptance.

Do not emit these during the preparation mission.

## FINAL DIRECTIVE

Flash has already unlocked the Pike.

Flash has already resolved the production RF normalization.

Flash has already corrected the reference execution harness.

Do not repeat that work.

Break through the remaining receiver parameter graph.

If the graph becomes a time sink, recover the required semantics and serializers through independently verified alternative reference execution paths.

Finish the actual native acquisition implementation.

Finish the transaction lifecycle.

Finish the shared-owner integration.

Finish the outdoor runner.

Cross-build everything.

DEPLOY EVERYTHING REQUIRED.

THE OWNER HAS AUTHORIZED DEPLOYMENT.

Verify the actual handset.

Preserve working sensors.

Prepare the complete outdoor mission.

Commit.

Push.

Tell the owner that the penguin is ready to go outside.

THEN TERMINATE.

No premature readiness announcements.

No research-only conclusion while executable implementation progress remains possible.

No unnecessary repetition.

No outdoor acquisition in this session.

BREAQ THE GRAPH.

BAM-A-LAAAAAM.

PREPARE THE PENGUIN FOR FIRST CONTACT.

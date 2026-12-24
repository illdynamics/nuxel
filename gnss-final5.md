# OPERATION PWN GNSS FINAL XXI — FLASH-A-LAAAAAM: UNLOCK THE PIKE

## MISSION: ACHIEVE 100% OUTDOOR TEST READINESS, PREPARE THE NEXT SESSION, AND TERMINATE

Repository: https://github.com/illdynamics/nuxel

Branch: `cs/pwn-gnss-final`

PR: #127

Worktree: `~/x/nuxel-pwn-gnss-final`

Previous reported checkpoint: `2d596c2a`

Device: Samsung Galaxy S10+ SM-G975F / beyond2lte / Exynos 9820.

GNSS silicon: BCM47752KUB1G.

ASIC ID: `0x004775B0`.

Model: DeepSeek V4 Flash Thinking.

SSH access:

```bash
ssh -i ~/.ssh/wicked_wqn_id_rsa -o IdentitiesOnly=yes root@10.11.12.99
```

## 0. ABSOLUTE MISSION OBJECTIVE AND STOPPING CONDITION

This is the final PRE-ACQUISITION preparation mission.

Your objective is to resolve every remaining blocker preventing the owner from taking the handset outdoors and performing the first genuine native GNSS satellite acquisition test.

You must complete the implementation, tests, authorized deployment, hardware readiness verification, capture preparation, rollback preparation and next-session handoff.

You must NOT perform the outdoor acquisition test in this session.

Once outdoor readiness is genuinely established:

1. Commit and push all relevant changes.
2. Update PR #127.
3. Save the complete outdoor testing handoff.
4. Tell the owner exactly what they need to do.
5. Emit the final outdoor readiness marker.
6. TERMINATE THE SESSION.

Do not wait for the owner to go outside.

Do not ask the owner to confirm that they are outside during this session.

Do not enter a polling loop.

Do not begin acquisition.

A separate agent session with a fresh context window will perform the outdoor test.

The owner wants to go outside as soon as possible. Prioritize executable implementation progress and the minimum verified standalone acquisition path over exhaustive reverse engineering of unrelated optional receiver functionality.

## 1. RECONCILE SESSION XX

Verify the actual branch, HEAD, origin and repository state.

Read the previous Session XX execution ledger, results, next-gates documentation, implementation changes and owner-local `gnss-final4-run.log` where available.

Preserve all existing work and owner-local mission files.

Reproduce the following reported breakthroughs:

- Missing ARM64 register imports corrected.
- Incorrect ARM64 instruction handling that truncated pointers corrected.
- Real transaction manager construction working.
- Real ProgramReceiverParameters execution working.
- Ten genuine GlMeSrdTransaction::Add calls observed for a tested configuration.
- Maximum satellite and carrier values derived from chipset configuration branches rather than necessarily requiring a live firmware capability report.
- Tested RF enum `0x22`: 70 satellites, 3 carriers.
- Tested RF enum `0x24`: 70 satellites, 3 carriers.
- Actual matched Samsung gps.xml RF enum `0x23`: unresolved configuration path.
- Previously missing hardware capture fixture restored or located.
- Live MCU firmware health reported as verified.
- Single shared hardware owner reported as verified.

Treat these as previous-session claims until reproduced or supported by actual evidence.

Do not repeat solved investigations unnecessarily.

The ten genuine Add calls are a major breakthrough, but they do not establish that the exact production RF configuration or complete acquisition transaction is correct.

## 2. PRIMARY BLOCKER — UNLOCK THE PIKE

Resolve the actual production configuration path for:

`GL_RF_4755_BRCM_EXT_LNA`

RF enum:

`0x23`

The actual matched Samsung configuration uses this value.

The previous session observed that the tested configuration branches for `0x22` and `0x24` populate maximum satellite and carrier counts, whereas the tested `0x23` path does not.

Determine why.

Trace the complete path from:

- gps.xml parsing.
- String-to-enum conversion.
- GlSettingsImpl::SetRfType.
- Hardware ASIC identification.
- RF configuration normalization, if any.
- GlMeSrdAsicConfig construction.
- SetRfType.
- SetConfigParameters.
- GetMaxNumSats.
- GetMaxNumCarriers.
- ProgramReceiverParameters.
- Actual transaction serialization.

Investigate whether the unresolved behavior is caused by:

- Missing configuration initialization.
- Incorrect constructor ordering.
- Missing interface object.
- Missing ASIC-specific setup.
- An incomplete settings-to-receiver mapping.
- Missing external LNA configuration.
- An RF enum normalization step.
- An incomplete reference harness.
- A separate production configuration path.
- A genuinely different hardware configuration requirement.

Do not assume that enum normalization necessarily exists.

Establish the actual explanation from matched reference evidence.

Do not substitute `0x22` or `0x24` for `0x23` merely because the resulting transaction executes.

Do not hardcode 70 satellites and 3 carriers for the production configuration without proving that those values apply.

Use real vendor reference execution, relocated vtables, constructor execution, dynamic instrumentation, register tracing, memory write tracing and differential configuration tests.

Recover the exact production configuration behavior.

Add regression tests that distinguish the genuine `0x23` path from the experimental `0x22` and `0x24` paths.

Emit only when genuinely established:

`BAM-PIKE: EXACT BEYOND2LTE RF CONFIGURATION RESOLVED`

## 3. RESOLVE THE REMAINING RECEIVER INTERFACE GRAPH

Continue from the actual Session XX execution boundary.

Prioritize the unresolved:

`GlMeReceiverParametersIfc`

Especially the virtual interface dispatch at:

`vtable + 0x78`

Verify the exact symbol, vtable identity and call site against the matched artifact before using these reported offsets.

Recover:

- Concrete implementation object.
- Constructor.
- Required parent objects.
- Object layout.
- Interface pointer adjustments.
- Relevant vtable slots.
- Accessor return semantics.
- Configuration field dependencies.
- Lifetime and initialization ordering.

Execute the actual interface implementation wherever possible.

Do not replace an unknown production accessor with an arbitrary constant.

Use the corrected ARM64 harness and real relocated vtables.

Extend the existing working reference execution rather than rebuilding the entire harness.

The target is to allow the exact production configuration to proceed through ProgramReceiverParameters and the required acquisition state-machine calls.

Record every genuine transaction Add invocation, its source configuration, payload and resulting wire representation.

Emit:

`BAM-IFC: RECEIVER PARAMETER INTERFACE GRAPH RESOLVED`

Only emit when the required interface path genuinely executes.

## 4. COMPLETE THE REQUIRED ASIC CONFIGURATION

Reconcile all actual receiver configuration values:

- ASIC identity.
- RF type.
- External LNA configuration.
- Frequency plan.
- Receiver clock.
- Sample clock.
- Satellite capacity.
- Carrier capacity.
- Constellation selection.
- CNTIN configuration.
- Acquisition channels.
- Tracking channels.
- Memory bins.
- Search parameters.
- Binning parameters.
- RF initialization.
- RF calibration.
- Required timing configuration.

Reuse previous verified discoveries:

- ASIC ID `0x4775b0`.
- Frequency plan enum `0x2f`.
- L1 carrier configuration `0x1`.
- Receiver clock frequency 49,152,000 Hz.
- Previously verified configuration accessor values.

Verify that these values apply to the selected production configuration.

Resolve CNTIN using the actual initialization and reference serialization path.

Determine whether any remaining fields genuinely require live receiver capability information.

If they do, identify exactly which fields and the supported discovery mechanism.

Do not repeat the previous unsupported assumption that all maximum satellite and carrier values require live capability discovery.

Emit:

`BAM-A: PRODUCTION ASIC CONFIG GRAPH FULLY RESOLVED`

## 5. COMPLETE THE MINIMUM STANDALONE ACQUISITION TRANSACTION

Build on the ten genuine Add calls already observed.

Determine which calls are mandatory for the exact production configuration and which belong to optional or unrelated receiver functionality.

Recover the actual state-machine ordering between:

- GlReqSm.
- GlMeSrdCtrlSm.
- GlMeSrdAcqMgrSm.
- GlMeReceiverParametersIfc.
- GlMeSrdAsicConfigIfc.
- GlMeSrdTransaction.
- GlMeSrdTransactionManager.
- The MEIF transport send boundary.

Recover the minimum complete standalone GNSS acquisition path, including:

- Receiver initialization.
- Required configuration.
- RF initialization and calibration.
- Frequency plan.
- Clock and CNTIN.
- Satellite initialization.
- Required common parameters.
- Required search parameters.
- Required binning parameters.
- Acquisition start.
- ACK/NACK handling.
- Measurement reception.
- Acquisition cancellation.
- Acquisition stop.
- Safe lease release.

Establish the actual ordering from evidence rather than treating the above list as a prescribed wire sequence.

Capture actual reference wire buffers.

Complete the corresponding native serializers.

Reuse previously byte-exact verified implementations of:

- `rf_set_frequency_plan`
- `sat_init`

For each additional required serializer, establish:

- Message identifier.
- RPC identifier.
- Payload length.
- Field ordering.
- Field widths.
- Byte and bit ordering.
- Sequence identifiers.
- Transaction boundaries.
- Required flags.
- Response handling.
- Timeout behavior.

Compare native serialization byte-for-byte against independently captured reference buffers.

Do not accept a matching payload produced by two implementations sharing the same unverified assumptions as independent validation.

Add tests for valid transactions, malformed responses, NACKs, timeouts, cancellation and partial failures.

Do not stop at an additional symbol inventory.

Do not stop at ten Add calls if the complete required transaction remains unresolved.

Emit:

`BAM-B: COMPLETE NATIVE ACQUISITION TRANSACTION VERIFIED`

## 6. IMPLEMENT THE PRODUCTION SHARED-OWNER ACQUISITION WORKFLOW

Integrate the verified native transaction sequence into the existing shared MCU ownership architecture.

The production implementation must have ZERO Android userspace dependencies.

Do not introduce a production dependency on:

- Android gpsd.
- Android GNSS HAL.
- Bionic.
- Android system services.
- Proprietary Android userspace execution.

The vendor reference implementation may be used for isolated offline research and comparison only.

Ensure:

- Exactly one `/dev/ttyBCM` owner.
- Existing MCU supervisor remains authoritative.
- Existing sensor functionality remains intact.
- GNSS uses the supported shared-owner command queue.
- Exclusive GNSS acquisition lease is enforced.
- Firmware generation is validated.
- Stale commands cannot cross firmware generations.
- ACK/NACK handling is deterministic.
- Acquisition can be cancelled.
- Acquisition can be stopped safely.
- Partial failures release resources correctly.
- Lease release is verified.
- Sensor traffic remains functional.

Preserve the existing authorization gate:

`/run/nuxel/ssp-06_01/gnss-owner-authorized`

Do not create this marker during the preparation mission merely to enable acquisition.

No outdoor acquisition authorization has been granted.

Implement or complete an offline dry-run mode that verifies the transaction plan without transmitting acquisition commands.

The dry-run mode must be clearly distinguishable from actual hardware execution.

## 7. PREPARE THE MEASUREMENT AND NAVIGATION PIPELINE

Continue from the existing MEIF decoder and native navigation engine.

Relevant previously recovered reference locations include:

- MEIF measurement listener `0x47ee28`.
- MEIF_DATA_MSG handler `0x47f6d0`.
- MEIF messages `0x000B` and `0x000C`.
- Measurement block types `0x2001`, `0x2002`, `0x2003`.

Verify these against the matched artifact.

Complete as much of the measurement reconstruction pipeline as can be independently established offline:

- Receiver epoch.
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
- Ephemeris validity and expiry.
- Multi-epoch reconstruction.
- Native solver input validation.

The compact 17-bit residual is not an absolute pseudorange.

Do not invent absolute time or pseudorange values.

Prepare the capture pipeline to preserve every relevant raw receiver frame during the subsequent outdoor session.

If genuine satellite observations are necessary to resolve the final measurement semantics, explicitly document:

- The exact unresolved field.
- The relevant message and block type.
- The required observation.
- How the next agent will capture it.
- How the next agent will validate its meaning.
- How it will be integrated into the native solver.

Distinguish between:

1. Outdoor acquisition and raw capture readiness.
2. Native position-fix readiness.

The first must reach 100% in this mission.

The second may require actual outdoor observations and must be truthfully reported.

Do not block outdoor readiness on a measurement semantic that can only be resolved using the outdoor capture, provided the acquisition, capture and cleanup workflow is complete and verified.

## 8. PREPARE THE OUTDOOR TEST RUNNER

Create or complete a single coordinated native outdoor acquisition test runner using the existing project architecture.

Prefer extending existing tools rather than creating duplicate implementations.

The next agent must be able to execute one documented workflow that performs:

1. Read-only handset preflight.
2. Firmware-generation validation.
3. ASIC and configuration validation.
4. Explicit owner authorization validation.
5. Exclusive GNSS lease acquisition.
6. Verified native acquisition transaction transmission.
7. ACK/NACK monitoring.
8. Receiver state monitoring.
9. Raw measurement capture.
10. Navigation message capture.
11. Satellite visibility reporting where verified.
12. Native position calculation where supported.
13. Sensor health monitoring.
14. Bounded timeout.
15. Safe acquisition cancellation or stop.
16. Lease release.
17. Evidence preservation.
18. Final diagnostic summary.

Prepare separate modes for:

- Read-only preflight.
- Offline transaction dry-run.
- Explicitly authorized outdoor acquisition.

The default mode must not transmit acquisition commands.

The outdoor runner must fail closed if authorization, firmware generation, component parity or shared ownership cannot be verified.

Provide clear status messages:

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

No simulated progress presented as hardware progress.

Prepare the outdoor capture paths and documentation.

Include raw frames, decoded messages, timestamps, state transitions, transaction results, sensor health and diagnostic evidence.

Do not commit private location coordinates.

DO NOT execute the outdoor acquisition mode in this session.

## 9. VERIFY AND CROSS-BUILD EVERYTHING

Run all applicable regression suites.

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

Run the restored hardware-capture fixture tests.

Run the relevant UI, Quick Settings, Settings and Maps integration tests.

Add regression coverage for:

- Exact production RF enum `0x23`.
- ASIC configuration initialization.
- External LNA configuration.
- Receiver interface graph.
- Satellite and carrier capacities.
- CNTIN.
- Required acquisition serializers.
- Independent reference byte equivalence.
- Transaction ordering.
- ACK/NACK handling.
- Timeouts.
- Cancellation.
- Acquisition stop.
- Shared-owner integration.
- Firmware-generation mismatch.
- Outdoor authorization enforcement.
- Measurement capture.
- Native solver input validation.
- Sensor coexistence.
- Dry-run mode never transmitting hardware commands.

Cross-build all required native components for the actual handset architecture.

Prepare checksums, installation manifests and rollback artifacts.

No unexplained critical regression failures may remain at the outdoor readiness gate.

Do not fabricate fixtures or suppress failing tests.

## 10. LIVE HANDSET PREFLIGHT AND AUTHORIZED DEPLOYMENT

Perform read-only handset inspection.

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
- Shared command queue availability.
- Stable SSH connectivity.
- Installed component versions.
- Rollback availability.
- Absence of active GNSS acquisition.
- Absence of stale GNSS authorization.

Do not assume previous-session live state is still current.

Before deployment, service restarts, firmware initialization or any other hardware mutation, require confirmation that concurrent hardware agents have finished and obtain explicit owner approval for the specific operation.

If approval is needed, emit:

`GNSS PREPARATION DEPLOYMENT APPROVAL REQUIRED`

Describe:

- Exact files to install.
- Exact services to restart, if any.
- Expected interruption.
- Firmware implications.
- Sensor implications.
- Rollback procedure.
- Confirmation that no outdoor acquisition will be initiated.

Wait for approval while continuing independent offline work where possible.

After approval, deploy only the required native components.

Verify installed checksums against the cross-built artifacts.

Verify shared-owner health and fresh sensor samples after deployment.

Do not initiate acquisition to prove deployment success.

Do not perform speculative resets.

Do not reboot or flash TWRP without demonstrated necessity and separate approval.

Emit:

`BAM-PREFLIGHT: LIVE MCU AND SHARED OWNER VERIFIED`

`BAM-DEPLOY: NATIVE GNSS COMPONENTS INSTALLED AND VERIFIED`

Only emit each marker when its evidence is complete.

## 11. INDOOR CAPABILITY DISCOVERY — ONLY IF GENUINELY REQUIRED

If resolving the exact production configuration reveals a genuine dependency on unavailable live firmware information, first exhaust existing captures and passive evidence.

If new hardware discovery is required:

- Identify the exact supported request or notification.
- Establish its expected response.
- Establish its maximum duration.
- Establish its cancellation and cleanup behavior.
- Establish that it does not initiate satellite acquisition.
- Use only the existing shared owner.
- Request separate explicit authorization.

Do not independently open `/dev/ttyBCM`.

Do not independently manipulate the shared power rail.

Do not perform an unauthorized firmware reload.

Do not request an indoor capability test simply because previous sessions assumed one was required.

If genuine capability information is captured, preserve a sanitized reference fixture and use it to complete the remaining implementation.

## 12. STRICT OUTDOOR READINESS ACCEPTANCE MATRIX

Before declaring readiness, verify every mandatory gate:

### Production configuration

- Correct ASIC identity.
- Exact Samsung RF configuration `0x23` resolved.
- Required external LNA behavior established.
- Required satellite and carrier capacities established.
- Receiver parameter interface graph resolved.
- Required clock and CNTIN configuration verified.

### Acquisition implementation

- Complete minimum standalone acquisition transaction recovered.
- Required serializers independently byte-verified.
- Correct transaction ordering established.
- Start transaction verified offline.
- Stop transaction verified offline.
- Cancellation implemented and tested.
- ACK/NACK handling implemented and tested.
- Bounded timeout and partial-failure cleanup implemented.

### Native integration

- Shared-owner command queue integration complete.
- Firmware-generation validation complete.
- Exclusive lease enforcement complete.
- No Android userspace dependency.
- Authorization enforcement complete.
- Read-only and dry-run modes cannot initiate acquisition.

### Actual handset

- Correct device verified.
- Actual firmware healthy.
- Current firmware generation verified.
- Exactly one ttyBCM owner.
- Fresh sensor samples verified.
- Required components built and installed.
- Installed component parity verified.
- Concurrent hardware agents finished before mutation.
- No active GNSS acquisition.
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
- Next-session instructions complete.

### Quality

- Applicable regression suites executed.
- No unexplained critical failures.
- Documentation updated.
- Feature branch committed and pushed.
- PR #127 updated.

Every mandatory gate must be PASS with evidence.

Do not substitute an estimated completion percentage for a failed readiness gate.

If any mandatory gate remains unresolved, continue implementation.

If a genuine blocker cannot be resolved, report NOT READY, document the precise blocker, preserve all progress and terminate truthfully.

Do not emit the final readiness marker in that case.

## 13. PREPARE THE NEXT AGENT'S OUTDOOR HANDOFF

Create:

`docs/hardware/gps/PWN-GNSS-SESSION-XXI-OUTDOOR-READINESS.md`

Also create:

`docs/hardware/gps/PWN-GNSS-OUTDOOR-TEST-HANDOFF.md`

The readiness document must contain:

- Starting and ending commit SHAs.
- Exact Session XXI implementation changes.
- Exact RF enum `0x23` resolution.
- Receiver interface graph resolution.
- CNTIN resolution.
- Genuine configuration evidence.
- Required acquisition transaction sequence.
- Independent serializer comparison results.
- Test results.
- Live handset preflight.
- Deployment evidence.
- Firmware-generation state.
- Shared-owner state.
- Sensor health.
- Rollback procedure.
- Complete outdoor readiness acceptance matrix.
- Estimated overall GNSS completion.
- Actual FLASH BAM-o-meter.
- Remaining BAM potential.

The outdoor handoff must be sufficiently detailed that a fresh agent does not need to repeat the reverse engineering.

Include:

- Exact branch and commit.
- Exact installed components.
- Exact test runner path.
- Exact command-line arguments.
- Exact preflight command.
- Exact authorization procedure.
- Exact acquisition command.
- Expected receiver responses.
- Expected status transitions.
- Capture paths.
- Recommended acquisition duration and maximum timeout.
- Safe cancellation procedure.
- Verified stop and cleanup procedure.
- Expected first-measurement evidence.
- Native solver invocation.
- Known remaining live-only measurement dependencies.
- How to diagnose ACK without measurements.
- How to diagnose measurements without a position fix.
- How to preserve evidence for subsequent offline analysis.
- Next steps for GNOME Maps, Nuxel Maps, GeoClue, Quick Settings, independent location settings and reboot persistence after genuine satellite acquisition.

Use exact commands derived from the implemented tools.

Do not invent command-line flags or paths.

Make the handoff executable, not merely descriptive.

Update the existing results, next-gates, serializer, measurement and navigation documentation.

Commit and push all relevant changes to `cs/pwn-gnss-final`.

Update PR #127.

Do not merge into main.

Do not bump the release version.

## 14. FINAL OWNER-FACING SUMMARY

When every mandatory outdoor readiness gate passes, provide a concise final summary containing:

**IMPLEMENTATION STATUS**

- Overall GNSS completion percentage.
- Outdoor test readiness percentage.
- Actual FLASH BAM-o-meter.
- What was fixed in this session.
- Whether the exact production RF configuration is resolved.
- Number of required serializers independently verified.
- Whether the complete acquisition transaction is ready.
- Whether the native position-fix pipeline is fully ready or still requires live observation semantics.

**HANDSET STATUS**

- Firmware health.
- Shared-owner health.
- Sensor health.
- Deployment parity.
- Whether TWRP is required.
- Whether reboot is required.
- Whether any additional indoor action is required.

**OUTDOOR OWNER INSTRUCTIONS**

Tell the owner exactly:

- Whether to keep the handset powered on.
- Whether to keep it unlocked.
- Whether to enable or disable GPS through the UI.
- Whether to enable or disable network location.
- How to maintain SSH connectivity outdoors.
- What sky visibility is needed.
- Whether the handset must remain stationary.
- How long the test is expected to take.
- What other hardware agents must remain stopped.
- What the owner should do if connectivity is interrupted.
- Whether any other physical interaction is required.

Do not invent requirements. Derive them from the implemented test workflow.

**NEXT SESSION HANDOFF**

- Final pushed commit SHA.
- PR status.
- Readiness document path.
- Outdoor handoff document path.
- Test runner path.
- Exact next-agent starting command or procedure.

Then emit:

`ULTIMATE PRE-ACQUISITION FLASH-A-LAAAAAM: GNSS OUTDOOR TEST READY`

Followed by:

**THE PENGUIN IS READY TO GO OUTSIDE.**

**THIS PREPARATION SESSION IS COMPLETE. START A NEW AGENT SESSION FOR THE OUTDOOR TEST.**

## 15. HARD STOP — TERMINATE

After delivering the final summary and saving the handoff:

STOP.

Do not continue into satellite acquisition.

Do not wait for outdoor confirmation.

Do not poll the handset.

Do not leave an acquisition process running.

Do not leave a GNSS acquisition lease held.

Do not leave temporary acquisition authorization active.

Do not consume additional context unnecessarily.

The owner will provide this session's log to another assistant and obtain a fresh outdoor acquisition prompt.

This session ends with the handset safely prepared and idle.

## 16. NON-NEGOTIABLE RESTRICTIONS

- ZERO Android userspace dependencies in production.
- Exactly one `/dev/ttyBCM` owner.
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
- No unauthorized hardware operations.
- No speculative reset or power cycling.
- No independent shared-rail manipulation.
- No reset-on-read factory sysfs probing.
- No unbounded hardware retries.
- No TWRP flash without demonstrated necessity and separate approval.
- No proprietary vendor artifacts committed.
- No private coordinates committed.
- No destructive Git operations.
- No force pushes.
- No main merge.
- No release version bump.
- NO OUTDOOR ACQUISITION DURING THIS SESSION.

## 17. PROGRESS MARKERS

Emit only when genuinely supported:

`BAM-PIKE: EXACT BEYOND2LTE RF CONFIGURATION RESOLVED`

`BAM-IFC: RECEIVER PARAMETER INTERFACE GRAPH RESOLVED`

`BAM-A: PRODUCTION ASIC CONFIG GRAPH FULLY RESOLVED`

`BAM-B: COMPLETE NATIVE ACQUISITION TRANSACTION VERIFIED`

`BAM-RUNNER: OUTDOOR ACQUISITION AND CAPTURE RUNNER READY`

`BAM-PREFLIGHT: LIVE MCU AND SHARED OWNER VERIFIED`

`BAM-DEPLOY: NATIVE GNSS COMPONENTS INSTALLED AND VERIFIED`

`BAM-HANDOFF: FRESH OUTDOOR AGENT SESSION FULLY PREPARED`

`ULTIMATE PRE-ACQUISITION FLASH-A-LAAAAAM: GNSS OUTDOOR TEST READY`

The following milestones are explicitly reserved for the NEXT session:

- Real receiver acquisition ACK.
- First genuine satellite observations.
- First genuine native satellite fix.
- Live Maps acceptance.

Do not emit these during the preparation mission.

## FINAL DIRECTIVE

Flash has already corrected fundamental reference execution bugs.

Flash has already demonstrated genuine transaction construction.

Flash has already challenged the previous firmware capability assumptions.

Now finish the exact production RF configuration.

Unlock the Pike.

Resolve the remaining receiver interface.

Finish CNTIN.

Finish the required transaction serializers.

Finish acquisition start and stop.

Finish the native shared-owner integration.

Prepare the outdoor capture runner.

Prepare and verify the actual handset.

Write the ultimate outdoor handoff.

Commit.

Push.

Tell the owner that the penguin is ready to go outside.

THEN STOP.

No more premature readiness announcements.

No more incomplete transaction graphs presented as acquisition readiness.

No unnecessary repetition of solved investigations.

FLASH-A-LAAAAAM.

UNLOCK THE PIKE.

PREPARE THE PENGUIN FOR SATELLITE COMMUNICATION.

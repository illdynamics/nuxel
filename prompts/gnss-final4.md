# OPERATION PWN GNSS FINAL XX — BAM-A-LAAAAAM: SATELLITE AWAKENING

## MISSION: FINISH EVERY PRE-ACQUISITION BLOCKER AND PREPARE THE HANDSET FOR THE FIRST REAL OUTDOOR GNSS TEST

Repository: https://github.com/illdynamics/nuxel

Branch: `cs/pwn-gnss-final`

PR: #127

Worktree: `~/x/nuxel-pwn-gnss-final`

Previous reported checkpoint: `dba6741e`

Device: Samsung Galaxy S10+ SM-G975F / beyond2lte / Exynos 9820.

GNSS silicon: BCM47752KUB1G.

ASIC ID: `0x004775B0`.

SSH:

```bash
ssh -i ~/.ssh/wicked_wqn_id_rsa -o IdentitiesOnly=yes root@10.11.12.99
```

## 0. MISSION DIRECTIVE

We are continuing directly from Session XIX — UNLEASH THE SATELLITES.

The objective of this mission is to finish the remaining configuration, firmware capability, transaction serialization and state-machine blockers so that the owner can take the handset outdoors and perform the first genuine native satellite acquisition.

Do not repeat solved investigations.

Do not announce hardware readiness prematurely.

Do not confuse a successful offline constructor, valid configuration accessor, firmware initialization, transport ACK or passing unit test with actual satellite acquisition readiness.

This mission must produce executable implementation progress.

The final target remains a fully functional, persistent native Linux GNSS implementation with ZERO Android userspace dependencies.

The owner wants to go outside to test as soon as the receiver is genuinely ready.

## 1. RECONCILE THE EXACT CURRENT STATE

Verify branch, HEAD, origin and main ancestry.

Read all Session XIX commits, updated documentation, configuration harness changes, transaction serializer changes and the latest execution ledger.

Inspect:

- `docs/hardware/gps/PWN-GNSS-FINAL-RESULTS.md`
- `docs/hardware/gps/PWN-GNSS-NEXT-GATES.md`
- `docs/hardware/gps/PWN-GNSS-TRANSACTION-SERIALIZER.md`
- `docs/hardware/gps/PWN-GNSS-MEIF-MEASUREMENT-MSG.md`
- `docs/hardware/gps/PWN-GNSS-NATIVE-NAVIGATION-ENGINE.md`
- `gnss_elf_reloc.py`
- `asic_config_harness.py`
- Existing transaction harnesses.
- Existing native receiver implementation.
- Existing shared MCU owner, lease and command queue.

Preserve all existing work and owner-local untracked mission files.

Verify the following reported Session XIX discoveries against the actual source and reference evidence:

- Matched Samsung gps.xml recovered.
- RF type enum: `0x23`.
- Frequency plan enum: `0x2f`.
- L1 carrier configuration: `0x1`.
- Receiver clock frequency: 49.152 MHz.
- Receiver memory bins: 110.
- Parallel acquisition channels: 16.
- Tracking channels: 48.
- Real ASIC configuration constructor working.
- Real configuration accessor chain executing.
- Relocated vendor vtables functioning.
- 408 reported passing Python tests.
- 56 reported failures associated with a missing capture fixture.

Do not blindly trust the previous session's conclusions.

Reproduce the critical evidence and determine whether any of these values were observed directly, inferred, or supplied by the harness.

## 2. FIX THE PREVIOUS FALSE HARDWARE READINESS CONDITION

Session XIX announced GNSS HARDWARE READY despite reporting unresolved acquisition prerequisites.

This must not happen again.

The remaining reported blockers include:

- Firmware capability values consumed by GetMaxNumSats.
- Firmware capability values consumed by GetMaxNumCarriers.
- `bri_wait4asic_ready` capability dependency.
- Incomplete GlReqSm / GlMeSrdCtrlSm interface graph.
- Unresolved CNTIN configuration.
- Incomplete verified acquisition transaction.
- Missing firmware-loaded marker during final handset inspection.
- No verified complete start/stop sequence.

Resolve each blocker or establish with concrete evidence that it is not required for the selected standalone acquisition path.

Do not silently remove requirements simply to declare readiness.

## 3. RECOVER FIRMWARE CAPABILITY DEPENDENCIES OFFLINE FIRST

Investigate the exact `bri_wait4asic_ready` implementation and its consumers.

Recover:

- The capability request or startup notification mechanism.
- Exact response framing.
- Response identifiers.
- Payload layout.
- Field widths.
- Byte order.
- Validity checks.
- Firmware-generation dependencies.
- ASIC identity checks.
- Maximum supported satellite count.
- Maximum supported carrier count.
- Any additional capability fields required by acquisition configuration.

Trace:

- `GetMaxNumSats`
- `GetMaxNumCarriers`
- Their initialization paths.
- Their backing storage.
- Their consumers.
- Their effect on transaction serialization.

Inspect all existing owner-local hardware captures, firmware startup logs, matched vendor artifacts and previously captured ASIC-ready messages.

Determine whether the required capability information already exists in historical captures.

If genuine historical data is sufficient, recover and validate it offline without unnecessary handset interaction.

Do not invent capability values or infer them solely from the chipset's advertised specifications.

Implement a strict native capability decoder and generation-aware capability cache.

Add independent fixtures and negative tests for malformed, truncated, stale and mismatched capability responses.

If capability discovery genuinely requires a new live capture, proceed to the separately authorized phase below.

## 4. COMPLETE THE ASIC CONFIGURATION GRAPH

Build directly upon the real relocated GlMeSrdAsicConfig implementation.

Finish the remaining accessor-to-field-to-wire mapping.

Resolve:

- Firmware-dependent capability accessors.
- CNTIN configuration.
- Receiver timing configuration.
- Clock initialization.
- RF initialization.
- RF calibration.
- Frequency plan.
- Carrier configuration.
- Constellation selection.
- Search parameters.
- Binning configuration.
- Required tracking parameters.

Use the actual matched Samsung configuration and real firmware capabilities.

Trace the remaining GlMeSrdAsicConfigIfc consumers.

Execute the actual ProgramReceiverParameters path.

Capture real GlMeSrdTransaction::Add arguments.

Demonstrate nonzero, semantically valid transaction payloads derived from the genuine configuration.

Where possible, use differential reference execution to demonstrate that changing an independently verified configuration input changes the expected serialized field.

Do not force branches or fabricate return values to manufacture a successful result.

Emit only when genuinely complete:

`BAM-A: ASIC CONFIG GRAPH FULLY RESOLVED`

## 5. COMPLETE THE ACQUISITION STATE-MACHINE GRAPH

Resolve the actual interface graph and call ordering between:

- GlReqSm.
- GlMeSrdCtrlSm.
- GlMeSrdAcqMgrSm.
- GlMeSrdAsicConfigIfc.
- GlMeSrdTransaction.
- GlMeSrdTransactionManager.
- The actual MEIF transport send boundary.

Recover the minimum complete standalone acquisition sequence for this exact receiver and firmware generation.

Prioritize:

1. Required capability initialization.
2. Receiver configuration.
3. RF initialization and calibration.
4. Clock and CNTIN configuration.
5. Frequency plan.
6. Satellite initialization.
7. Common parameters.
8. Search parameters.
9. Binning configuration.
10. Acquisition start.
11. Receiver acknowledgment.
12. Measurement reception.
13. Acquisition cancellation.
14. Acquisition stop.
15. Safe lease release.

This list describes required functional areas, not an assumed wire ordering. Establish the actual ordering from reference execution.

Do not waste another entire session recovering optional serializers unrelated to first acquisition.

Use isolated reference execution, instrumentation, actual constructor execution, dynamic vtable tracing and backwards analysis from the send boundary.

If a harness dependency blocks progress, implement the smallest evidence-backed solution and continue.

## 6. COMPLETE AND VERIFY THE NATIVE ACQUISITION TRANSACTIONS

Reuse the previously byte-exact verified serializers:

- `rf_set_frequency_plan`
- `sat_init`

Recover the remaining required serializers.

Capture actual vendor reference wire buffers.

Implement equivalent native serializers.

Compare native output byte-for-byte against independently captured reference output.

Verify:

- Message identifiers.
- RPC identifiers.
- Transaction boundaries.
- Payload lengths.
- Bitfield widths.
- Bit ordering.
- Sequence identifiers.
- Required flags.
- Transaction ordering.
- ACK/NACK handling.
- Response-dependent state transitions.
- Timeouts.
- Cancellation.
- Stop behavior.
- Partial failure cleanup.

Integrate the verified sequence into the existing native shared-owner GNSS command queue.

The production implementation must not require vendor gpsd, Android HAL, Bionic or any Android userspace process.

Emit only when genuinely complete:

`BAM-B: VERIFIED NATIVE ACQUISITION TRANSACTION READY`

## 7. PREPARE THE LIVE FIRMWARE CAPABILITY DISCOVERY

If genuine capability data cannot be recovered offline, prepare a bounded live discovery operation.

Before requesting authorization, establish:

- Exact supported capability discovery mechanism.
- Exact commands, if any, that must be transmitted.
- Expected response.
- Maximum operation duration.
- Failure and timeout behavior.
- Safe cancellation.
- Cleanup.
- Shared-owner integration.
- Whether firmware initialization is necessary.

The capability discovery phase must not automatically begin satellite acquisition.

Do not require the owner to go outside for capability discovery unless concrete evidence demonstrates that it is necessary.

If the capability report is emitted automatically during an already authorized normal firmware initialization, capture it through the existing shared-owner receive path.

Do not independently open `/dev/ttyBCM`.

Do not manipulate the shared power rail independently.

Do not initiate a reset or firmware reload without appropriate authorization.

## 8. VERIFY THE LIVE HANDSET SAFELY

Read-only preflight may proceed when it will not interfere with other agents.

Before any hardware mutation, deployment, firmware initialization or live command transmission, require confirmation that all concurrent hardware agents have finished.

Verify:

- Exact device identity.
- Running kernel.
- Boot ID.
- Current firmware-generation token.
- MCU supervisor state.
- Actual firmware-loaded state.
- Exactly one `/dev/ttyBCM` owner.
- Exactly one appropriate `/dev/bbd_sensor` owner.
- Shared command queue availability.
- Fresh accelerometer samples.
- Fresh gyroscope samples.
- Sensor and auto-rotation health.
- Stable SSH connectivity.
- Installed component versions.
- Rollback availability.

The previous session reported that the firmware-loaded marker was absent.

Determine whether this is caused by:

- Actual firmware loss.
- MCU supervisor restart.
- Stale or missing runtime metadata.
- Firmware-generation mismatch.
- Concurrent agent activity.
- A different installed implementation.

Do not recreate the marker to simulate successful initialization.

Establish actual firmware health using the existing verified supervisor contract.

If firmware is genuinely absent, prepare the normal supported initialization path through the existing MCU owner.

No speculative rail cycling.

No reset-on-read factory sysfs probing.

No independent firmware downloader competing with the sensor owner.

## 9. OWNER AUTHORIZATION CHECKPOINT — INDOOR CAPABILITY TEST

If live capability discovery is required, emit:

`GNSS INDOOR CAPABILITY TEST READY`

Then provide:

- Exact reason live discovery is necessary.
- Exact operations proposed.
- Current shared-owner state.
- Whether normal firmware initialization is required.
- Expected capability response.
- Maximum duration.
- Cancellation and cleanup behavior.
- Confirmation that no satellite acquisition will be initiated.
- Confirmation that no TWRP flash is required, if supported by the evidence.

Ask the owner:

"Please confirm all concurrent hardware agents have finished and authorize this bounded indoor GNSS firmware capability discovery operation."

Wait for explicit approval.

Do not interpret the general mission prompt as approval for hardware mutation.

While waiting, continue independent offline implementation work.

After approval, execute only the scoped discovery operation.

Capture the genuine capability response.

Validate ASIC identity, firmware generation and capability fields.

Preserve a sanitized capture and reference fixture.

Verify sensor functionality afterwards.

Emit:

`BAM-CAP: REAL BCM47752 FIRMWARE CAPABILITIES CAPTURED`

Use the newly verified capability values to finish the remaining configuration and acquisition transactions.

Do not stop the mission merely because capability discovery succeeded.

## 10. FINISH MEASUREMENT AND NAVIGATION PREPARATION

Prepare the receiver data path before asking the owner to go outside.

Resume from:

- MEIF measurement listener `0x47ee28`.
- MEIF_DATA_MSG handler `0x47f6d0`.
- MEIF message `0x000B`.
- MEIF message `0x000C`.
- Measurement block types `0x2001`, `0x2002`, `0x2003`.

Recover and implement as far as the available reference evidence permits:

- Receiver epoch.
- GPS week and time-of-week.
- Satellite transmit time.
- Receiver clock offset and drift.
- Absolute pseudorange reconstruction.
- Integer code-phase ambiguity resolution.
- Doppler.
- Signal strength and uncertainty.
- Satellite and constellation mapping.
- Navigation data assembly.
- Ephemeris validity and expiry.
- Multi-epoch reconstruction.

The compact 17-bit residual is not an absolute pseudorange.

Do not treat unverified time fields as absolute GPS time.

Use the existing independently tested native navigation engine.

Ensure the capture pipeline can preserve all genuine raw observations and navigation messages necessary for later offline analysis.

If a remaining measurement semantic genuinely requires real satellite data, document the precise missing field and prepare a bounded capture that can resolve it.

Distinguish between:

- Acquisition capture readiness.
- Native position-fix readiness.

Do not promise a first native fix if the required observation reconstruction remains incomplete.

## 11. PREPARE A SINGLE OUTDOOR TEST PACKAGE

The owner should not need to manually execute ten unrelated commands outdoors.

Prepare one coordinated, bounded acquisition workflow using the existing native shared owner.

It must support:

- Passive preflight.
- Firmware-generation validation.
- Capability validation.
- Exclusive GNSS lease.
- Verified acquisition start.
- ACK/NACK monitoring.
- Real-time receiver state.
- Raw measurement capture.
- Navigation message capture.
- Satellite visibility reporting where verified.
- Native position calculation where supported.
- Continuous sensor health checks.
- Safe cancellation.
- Verified acquisition stop.
- Lease release.
- Evidence preservation.

Provide a readable live status stream.

Example status categories:

- MCU READY
- CAPABILITIES VERIFIED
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

Only emit each status when its underlying event actually occurred.

No fabricated progress animation or synthetic satellite count.

Prepare the capture directory, timestamps, logs, raw frames and diagnostic summaries.

Keep exact private coordinates outside Git.

## 12. FIX AND RE-RUN THE REGRESSION SUITE

The previous session reported 408 passing Python tests and 56 failures attributed to a missing hardware-capture fixture on macOS.

Investigate the actual failures.

Establish whether the failures are:

- Missing external reference artifacts.
- Missing fixture setup.
- Platform-specific path problems.
- Actual implementation regressions.

Restore or locate the legitimate fixture where available.

Do not fabricate hardware captures.

Do not suppress failures merely to obtain a green test report.

Tests that legitimately require unavailable external hardware artifacts must report their dependency clearly and remain distinguishable from passing tests.

Run the complete applicable suites:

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

Run the applicable UI, Quick Settings, Settings and Maps Node tests.

Add regression coverage for:

- Real configuration graph.
- Firmware capability decoding.
- Firmware-generation validation.
- CNTIN configuration.
- Complete acquisition serializers.
- Reference byte equivalence.
- Transaction ordering.
- ACK/NACK handling.
- Acquisition cancellation.
- Stop behavior.
- Shared ownership.
- Measurement capture.
- Navigation input validation.
- Sensor coexistence.

Cross-build the required native components for the actual handset architecture.

Prepare deployment and rollback.

Do not deploy or restart shared hardware services without owner approval.

## 13. THE STRICT OUTDOOR READINESS GATE

Before announcing outdoor readiness, every mandatory item below must be satisfied:

- Correct ASIC identity established.
- Genuine firmware capability values available.
- Complete required configuration graph resolved.
- Required CNTIN and receiver clock configuration verified.
- Complete minimum acquisition transaction recovered.
- Required native serializers independently byte-verified.
- Acquisition start verified offline.
- Acquisition stop and cancellation verified offline.
- ACK/NACK handling implemented.
- Shared-owner command queue integration complete.
- Actual firmware loaded and healthy.
- Current firmware-generation token verified.
- Exactly one ttyBCM owner.
- Fresh sensor samples verified.
- Required native components built.
- Installed component parity established through authorized deployment.
- No unexplained critical regression failures.
- Raw measurement capture ready.
- Navigation message capture ready.
- Bounded acquisition test ready.
- Safe cleanup and rollback ready.
- Concurrent hardware agents finished.

If any mandatory item is missing, report the exact blocker and continue implementation.

Do not announce outdoor readiness while any required acquisition prerequisite remains unresolved.

## 14. FINAL OWNER REQUEST — TIME TO GO OUTSIDE

Only after passing the strict readiness gate, emit:

`ULTIMATE PRE-ACQUISITION BAM: GNSS OUTDOOR TEST READY`

Then communicate clearly:

**THE PENGUIN IS READY TO GO OUTSIDE.**

Please take the phone outdoors with a clear view of the sky.

Keep the phone powered on in normal Nuxel mode.

Keep the existing SSH connection available.

Do not reboot.

Do not enter TWRP.

Do not start other hardware agents.

Confirm when you are outside and ready to begin the bounded satellite acquisition test.

Include:

- What has been completed.
- Whether genuine capability discovery was necessary.
- Whether the firmware is currently loaded.
- Whether the acquisition transaction is fully verified.
- Whether native fix reconstruction is ready or still requires live evidence.
- Expected acquisition duration based on the verified implementation.
- Exact owner interaction required.
- Safe cancellation and cleanup behavior.

Wait for the owner's explicit outdoor confirmation before transmitting acquisition commands.

Do not start acquisition merely because the owner has authorized the earlier indoor capability discovery.

## 15. AFTER THE OWNER CONFIRMS OUTDOOR READINESS

If the owner confirms during this same session, continue directly into the prepared bounded outdoor acquisition workflow.

Do not repeat offline investigations that are already resolved.

Capture:

- Actual acquisition transmission.
- Genuine receiver ACK/NACK.
- Actual receiver state transitions.
- Genuine satellite measurements.
- Actual navigation messages.
- Satellite visibility.
- Signal strength where verified.
- Receiver timing.
- Ephemeris availability.
- Sensor health.

Emit only after actual evidence:

`BAM-C: REAL RECEIVER ACK AND SATELLITE OBSERVATIONS`

If sufficient verified navigation inputs are available, calculate the genuine native satellite position.

Emit only after actual evidence:

`BAM-D: FIRST NATIVE SATELLITE FIX — THE PENGUIN CAN NAVIGATE`

If the first acquisition produces measurements but not a fix, preserve the complete capture and diagnose the exact missing navigation prerequisite.

Do not fabricate coordinates or use network location as a substitute.

If a genuine native fix is achieved, continue towards:

- Production native GNSS lifecycle.
- Supported GeoClue integration.
- GNOME Maps.
- Nuxel Maps.
- Nuxel Weather.
- GPS Quick Settings.
- Independent satellite and network location controls.
- Stale fix invalidation.
- Permission enforcement.
- Suspend/resume.
- Three controlled reboot acceptance modes.

Request separate approval before reboot testing.

## 16. NON-NEGOTIABLE RESTRICTIONS

- ZERO Android userspace dependencies in production.
- Exactly one `/dev/ttyBCM` owner.
- Preserve sensors and auto-rotation.
- No concurrent hardware agent interference.
- No fabricated capability values.
- No fabricated configuration values.
- No fabricated measurements.
- No fabricated ACKs.
- No fabricated coordinates.
- No synthetic ESW:READY.
- No fake firmware-loaded marker.
- No authorization-gate bypass.
- No unauthorized hardware operations.
- No speculative reset or power cycling.
- No independent shared-rail manipulation.
- No reset-on-read factory sysfs probing.
- No unbounded hardware retries.
- No TWRP or boot image flashing without demonstrated necessity and separate approval.
- No proprietary vendor artifacts committed.
- No private coordinates committed.
- No destructive Git operations.
- No force pushes.
- No main merge, release or version bump.

Preserve the existing authorization gate:

`/run/nuxel/ssp-06_01/gnss-owner-authorized`

Do not create it merely to satisfy a service condition.

All authorization must correspond to an actual owner-approved operation.

## 17. PROGRESS MARKERS

Emit only when genuinely supported:

`BAM-CAP: REAL BCM47752 FIRMWARE CAPABILITIES CAPTURED`

`BAM-A: ASIC CONFIG GRAPH FULLY RESOLVED`

`BAM-B: VERIFIED NATIVE ACQUISITION TRANSACTION READY`

`BAM-PREFLIGHT: LIVE MCU AND SHARED OWNER VERIFIED`

`BAM-DEPLOY: NATIVE ACQUISITION COMPONENTS INSTALLED AND VERIFIED`

`ULTIMATE PRE-ACQUISITION BAM: GNSS OUTDOOR TEST READY`

After separate outdoor authorization:

`BAM-C: REAL RECEIVER ACK AND SATELLITE OBSERVATIONS`

`BAM-D: FIRST NATIVE SATELLITE FIX — THE PENGUIN CAN NAVIGATE`

Never emit a marker for an inferred, simulated or incomplete milestone.

## 18. FINAL DELIVERY

Update:

- `docs/hardware/gps/PWN-GNSS-FINAL-RESULTS.md`
- `docs/hardware/gps/PWN-GNSS-NEXT-GATES.md`
- Transaction serializer documentation.
- Measurement reconstruction documentation.
- Native navigation engine documentation.

Create:

`docs/hardware/gps/PWN-GNSS-SESSION-XX-OUTDOOR-READINESS.md`

Include:

- Exact starting and ending commit SHAs.
- All implementation changes.
- Configuration graph evidence.
- Firmware capability evidence.
- CNTIN resolution.
- Verified acquisition transaction sequence.
- Byte-exact serializer comparisons.
- Start/stop and cancellation evidence.
- Hardware readiness evidence.
- Firmware-generation state.
- Shared-owner state.
- Sensor health.
- Deployment parity.
- Regression test results.
- Missing fixture investigation.
- Exact remaining blockers, if any.
- Outdoor readiness acceptance matrix.
- Exact outdoor test procedure.
- Owner action required.
- Estimated completion percentage.
- Actual BAM-o-meter.
- Remaining BAM potential.

Commit and push all relevant implementation changes to `cs/pwn-gnss-final`.

Update PR #127 with truthful progress and acceptance evidence.

Do not claim 100% completion merely because outdoor acquisition is ready.

## FINAL DIRECTIVE

We have the real ASIC identity.

We have the relocated vendor vtables.

We have the real configuration constructor.

We have the Samsung receiver configuration.

We have the RF type.

We have the frequency plan.

We have the receiver clock.

We have the native navigation engine.

We have the shared MCU architecture.

Now finish the remaining capability dependencies.

Finish CNTIN.

Finish the interface graph.

Finish the transaction serializers.

Finish acquisition start and stop.

Prepare the actual handset.

Do not stop at another symbol inventory.

Do not announce readiness with unresolved mandatory acquisition blockers.

Make this the mission that finally gets the owner outside with a genuinely acquisition-ready native Linux GNSS receiver.

BAM-A-LAAAAAM.

SATELLITE AWAKENING.

MAKE THE PENGUIN NAVIGATE.

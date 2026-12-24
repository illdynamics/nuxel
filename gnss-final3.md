# OPERATION PWN GNSS FINAL XIX — UNLEASH THE SATELLITES

## MISSION: BREAK THE FINAL ACQUISITION BLOCKER — FIRST REAL SATELLITE FIX — 100% NATIVE GNSS

Repository: https://github.com/illdynamics/nuxel

Branch: `cs/pwn-gnss-final`

PR: #127

Worktree: `~/x/nuxel-pwn-gnss-final`

Latest verified checkpoint: `65d209c8`

Device: Samsung Galaxy S10+ SM-G975F / beyond2lte / Exynos 9820.

GNSS silicon: BCM47752KUB1G, ASIC ID `0x004775B0`.

SSH:

```bash
ssh -i ~/.ssh/wicked_wqn_id_rsa -o IdentitiesOnly=yes root@10.11.12.99
```

## 0. MISSION DIRECTIVE

This is the continuation of Session XVIII — BREAQ THE BLOQQER.

The previous session achieved a genuine mechanical breakthrough in the vendor reference execution harness. We are no longer dealing with an unexplained failure of the ASIC configuration constructor.

Your mission is to convert that breakthrough into a complete, verified native acquisition implementation, obtain genuine satellite measurements, calculate the first real native GNSS position and finish all production integration and acceptance requirements.

Do not terminate after another round of documentation, symbol inventories or partial reverse engineering if actionable implementation work remains.

Do not mistake successful offline execution for successful hardware acquisition.

The ultimate target remains a fully functional native Linux GNSS implementation with ZERO Android userspace dependencies.

## 1. RESUME FROM THE ACTUAL BREAKTHROUGH

Verify the current branch, HEAD, origin and main ancestry.

Preserve all existing work and owner-local untracked mission files.

Read the latest GNSS documentation, Session XVII handoff, Session XVIII changes, transaction serializer documentation, MEIF protocol documentation, native navigation engine and shared MCU ownership implementation.

Inspect commit:

`65d209c8 — GNSS: relocated-vtable loader + real GlMeSrdAsicConfig construction (Breakthrough A)`

The previous session established:

- The matched DTK9 vendor gpsd binary is a static PIE.
- The previous reference harness copied PT_LOAD segments without applying dynamic relocations.
- 12,634 R_AARCH64_RELATIVE relocations were missing.
- Real C++ vtable entries were consequently zero.
- This forced previous attempts to rely on synthetic zero-returning configuration stubs.
- The new relocation-aware loader resolves the real vtable pointers.
- The real GlMeSrdAsicConfig constructor executes successfully.
- SetRfType executes and stores the RF enum at object offset +828.
- SetConfigParameters executes to completion.
- Five new configuration harness tests pass.
- The full SSP runtime regression suite passes.
- SSP native checks pass with one host boot-ID-related skip.
- 20 GNSS Python tests pass.
- 137 orientation tests pass.
- 84 location, policy, Maps, provider and ownership tests pass.

New files to build upon:

- `gnss_elf_reloc.py`
- `asic_config_harness.py`
- `test_asic_config_harness.py`

The previous session did NOT establish:

- Complete configuration accessor-to-field mapping.
- Verified configuration-to-wire payload mapping.
- Complete acquisition transaction ordering.
- A real acquisition command sent to hardware.
- Genuine satellite measurements.
- A real satellite-derived position.
- Complete production GNSS lifecycle and application acceptance.

Do not repeat the solved relocation investigation.

## 2. PRIMARY TARGET — COMPLETE THE REAL ASIC CONFIGURATION GRAPH

Resume directly from the relocated configuration object.

Relevant vendor function boundaries:

- GlMeSrdAsicConfig constructor: `0x4a6538`
- SetRfType: `0x4a6a38`
- SetConfigParameters: `0x4a8c68`
- ProgramReceiverParameters: `0x54d710`
- GlMeSrdTransaction::Add: `0x49541c`
- GlMeSrdTransaction::Complete: `0x495674`

These addresses refer to the matched vendor artifact. Verify its identity and hash before relying on them.

The previous session established that SetConfigParameters performs key comparisons through memcmp and that several previously investigated ADRP references were logging objects rather than actual configuration keys.

Use dynamic execution to resolve this efficiently instead of continuing blind static string searches.

Implement an instrumented configuration harness that records:

- Actual memcmp input buffers and lengths.
- Configuration key comparisons.
- Comparison results.
- Real object writes and offsets.
- Object state before and after each setter.
- Vtable dispatch targets.
- Accessor return values.
- Configuration-dependent branches.
- Transaction-builder arguments.

Locate the real gps.xml and matching NV configuration in the existing owner-local reference artifacts.

Recover the exact parsing and initialization behavior for:

- RfType.
- FrqPlan.
- LPmode.
- Receiver clock configuration.
- Supported constellations.
- RF initialization.
- RF calibration.
- Search parameters.
- Acquisition parameters.
- Other fields proven necessary by the actual receiver state machine.

Determine how the actual RfType and FrqPlan values propagate into:

- `rf_init_type`
- `rf_rccal_type`
- Other required ESW RPC structures.
- Actual GlMeSrdTransaction::Add payloads.

Use real constructor and setter execution wherever possible.

Do not assume that SetConfigParameters returning successfully means that it actually populated the required fields. Prove the relevant writes and resulting accessor values.

Where required, recover dependent objects using their real constructors, allocator behavior, object lifetimes and initialization order.

Keep proprietary reference artifacts outside Git.

### BREAKTHROUGH GATE A

Execute the real receiver parameter path using the correctly initialized configuration object.

Demonstrate nonzero, semantically valid GlMeSrdTransaction::Add calls derived from the matched receiver configuration.

Do not force branches or fabricate configuration values to manufacture a successful result.

Emit only after genuine verification:

`BAM-A: ASIC CONFIG GRAPH FULLY RESOLVED`

## 3. GENERATE THE MINIMUM COMPLETE ACQUISITION TRANSACTION

The goal is not to recover every possible Broadcom RPC serializer before first acquisition.

Determine the minimum complete and valid transaction sequence for this exact BCM47752 firmware generation.

Trace the actual state-machine path through:

- GlReqSm.
- GlMeSrdCtrlSm.
- GlMeSrdAcqMgrSm.
- ProgramReceiverParameters.
- ProgramCommonParameters.
- ProgramSearchParameters.
- ProgramBinningSteps.
- GlMeSrdTransaction::Add.
- GlMeSrdTransaction::Complete.
- Actual transport send boundaries.

Reuse the previously byte-exact verified serializers:

- `rf_set_frequency_plan`
- `sat_init`

Recover the remaining serializers required for the first standalone acquisition.

Capture actual serialized buffers at the vendor send boundary.

Establish and verify:

- Exact transaction ordering.
- Required receiver initialization.
- RF configuration.
- Frequency plan.
- Clock configuration.
- Search configuration.
- Acquisition start.
- Acquisition stop.
- Sequence identifiers.
- ACK/NACK behavior.
- Response-dependent state transitions.
- Timeouts and cancellation.
- Standalone versus assisted acquisition requirements.

Do not confuse internal C++ structures, DAC records or intermediate RPC buffers with the final transmitted MEIF frames.

Implement the equivalent native serializers and compare their output byte-for-byte against the matched reference execution.

Add independent fixtures and negative tests.

Integrate the verified sequence into the existing native shared-owner GNSS command queue.

### BREAKTHROUGH GATE B

A complete, verified acquisition sequence exists, including safe cancellation and stop behavior.

The native implementation produces the same required wire bytes as the matched reference.

Emit:

`BAM-B: VERIFIED NATIVE ACQUISITION TRANSACTION READY`

## 4. AVOID ANOTHER RESEARCH-ONLY SESSION

If the current Unicorn harness encounters another missing dependency, identify the exact dependency and implement the smallest evidence-backed solution.

Use alternative approaches where appropriate:

A. Execute isolated original constructor and accessor slices.

B. Instrument actual configuration parsing and memory writes.

C. Trace transaction serialization backwards from the send boundary.

D. Recover actual state-machine transitions independently.

E. Extend the relocation-aware harness with missing runtime behavior.

F. Use an isolated offline reference environment for the matched vendor artifact if necessary.

G. Recover the smallest complete standalone acquisition path before optional assistance and advanced power modes.

H. Use differential execution with independently verified configuration inputs to identify which fields influence which serialized outputs.

For every approach, record:

- What was attempted.
- What actually executed.
- The exact failing boundary.
- What implementation changed.
- What evidence proves the improvement.

Do not spend the entire mission cataloguing symbols or rewriting status documentation.

If a particular path stops producing new evidence, switch approaches.

Commit meaningful executable progress as it is achieved.

## 5. PARALLEL OFFLINE WORK — ABSOLUTE OBSERVATION RECONSTRUCTION

Do not wait until the outdoor test to begin solving the remaining measurement reconstruction problem.

The existing native navigation engine has already demonstrated agreement with RTKLIB using independent recorded observation data.

The remaining critical gap is converting genuine BCM47752 measurements into valid navigation inputs.

Resume from:

- MEIF measurement listener: `0x47ee28`
- MEIF_DATA_MSG handler: `0x47f6d0`
- MEIF message `0x000B`
- MEIF message `0x000C`
- Measurement block types `0x2001`, `0x2002`, `0x2003`

Recover and implement:

- Receiver epoch.
- GPS week and time-of-week.
- Satellite transmit time.
- Receiver clock offset and drift.
- Integer code-phase ambiguity.
- Absolute pseudorange.
- Doppler.
- Signal strength and uncertainty where verified.
- Constellation and satellite ID mapping.
- Ephemeris assembly.
- Navigation data validity and expiry.
- Multi-epoch reconstruction where required.

The compact 17-bit residual is NOT an absolute pseudorange.

Do not treat the 0x2003 integer/fraction time fields as absolute GPS week/TOW without evidence.

Trace the vendor GlPe position engine and GlPeEphemerisMgr paths to establish how genuine receiver measurements become navigation inputs.

Validate against independent known-answer data and RTKLIB.

If actual measurements require a multi-epoch ambiguity-resolution algorithm, implement that algorithm rather than inventing a conversion.

Use the existing native SPP implementation where qualified.

Investigate solver accuracy, clock corrections, TGD, Earth rotation, atmospheric corrections, satellite geometry and residual rejection as necessary.

Do not use the owner's known physical location as a navigation input or substitute it for a calculated solution.

## 6. HARDWARE READINESS — WAIT FOR THE OWNER

Do not interrupt other concurrent hardware agents.

The handset was last reported with:

- Kernel `4.14.253-g73727632c863-dirty`.
- Exactly one shared `/dev/ttyBCM` and `/dev/bbd_sensor` owner.
- `nuxel-ssp-bridge` running.
- `firmware_loaded=true`.
- Successful fresh MCU initialization.
- GNSS service inactive/disabled and condition-gated.

These are historical observations, not proof of the current live state.

Before any hardware acquisition, verify:

- All other hardware agents have finished.
- Exclusive handset testing has been confirmed by the owner.
- Exact handset identity.
- Running kernel and boot ID.
- Current firmware-generation token.
- Firmware loaded state.
- Shared MCU supervisor health.
- Exactly one ttyBCM owner.
- Fresh accelerometer and gyroscope samples.
- Shared-owner lease and queue availability.
- Stable SSH connectivity.
- Source-to-installed parity.
- Rollback and recovery availability.

Preserve the existing authorization gate:

`/run/nuxel/ssp-06_01/gnss-owner-authorized`

Do not create or bypass this authorization merely to satisfy a service condition.

Only when the acquisition transaction and safe stop behavior are verified, issue this explicit owner request in normal output:

**GNSS HARDWARE READY — PLEASE CONFIRM ALL OTHER AGENTS HAVE FINISHED AND MOVE THE PHONE OUTDOORS WITH OPEN SKY.**

Include:

- What has been verified offline.
- Exact proposed hardware operations.
- Proposed bounded acquisition duration.
- Cancellation and cleanup behavior.
- Supported authorization mechanism.
- Whether any owner interaction is required.

Wait for explicit confirmation before live acquisition.

If owner confirmation is pending, continue independent offline work where possible.

## 7. FIRST REAL SATELLITE ACQUISITION

After authorization and outdoor readiness are confirmed, execute the verified acquisition through the existing shared MCU owner.

Do not start a second ttyBCM owner.

Do not independently manipulate the shared power rail.

Capture bounded, timestamped evidence of:

- Command transmission.
- Transaction identifiers.
- ACK/NACK responses.
- Receiver state transitions.
- Actual MEIF measurement messages.
- Actual MEIF navigation/data messages.
- Satellite visibility.
- Signal strength where verified.
- Receiver timing.
- Ephemeris availability.
- Sensor health during GNSS acquisition.

Allow a reasonable bounded cold-start window appropriate for the receiver and observed conditions.

Do not repeatedly reset the receiver simply because the first fix takes time.

If acquisition fails, determine whether the failure occurs at:

- Command queue.
- Transport.
- Transaction serialization.
- Receiver ACK.
- RF initialization.
- Search state.
- Satellite tracking.
- Navigation data.
- Observation reconstruction.
- Position solver.

Fix the first proven failing boundary.

Preserve evidence and stop safely on unexpected ownership changes, firmware loss, sensor regressions, unrecoverable protocol errors or expiration of the authorized trial.

### BREAKTHROUGH GATE C

The real BCM47752 receiver acknowledges acquisition and produces genuine satellite-originated observations.

Emit:

`BAM-C: REAL RECEIVER ACK AND SATELLITE OBSERVATIONS`

## 8. FIRST NATIVE SATELLITE FIX

Feed genuine validated receiver observations into the native navigation engine.

Require:

- Valid receiver time.
- Valid satellite transmit times.
- Valid absolute pseudoranges.
- Valid ephemerides.
- Adequate satellite geometry.
- Plausible clock solution.
- Residual and accuracy checks.
- Fresh timestamps.
- Proven satellite-origin provenance.

Compare the calculated solution with an independent reference.

Verify multiple consecutive fixes.

Ask the owner to physically move the phone and verify that the position updates consistently.

Record:

- Time to first fix.
- Satellites visible.
- Satellites used.
- Estimated accuracy.
- Solution age.
- Residual RMS.
- Fix continuity.
- Independent reference agreement.

Keep private coordinates outside committed evidence.

### BREAKTHROUGH GATE D

The actual handset produces a genuine position calculated natively from real satellite observations.

Emit:

`BAM-D: FIRST NATIVE SATELLITE FIX — THE PENGUIN CAN NAVIGATE`

## 9. FINISH THE PRODUCTION NATIVE GNSS SERVICE

Integrate the verified acquisition and navigation implementation into the normal Nuxel service architecture.

Implement the complete lifecycle:

Disabled → Starting → Searching → Fix → Stale / Error → Recovery.

Requirements:

- Native Linux userspace only.
- Shared MCU ownership.
- Generation-aware leases.
- Verified command queue.
- Acquisition cancellation.
- Bounded retries and backoff.
- Freshness validation.
- Stale fix invalidation.
- Firmware-loss handling.
- Owner restart recovery.
- Suspend/resume recovery.
- Correct service dependencies.
- Normal image packaging.
- No manual startup commands required for normal operation.

Publish the genuine satellite-derived location through the supported GeoClue, D-Bus and portal integration appropriate for the installed GeoClue version.

Do not invent an unsupported provider interface.

Ensure both native and Flatpak clients can consume the location through normal permission enforcement.

Expose truthful GNSS provenance, accuracy, freshness and receiver state.

Never allow IP or Wi-Fi location to masquerade as satellite-derived location.

## 10. FINISH GPS QUICK SETTINGS

The GPS Quick Setting must genuinely control the native receiver lifecycle.

GPS ON:

- Enable the canonical GNSS preference.
- Request the native GNSS lifecycle.
- Acquire the shared-owner lease.
- Begin verified acquisition.
- Display effective backend state.

GPS OFF:

- Cancel active acquisition.
- Execute verified stop behavior.
- Release the GNSS lease.
- Invalidate satellite fixes.
- Prevent further satellite publication.

GPS OFF must not disable:

- Accelerometer.
- Gyroscope.
- Auto-rotation.
- Network positioning.
- Normal Internet connectivity.

Master Location OFF remains authoritative.

Verify:

- Rapid ON/OFF toggling.
- Cancellation during search.
- Settings synchronization.
- Backend errors.
- Owner restart.
- Firmware-generation changes.
- Re-enabling after cancellation.

No optimistic UI-only state.

## 11. FINISH LOCATION SETTINGS

Implement persistent and independently enforceable controls for:

- Master Location.
- Satellite / GNSS location.
- Internet / network location.

Add additional controls only when genuinely supported and independently enforceable:

- Assisted GNSS.
- Wi-Fi positioning.
- IP positioning.
- Cellular positioning.
- Supported satellite constellations.
- Accuracy modes.
- Power modes.

Do not expose nonfunctional controls.

Distinguish:

- Saved user preference.
- Effective provider policy.
- Actual receiver state.

Master Location OFF must disable all location publication without destroying the saved individual preferences.

GNSS OFF must preserve network location.

Network location OFF must preserve normal Internet access, map downloads and weather forecasts.

Verify actual runtime enforcement, including active clients, not merely configuration file readback.

## 12. BOTH MAPS APPLICATIONS — FULL LIVE ACCEPTANCE

After achieving a genuine satellite fix, install or verify GNOME Maps through Nuxel Software.

Test independently:

1. GNOME Maps actual current-location action.
2. Nuxel Maps actual Locate action.
3. Nuxel Weather network-location behavior.

Ask the owner to perform physical UI actions when required.

Prove that both Maps applications receive the genuine satellite-derived position through the production location stack.

Test:

- Repeated location updates.
- Physical movement.
- GNSS-only operation.
- Network-only operation.
- Master Location OFF.
- GNSS OFF while network location remains enabled.
- Permission revocation and restoration.
- Native and Flatpak clients.
- No-sky behavior.
- Search cancellation.
- Service restart.
- Suspend/resume.
- Simultaneous accelerometer, gyroscope and auto-rotation functionality.

Test standalone satellite acquisition without Internet assistance where supported, while preserving a safe recovery and control path.

Do not claim standalone operation if assistance remains necessary.

Emit after both Maps applications pass:

`BAM-E: GNOME MAPS AND NUXEL MAPS VERIFIED`

Emit after actual source-policy and receiver-control acceptance:

`BAM-F: GPS QUICK SETTINGS AND LOCATION SOURCE POLICY VERIFIED`

## 13. REBOOT PERSISTENCE — THREE CONTROLLED MODES

Request explicit authorization for the reboot test sequence.

Ensure no other hardware agents are active.

### Reboot 1 — GNSS enabled

Verify:

- Preferences persist.
- Shared MCU initializes correctly.
- GNSS service starts through normal dependencies.
- GNSS lease is reacquired.
- Receiver acquisition resumes.
- A fresh satellite fix becomes available.
- No previous-boot position is reused.

### Reboot 2 — GNSS disabled, network location enabled

Verify:

- GNSS remains disabled.
- No GNSS lease or acquisition.
- Network location remains functional.
- Sensors and auto-rotation remain functional.

### Reboot 3 — Master Location disabled

Verify:

- Both location sources remain effectively disabled.
- No coordinate publication.
- No GNSS lease.
- Individual preferences remain saved.
- Sensors and normal network connectivity remain functional.

After the final reboot, restore the owner's preferred location settings with confirmation.

Demonstrate a fresh GNSS fix in both Maps applications.

Emit:

`BAM-G: ALL THREE REBOOT MODES VERIFIED`

## 14. REGRESSION TESTS AND PACKAGING

Run the complete applicable test suites:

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

Run the applicable Nuxel UI Node suites, GPS Quick Setting tests, Settings tests and Maps integration tests.

Add regression coverage for:

- Relocated configuration object initialization.
- Configuration key parsing.
- Accessor-to-wire mapping.
- Verified acquisition serializers.
- Transaction ordering.
- ACK/NACK processing.
- Measurement reconstruction.
- Navigation data handling.
- Native solver inputs.
- GNSS lifecycle.
- Cancellation.
- Firmware-generation changes.
- Source policy.
- Stale fix invalidation.
- Permission enforcement.

Build and package the native components.

Verify source-to-installed parity.

Do not claim hardware functionality solely from passing host tests.

## 15. NON-NEGOTIABLE RESTRICTIONS

- ZERO Android userspace dependencies in production.
- Exactly one `/dev/ttyBCM` owner.
- Preserve existing sensor and auto-rotation functionality.
- No fabricated coordinates.
- No fabricated measurements.
- No fabricated ACKs.
- No synthetic ESW:READY.
- No guessed configuration values presented as verified.
- No unauthorized hardware operations.
- No authorization-gate bypass.
- No speculative hardware resets.
- No unbounded hardware retries.
- No independent shared-rail manipulation.
- No reset-on-read factory sysfs probing.
- No TWRP, kernel, boot or partition flashing without demonstrated necessity and separate explicit owner approval.
- No firmware persistence changes without separate approval.
- No proprietary vendor artifacts committed.
- No private coordinates committed.
- No destructive Git operations.
- No force pushes.
- No main merge, release or version bump.

If a kernel change genuinely becomes necessary, explain the exact proven limitation and request approval before building or flashing a replacement boot image.

## 16. PROGRESS MARKERS

Emit these only when supported by actual evidence:

`BAM-A: ASIC CONFIG GRAPH FULLY RESOLVED`

`BAM-B: VERIFIED NATIVE ACQUISITION TRANSACTION READY`

`BAM-C: REAL RECEIVER ACK AND SATELLITE OBSERVATIONS`

`BAM-D: FIRST NATIVE SATELLITE FIX — THE PENGUIN CAN NAVIGATE`

`BAM-E: GNOME MAPS AND NUXEL MAPS VERIFIED`

`BAM-F: GPS QUICK SETTINGS AND LOCATION SOURCE POLICY VERIFIED`

`BAM-G: ALL THREE REBOOT MODES VERIFIED`

`ULTIMATE BAM: NATIVE GNSS FULLY FUNCTIONAL`

Never emit a marker for a simulated, inferred or untested milestone.

## 17. FINAL DELIVERY

Update:

- `docs/hardware/gps/PWN-GNSS-FINAL-RESULTS.md`
- `docs/hardware/gps/PWN-GNSS-NEXT-GATES.md`
- Transaction serializer documentation.
- Measurement reconstruction documentation.
- Native navigation engine documentation.
- Current-state and implementation documentation.

Create a detailed Session XIX execution ledger containing the actual implementation changes, evidence, remaining limitations and acceptance results.

Commit and push all relevant implementation changes to `cs/pwn-gnss-final`.

Update PR #127 with a truthful acceptance matrix.

Report:

- Exact final commit SHA.
- Implementations completed.
- Configuration graph evidence.
- Verified acquisition bytes.
- Actual receiver ACK/NACK.
- Real satellite observations.
- First-fix time.
- Satellite count.
- Estimated accuracy.
- Fix freshness and provenance.
- GNOME Maps results.
- Nuxel Maps results.
- Weather results.
- GPS Quick Setting results.
- Independent location-source policy results.
- Three reboot-persistence results.
- All regression tests actually executed.
- Remaining blockers.
- Whether any additional owner action is necessary.
- Estimated end-to-end completion percentage.
- Actual BAM-o-meter.
- Remaining BAM potential.

If blocked, do not stop merely because you rediscovered a known blocker.

Exhaust the relevant safe implementation alternatives, preserve executable progress and identify the exact unresolved dependency.

The mission is not complete until the actual handset obtains a genuine satellite-derived fix, both Maps applications consume it, receiver controls genuinely work and the implementation survives reboot.

We already fixed the broken reference loader.

We already have real vtables.

We already have the real configuration constructor.

We already have a native navigation engine.

We already have working shared MCU ownership.

Now connect the remaining pieces.

NO MORE REPEATING SOLVED PROBLEMS.

NO SIMULATED PENGUIN GPS.

GENERATE THE TRANSACTIONS.

ACQUIRE THE SATELLITES.

CALCULATE THE POSITION.

MAKE IT PERSIST.

MAKE THE PENGUIN NAVIGATE.

ULTIMATE BAM.

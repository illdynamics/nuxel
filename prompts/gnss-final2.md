# OPERATION PWN GNSS FINAL XVIII — BREAQ THE BLOQQER

## MISSION: FIRST SATELLITE FIX — FULL NATIVE IMPLEMENTATION — FINAL ACCEPTANCE

Repository: https://github.com/illdynamics/nuxel

Branch: `cs/pwn-gnss-final`

PR: #127

Previous session final commit:
`e38933ac862c8d8d9ce0d12f8b068b6f40bacfc3`

Worktree: `~/x/nuxel-pwn-gnss-final`

Device: Samsung Galaxy S10+ SM-G975F / beyond2lte / Exynos 9820.

GNSS silicon: BCM47752KUB1G, ASIC ID `0x004775B0`.

SSH:
`ssh -i ~/.ssh/wicked_wqn_id_rsa -o IdentitiesOnly=yes root@10.11.12.99`

## 0. Mission directive

This is an implementation and hardware acceptance mission, not another research-only session.

Session XVII successfully reconciled main, corrected the chip identity, verified shared MCU ownership and passed 241 combined regression tests.

However, it ended without sending a GNSS acquisition command.

Do not repeat the previous session's investigation and documentation work without implementing the missing functionality.

Your primary objective is to break the acquisition transaction blocker, obtain genuine satellite measurements, produce a validated native satellite-derived position and finish the entire GNSS feature.

Do not terminate simply because you rediscover a known blocker. Attempt concrete implementations and alternative approaches to resolve it.

Maintain zero Android userspace dependencies in the production implementation.

## 1. Resume from the actual checkpoint

Read:

- `docs/hardware/gps/PWN-GNSS-SESSION-XVII-AGENT-HANDOFF.md`
- `docs/hardware/gps/PWN-GNSS-FINAL-RESULTS.md`
- `docs/hardware/gps/PWN-GNSS-NEXT-GATES.md`
- `docs/hardware/gps/PWN-GNSS-TRANSACTION-SERIALIZER.md`
- All relevant MEIF protocol, measurement, command encoder and navigation engine documentation.

Inspect the previous session commits:

- `44d83f20` — main reconciliation.
- `6054549d` — BCM47752 identity correction.
- `e38933ac` — Session XVII results and remaining blockers.

Verify current HEAD and origin/main ancestry.

Do not repeat reconciliation if already complete. Preserve all existing work and any owner-local files.

The previous session established:

- Exactly one `/dev/ttyBCM` owner.
- Working shared MCU supervisor and sensor bridge.
- Firmware initialization succeeds.
- Accelerometer and gyroscope remain functional.
- 241 combined tests passed.
- Native GNSS solver and protocol infrastructure already exist.
- GNSS acquisition remains unimplemented at the verified transaction level.

## 2. BREAKTHROUGH A — eliminate the stubbed ASIC configuration blocker

The exact previous failure:

The vendor ProgramReceiverParameters driver reaches `0x54d710` under Unicorn but produces ZERO `GlMeSrdTransaction::Add()` calls.

The previous harness contains stubbed or empty `GlMeSrdAsicConfigIfc` accessors.

This is now the primary implementation target.

Locate and inspect all existing owner-local vendor reference artifacts, including the recovered gps.xml, matching NV configuration and firmware-specific configuration data.

Do not commit proprietary artifacts.

Recover the actual configuration object construction and initialization paths for:

- `GlMeSrdAsicConfig`
- `GlMeSrdAsicConfigIfc`
- Frequency plan / FrqPlan.
- RF type / RfType.
- LPmode.
- Supported constellation configuration.
- Receiver clock configuration.
- Acquisition/search configuration.
- Other fields proven necessary by the actual execution path.

Trace constructor calls, object allocations, vtable dispatch, accessor return values, configuration loading and initialization dependencies.

Replace zero-returning configuration stubs with evidence-backed configuration behavior.

Where possible, execute the original constructor and configuration initialization functions under Unicorn instead of manually guessing the entire object graph.

Instrument every relevant accessor and branch predicate.

Identify exactly why the transaction Add calls are skipped.

Implement the missing behavior and rerun the receiver parameter driver.

**BREAKTHROUGH GATE A:**

A real vendor-derived execution path generates nonzero, semantically valid `GlMeSrdTransaction::Add()` calls using the correct receiver configuration.

Merely forcing branches, inserting arbitrary nonzero values or fabricating transaction entries does not satisfy this gate.

## 3. BREAKTHROUGH B — recover the minimum viable acquisition transaction

Previous findings indicate that approximately 2 of 60 serializer layouts have been recovered byte-exactly.

Do not assume that all 60 serializers are required for first acquisition.

Determine the minimum verified transaction sequence required for standalone GNSS acquisition on this exact BCM47752 firmware generation.

Recover and implement the relevant paths through:

- `GlReqSm`
- `GlMeSrdCtrlSm`
- `GlMeSrdAcqMgrSm`
- `ProgramReceiverParameters`
- `ProgramCommonParameters`
- `ProgramSearchParameters`
- `ProgramBinningSteps`
- `GlMeSrdTransaction::Add`
- `GlMeSrdTransaction::Complete`
- Actual transactional send and receive boundaries.

Reuse the already verified `rf_set_frequency_plan` and `sat_init` serializers.

Recover only the additional serializers required by the actual acquisition state machine first.

Establish:

- Exact transaction ordering.
- Required initialization prerequisites.
- Receiver configuration payloads.
- Search parameters.
- Start and stop semantics.
- Sequence identifiers.
- ACK/NACK handling.
- Timeout behavior.
- Required response-dependent transitions.
- Standalone versus assisted acquisition behavior.

Capture the actual serialized buffers at the vendor send boundary.

Compare the native implementation against reference execution byte-for-byte.

Implement a reproducible offline reference test for each required transaction.

Do not confuse internal DAC records, C++ object layouts or RPC structures with actual transmitted MEIF frames.

**BREAKTHROUGH GATE B:**

A complete, verified, firmware-matched acquisition sequence exists and is integrated into the native shared-owner command queue.

## 4. Alternative strategies — do not get trapped in Unicorn again

If the existing Unicorn harness cannot execute the required configuration graph, investigate and implement an alternative rather than repeatedly reporting the same limitation.

Possible approaches:

A. Execute smaller original constructor/accessor slices with accurately reconstructed dependencies.

B. Recover configuration values through static data-flow analysis of the matching vendor binary and configuration parser.

C. Trace the vendor transaction builder from its final serialization boundary backwards to the originating configuration fields.

D. Extend the reference harness with the minimum required allocator, relocation, object lifetime, virtual dispatch and configuration-loading support.

E. Investigate existing legally available owner-local reference captures and matched firmware artifacts.

F. Evaluate whether an isolated offline reference environment can execute the necessary original initialization path without introducing Android dependencies into Nuxel itself.

G. Trace receiver configuration and acquisition as separate state-machine transitions rather than attempting to emulate the entire vendor application at once.

Select the approach that produces verified executable results most efficiently.

Maintain a short ledger of attempted approaches, concrete failures and resulting implementations.

Do not spend the entire session producing another symbol inventory.

## 5. BREAKTHROUGH C — real handset satellite acquisition

Before any live receiver transaction, request confirmation that all other hardware agents have finished and that the handset is reserved for GNSS testing.

Continue offline implementation while waiting for confirmation.

Verify:

- Exact handset identity and running kernel.
- Current boot ID.
- Firmware-generation token.
- `firmware_loaded=true`.
- Exactly one `/dev/ttyBCM` owner.
- Healthy MCU supervisor.
- Fresh accelerometer and gyroscope readings.
- Shared-owner lease and queue availability.
- Stable SSH connectivity.
- Source-to-installed component parity.
- Available rollback and recovery path.

The previous session found the authorization gate:

`/run/nuxel/ssp-06_01/gnss-owner-authorized`

Preserve this gate.

When the acquisition transaction is verified, request explicit, narrowly scoped owner authorization through the existing supported mechanism.

Do not bypass the gate or create authorization merely to silence a service error.

Tell me:

**GNSS HARDWARE READY — PLEASE MOVE THE PHONE OUTDOORS WITH OPEN SKY.**

Specify the exact transaction scope and bounded acquisition duration.

Once authorized and outdoor readiness is confirmed, execute the verified acquisition sequence through the existing shared MCU owner.

Capture bounded, timestamped evidence of:

- Command transmission.
- Transaction identifiers.
- Receiver ACK/NACK.
- Acquisition state transitions.
- MEIF measurement messages.
- MEIF data/navigation messages.
- Satellite visibility.
- Signal strength where verified.
- Receiver clock information.
- Sensor health during acquisition.

Allow a reasonable bounded cold-start acquisition window based on receiver behavior. Do not repeatedly reset the receiver if the first fix takes time.

Stop safely on timeout, unexpected owner changes, firmware-generation changes, sensor regression or unrecoverable protocol error.

**BREAKTHROUGH GATE C:**

The actual handset receiver acknowledges acquisition and produces genuine satellite-originated observations.

## 6. BREAKTHROUGH D — reconstruct genuine absolute observations

The previous session identified the measurement listener at `0x47ee28` and MEIF_DATA_MSG at `0x47f6d0`.

Continue from these exact boundaries.

Recover and implement:

- MEIF `0x000B` measurement handling.
- MEIF `0x000C` data/navigation handling.
- Block types `0x2001`, `0x2002`, `0x2003`.
- Verified constellation and satellite ID mappings.
- Receiver epoch source.
- GPS week and time-of-week reconstruction.
- Receiver clock offset and drift.
- Satellite transmit time.
- Integer code-phase ambiguity.
- Absolute pseudorange.
- Doppler and signal-quality fields where verified.
- Ephemeris assembly, validation and expiry.

The 17-bit compact residual is NOT an absolute pseudorange.

The `0x2003` time integer/fraction fields are NOT automatically absolute GPS week/TOW.

Do not assign guessed physical units or validity semantics.

Trace the vendor GlPe position engine and GlPeEphemerisMgr paths to determine how the original implementation converts receiver observations into valid navigation inputs.

Use independent known-answer vectors and RTKLIB comparisons to validate the reconstruction.

Where ambiguity resolution requires multiple epochs, implement and test the actual multi-epoch behavior.

Feed only validated observations into the existing native SPP solver.

If the solver produces inaccurate results, investigate satellite state calculation, clock corrections, TGD, Earth rotation, atmospheric corrections, residual rejection and geometry.

Do not substitute known handset coordinates as a solver input or expected output.

**BREAKTHROUGH GATE D:**

The native navigation engine produces a genuine position solution from actual handset satellite observations, with validated timing, ephemeris, residuals and plausible accuracy.

Record first-fix time, satellite count, solution age, estimated accuracy and comparison against an independent reference.

Keep private coordinates out of committed evidence.

## 7. BREAKTHROUGH E — production native GNSS service

Integrate the verified acquisition and navigation pipeline into the existing native Nuxel service architecture.

Implement the complete lifecycle:

Disabled → Starting → Searching → Fix → Stale / Error → Recovery.

Requirements:

- Shared MCU ownership only.
- Generation-aware GNSS leases.
- Verified command queue.
- Acquisition cancellation.
- Bounded retry and backoff.
- Freshness validation.
- Stale fix invalidation.
- Firmware-loss handling.
- Owner restart recovery.
- Suspend/resume recovery.
- No second tty owner.
- No independent shared-rail manipulation.

Publish validated satellite-derived location through the actual supported GeoClue, D-Bus and portal integration.

Use a supported native provider interface appropriate for the installed GeoClue version. Do not invent an interface and claim that GeoClue consumes it.

Ensure permissions and source policy are enforced for both native and Flatpak clients.

Expose truthful GNSS provenance and diagnostics.

Do not allow IP or Wi-Fi coordinates to enter the satellite publication path.

Build and package all required components into the normal Nuxel installation architecture.

## 8. Finish GPS Quick Settings

The GPS tile must genuinely control receiver acquisition through the canonical backend.

ON:

- Request GNSS.
- Acquire the shared-owner lease.
- Begin the verified receiver acquisition sequence.
- Display effective backend state.

OFF:

- Cancel active acquisition.
- Execute verified stop behavior.
- Release the GNSS lease.
- Invalidate satellite fixes.
- Prevent further satellite publication.

GNSS OFF must not disable network location, accelerometer, gyroscope or auto-rotation.

Master Location OFF remains authoritative.

Verify rapid toggles, cancellation during search, backend errors, Settings synchronization and re-enabling after owner restart.

No optimistic UI-only toggles.

## 9. Finish Location Settings

Provide persistent, independent controls for:

- Master Location.
- Satellite / GNSS location.
- Internet / network location.

Provide additional controls only when independently supported and enforceable:

- Assisted GNSS.
- Wi-Fi positioning.
- IP positioning.
- Cellular positioning.
- Supported satellite constellations.
- Supported accuracy or power modes.

Do not expose nonfunctional controls.

Distinguish persisted preferences, effective provider policy and live receiver state.

Master OFF overrides all location publication without destroying the saved individual preferences.

Network location OFF must not disable normal Internet connectivity, map downloads or weather forecasts.

GNSS OFF must preserve network location.

Verify actual runtime enforcement rather than only configuration file changes.

## 10. FULL BAM — test both Maps applications

After achieving a genuine satellite fix, install or verify GNOME Maps through Nuxel Software.

Test independently:

1. GNOME Maps actual current-location action.
2. Nuxel Maps actual Locate action.
3. Nuxel Weather network-location behavior.

Ask me to perform physical UI actions when required.

For both Maps applications, prove that the displayed location originates from the validated satellite solution.

Test repeated updates and physical movement.

Test GNSS-only operation with network positioning disabled. Where safe, disconnect Internet connectivity after maps are loaded, while preserving a recovery/control path.

Do not claim standalone operation if assistance remains necessary.

Test network-only operation with GNSS disabled.

Test master Location OFF and confirm no fresh or stale coordinates are served.

Test permission revocation and restoration.

Test no-sky behavior, acquisition cancellation, service recovery, suspend/resume and simultaneous sensor/auto-rotation functionality.

**BREAKTHROUGH GATE E:**

Both Maps applications successfully consume a real, fresh, satellite-derived position through the production native Nuxel location stack.

## 11. Reboot persistence — three controlled modes

Prepare and request authorization for three controlled reboot tests.

Reboot 1: GNSS enabled.

- Preferences persist.
- Shared MCU firmware initializes correctly.
- GNSS service reacquires its lease.
- Receiver acquisition resumes.
- A fresh satellite fix becomes available.
- No previous-boot fix is reused.

Reboot 2: GNSS disabled, network location enabled.

- GNSS remains disabled.
- No GNSS lease or acquisition.
- Network location remains functional.
- Sensors remain functional.

Reboot 3: Master Location disabled.

- Both location sources remain effectively disabled.
- No coordinate publication.
- No GNSS lease.
- Individual preferences remain saved.
- Sensors and normal network connectivity remain functional.

After the final reboot, restore my preferred location settings with my confirmation and demonstrate a fresh GNSS fix in both Maps applications.

Do not perform reboots while another hardware agent is active.

## 12. Regression tests and packaging

Run all relevant suites, including:

`pytest -q services/nuxel-orientation/tests services/nuxel-gnss/tests tests/pwnage42000/test_gnss_provider.py tests/pwnage64000/test_gnss_completion.py tests/a72/test_location_provider.py tests/a72/test_location_source_policy.py tests/a72/test_maps_location_integration.py tests/pwnage42000/test_mcu_shared_ownership.py`

`make -C tools/s10plus/ssp-runtime OUT=/tmp/nuxel-ssp-helpers check`

`make -C tools/s10plus/ssp-native OUT=/tmp/ssp-offline all check`

Run the applicable Nuxel UI Node suites and GPS Quick Setting tests.

Add regression coverage for every newly implemented transaction, observation reconstruction, lifecycle transition and policy enforcement boundary.

Build and package the native components.

Verify source-to-installed parity on the handset.

Do not claim hardware functionality solely from passing host tests.

## 13. Non-negotiable restrictions

- Zero Android userspace dependencies in production.
- Exactly one `/dev/ttyBCM` owner.
- No fabricated coordinates, measurements, ACKs or receiver state.
- No synthetic ESW:READY.
- No speculative hardware resets.
- No unbounded hardware retries.
- No unsafe shared-rail manipulation.
- No reset-on-read factory sysfs probing.
- Preserve accelerometer, gyroscope and auto-rotation.
- No TWRP, kernel, boot or partition flashing without demonstrated necessity and separate explicit approval.
- No firmware persistence changes without separate approval.
- No unauthorized hardware operations.
- No proprietary firmware or private location data committed.
- No main merge, release or version bump.
- No destructive Git operations or force pushes.

## 14. Progress markers

Emit these markers only when supported by actual evidence:

`BAM-A: ASIC CONFIG GRAPH RESOLVED`

`BAM-B: VERIFIED ACQUISITION TRANSACTION GENERATED`

`BAM-C: REAL RECEIVER ACK AND SATELLITE OBSERVATIONS`

`BAM-D: FIRST NATIVE SATELLITE FIX`

`BAM-E: BOTH MAPS APPLICATIONS VERIFIED`

`BAM-F: GPS QUICK SETTINGS AND SOURCE POLICY VERIFIED`

`BAM-G: THREE REBOOT MODES VERIFIED`

`ULTIMATE BAM: NATIVE GNSS FULLY FUNCTIONAL`

Never emit a marker for an untested or simulated milestone.

## 15. Final delivery

Update:

- `docs/hardware/gps/PWN-GNSS-FINAL-RESULTS.md`
- `docs/hardware/gps/PWN-GNSS-NEXT-GATES.md`
- Relevant current-state and implementation documentation.

Commit and push actual implementation changes to `cs/pwn-gnss-final`.

Update PR #127 with a truthful acceptance matrix.

Report:

- Exact final commit SHA.
- Implementations completed.
- Acquisition transaction evidence.
- Receiver ACK/NACK results.
- Real satellite observations.
- First-fix time.
- Satellite count and estimated accuracy.
- Fix provenance and freshness.
- GNOME Maps results.
- Nuxel Maps results.
- Weather and network-location results.
- GPS Quick Setting results.
- Independent source-switch results.
- Three reboot-persistence results.
- Regression tests actually executed.
- Remaining blockers.
- Estimated end-to-end completion percentage.
- BAM-o-meter.

If blocked, do not stop at rediscovering the existing blocker. Exhaust the relevant safe implementation alternatives, preserve executable progress and identify the exact unresolved dependency.

If owner action or authorization is required, provide the exact request and continue independent offline work where possible.

The mission is not complete until the actual handset obtains a genuine satellite-derived fix, both Maps applications consume it, receiver controls genuinely work and the implementation survives reboot.

No simulated penguin GPS.

BREAK THE BLOCKER.

GET FIRST LIGHT.

FINISH THE IMPLEMENTATION.

MAKE THE PENGUIN NAVIGATE.

BAM.

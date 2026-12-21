# OPERATION XXXI — GNSS ABSOLUTE BAMAGEDDON
## THE LAST THREE BLOQQAHS MUST DIE

**ACTION ONLY — FULL IMPLEMENTATION, LIVE DEPLOYMENT, HARDWARE QUALIFICATION AND APPLICATION ACCEPTANCE.**

Your mission is to take the current Nuxel GNSS implementation on the Samsung Galaxy S10+ beyond2lte from its existing working kernel and transport foundation to a completely functional, production-quality, native Linux location stack.

Do not stop at intermediate milestones.

Do not stop after implementing code.

Do not stop after passing synthetic tests.

Do not stop after obtaining transport acknowledgements.

Do not stop after obtaining the first satellite fix.

Continue through every remaining implementation, integration, configuration, deployment and acceptance requirement until the entire location stack is genuinely operational.

## 01 — RECOVER THE CURRENT CHECKPOINT

Worktree:

`~/x/nuxel-pwn-gnss-final`

Branch:

`cs/pwn-gnss-final`

PR:

`#127`

Latest reported checkpoint:

`d4e39b10`

Previous implementation checkpoint:

`3633fea3`

Read and reconcile:

- pwn-gnss-final-current-state.md
- pwn-gnss-final-implementation-plan.md
- bam-gps-now-run.log
- Existing execution ledgers and protocol evidence.
- All relevant GNSS, BBD, SSP, location and application implementations.

Fetch the latest branch state and verify the actual handset state before proceeding.

Do not assume historical documentation supersedes newer live evidence.

## 02 — PRESERVE EVERYTHING ALREADY WORKING

The previous operation established:

- Successful TWRP BOOT-only deployment.
- Working patched kernel #17.
- CMA256.
- Native kernel non-sensor RX demultiplexing.
- Bidirectional BBD transport.
- Genuine MCU transport acknowledgements.
- Native firmware initialization and verified firmware identity.
- Working camera with genuine captured frames.
- Working GPU and display.
- Working accelerometer and gyroscope.
- Working networking and SSH.
- Shared MCU transport ownership.
- Pending GNSS request timeout remediation.
- 213 passing regression tests.

Revalidate these prerequisites efficiently.

Do not repeat the previous 250-million-token investigation.

Do not rebuild the kernel, reflash BOOT or reload firmware unnecessarily.

Preserve all existing functionality and coordinate shared resources with any parallel Nuxel development agents.

## 03 — AUTHORIZATION

You are authorized to perform all necessary legitimate engineering operations required to complete this mission, including:

- Source inspection and modification.
- Native protocol reverse engineering of owner-provided reference artifacts.
- Native Linux implementation.
- Compilation and testing.
- Deployment to the handset.
- Necessary service restarts.
- Controlled firmware lifecycle operations.
- Bounded hardware acquisition sessions.
- Installation and configuration of applications.
- Settings and Quick Settings implementation.
- Necessary normal reboots.
- Kernel changes if new evidence establishes an actual kernel defect.
- Verified BOOT-only TWRP flashing if genuinely required.
- Safe rollback and recovery.
- Git commits, pushes and PR updates.

Prefer userspace remediation when the defect is in userspace.

Do not enter Download Mode.

Do not use Heimdall or Odin.

Do not flash BOOT directly from running Nuxel.

Do not modify unrelated partitions, EFS, modem firmware, bootloader or secure storage.

Preserve a verified rollback path before potentially disruptive operations.

## 04 — ABSOLUTE ENGINEERING REQUIREMENTS

No Android userspace dependencies.

No Bionic runtime dependencies.

No proprietary Android daemon running as a production compatibility layer.

No fabricated receiver responses.

No synthetic satellite observations presented as hardware measurements.

No hardcoded location.

No network-derived location disguised as GNSS.

No guessed protocol fields.

No bypassing legitimate readiness, permission or hardware safety gates.

No suppressing errors to make tests pass.

No temporary workaround presented as a production solution.

No duplicate ownership of the shared MCU transport.

No disabling working sensors to make GNSS appear functional.

Reference binaries may be used for isolated, hardware-denied protocol analysis, but the production implementation must be native Linux.

Every defect encountered must be investigated at its actual root cause and corrected properly.

## 05 — BLOQQAH ONE: GENUINE GNSS APPLICATION COMMUNICATION

The transport foundation is operational.

The unresolved problem is that the MCU acknowledges transport traffic without returning the expected correlated GNSS application response.

This is your highest-priority blocker.

Establish the exact difference between the working reference communication lifecycle and Nuxel's current native implementation.

Investigate and verify:

- MCU application readiness.
- GPSD:CORE_ON lifecycle.
- GNSS-specific firmware application initialization.
- Service registration and activation.
- Required startup transactions and ordering.
- Transport synchronization.
- Reliable packet sequence and acknowledgement semantics.
- RPC-30 and RPC-31 routing.
- MEIF envelope framing.
- Inner and outer sequence counters.
- Transaction identifiers.
- Checksums and byte escaping.
- Fragmentation and reassembly.
- Receive-side dispatch.
- Transaction completion semantics.
- Required asynchronous notifications.
- Request cancellation and timeout behavior.

Use differential execution against the hash-matched reference implementation.

Capture the actual reference serializer output, transaction state transitions and initialization ordering in a hardware-denied harness.

Compare those results against the native implementation.

Do not merely produce another static symbol catalog.

Do not repeatedly transmit the same unsuccessful request without a new evidence-backed hypothesis.

Distinguish between:

1. Successful host write.
2. Successful transport delivery.
3. Genuine transport acknowledgement.
4. Genuine application response.
5. Successful application transaction completion.

The first three are not sufficient.

Obtain an authentic, correlated GNSS application response from the physical BCM47752 hardware through the existing native shared transport.

Verify repeatability and coexistence with active sensors.

Only then declare:

**BAM-APPLICATION-PROTOCOL — GENUINE NATIVE GNSS APPLICATION COMMUNICATION VERIFIED.**

## 06 — BLOQQAH TWO: RF SUBTYPE AND CALIBRATION

Recover the actual runtime RF subtype and receiver-specific initialization requirements for this exact handset and firmware.

Establish:

- RF configuration constructor inputs.
- Hardware-specific subtype selection.
- Reference clock requirements.
- RF initialization sequence.
- Required calibration parameters.
- Receiver configuration serialization.
- Transaction ordering.
- Genuine acceptance and error responses.

Use verified reference behavior and actual hardware evidence.

Do not infer RF subtype solely from ASIC identity.

Do not substitute guessed defaults.

Implement the correct native production initialization and verify genuine receiver acceptance.

Only then declare:

**BAM-RF — RECEIVER RF CONFIGURATION VERIFIED.**

## 07 — BLOQQAH THREE: CNTIN PRODUCTION CONFIGURATION

Recover and implement the complete CNTIN production transaction.

The previously identified caller values include:

- 49152000
- 300
- 1000

Verify their actual meanings, units, field widths, placement, serialization and runtime applicability.

Recover the complete transaction lifecycle, not merely the constructor arguments.

Verify:

- Exact production wire representation.
- Correct reference-clock propagation.
- Required initialization ordering.
- Receiver acceptance.
- Error handling.
- Repeatability.

A standalone clock-frequency round trip does not constitute complete CNTIN qualification.

Only declare completion after genuine production transaction acceptance.

**BAM-CNTIN — FINAL INITIALIZATION BLOQQAH DESTROYED.**

## 08 — COMPLETE THE NATIVE ACQUISITION LIFECYCLE

Once the three protocol blockers are resolved, continue immediately.

Implement and qualify:

- Receiver initialization.
- Acquisition start.
- Acquisition stop.
- Tracking.
- Receiver time handling.
- Satellite status.
- Measurement delivery.
- Ephemeris and navigation data.
- Absolute pseudorange recovery.
- Doppler and signal-strength measurements.
- Transaction cancellation.
- Timeout recovery.
- Reacquisition.
- Transport interruption recovery.
- Firmware generation changes.
- Concurrent client leases.
- Suspend and resume.

Use genuine receiver-originated data.

Do not interpret compact residual fields as absolute pseudoranges without verified semantics.

Preserve the existing native navigation engine and correct any integration defects discovered.

## 09 — FIRST SATELLITE LIGHT

Run a bounded acquisition session on the actual handset.

Obtain genuine satellite observations, including applicable:

- Satellite identifiers.
- Constellation identifiers.
- Signal strength.
- Receiver time.
- Tracking status.
- Measurement validity.
- Navigation data.

Prove that the observations originate from the physical GNSS receiver.

Do not use replay fixtures as live evidence.

When genuine observations arrive, declare:

**BAM-SATELLITES — NUXEL CAN SEE THE SKY.**

Continue immediately to position calculation.

## 10 — FIRST GENUINE NATIVE GNSS FIX

Feed genuine receiver measurements into the native navigation engine.

Resolve any remaining observation normalization, time, ephemeris, clock correction or solver defects.

Obtain a genuine physical position solution with:

- Latitude and longitude.
- Altitude when supported.
- Horizontal accuracy.
- Receiver timestamp.
- Fix validity.
- Satellite count.
- Speed and heading when available and valid.
- Explicit GNSS source provenance.

Verify that the result is geographically plausible and independently consistent with the handset's actual position.

Test standalone GNSS with network positioning and assistance disabled.

Prove that no network location fallback contributed to the result.

Do not disconnect the sole remote recovery connection unnecessarily.

Begin testing at the current handset placement.

If insufficient sky visibility becomes a demonstrated physical limitation after the acquisition protocol is working, complete all independent engineering tasks and request the exact outdoor test required.

Do not use indoor placement as an excuse for unresolved protocol initialization.

Upon obtaining a genuine native fix, declare:

**BAM-GNSS-FIRST-FIX — THE PENGUIN KNOWS WHERE IT IS.**

Do not stop.

## 11 — PRODUCTION NATIVE LOCATION INFRASTRUCTURE

Complete and qualify the entire production stack:

- Native GNSS daemon.
- Shared MCU transport ownership.
- Receiver lifecycle management.
- Systemd service integration.
- Native location provider.
- GeoClue integration.
- D-Bus interfaces.
- Application permission enforcement.
- Location acquisition leases.
- Multiple simultaneous consumers.
- Source provenance.
- Accuracy and freshness handling.
- Cache invalidation.
- Error reporting.
- Service recovery.
- Power management.
- Packaging and clean-install integration.

Ensure ordinary applications can obtain genuine GNSS location without manually running diagnostic tools or development scripts.

The system must work through normal production interfaces.

## 12 — GRAPHENEOS-INSPIRED LOCATION SETTINGS

Audit the actual Nuxel Settings implementation against the intended GrapheneOS-inspired location controls.

Identify every existing, incomplete, missing and hardware-inapplicable setting.

Implement and qualify all applicable functionality, including:

- Global location master switch.
- Standalone GNSS.
- Assisted GNSS.
- Internet-based positioning.
- Wi-Fi positioning.
- Cellular positioning.
- IP-based positioning where supported.
- Application location permissions.
- Precise versus approximate location where supported.
- SUPL configuration.
- SUPL server selection.
- Assistance data configuration.
- PSDS/XTRA or the actual Broadcom-supported equivalent.
- Assistance server selection where applicable.
- Privacy-preserving assistance options.
- Location diagnostics.
- Receiver status and availability.
- Persistent provider preferences.

Verify the actual hardware and native software capabilities before exposing settings.

Do not expose decorative switches that do nothing.

Do not blindly copy Qualcomm-specific functionality onto Broadcom hardware.

Do not silently contact third-party positioning or assistance services without the applicable policy allowing it.

Where a feature is genuinely inapplicable, document the technical reason rather than fabricating support.

## 13 — QUICK SETTINGS: OFF MEANS BLOODY OFF

The GPS/Location Quick Settings tile must be the authoritative global master switch for the entire system-managed location stack.

It is not merely a GNSS radio toggle.

When OFF:

- Standalone GNSS acquisition stops.
- Assisted GNSS stops.
- Assistance downloads and requests stop.
- Internet positioning stops.
- Wi-Fi positioning stops.
- Cellular positioning stops.
- IP-based system positioning stops.
- Active location leases are revoked.
- Pending requests are cancelled.
- New requests are denied.
- Cached locations cannot be returned as current.
- Late asynchronous results cannot escape the disabled policy.
- GeoClue, D-Bus, native APIs and application bridges enforce the same policy.

Preserve ordinary networking, telephony and unrelated sensor functionality.

Do not overwrite the user's individual provider preferences.

When ON:

- Restore only the individually enabled location providers.
- Respect application permissions.
- Resume permitted acquisition on demand.
- Synchronize Settings and Quick Settings immediately.

The authoritative effective policy must follow:

- Effective GNSS = master AND GNSS preference.
- Effective A-GNSS = master AND GNSS preference AND A-GNSS preference.
- Effective internet location = master AND internet location preference.

Additional individual provider restrictions must also be enforced.

The privacy guarantee applies to system-managed location services. Do not falsely claim that it prevents arbitrary websites or third-party applications from independently inferring location from ordinary network traffic.

Verify the policy at the backend, not merely through UI appearance.

## 14 — LOCATION POLICY ACCEPTANCE MATRIX

Exercise all relevant combinations of:

- Global location OFF and ON.
- GNSS OFF and ON.
- A-GNSS OFF and ON.
- Internet positioning OFF and ON.
- Individual network providers.
- Application permission granted and denied.
- Precise and approximate access where supported.
- Cached and fresh locations.
- Pending acquisition.
- Concurrent application requests.

Specifically prove:

- Master OFF overrides every enabled provider.
- GNSS-only works without network positioning.
- Network-only never claims GNSS provenance.
- A-GNSS does not silently enable network positioning.
- Master OFF during active acquisition cancels delivery.
- Master OFF during an assistance request cancels or safely terminates it.
- Re-enabling the master restores the user's saved preferences.
- Settings and Quick Settings remain synchronized.
- Policy survives service restarts and reboot.

Correct every failure discovered.

## 15 — REAL APPLICATION ACCEPTANCE

Install or repair the required applications as necessary.

Verify through the actual visible application interfaces:

### Nuxel Maps

- Launch normally from the home launcher.
- Press the real Locate button.
- Obtain genuine current location.
- Display the correct position and accuracy circle.
- Correctly identify location source and freshness.
- Handle disabled location gracefully.
- Stop acquisition when no longer needed.

### GNOME Maps

- Install the appropriate native or Flatpak package if necessary.
- Ensure its launcher icon is visible.
- Launch the actual application.
- Use its real current-location functionality.
- Obtain genuine location through the production GeoClue integration.
- Respect global and per-application location permissions.
- Correctly handle revocation and disabled location.

### Nuxel Weather

- Obtain location through the same production location stack.
- Use the actual authorized location for weather requests.
- Distinguish forecast networking from network positioning.
- Do not silently substitute IP-based location in GNSS-only mode.

Test all applicable applications with standalone GNSS and internet positioning independently.

Do not claim application success merely because a backend command returns coordinates.

## 16 — RELIABILITY AND PERSISTENCE

Perform complete production qualification:

- Cold acquisition.
- Warm acquisition.
- Repeated acquisition.
- Acquisition cancellation.
- Concurrent clients.
- Loss and restoration of signal.
- Transport interruption.
- Service restart.
- Suspend and resume.
- Screen lock and unlock.
- Normal reboot.
- Location preferences persistence.
- Quick Settings persistence.
- Automatic provider availability after boot.
- No unexpected location acquisition while disabled.

Verify actual live behavior after reboot.

Correct every reproducible defect.

## 17 — PROTECT THE REST OF NUXEL

After all changes, perform relevant live regression qualification for:

- All previously working camera paths.
- CMA256.
- GPU acceleration.
- Display and compositor.
- Accelerometer.
- Gyroscope.
- Auto-rotation.
- Wi-Fi.
- Mobile networking.
- Telephony.
- Audio.
- Existing fingerprint infrastructure.
- SSH connectivity.
- Boot stability.
- Power consumption and shared MCU ownership.

Do not overwrite unrelated work from other agents.

If a GNSS change causes a regression, investigate and correct its root cause before declaring completion.

## 18 — NO ENDLESS INVESTIGATION LOOPS

The previous Flash session consumed approximately 250 million tokens without resolving the three principal protocol blockers.

Do not repeat that approach.

Maintain a concise execution ledger containing:

- Current blocker.
- Verified facts.
- Disproved hypotheses.
- New hypothesis.
- Decisive experiment.
- Actual result.
- Implemented correction.
- Next acceptance gate.

Every repeated experiment must have a meaningful changed condition or a specific verification purpose.

If an approach fails repeatedly, change the investigation method.

Use targeted reference execution, differential tracing, transaction-state analysis and minimal reproducible hardware experiments.

Do not spend the entire session generating reports about why the implementation is incomplete.

Implement, deploy, test, correct and continue.

## 19 — COMPLETION GATES

The mission is complete only when all applicable gates pass:

- Working native kernel transport.
- Genuine GNSS application response.
- Verified RF subtype and calibration.
- Verified CNTIN production configuration.
- Genuine satellite observations.
- Genuine standalone native GNSS position.
- Working assisted GNSS where supported.
- Working internet positioning.
- Correct independent provider configuration.
- Global Quick Settings location master enforcement.
- Application permission enforcement.
- Working Nuxel Maps.
- Working GNOME Maps.
- Working Nuxel Weather location integration.
- Persistent Settings and Quick Settings.
- Suspend/resume qualification.
- Reboot qualification.
- Shared MCU coexistence.
- Relevant hardware regression qualification.
- Production packaging.
- Clean regression tests.
- Committed and pushed implementation.
- Updated PR #127 with truthful evidence.

Distinguish source-verified, offline-tested, deployed, live-hardware-verified and owner-verified results.

No fabricated completion percentages.

No claiming 100% while applicable gates remain unverified.

## 20 — FINAL DELIVERY

Update:

- pwn-gnss-final-current-state.md
- pwn-gnss-final-implementation-plan.md
- Execution ledger.
- GNSS hardware documentation.
- Production deployment documentation.
- Relevant feature documentation.
- PR #127.

Commit and push all reviewed changes to `cs/pwn-gnss-final`.

Do not merge the PR.

Provide actual evidence of every completed acceptance gate.

Continue until all actionable engineering work is complete.

Only pause for a genuinely unavoidable physical dependency, external dependency or hardware safety constraint that cannot be resolved autonomously. Before pausing, finish every independent actionable task and provide the exact required next action.

An intermediate success is not a stopping condition.

A difficult blocker is not a stopping condition.

A failed test is an instruction to investigate, fix and retest.

The final success declaration is permitted only after genuine full qualification:

**BAMAGEDDON COMPLETE — NUXEL NATIVE GNSS 100% OPERATIONAL.**

NO ANDROID.
NO HACKS.
NO FAKE FIXES.
NO HALF-ASSING.

ACTION ONLY.

LET THE PENGUIN CONQUER THE BLOODY SATELLITES.

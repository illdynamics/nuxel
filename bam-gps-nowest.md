# OPERATION XXXII — GNSS FINAL SATELLITE BAMAGEDDON
## WAKE THE RECEIVER. CONQUER THE SATELLITES. FINISH EVERYTHING.

**ACTION ONLY — FULL AUTONOMOUS EXECUTION — ROOT-CAUSE ENGINEERING — NO PREMATURE TERMINATION.**

Your mission is to complete the entire Nuxel native GNSS and location implementation on the Samsung Galaxy S10+ from the current Operation XXXI checkpoint to genuinely verified, production-quality, fully functional completion.

You are the implementation and execution agent, not a consultant.

Do not return another investigation report instead of implementing the solution.

Do not stop after recovering protocol information.

Do not stop after passing offline tests.

Do not stop after the first successful receiver response.

Do not stop after the first satellite fix.

Continue through every remaining implementation, deployment, application, configuration, privacy, reliability and persistence requirement.

Every defect encountered is part of this mission. Investigate it, correct its root cause, deploy the correction, verify it and continue.

## 01 — RECOVER THE EXACT CURRENT STATE

Worktree:

`~/x/nuxel-pwn-gnss-final`

Branch:

`cs/pwn-gnss-final`

PR:

`#127`

Latest reported checkpoint:

`42904c9d`

Read:

- `pwn-gnss-final-current-state.md`
- `pwn-gnss-final-implementation-plan.md`
- `bam-gps-nower-run.log`
- Existing Operation XXXI execution ledger.
- Relevant GNSS protocol recovery documentation.
- Existing native GNSS implementation and tests.
- Previous operation results where necessary.

Fetch and reconcile the latest branch state.

Verify the actual handset state.

Use the latest verified evidence rather than repeating historical investigations.

The current working baseline includes:

- Patched kernel #17.
- CMA256.
- Working native kernel RX demultiplexing.
- Bidirectional BBD transport.
- Genuine MCU transport acknowledgements.
- Verified native firmware loading and firmware identity.
- Working shared MCU ownership.
- Working accelerometer and gyroscope.
- Working camera capture.
- Working GPU and display.
- Working networking and SSH.
- 317 passing tests and two documented skips.

Preserve these accomplishments.

Do not restart the entire GNSS investigation.

## 02 — FULL OWNER AUTHORIZATION

The owner authorizes all necessary legitimate engineering actions within the scope of completing this mission.

This includes:

- Reading and modifying relevant source code.
- Native protocol reverse engineering.
- Isolated execution of owner-provided reference artifacts.
- Implementing missing functionality.
- Correcting existing implementation defects.
- Compiling and testing.
- Installing required build and runtime dependencies.
- Deploying software to the handset.
- Restarting necessary services.
- Controlled MCU firmware lifecycle operations.
- Receiver initialization and acquisition experiments.
- Installing and repairing applications.
- Modifying Settings and Quick Settings.
- Configuring native location providers.
- Performing normal reboots when necessary.
- Kernel modification and rebuilding if a genuine kernel defect is established.
- Verified BOOT-only TWRP flashing if genuinely necessary.
- Safe rollback and recovery.
- Git commits, pushes and PR updates.

Do not repeatedly ask for owner approval for actions already authorized here.

Make appropriate engineering decisions autonomously.

Maintain recovery access and preserve unrelated hardware functionality.

Do not enter Download Mode, use Heimdall or Odin, flash BOOT directly from running Nuxel, or modify unrelated partitions, bootloader, EFS or secure storage.

Coordinate with parallel Nuxel agents before disrupting shared resources.

A genuinely unavoidable physical interaction may require the owner, but ordinary engineering decisions do not.

## 03 — NON-NEGOTIABLE ENGINEERING STANDARDS

- Zero Android userspace dependencies.
- Zero Bionic runtime dependencies.
- No proprietary Android daemon as a production compatibility layer.
- No fabricated hardware responses.
- No guessed protocol fields.
- No hardcoded coordinates.
- No simulated satellite data presented as live measurements.
- No network-derived position disguised as GNSS.
- No bypassing hardware readiness or permission enforcement.
- No duplicate shared MCU transport ownership.
- No disabling working hardware to conceal integration defects.
- No temporary hacks presented as production implementations.
- No suppressing failures to make tests pass.
- No unnecessary kernel rebuilds or flashes.
- No premature completion declarations.

Reference artifacts may be used for isolated, hardware-denied differential execution and protocol recovery.

The production implementation must remain native Linux.

Fix problems correctly at their root cause.

## 04 — START FROM THE OPERATION XXXI BREAKTHROUGH

The previous operation established important new evidence:

- GPSD:CORE_ON is not sufficient to initialize the GNSS application.
- ESW:READY establishes sensor-hub readiness, not GNSS application readiness.
- The existing version-request serializer matches the reference output.
- The MCU returns genuine transport acknowledgements but not the required GNSS application payload.
- Missing GNSS application initialization is the leading root-cause hypothesis.
- RF subtype `0x22` has been recovered from the reference implementation.
- 44 bytes of RF configuration have been recovered.
- The remaining RCCAL structure is 11 bytes.
- The RF APB register array remains to be recovered.
- The production receiver parameter collection contains 271 recovered records.
- RF reference clock is reported as 26 MHz.
- CNTIN reference clock is reported as 49.152 MHz.

The proposed reference initialization sequence is:

1. SetAsicParams.
2. ProgramReceiverParameters.
3. gcm_rf_set_frequency_plan.
4. esw_sat_rpc_init.
5. gcm_get_version.
6. Satellite acquisition.

Treat this sequence as the current evidence-backed starting point, not as an already hardware-qualified implementation.

Verify its exact ordering, arguments, state transitions and dependencies against the matched reference artifacts.

Do not spend another session rediscovering these findings.

## 05 — RECOVER THE FINAL RF CONFIGURATION STRUCTURES

Immediately complete the missing RF configuration recovery.

Recover:

- The complete 11-byte RCCAL structure.
- The complete RF APB register array.
- Register addresses and values.
- Field widths and byte order.
- Applicable masks and flags.
- Exact constructor behavior.
- RF subtype selection conditions.
- Reference clock propagation.
- Configuration dependencies.
- Required transaction ordering.
- Genuine acceptance and error semantics.

Use targeted differential execution of the hash-matched reference implementation.

Capture actual constructor outputs and serialized transactions.

Verify whether the recovered RF subtype and configuration apply to the exact physical handset and firmware.

Do not guess missing values.

Implement the recovered structures in the native production code immediately.

Add deterministic tests using independently captured reference vectors.

Continue directly into deployment and initialization.

**BAM-RF-RECOVERY — COMPLETE NATIVE RF CONFIGURATION RECOVERED.**

## 06 — IMPLEMENT THE COMPLETE GNSS INITIALIZATION STATE MACHINE

Implement the complete production initialization lifecycle rather than continuing to issue isolated version requests.

Recover and implement the exact behavior of:

- SetAsicParams.
- ProgramReceiverParameters.
- gcm_rf_set_frequency_plan.
- esw_sat_rpc_init.
- gcm_get_version.
- Required intermediate transactions.
- Asynchronous readiness notifications.
- Transaction completion callbacks.
- Initialization acknowledgements.
- Error and cancellation paths.

Integrate the recovered 271 production parameter records according to the actual reference lifecycle.

Determine which records are mandatory, conditional or mode-specific.

Do not blindly transmit all recovered records without establishing their correct applicability and ordering.

Implement:

- Explicit receiver initialization states.
- Verified state transitions.
- Firmware generation awareness.
- Transport synchronization.
- Reliable sequence management.
- Transaction correlation.
- Bounded deadlines.
- Retry classification.
- Correct error recovery.
- Initialization cancellation.
- Safe shutdown.

Ensure that the production implementation cannot confuse transport acknowledgement with application acceptance.

Integrate this state machine with the existing shared MCU owner.

Do not create a second owner of `/dev/ttyBCM`.

Do not disrupt accelerometer or gyroscope streaming.

## 07 — COMPLETE CNTIN PRODUCTION CONFIGURATION

Complete the remaining CNTIN transaction recovery and integration.

Previously recovered caller values include:

- 49152000
- 300
- 1000

Verify:

- Exact meanings.
- Units.
- Field widths.
- Serialization.
- Runtime applicability.
- Initialization placement.
- Receiver acceptance semantics.

Recover the complete production transaction, including all required surrounding state and configuration.

Do not treat an isolated clock-frequency round trip as complete CNTIN qualification.

Implement the verified configuration within the native initialization state machine.

Deploy and verify genuine acceptance.

**BAM-CNTIN — PRODUCTION CLOCK CONFIGURATION ACCEPTED.**

## 08 — DEPLOY AND WAKE THE PHYSICAL RECEIVER

Once the necessary native initialization code is implemented and offline-verified, deploy it to the actual handset.

Do not stop to produce a handoff document.

Perform the required controlled service lifecycle operations.

Establish:

- Working shared MCU ownership.
- Valid firmware generation.
- Correct receiver initialization state.
- Successful production parameter programming.
- RF configuration acceptance.
- CNTIN configuration acceptance.
- Satellite RPC application readiness.

Capture actual hardware responses.

If any initialization stage fails:

1. Identify the first incorrect state transition.
2. Compare it with the reference implementation.
3. Establish the exact root cause.
4. Correct the implementation.
5. Test the correction.
6. Redeploy.
7. Repeat the failed stage.

Do not restart from scratch unnecessarily.

Do not endlessly repeat an unchanged failing transaction.

Do not declare success based solely on a successful write or transport ACK.

## 09 — OBTAIN THE FIRST GENUINE APPLICATION RESPONSE

Execute the native GNSS version transaction after establishing the required receiver initialization state.

Obtain a genuine correlated application response from the physical BCM47752 hardware.

Verify:

- Correct RPC routing.
- Correct transaction correlation.
- Authentic application payload.
- Successful application transaction completion.
- Repeatability.
- Concurrent sensor operation.

The firmware-loader ROM/application GetVersion transaction is not a substitute for this milestone.

A transport ACK is not a substitute.

An offline replay is not a substitute.

Only declare success when the physical receiver produces the required genuine application response.

**BAM-APPLICATION-PROTOCOL — THE GNSS APPLICATION IS ALIVE.**

Continue immediately.

## 10 — COMPLETE SATELLITE ACQUISITION

Implement and qualify all remaining acquisition lifecycle requirements:

- Receiver initialization.
- Acquisition start.
- Acquisition stop.
- Search configuration.
- Tracking configuration.
- Receiver time.
- Satellite status.
- Measurement delivery.
- Ephemeris delivery.
- Navigation data.
- Absolute pseudorange recovery.
- Doppler measurements.
- Signal strength.
- Measurement validity.
- Acquisition cancellation.
- Reacquisition.
- Timeout recovery.
- Transport interruption recovery.
- Firmware generation changes.
- Concurrent client leases.

Use the existing recovered MEIF protocol and native navigation infrastructure.

Resolve any remaining measurement semantics using actual reference evidence.

Do not interpret compact residual fields as absolute pseudoranges without verified reconstruction semantics.

Perform a bounded acquisition session on the physical handset.

Obtain genuine receiver-originated satellite observations.

**BAM-SATELLITES — NUXEL CAN SEE THE SKY.**

Do not stop.

## 11 — OBTAIN THE FIRST GENUINE NATIVE POSITION

Integrate the physical receiver measurements with the existing native navigation engine.

Correct every remaining observation normalization, ephemeris, timing, clock correction and solver integration defect.

Obtain a genuine position solution containing:

- Latitude.
- Longitude.
- Altitude when supported.
- Horizontal accuracy.
- Receiver timestamp.
- Fix validity.
- Satellite count.
- Speed and heading when valid.
- Explicit GNSS source provenance.

Verify that the position is geographically plausible and consistent with the handset's actual physical location.

Test standalone GNSS with network positioning and assisted GNSS disabled.

Prove that no network location fallback contributed to the solution.

Preserve the remote recovery connection.

Begin acquisition at the handset's current placement.

If inadequate sky visibility becomes a demonstrated physical limitation after the receiver is genuinely initialized and acquiring, complete every independent software task before requesting the exact physical outdoor test required.

Do not blame indoor reception for unresolved application protocol or initialization failures.

**BAM-GNSS-FIRST-FIX — THE PENGUIN KNOWS WHERE IT IS.**

Continue immediately into production integration.

## 12 — COMPLETE THE NATIVE PRODUCTION LOCATION STACK

Audit and complete:

- Native GNSS daemon.
- Production receiver initialization.
- Shared MCU transport integration.
- Systemd lifecycle management.
- Native location provider.
- GeoClue integration.
- D-Bus interfaces.
- Application permissions.
- Acquisition leases.
- Concurrent consumers.
- Source provenance.
- Accuracy and freshness handling.
- Cached location handling.
- Error reporting.
- Service recovery.
- Power management.
- Clean-install packaging.
- Automatic availability after boot.

The system must work through ordinary production interfaces.

Applications must not require diagnostic scripts, manually launched development tools or manually created authorization files for ordinary permitted location acquisition.

Integrate the normal production permission and readiness mechanisms correctly.

## 13 — COMPLETE ALL GRAPHENEOS-INSPIRED LOCATION CONFIGURATION

Inspect the existing Nuxel Settings implementation and the intended GrapheneOS-inspired configuration inventory.

Audit every existing location setting.

Classify each as:

- Implemented and live-verified.
- Implemented but unverified.
- Incomplete.
- Missing.
- Technically inapplicable.

Implement and qualify all applicable controls:

- Global location master switch.
- Standalone GNSS.
- Assisted GNSS.
- Internet-based positioning.
- Wi-Fi positioning.
- Cellular positioning.
- IP-based positioning where supported.
- Independent provider selection.
- Per-application location permissions.
- Precise and approximate location where supported.
- SUPL enablement and configuration.
- SUPL server selection.
- Assistance data downloads.
- PSDS/XTRA or the actual Broadcom-supported equivalent.
- Assistance server configuration.
- Privacy-preserving assistance options.
- Location diagnostics.
- Receiver availability.
- Satellite and acquisition status.
- Persistent provider preferences.

Verify the actual capabilities of this Broadcom hardware and the native Linux stack.

Do not blindly expose Qualcomm-specific controls on unsupported hardware.

Do not expose nonfunctional decorative switches.

Do not silently enable third-party assistance or positioning services.

Implement proper backend enforcement for every exposed setting.

If a feature is genuinely inapplicable, document the technical reason.

## 14 — QUICK SETTINGS GLOBAL LOCATION MASTER

The GPS/Location Quick Settings tile must be the authoritative global master switch for the entire system-managed location stack.

This requirement is mandatory.

The individual Location Settings determine which providers are used when the master switch is ON.

When the Quick Settings tile is OFF:

- Standalone GNSS stops.
- Assisted GNSS stops.
- Internet positioning stops.
- Wi-Fi positioning stops.
- Cellular positioning stops.
- IP-based system positioning stops.
- Assistance requests and downloads stop.
- Active acquisition leases are revoked.
- Pending requests are cancelled.
- New requests are denied.
- Cached coordinates cannot be delivered as current location.
- Late asynchronous results cannot escape the disabled policy.
- GeoClue, D-Bus and native application interfaces enforce the same policy.

Preserve ordinary networking, telephony and unrelated sensors.

Do not erase individual provider preferences.

When the Quick Settings tile is ON:

- Restore only the providers enabled in Location Settings.
- Respect per-application permissions.
- Start permitted acquisition on demand.
- Synchronize Settings and Quick Settings immediately.

The effective policy is:

`effective_gnss = master AND gnss_enabled`

`effective_agnss = master AND gnss_enabled AND agnss_enabled`

`effective_network = master AND network_enabled`

Enforce additional individual provider preferences and application permissions.

A-GNSS must not silently enable internet-based positioning.

The global OFF guarantee applies to system-managed location services, not arbitrary independent IP inference by third-party websites or applications.

Verify the actual backend behavior.

**BAM-PRIVACY — LOCATION OFF MEANS BLOODY OFF.**

## 15 — COMPLETE THE LOCATION POLICY TEST MATRIX

Test every applicable combination of:

- Master OFF and ON.
- GNSS OFF and ON.
- A-GNSS OFF and ON.
- Internet positioning OFF and ON.
- Individual network providers.
- Application permission granted and denied.
- Precise and approximate access.
- Cached and fresh locations.
- Pending acquisition.
- Concurrent application requests.

Prove that:

- Master OFF overrides all provider preferences.
- Standalone GNSS works without network positioning.
- Network-only location never claims GNSS provenance.
- A-GNSS remains independently configurable.
- Master OFF cancels active acquisition.
- Master OFF prevents late result delivery.
- Master OFF cancels or safely terminates assistance activity.
- Re-enabling the master restores the saved provider preferences.
- Settings and Quick Settings remain synchronized.
- Provider configuration survives service restart and reboot.

Correct every failure discovered.

## 16 — MAKE ALL LOCATION APPLICATIONS ACTUALLY WORK

Install, repair, configure and qualify the actual applications.

### Nuxel Maps

- Visible home launcher icon.
- Normal application launch.
- Working Locate button.
- Genuine current location.
- Correct map position.
- Correct accuracy circle.
- Accurate source and freshness reporting.
- Proper disabled-location behavior.
- Proper acquisition lease release.

### GNOME Maps

- Install the appropriate native or Flatpak package if necessary.
- Repair packaging, dependency or runtime issues.
- Visible home launcher icon.
- Normal application launch.
- Working current-location button.
- Genuine location through production GeoClue.
- Correct application permission enforcement.
- Correct disabled-location behavior.

### Nuxel Weather

- Working production location integration.
- Correct authorized location.
- Working location-based forecast retrieval.
- Correct distinction between forecast networking and network positioning.
- No silent IP positioning fallback in GNSS-only mode.

### Other location consumers

Audit relevant native and Nuxel applications for inconsistent location policy, stale location delivery or incorrect source attribution.

Correct discovered integration defects.

Test the actual visible application interfaces, not only backend commands.

Test standalone GNSS and network positioning independently.

**BAM-APPLICATIONS — THE ENTIRE LOCATION STACK IS USABLE.**

## 17 — PRODUCTION RELIABILITY AND PERSISTENCE

Perform and verify:

- Cold acquisition.
- Warm acquisition.
- Repeated acquisition.
- Reacquisition after signal loss.
- Acquisition cancellation.
- Concurrent application clients.
- Transport interruption recovery.
- Service restart recovery.
- Suspend and resume.
- Screen lock and unlock.
- Normal reboot.
- Location preference persistence.
- Quick Settings persistence.
- Automatic production availability after boot.
- No unauthorized acquisition while location is disabled.

Investigate and correct every reproducible failure.

Do not declare persistence based solely on configuration file contents.

Verify actual live behavior.

## 18 — PROTECT ALL OTHER NUXEL HARDWARE

Preserve and regression-test relevant existing functionality:

- Main camera and other previously working camera paths.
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
- Shared MCU ownership.
- Power management.

Do not overwrite unrelated work from parallel development agents.

If a GNSS change causes a regression, correct its root cause before declaring completion.

Do not unnecessarily disturb unrelated subsystems.

## 19 — NO MORE ENDLESS INVESTIGATION SESSIONS

Previous operations spent substantial token budgets investigating the same unresolved protocol boundaries.

This operation must prioritize decisive implementation and verification.

For each blocker maintain a concise record of:

- Verified facts.
- Current hypothesis.
- Disproved hypotheses.
- Decisive experiment.
- Actual result.
- Implemented correction.
- Next acceptance gate.

Do not repeat unchanged unsuccessful experiments.

If an investigation method stops producing useful evidence, change the method.

Use targeted differential execution, reference constructor capture, transaction tracing and bounded physical experiments.

After recovering sufficient evidence for a component, implement it immediately.

After implementing it, test it.

After testing it, deploy it.

After deploying it, verify actual hardware behavior.

After verifying it, continue to the next incomplete component.

Do not terminate the session merely because you have produced a useful commit or discovered a promising explanation.

## 20 — ABSOLUTE DEFINITION OF DONE

Every applicable acceptance gate must pass:

- Native kernel transport.
- Complete native receiver initialization.
- Genuine GNSS application response.
- Verified RF subtype.
- Verified RF configuration and calibration.
- Verified CNTIN production configuration.
- Genuine satellite observations.
- Genuine standalone native GNSS fix.
- Working assisted GNSS where supported.
- Working internet positioning.
- Independent provider configuration.
- Global Quick Settings location master.
- Backend privacy enforcement.
- Application permission enforcement.
- Working Nuxel Maps.
- Working GNOME Maps.
- Working Nuxel Weather.
- Persistent location configuration.
- Suspend/resume qualification.
- Reboot qualification.
- Shared MCU coexistence.
- Relevant hardware regression qualification.
- Production packaging.
- Passing regression tests.
- Committed and pushed implementation.
- Updated PR #127.

Distinguish offline verification, deployed implementation, live hardware verification and owner-visible acceptance.

Do not claim 100% completion while applicable acceptance gates remain unresolved.

## 21 — FINAL DELIVERY

Update:

- `pwn-gnss-final-current-state.md`
- `pwn-gnss-final-implementation-plan.md`
- Execution ledger.
- Hardware protocol documentation.
- Native GNSS documentation.
- Production deployment documentation.
- Location configuration documentation.
- PR #127.

Commit and push all reviewed changes to:

`cs/pwn-gnss-final`

Do not merge the PR.

Provide actual evidence for each completed acceptance gate.

Do not request routine owner approval.

Do not stop because an implementation is difficult.

Do not stop because an experiment failed.

Do not stop because an intermediate milestone succeeded.

Continue until every actionable engineering task is complete.

Only pause for an unavoidable physical interaction, unavailable external dependency or genuine hardware safety constraint that cannot be resolved autonomously. Complete all independent work first and state the exact required interaction.

The only permitted full-success declaration is:

# BAMAGEDDON COMPLETE
## NUXEL NATIVE GNSS — 100% OPERATIONAL

NO ANDROID.
NO HACKS.
NO FAKE FIXES.
NO HALF-ASSING.
NO UNNECESSARY DETOURS.

FIX. DEPLOY. VERIFY. CONTINUE.

ACTION ONLY.

WAKE THE BLOODY RECEIVER AND LET THE PENGUIN CONQUER THE SATELLITES.

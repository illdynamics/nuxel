# OPERATION XXXIII — GNSS ABSOLUTE FINAL BAMAGEDDON
## DESTROY THE LAST TWO PROTOCOL BLOQQAHS AND FINISH THE ENTIRE LOCATION STACK

**ACTION ONLY — AUTONOMOUS IMPLEMENTATION — FULL OWNER AUTHORIZATION — NO PREMATURE TERMINATION.**

You are the autonomous implementation and execution agent responsible for completing the entire Nuxel native GNSS and location stack on the Samsung Galaxy S10+ beyond2lte.

Your mission starts from the completed Operation XXXII checkpoint.

Your target is genuine, production-quality, fully functional native GNSS, assisted GNSS, internet positioning, complete location configuration, global privacy enforcement and working applications.

You are not here to produce another investigation report.

You are here to implement, deploy, verify, fix and continue until the entire mission is complete.

Every encountered defect becomes part of this mission.

Do not stop after discovering a root cause.

Do not stop after recovering a protocol.

Do not stop after implementing a serializer.

Do not stop after passing tests.

Do not stop after obtaining the first genuine application response.

Do not stop after obtaining the first satellite fix.

Continue through every remaining acceptance gate.

## 01 — RECOVER THE EXACT CURRENT CHECKPOINT

Worktree:

`~/x/nuxel-pwn-gnss-final`

Branch:

`cs/pwn-gnss-final`

PR:

`#127`

Latest reported checkpoint:

`4b267aa3`

Operation XXXII commits:

- `8a2f4150`
- `58c974fd`
- `7912c45f`
- `34efc54e`
- `275388e0`
- `2cda1c72`
- `4b267aa3`

Read and reconcile:

- `pwn-gnss-final-current-state.md`
- `pwn-gnss-final-implementation-plan.md`
- `bam-gps-nowest-run.log`
- Operation XXXII execution ledger.
- Existing protocol recovery documentation.
- Existing native GNSS implementation.
- Existing reference execution harnesses.
- Existing regression and hardware acceptance tests.

Fetch the latest branch state and inspect concurrent changes.

Verify the actual live handset state.

Do not restart the entire investigation.

Do not rediscover completed work.

## 02 — FULL OWNER AUTHORIZATION

The owner explicitly authorizes all necessary legitimate engineering actions within the scope of completing this mission.

This includes:

- Source inspection and modification.
- Native protocol reverse engineering.
- Isolated execution of owner-provided reference artifacts.
- Implementation of missing functionality.
- Root-cause correction of existing defects.
- Compilation and testing.
- Installation of necessary dependencies.
- Live deployment.
- Necessary service restarts.
- Controlled MCU firmware lifecycle operations.
- Bounded receiver initialization and acquisition experiments.
- Application installation and repair.
- Settings and Quick Settings modification.
- Native location provider configuration.
- Necessary normal reboots.
- Kernel modification and compilation if genuinely required.
- Verified BOOT-only TWRP flashing if genuinely required.
- Safe rollback and recovery.
- Git commits and pushes.
- PR #127 updates.

Do not ask for routine owner approval.

Do not request permission for actions already authorized.

Make engineering decisions autonomously.

Maintain verified recovery access.

Coordinate shared resources with parallel Nuxel agents.

Do not enter Download Mode, use Heimdall or Odin, flash BOOT directly from running Nuxel, or modify unrelated partitions, bootloader, EFS or secure storage.

Physical interactions that cannot be performed autonomously remain legitimate dependencies, but they must not prevent completion of independent engineering work.

## 03 — PRESERVE THE WORKING FOUNDATION

The existing baseline includes:

- Working patched kernel #17.
- CMA256.
- Native kernel RX demultiplexing.
- Bidirectional BBD transport.
- Genuine MCU transport acknowledgements.
- Native firmware loading.
- Verified firmware identity.
- Single shared MCU transport owner.
- Working camera capture.
- Working GPU and display.
- Working accelerometer and gyroscope.
- Working networking and SSH.
- Active orientation and SSP bridge services.
- Zero failed systemd units at the last checkpoint.
- 403 reported Python test passes.
- Passing Node regression suites.

Preserve these accomplishments.

Do not rebuild or reflash the kernel unless new evidence establishes a genuine kernel defect.

Do not disrupt working sensors to obtain GNSS functionality.

The current primary blockers are application protocol and initialization integration, not kernel deployment.

## 04 — START FROM THE OPERATION XXXII BREAKTHROUGH

The following work has already been completed and must be reused.

### Correct production RF protocol

The BCM47752 Pike multi-carrier RF frequency plan uses:

`PikeEswRpcGcmEncImp::esw_gcm_rpc_rf_set_frequency_plan_multi_carr`

Reference address:

`0x4a0d74`

GCM sub-ID:

`0x12`

The previous single-carrier sub-ID `0x01` was not the correct production path.

The multi-carrier serializer is now implemented and tested.

### Recovered RF calibration data

- RF initialization structure: 44 bytes.
- RCCAL structure: 11 bytes.
- Recovered analog-radio APB entry: `(0xe0, 0xef, 0x80)`.
- RF reference clock: 26 MHz.
- CNTIN reference clock: 49.152 MHz.
- RCCAL constant: `0xD0640000`.

Use the existing recovered native implementation.

Verify hardware applicability rather than treating reference constants as live acceptance.

### Existing native implementation

Reuse and extend:

- `esw_rpc_stream.py`
- `nuxel_rf_config.py`
- `nuxel_gnss_init.py`
- `nuxel_gnss_transaction.py`
- `meif_transaction.py`

The initialization orchestration state machine already exists.

Do not replace it unnecessarily.

Complete its missing production transport integration and hardware qualification.

## 05 — BLOQQAH ONE: RECOVER THE EXACT MEIF 0x8002 INITIALIZATION ENVELOPE

This is an immediate priority.

The receiver-parameter DAC records, multi-carrier RF frequency plan and satellite initialization records require a distinct MEIF `0x8002` receiver-parameter/ASIC-data envelope.

The existing get_version envelope is not sufficient.

Investigate the already identified reference functions:

- `GlMeMeifCodec::EncodeData` — `0x48637c`
- `GlMeSrdPacketManager` — `0x495a74`
- `GlMeSrdPacketManager` — `0x4969c8`

Use targeted differential execution of the hash-matched reference implementation.

Capture the actual production initialization envelope.

Recover and verify:

- Message type.
- Header layout.
- Record grouping.
- Payload length semantics.
- Sequence counters.
- Transaction identifiers.
- Message fragmentation.
- Continuation semantics.
- Checksums.
- Byte escaping.
- Reliable transport integration.
- Completion callbacks.
- Application acceptance semantics.
- Error responses.

Verify the relationship between:

- Receiver-parameter DAC records.
- ASIC configuration data.
- Multi-carrier RF configuration.
- CNTIN configuration.
- Satellite initialization records.
- Outer MEIF packet construction.
- BBD reliable transport.

Do not reuse the get_version envelope merely because it produces valid transport acknowledgements.

Do not guess missing fields.

Capture independent reference vectors.

Implement the exact native production serializer immediately.

Add deterministic positive and negative regression tests.

Integrate it into the existing initialization state machine.

Do not stop after recovering or implementing the envelope.

Proceed directly to the second blocker and live integration.

**BAM-MEIF-8002 — THE PRODUCTION INITIALIZATION ENVELOPE IS RECOVERED.**

## 06 — BLOQQAH TWO: GENUINE FIRMWARE NV-RAM RF SUBTYPE

The previous operation established that the RF version is selected through:

`GlMeSrdAsicConfig +0x14`

Constructor sentinel:

`0xff`

The field is populated through firmware NV-RAM initialization.

Relevant reference function:

`Bri_RequestNvRamWord7`

Recover the exact request and response contract.

Determine:

- Request message identity.
- Request serialization.
- Required firmware readiness.
- Correct transaction ordering.
- Response routing.
- Response payload structure.
- Field offsets.
- RF subtype extraction.
- Validity checks.
- Error semantics.
- Transaction correlation.
- Runtime configuration selection.

Distinguish reference-recovered subtype `0x22` from the actual physical handset's runtime subtype.

Do not hardcode the RF subtype.

Do not replace the sentinel with an assumed value.

Do not fabricate an NV-RAM response.

Do not modify persistent firmware NV-RAM or calibration data.

Recover the legitimate read/query transaction and execute it through the existing shared MCU owner.

Obtain the genuine firmware-originated response.

Select the correct native RF configuration based on actual hardware evidence.

Integrate this into the production initialization state machine.

**BAM-NVRAM — GENUINE HARDWARE RF SUBTYPE VERIFIED.**

## 07 — COMPLETE THE PRODUCTION INITIALIZATION LIFECYCLE

With both protocol prerequisites resolved, immediately complete the native receiver initialization.

Verify and implement the exact reference lifecycle involving:

- Firmware readiness.
- NV-RAM RF subtype query.
- SetAsicParams.
- ProgramReceiverParameters.
- Multi-carrier RF frequency plan.
- RCCAL and applicable APB configuration.
- CNTIN production configuration.
- Satellite RPC initialization.
- Application readiness.
- gcm_get_version.

Determine the actual ordering from reference execution.

Do not assume the order above is already hardware-qualified.

Integrate the recovered 271 receiver-parameter records according to their verified production applicability.

Identify mandatory, conditional and mode-specific records.

Do not blindly transmit all records.

Complete:

- Initialization state transitions.
- Firmware generation awareness.
- Transport synchronization.
- Reliable sequence management.
- Transaction correlation.
- Application-level completion.
- Bounded deadlines.
- Retry classification.
- Cancellation.
- Error recovery.
- Safe shutdown.

Preserve single ownership of `/dev/ttyBCM`.

Integrate with the existing SSP bridge.

Maintain working accelerometer and gyroscope functionality.

Do not stop after offline qualification.

Deploy the implementation to the actual handset.

## 08 — LIVE INITIALIZATION AND ROOT-CAUSE CORRECTION

Execute the complete native production initialization sequence on the physical BCM47752.

Capture actual hardware responses.

Verify:

- Firmware readiness.
- Genuine RF subtype.
- Correct receiver-parameter programming.
- RF configuration acceptance.
- Calibration applicability.
- CNTIN production acceptance.
- Satellite RPC initialization.
- Genuine application readiness.

If any stage fails:

1. Identify the first incorrect state transition.
2. Compare the native behavior with the reference implementation.
3. Establish a specific evidence-backed root-cause hypothesis.
4. Perform a decisive experiment.
5. Correct the actual defect.
6. Add regression coverage.
7. Deploy the correction.
8. Verify the corrected behavior.
9. Continue.

Do not repeatedly execute an unchanged failing transaction.

Do not confuse a successful host write with receiver acceptance.

Do not confuse a transport ACK with application completion.

Do not suppress failures.

Do not introduce a temporary workaround to claim success.

**BAM-INITIALIZATION — THE PHYSICAL GNSS RECEIVER IS PROPERLY INITIALIZED.**

## 09 — OBTAIN GENUINE GNSS APPLICATION COMMUNICATION

Obtain a genuine correlated RPC-30/31 application response from the physical receiver.

Verify:

- Correct message routing.
- Correct transaction identity.
- Authentic application payload.
- Application-level completion.
- Valid response semantics.
- Repeatability.
- Concurrent sensor operation.

The firmware-loader ROM/application GetVersion response is not a substitute.

Transport acknowledgements are not a substitute.

Offline replay is not a substitute.

Only actual receiver-originated GNSS application communication satisfies this gate.

If the application response remains absent, continue investigating and correcting the initialization, transport and transaction lifecycle until it works.

**BAM-APPLICATION-PROTOCOL — THE BLOODY GNSS APPLICATION IS ALIVE.**

Continue immediately.

## 10 — COMPLETE CNTIN AND RF HARDWARE QUALIFICATION

Verify the complete production CNTIN transaction.

Previously recovered values include:

- 49152000
- 300
- 1000

Verify their actual meanings, units, field widths, ordering and runtime applicability.

Obtain genuine production transaction acceptance.

Qualify the complete RF configuration using the actual hardware-selected subtype.

Do not treat recovered constants, serialized packets or transport acknowledgements as sufficient hardware qualification.

**BAM-RF-CNTIN — ALL THREE ORIGINAL PROTOCOL BLOQQAHS DESTROYED.**

## 11 — COMPLETE NATIVE SATELLITE ACQUISITION

Implement, deploy and qualify all remaining acquisition lifecycle functionality:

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

Reuse the existing recovered MEIF measurement decoder and native navigation infrastructure.

Resolve any remaining measurement semantics from actual reference evidence.

Do not interpret compact residual fields as absolute pseudoranges without verified reconstruction semantics.

Perform bounded acquisition on the physical handset.

Obtain genuine receiver-originated satellite observations.

**BAM-SATELLITES — NUXEL CAN SEE THE SKY.**

Do not stop.

## 12 — FIRST GENUINE NATIVE GNSS FIX

Integrate actual receiver measurements with the native navigation engine.

Correct any remaining:

- Measurement normalization defects.
- Timing defects.
- Ephemeris integration defects.
- Satellite clock correction defects.
- Reference-frame defects.
- Pseudorange reconstruction defects.
- Solver convergence defects.
- Position validity defects.
- Accuracy estimation defects.

Obtain a genuine physical position solution with:

- Latitude and longitude.
- Altitude when supported.
- Horizontal accuracy.
- Receiver timestamp.
- Fix validity.
- Satellite count.
- Speed and heading when valid.
- Explicit GNSS source provenance.

Verify that the result is geographically plausible and consistent with the handset's actual position.

Test standalone GNSS with network positioning and assistance disabled.

Prove that no network location fallback contributed to the result.

Do not unnecessarily disconnect the remote recovery connection.

Begin at the current handset placement.

If inadequate sky visibility becomes a demonstrated physical limitation after genuine acquisition is operational, complete all independent software and application work before requesting the exact outdoor test required.

Do not use indoor placement as an explanation for unresolved protocol initialization.

**BAM-GNSS-FIRST-FIX — THE PENGUIN FINALLY KNOWS WHERE IT IS.**

Continue immediately.

## 13 — COMPLETE THE PRODUCTION NATIVE LOCATION STACK

Audit and finish all remaining production integration:

- Native GNSS daemon.
- Production initialization lifecycle.
- Shared MCU transport ownership.
- Systemd lifecycle management.
- Native location provider.
- GeoClue integration.
- D-Bus interfaces.
- Application permission enforcement.
- Acquisition leases.
- Concurrent location consumers.
- Source provenance.
- Accuracy and freshness handling.
- Cached location handling.
- Error reporting.
- Service recovery.
- Power management.
- Production packaging.
- Clean-install integration.
- Automatic availability after boot.

Applications must work through ordinary production interfaces.

Do not require diagnostic commands, manually created authorization files or development scripts for ordinary permitted location acquisition.

Integrate legitimate production permission and readiness mechanisms.

Preserve least privilege and fail-closed behavior.

## 14 — COMPLETE ALL GRAPHENEOS-INSPIRED LOCATION SETTINGS

Audit the actual Nuxel Settings implementation and intended GrapheneOS-inspired configuration inventory.

Classify every relevant control as:

- Implemented and live-verified.
- Implemented but unverified.
- Incomplete.
- Missing.
- Technically inapplicable.

Implement and qualify all applicable functionality:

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
- SUPL enablement.
- SUPL server selection.
- Assistance data configuration.
- Assistance download controls.
- PSDS/XTRA or the actual Broadcom-supported equivalent.
- Assistance server selection.
- Privacy-preserving assistance options.
- Location diagnostics.
- Receiver availability.
- Satellite status.
- Acquisition status.
- Persistent provider preferences.

Verify the actual hardware and native software capabilities.

Do not blindly expose Qualcomm-specific features on Broadcom hardware.

Do not expose decorative or nonfunctional switches.

Do not silently enable third-party assistance or positioning services.

Implement real backend enforcement for every exposed control.

Where a feature is genuinely inapplicable, document the technical reason.

## 15 — QUICK SETTINGS: GLOBAL LOCATION OFF MEANS EVERYTHING OFF

The GPS/Location Quick Settings tile must be the authoritative global master switch for the entire system-managed location stack.

It is not a GNSS-only toggle.

Individual Location Settings determine which providers are permitted when the master switch is ON.

When the master switch is OFF:

- Standalone GNSS acquisition stops.
- Assisted GNSS stops.
- Internet positioning stops.
- Wi-Fi positioning stops.
- Cellular positioning stops.
- IP-based system positioning stops.
- Assistance downloads and requests stop.
- Active acquisition leases are revoked.
- Pending requests are cancelled.
- New requests are denied.
- Cached locations cannot be returned as current.
- Late asynchronous results cannot escape the disabled policy.
- GeoClue, D-Bus and native application interfaces enforce the same policy.

Preserve ordinary networking, telephony and unrelated sensors.

Do not erase the user's individual provider preferences.

When the master switch is ON:

- Restore only the providers enabled in Location Settings.
- Respect per-application permissions.
- Start permitted acquisition on demand.
- Synchronize Settings and Quick Settings immediately.

The authoritative effective policy is:

`effective_gnss = master AND gnss_enabled`

`effective_agnss = master AND gnss_enabled AND agnss_enabled`

`effective_network = master AND network_enabled`

Enforce additional individual provider preferences and application permissions.

A-GNSS must not silently enable internet-based positioning.

The global OFF guarantee applies to system-managed location services, not arbitrary independent IP inference by third-party websites or applications.

Verify actual backend behavior, provider activity and request cancellation.

**BAM-PRIVACY — LOCATION OFF MEANS BLOODY OFF.**

## 16 — COMPLETE LOCATION POLICY ACCEPTANCE

Test all applicable combinations of:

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
- Re-enabling the master restores saved preferences.
- Settings and Quick Settings remain synchronized.
- Configuration survives service restart and reboot.

Correct every failure discovered.

## 17 — MAKE ALL LOCATION APPLICATIONS FULLY FUNCTIONAL

Install, repair, configure and qualify the actual visible applications.

### Nuxel Maps

- Visible home launcher icon.
- Normal application launch.
- Working Locate button.
- Genuine current location.
- Correct map position.
- Correct accuracy circle.
- Accurate location source and freshness reporting.
- Proper disabled-location behavior.
- Proper acquisition lease release.

### GNOME Maps

- Install the appropriate native or Flatpak package if necessary.
- Correct packaging, dependency and runtime issues.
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

Open the actual applications on the handset and exercise their real interfaces.

Do not claim application success merely because a backend command returns coordinates.

Test standalone GNSS and internet positioning independently.

**BAM-APPLICATIONS — THE ENTIRE LOCATION STACK IS ACTUALLY USABLE.**

## 18 — RELIABILITY, POWER MANAGEMENT AND PERSISTENCE

Perform genuine production qualification:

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
- Automatic provider availability after boot.
- No unauthorized acquisition while location is disabled.
- Proper power management.
- No unnecessary background receiver activity.

Correct every reproducible defect.

Verify actual live behavior after reboot.

Do not declare persistence based solely on configuration file contents.

## 19 — PROTECT ALL OTHER NUXEL HARDWARE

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

If a GNSS change causes a regression, investigate and correct its root cause before declaring completion.

Do not unnecessarily disturb unrelated subsystems.

## 20 — NO HACKS, NO WORKAROUNDS, NO FALSE SUCCESS

Non-negotiable engineering requirements:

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
- No disabling working hardware to conceal defects.
- No temporary hacks presented as production solutions.
- No suppressing failures to make tests pass.
- No unnecessary kernel rebuilds or flashes.
- No premature completion declarations.

Reference artifacts may be used for isolated, hardware-denied differential execution.

The production implementation must remain native Linux.

Correct defects at their actual root cause.

## 21 — NO MORE PREMATURE SESSION TERMINATION

Operation XXXI stopped after recovering important initialization evidence.

Operation XXXII stopped after implementing substantial RF and initialization infrastructure.

Operation XXXIII must continue beyond these intermediate milestones.

Do not terminate merely because:

- A protocol has been recovered.
- A serializer has been implemented.
- A test suite passes.
- A commit has been pushed.
- A useful report has been written.
- A new blocker has been identified.
- An experiment failed.
- An intermediate milestone succeeded.

Maintain a concise execution ledger containing:

- Current blocker.
- Verified facts.
- Disproved hypotheses.
- Current hypothesis.
- Decisive experiment.
- Actual result.
- Implemented correction.
- Deployment status.
- Next acceptance gate.

Every repeated experiment must have a meaningful changed condition or specific verification purpose.

If an investigation method stops producing useful evidence, change the method.

Do not waste another session repeatedly investigating already disproved hypotheses.

After recovering sufficient evidence, implement immediately.

After implementing, test immediately.

After testing, deploy immediately.

After deploying, verify actual hardware behavior.

After verification, continue to the next incomplete component.

If an unavoidable runtime or context limit approaches, persist a precise executable checkpoint containing the next concrete action, not merely a generic investigation summary.

## 22 — ABSOLUTE DEFINITION OF DONE

Every applicable acceptance gate must pass:

- Working native kernel transport.
- Correct MEIF 0x8002 production envelope.
- Genuine NV-RAM RF subtype response.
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
- Complete applicable GrapheneOS-inspired location settings.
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

Distinguish:

- Source verified.
- Offline tested.
- Built.
- Deployed.
- Live hardware verified.
- Owner-visible acceptance.
- Blocked.
- Not tested.

Do not claim 100% completion while applicable acceptance gates remain unresolved.

## 23 — FINAL DELIVERY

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

Only pause for an unavoidable physical interaction, unavailable external dependency or genuine hardware safety constraint that cannot be resolved autonomously.

Complete every independent actionable task first.

The only permitted full-success declaration is:

# BAMAGEDDON COMPLETE
## NUXEL NATIVE GNSS — 100% OPERATIONAL

NO ANDROID.
NO HACKS.
NO WORKAROUNDS.
NO FAKE FIXES.
NO HALF-ASSING.
NO PREMATURE TERMINATION.

RECOVER.
IMPLEMENT.
DEPLOY.
VERIFY.
FIX.
CONTINUE.

ACTION ONLY.

DESTROY THE FINAL TWO PROTOCOL BLOQQAHS AND LET THE PENGUIN CONQUER THE BLOODY SATELLITES.

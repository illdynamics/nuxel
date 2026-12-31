# OPERATION XLI
# VIVA LA BAMELLITE — SOLAR SATELLITE BNE BOOMIN' BAMHUNTERS
## NUXEL NATIVE GPS/GNSS TOTAL FINALIZATION

ACTION ONLY. EXECUTE IMMEDIATELY.

Finish the complete native GPS/GNSS and system location component of Nuxel on the physical Samsung Galaxy S10+ SM-G975F beyond2lte, from the shared MCU transport through genuine satellite acquisition, positioning, application integration, configuration, privacy, persistence and production packaging.

One mission. One objective. Complete the entire component.

Do not stop at another protocol catalog, successful firmware version response, transport ACK, patch compilation, implementation report or proposed next step.

## 00 — Execution environment and checkpoint

- Repository: illdynamics/nuxel
- Worktree: ~/x/nuxel-pwn-gnss-final
- Branch: cs/pwn-gnss-final
- PR: #127
- Last verified remote checkpoint: 4ba56148716df9ad58716d9883d8646a74903435
- Handset: SM-G975F beyond2lte, Exynos 9820, BCM47752
- Previous SSH endpoint: root@10.11.12.99
- Last reported live kernel: 4.14.253-g73727632c863-dirty #18

Reconcile current HEAD, origin, working-tree changes, handset identity, running kernel, deployed code, firmware generation and concurrent camera work.

Preserve all newer work. Never downgrade to the checkpoint blindly.

Read:

- pwn-gnss-final-current-state.md
- pwn-gnss-final-implementation-plan.md
- evidence/opxl-b/FLASH-SESSION-1.md
- evidence/opxl-b/ROOT-CAUSE-ANALYSIS.md
- evidence/opxl/OPXL-LEDGER.md
- Latest bamalam-gnss-handover-run.log
- Relevant source and tests from commits 741d57cb, 5ec9da87, 15a70491 and 4ba56148.

Maintain a compact Operation XLI execution ledger throughout this mission.

## 01 — Start exactly where Flash stopped

Known physical evidence:

- Native firmware download succeeds.
- WHOAMI 0x55 succeeds.
- Sensor streams remain healthy for minutes without GNSS probes.
- RPC-0 produces genuine RPC-3 responses, including 1 ms replies.
- RPC-1 produces genuine RPC-4 responses, including a 56 ms reply.
- After the answered probe, autonomous RPC-24 notifications occur.
- SSI RX-zero storms follow.
- The sensor bypass stream stalls.
- The watchdog subsequently resets the MCU.
- Kernel patch 0035 prevents the native SSP bridge from being killed.
- Patch 0035 clears the previous sticky EBUSY recovery problem, but initialization can still fail with EIO.
- Timestamp gating did not eliminate the stall.
- Bridge-only non-sensor ACKs did not eliminate the stall.
- Non-reliable probes did not eliminate the stall.
- Changing RPC-0 to RPC-1 did not eliminate the stall.
- Flash restored a healthy instance before stopping.

Do not spend another session repeating E8i, E8j or E9a–E9d unchanged.

The reset is downstream of a reproducible transport failure. Resolve the original failure, not merely its recovery symptoms.

## 02 — OPERATION 0036: COMPLETE THE TRANSPORT CONTRACT

Begin with matched kernel and vendor transport implementation analysis.

Inspect:

- bbd_rpc_lh.c
- bcm_gps_spi.c
- bbd.c
- ssp_bbd.c
- services/nuxel-orientation/nuxel_ssp_bridge.py
- services/nuxel-gnss/src/nuxel_bbd_tl.py
- The matched DTK9 vendor lhd TransportLayer implementation
- Existing native bridge and framing tests

Recover the complete bidirectional TL contract:

- Packet sequence handling.
- Reliable sequence handling.
- Packet ACK versus reliable ACK.
- Reliable NACK and retransmission.
- Duplicate packets.
- Out-of-order packets.
- Sequence wraparound.
- Internal packets.
- IGNORE_SEQID semantics.
- Delayed acknowledgement thresholds.
- Transport generation reset.
- CRC, escaping and length boundaries.
- Sensor and navigation multiplexing.
- Flow control and transmit-window accounting.

The existing kernel parser calculates ACK/NACK flags but reportedly never sends them.

Implement the missing behavior at the correct architectural boundary.

A kernel-side patch 0036 is a candidate, not a predetermined architecture. If forwarding validated acknowledgement intents into the existing userspace transport owner is safer and preserves sequence correctness, implement that approach instead.

MANDATORY:

There must be exactly ONE authoritative outbound sequence allocator and acknowledgement policy.

Do not introduce a second independent TL transmitter or competing sequence domain.

Coordinate kernel and userspace acknowledgement ownership. Never emit duplicate ACKs merely because both layers see the same packet.

The currently deployed _gnss_send_tl_ack() is experimental. Audit it against the reference implementation. In particular:

- It ACKs decoded non-sensor packets.
- It runs before internal-packet filtering.
- It increments the bridge TX sequence.
- It does not reproduce the entire matched receive-window policy.
- Its behavior for RPC-24 frames carrying FLAG_IGNORE_SEQID needs verification.

Do not assume the previous implementation is correct simply because its unit tests pass.

Build golden-vector regression tests for the recovered contract, including duplicate reliable frames, out-of-order frames, NACKs, ACK-only frames, ignored sequence IDs, wraparound, sensor/navigation interleaving and generation changes.

Validate the new transport implementation offline before deployment.

Also verify that the earlier select.poll CPU improvement handles invalid, hung-up and permanently readable file descriptors without busy polling or increased sensor latency.

## 03 — OPERATION RPC-24: COMPLETE THE MISSING TRANSACTION

Resolve the actual meaning of the observed firmware-originated RPC-24 records.

Known observed candidate:

- RPC ID: 0x18
- Flags: 0x280
- Observed first field: 0x00de / 222
- Repeated zero-valued fields
- Strings referencing rpc_engine.cpp and pvt_api_internal.cpp

Matched vendor investigation targets:

- RPC-24 dispatcher around 0x3d364 / 0x3d388
- Indirect callback through [this+0x10].vtable[+24]
- Navigation sender around 0x35ef4 / 0x36198
- Navigation encoder around 0x3dbd4
- 1000-byte chunking path

Trace actual object construction, vtable identity, callback registration, argument provenance and state transitions.

Determine whether RPC-24 is:

- A navigation transaction notification.
- A transmit-window or credit report.
- Diagnostic or assertion output.
- A transaction-completion event.
- Another event with different semantics.

The previous field names and meaning are hypotheses until verified.

Do not blindly echo incoming payloads, fabricate credits, send guessed navigation data or force the firmware into a ready state.

Recover the exact expected AP action from matched evidence.

Implement the native event-driven response path in the shared owner.

Use real captured vectors and hardware-denied reference execution where useful.

Add positive and negative regression tests.

Deploy and execute the first discriminating experiment immediately.

## 04 — ELIMINATE THE SSI DEADLOCK

Instrument the physical receive/transmit path around the first failure.

Capture bounded evidence covering:

- MCU_REQ and MCU_RESP.
- Host request state.
- SSI header and returned RX length.
- SPI transaction completion.
- IRQ enable and interrupt counters.
- TL receive sequence and reliability state.
- ACK/NACK intents and actual transmissions.
- Inbound RPC records.
- Kernel sensor bypass frames.
- Changes in live accelerometer and gyroscope samples.
- Watchdog and MCU reset events.

Determine the first causally relevant divergence from a healthy transaction.

Establish why bcm_ssi_rx receives zero lengths and why the driver repeatedly substitutes 254.

Distinguish:

- Firmware waiting for an AP-side transaction.
- Lost or incorrect flow control.
- SSI framing or receive-length failure.
- IRQ/handshake synchronization.
- Transport ownership conflict.
- Sequence/window corruption.

Implement the evidenced correction.

Do not claim a fix from rate-limited warnings or fewer log messages alone.

Preserve genuine error reporting and recovery.

Any retry/backoff/resynchronization behavior must be bounded and must restore the real protocol state.

Audit patch 0035 for simultaneous reset and bring-up races. Serialize recovery, preserve transport ownership, and avoid unnecessary power-cycling of a healthy MCU.

## 05 — HARDWARE BAM 1: SUSTAINED BIDIRECTIONAL COMMUNICATION

Deploy the corrected implementation through a coordinated, rollback-protected procedure.

First establish an idle healthy MCU baseline.

Then perform bounded, evidence-driven RPC exchanges using verified requests.

Acceptance:

- Genuine correlated responses.
- Repeated exchanges across multiple minutes.
- Stable MCU generation.
- No recurring SSI RX-zero storm.
- No transport-owner death.
- No unexpected watchdog reset.
- Fresh changing accelerometer and gyroscope data throughout.
- Normalized CPU consumption.
- Correct transport ACK and reliability accounting.

Do not proceed on the assumption that one successful RPC-3 response means the transport works.

Announce:

BAM 1 — STABLE NATIVE MCU TRANSPORT

Only when sustained live evidence establishes it.

Continue immediately.

## 06 — HARDWARE BAM 2: BRI/MEIF AND RF INITIALIZATION

Use the previously recovered native GNSS protocol infrastructure.

Recover and execute the exact production startup sequence, including:

- Flow control.
- Hardware identity.
- Firmware patch and retention state.
- Application activation.
- BRI GetOutOfLegacy.
- Verified read-only NV-RAM word-7 request.
- RF subtype determination.
- ASIC readiness.
- Receiver parameter programming.
- SAT/DR initialization.
- Clock and time synchronization.
- Receiver subscriptions and acquisition configuration.

Use the actual appropriate RPC endpoint and startup window.

Resolve the outstanding EXT_LNA and Pike RF-profile mapping from the handset's genuine response and matched configuration.

Do not guess RF subtype or mutate calibration data.

Complete the previously recovered lifecycle:

- 16-entry dispatch model.
- 12-detail event switch.
- Verified readiness-mask transitions.
- 271-record initialization boundaries.
- Verified inner sequence handling.
- Maximum 1000-byte chunk boundaries.
- Start, stop, cancel and retry behavior.
- Firmware-generation invalidation.
- Shared MCU lease ownership.

Require genuine BRI/MEIF application responses, not just acknowledgement of transport delivery.

Announce:

BAM 2 — NATIVE GNSS RECEIVER INITIALIZED

Continue immediately.

## 07 — HARDWARE BAM 3: SATELLITE FIRST LIGHT

Start real satellite acquisition through the native receiver implementation.

Attempt indoors initially.

Capture genuine firmware-originated:

- Satellite identifiers.
- Constellation.
- Signal strength / C/N0.
- Search and tracking state.
- Receiver time.
- Measurement epochs.
- Navigation data.
- Ephemerides.
- Satellites used in the solution.

Complete outstanding measurement decoding and normalization using captured real data.

Do not interpret compact residual fields as absolute pseudoranges without proof.

Do not infer satellite visibility or tracking from a firmware version, transport ACK, capability table, expected constellation or location-provider output.

If outdoor sky access is genuinely required:

- Prepare a persistent unattended acquisition recorder.
- Ensure it survives SSH loss.
- Verify recording and timestamps.
- Continue independent application and configuration acceptance work.
- Request physical placement only when unavoidable.

Announce:

BAM 3 — GENUINE SATELLITE FIRST LIGHT

Record actual satellite IDs and signal evidence.

Continue immediately.

## 08 — HARDWARE BAM 4: FIRST REAL NUXEL SATELLITE FIX

Integrate the existing native single-point-positioning solver with validated live observations.

Alternatively, use a proven firmware-originated position solution if supported and correctly decoded.

The existing solver was independently compared against RTKLIB reference results at sub-metre agreement on recorded reference data. That is not handset accuracy.

Validate real handset operation separately.

Record:

- Number of observed satellites.
- Number used in solution.
- Position validity.
- Estimated accuracy.
- Measurement and fix age.
- Time to first fix.
- Update cadence.
- Cold and warm starts.
- Signal-loss detection.
- Signal reacquisition.

Cross-check solver inputs and outputs, reject invalid observations, unhealthy ephemerides, stale epochs and poor geometry.

Perform standalone GNSS acquisition with network positioning and assistance disabled.

Prove the location does not originate from GeoClue IP fallback, Wi-Fi, cell estimation, cached positions, assistance coordinates or replayed fixtures.

Announce:

BAM 4 — FIRST GENUINE NUXEL GPS FIX

Continue immediately.

## 09 — COMPLETE THE NATIVE LOCATION PROVIDER

Finish production service integration.

The native GNSS service must:

- Start acquisition when an authorized client requests it.
- Publish valid satellite observations and fresh fixes.
- Expose truthful source provenance.
- Report degraded, searching, tracking, fixing and unavailable states.
- Maintain reference-counted acquisition leases.
- Support multiple concurrent clients.
- Cancel outstanding work promptly.
- Stop acquisition when no authorized demand remains.
- Recover correctly after MCU reset, firmware reload, service restart and suspend.
- Never publish stale or synthetic results as current hardware fixes.

Integrate correctly with:

- Nuxel bridge.
- Native location API.
- GeoClue.
- Permission daemon.
- Desktop portal.
- Native GTK applications.
- Flatpak applications.
- Nuxel PWA applications.

Maintain least privilege and fail-closed behavior.

## 10 — FINALIZE ALL LOCATION SETTINGS

Complete the intended GrapheneOS-inspired source-control model in Nuxel Settings.

Recover the four intended controls from the existing implementation plan rather than inventing unrelated options.

The resulting settings must distinctly control:

- Standalone GNSS.
- Assisted GNSS.
- Supported network-backed location.
- Additional supported location/assistance method from the existing design.

Where SUPL and predictive assistance are separate capabilities, expose and wire them accurately according to the agreed settings model.

Verify actual backend behavior for every visible control.

Distinguish Wi-Fi positioning, cellular positioning and IP fallback. Do not claim availability of an unsupported provider.

Assisted GNSS must use genuine supported assistance endpoints and data.

Verify assistance expiry and cancellation.

Persist independent preferences.

Master OFF must:

- Cancel active GNSS acquisition.
- Revoke active location leases.
- Disable system-managed network location.
- Stop assistance downloads.
- Block stale cached coordinate delivery.
- Deny new system location requests.
- Prevent delayed callbacks from reactivating location.
- Remain effective across service restarts and reboot.

Master ON must restore only previously selected and supported sources.

Support the no-method-selected configuration without falling back silently to an unwanted provider.

Preserve ordinary internet connectivity, manual map browsing and manual weather-city selection.

## 11 — FINALIZE QUICK SETTINGS

The GPS/Location Quick Settings tile must be fully operational.

Physically exercise the actual rendered interface.

- Tap: master location toggle.
- Long press: open Location settings.
- Long press must not accidentally toggle the setting.
- OFF and ON visuals must reflect the effective backend policy.
- Source selections must be preserved.
- Location state must survive launcher restart and reboot.

Verify backend events and UI state together.

Use safe existing persistent input and bounded compositor capture methods.

Do not treat a FIFO write or unchanged screenshot as successful interaction.

## 12 — NUXEL MAPS, GNOME MAPS AND WEATHER TOTAL ACCEPTANCE

Test the actual installed applications on the handset.

### Nuxel Maps

- Real GNSS-only positioning.
- Network-only positioning.
- Visible location marker.
- Correct source attribution.
- Accuracy circle.
- Recenter behavior.
- Fresh position updates.
- Real movement when available.
- Source switching.
- Permission grant/deny/revoke.
- Immediate removal of live tracking status following master OFF.
- Manual browsing while location is disabled.

### GNOME Maps

- Launch the actual application.
- Confirm native consent and portal behavior.
- Receive the verified location provider output.
- Demonstrate a visible current location.
- Verify accuracy and position freshness.
- Verify denial and revocation.
- Preserve least-privilege graphics access.
- Do not use blanket sandbox bypasses.

### Weather

- Automatic forecast based on the authorized source.
- Explicit distinction between location acquisition and forecast retrieval.
- Manual location/city selection while location is disabled.
- Permission revocation.
- Correct stale-data behavior.

Test at least one independent supported native or Flatpak location client.

Announce:

APP BAM — NATIVE GNSS WORKING THROUGH THE COMPLETE APPLICATION STACK

Continue immediately.

## 13 — PRIVACY, PERSISTENCE AND RESILIENCE

Preserve the previous delegate-revocation correction.

Prove:

- Multiple concurrent authorized clients.
- Independent read/manage capability behavior.
- Revocation of the complete permission family.
- Re-grant behavior.
- Master OFF across all system-managed clients.
- No leaked cached coordinates.
- No delayed unauthorized coordinate delivery.
- Independent source-policy persistence.
- Rapid toggle sequences.
- No-method mode.
- Cancellation and restart.
- Suspend/resume.
- Normal reboot with master ON.
- Normal reboot with master OFF.
- Offline standalone acquisition.
- Assisted acquisition separately.
- Warm and cold acquisition.
- Signal-loss recovery.

Distinguish operating-system-managed location privacy from location inference performed independently by external services.

No exaggerated privacy guarantees.

## 14 — HARDWARE COEXISTENCE AND PERFORMANCE

Preserve all working Nuxel hardware.

Coordinate with CAMALAM and the camera worktree.

Do not blindly overwrite camera kernel changes, device trees, CMA settings or boot infrastructure.

Verify:

- All previously working camera interfaces remain available.
- Accelerometer.
- Gyroscope.
- Auto-rotation.
- Wi-Fi and mobile networking.
- Audio.
- Display and compositor.
- Suspend/resume where supported.
- GNSS with concurrent sensor demand.
- GNSS with concurrent camera activity.
- Stable CPU consumption.
- No interrupt or SPI logging storm.
- No continuously pinned SSP bridge core.
- No runaway raw capture files.
- Correct idle lease release and power behavior.

Measure sustained idle and active behavior.

Correct any regressions introduced by Operation XLI.

## 15 — FULL 36-GATE ACCEPTANCE MATRIX

Maintain the original A01–A36 matrix. Use the original definitions where more specific than the following checklist.

A01 — Verified serialization and wire format.
A02 — Actual handset RF subtype.
A03 — ASIC/RF initialization.
A04 — Genuine correlated GNSS application reply.
A05 — Live acquisition.
A06 — Genuine satellite observations.
A07 — Fresh satellite-derived position.
A08 — Repeated fresh position updates.

A09 — Standalone offline GNSS.
A10 — Genuine assisted GNSS.
A11 — Independent network positioning.
A12 — Correct source provenance.
A13 — GeoClue integration.
A14 — Native location bridge.
A15 — Permission enforcement.
A16 — Master OFF.
A17 — Master ON.
A18 — Independent preference persistence.

A19 — GrapheneOS-inspired Location settings.
A20 — Real Nuxel Maps acceptance.
A21 — Real GNOME Maps acceptance.
A22 — Real Weather acceptance.
A23 — Concurrent clients.
A24 — Cancel/restart.
A25 — Cold start.
A26 — Warm start.
A27 — Signal-loss/reacquisition.
A28 — Physical movement.

A29 — Suspend/resume.
A30 — Service restart.
A31 — Normal reboot.
A32 — Master-OFF boot privacy.
A33 — Idle-power acceptance.
A34 — Shared SSP and sensors.
A35 — Camera and unrelated subsystem regression.
A36 — Reproducible production packaging.

Every gate must contain:

- PASS, FAIL, BLOCKED or UNTESTED.
- Exact evidence reference.
- Relevant deployed commit/hash.
- Actual result.
- Remaining corrective action, if any.

Unit tests alone must never pass a live hardware gate.

## 16 — EXECUTION AUTHORITY

The owner authorizes all necessary scoped source modifications, dependencies, native compilation, deployment, SSH/ADB, service restarts, normal reboot, verified TWRP flashing, rollback, scoped commits and pushes.

Prefer userspace deployment or incremental builds where technically justified.

For kernel work:

- Verify actual target identity.
- Reconcile concurrent camera changes.
- Preserve existing kernel configuration and working hardware support.
- Verify boot partition mapping independently.
- Verify power and available storage.
- Preserve a known-good off-device rollback image.
- Validate boot image structure and compatibility.
- Verify recovery availability.
- Use the established verified deployment procedure.
- Do not improvise an unverified raw boot-partition write.

If the owner is away and physical recovery is unavailable, do not risk an unrecoverable unattended boot failure.

Prepare everything offline first, complete all independent achievable tasks, and request only the genuinely unavoidable physical action.

No user-data wipe, EFS modifications or weakening of security.

No Android userspace dependencies in the production GNSS stack.

## 17 — PRODUCTION PACKAGING AND FINAL REPOSITORY STATE

Every successful change must exist in tracked source and packaging.

No handset-only fixes.

- Reconcile package manifests.
- Reconcile services and systemd units.
- Include validated required kernel patches.
- Ensure deterministic installation and upgrade behavior.
- Run relevant native, Python and JavaScript regression suites.
- Verify deployed hashes.
- Remove temporary overrides.
- Restore intended owner policy.
- Clean up experimental background processes and capture buffers.
- Preserve redacted evidence.
- Commit and push scoped fixes to cs/pwn-gnss-final.
- Update PR #127 with truthful completion status.

Do not merge into main without the owner's explicit merge approval.

## 18 — NO PREMATURE VICTORY

Do not voluntarily terminate with an executable next step remaining.

A completed experiment is not a completed mission.

A compiled patch is not a hardware fix.

A successful RPC is not satellite acquisition.

A network-derived position is not a GPS fix.

A passing fixture is not a live application test.

If one track is blocked, complete every independent achievable track.

If an external usage or physical-access limit genuinely prevents continuation, leave a durable checkpoint containing:

- Exact current state.
- Last successful experiment.
- Last failed experiment.
- Deployed hashes.
- Handset health.
- Outstanding acceptance gates.
- Exact next executable action.

Do not produce repeated lengthy summaries during implementation. Preserve context for actual engineering.

Only declare FULL BAMAGEDDON when every original acceptance gate passes.

FINAL SUCCESS STATE:

NATIVE_GNSS_FULLY_FUNCTIONAL

REAL SATELLITES.
REAL POSITION.
REAL APPLICATIONS.
REAL PRIVACY.
REAL PERSISTENCE.
ZERO ANDROID USERSPACE DEPENDENCIES.

VIVA LA BAMELLITE.

BEGIN WITH OPERATION 0036 AND THE RPC-24 CALLBACK CONTRACT NOW.

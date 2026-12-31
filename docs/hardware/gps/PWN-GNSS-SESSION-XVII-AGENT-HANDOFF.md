# PWN GNSS FINAL — Session XVII execution handoff

**Baseline:** `cs/pwn-gnss-final` at `1198f37bfc6239661fd0734254549664bb520850` (2026-12-16).
**PR:** #127, draft, base `main`. At handoff the branch is 54 commits ahead and 2 commits behind `main`; it is diverged. Reconcile those two base commits deliberately after inspecting their changes. Do not force-push, reset, merge to main, release, or flash a boot image.
**Target:** Samsung Galaxy S10+ SM-G975F / beyond2lte / Exynos 9820, Nuxel native Fedora-based userspace, zero Android/Bionic userspace dependencies.

## Mission — stop doing preparation-only work; obtain a real GNSS fix and finish product acceptance

The previous Session XVI checkpoint added shared-owner lease/queue state, MEIF framing/demultiplex hooks, a fail-closed verified-command gate, stricter observation reconstruction, and a Unicorn harness boundary. Reported tests: 133 orientation/MCU tests and SSP runtime Makefile checks passed. The handset was reported with bridge PID 36719, firmware_loaded=true, and fresh accel/gyro. **No GNSS acquisition command was sent. No genuine handset fix exists.** Do not describe the branch as complete based on synthetic fixtures, reverse-engineered symbols, or offline solver tests.

The functional estimate at this baseline is approximately **70% end-to-end**. This is an engineering estimate, not a measured metric. Raise it only when each acceptance gate below has evidence. Offline protocol preparation is advanced; receiver acquisition, real position, native provider integration and reboot/app acceptance remain the critical path.

## Non-negotiable safety and architecture

1. Read the full GNSS results, next-gates, transaction serializer, MEIF protocol/measurement/codec docs, current-state notes, and the complete SSP shared-owner implementation before editing.
2. Keep exactly one owner of `/dev/ttyBCM` and the shared BCM47752 MCU lifecycle. The sensor supervisor remains the transport owner. GNSS must use the shared-owner lease/command queue; it must never open the tty, race the sensor process, or independently manipulate the shared rail.
3. Preserve working accelerometer/gyro/orientation. Do not power-cycle the MCU, read reset-on-read factory sysfs attributes, use `nuxel_bringup`, synthesize `ESW:READY`, bypass the kernel handshake, or run unbounded retries.
4. Before any live transaction, verify device identity, current boot ID/kernel, current sensor owner PID and lease, firmware-generation token, rail state, rollback/recovery path, and that the owner is healthy. Use the existing owner-mediated bounded trial and record exact authorization/scope in the run log. If the required approval is absent or the owner is unhealthy, stop and continue with offline analysis only.
5. No TWRP, boot/kernel/partition flash, firmware persistence modification, main merge, version bump, or release without separate explicit approval and a demonstrated need. The MCU firmware is RAM-resident; a reboot/power loss invalidates its generation.
6. Keep coordinates, SSIDs, device identifiers, credentials, and other personal data out of committed logs. Do not commit proprietary vendor binaries or owner-local extracted artifacts.

## Work order A — make the receiver acquire real data

### A1. Reconcile Session XVI against actual source and handset
- Verify the live branch head and clean working tree; fast-forward from origin.
- Inspect the two commits by which `main` advanced. Determine whether they touch SSP owner, GNSS, GeoClue, Settings, QS, packaging or tests. Integrate without losing the feature work; preserve a reviewable merge/rebase history.
- Confirm the deployed bridge/owner code hashes correspond to this exact branch. Confirm there is one tty owner, a stable firmware-generation token, `firmware_loaded`, and fresh sensor data before starting.
- Re-run all host suites from the complete checkout. Do not rely solely on test counts recorded in documentation.

### A2. Finish the real receiver transaction contract
- Resume from `PWN-GNSS-TRANSACTION-SERIALIZER.md` and Session XVI's Unicorn harness. Recover the concrete `Program*` transaction payload values and ordering, not just function names or a synthetic call path.
- Establish exact acquisition start/stop, receiver configuration, search parameters, aiding/assistance behavior, ACK/NACK and sequence semantics. Compare serialized bytes against the matched vendor implementation under Unicorn where possible.
- Do not infer wire ordering from `CreateMeJob` call order. Record branch predicates, concrete arguments, vtable slots and exact encoded frames. Any unresolved field stays explicitly unknown.
- Trace ordinary MEIF `0x000B` measurements and `0x000C` data/ephemeris through the shared owner. Recover receiver time, satellite transmit time, integer code-phase ambiguity, constellation/week/TOW and ephemeris validity. The compact 17-bit residual is not absolute pseudorange and must never be treated as such.
- Prove clock/ambiguity reconstruction with independent vectors. Feed only validated observations to the native solver. Use known-answer RINEX/reference datasets to validate the solver separately; do not confuse those tests with a handset fix.
- If the current adapter cannot produce physically valid absolute pseudorange and satellite states from actual receiver frames, identify the exact missing field/transaction and continue targeted reverse engineering. Do not manufacture a PVT record or use PositionBlob as a general fix shortcut.

### A3. Run one bounded owner-mediated live acquisition
- Only after A1/A2 and the required explicit scoped owner approval: perform a bounded initialization/acquisition while the shared sensor supervisor remains sole transport owner.
- Capture raw, timestamped, bounded MEIF frames and ACK/NACK/transaction events through the owner. Never dump unbounded traffic. Record firmware generation, boot ID, receiver configuration, and sensor health.
- Test outdoors with open sky. Capture multiple epochs, satellites and ephemerides; require a stable receiver-originated solution with plausible accuracy, clock/residual checks and monotonically fresh timestamps.
- Compare the result against an independent reference (e.g. RTKLIB on matching observation data) and physically plausible handset location. Verify the fix changes consistently after moving the phone. Clearly label any reference-data or replay test as offline.
- If no fix, stop at the first failing boundary and preserve diagnostics. Do not repeatedly reset/reflash the device.

## Work order B — production service and source policy

### B1. Native GNSS provider
- Implement a persistent native receiver service that acquires/relinquishes a GNSS lease through the shared owner, supports cancellation, bounded retries/backoff and firmware-generation invalidation, and publishes only validated satellite-derived fixes.
- Publish through the supported GeoClue/D-Bus/portal path so native GTK and Flatpak clients use the same permission and provenance enforcement. Do not ship or depend on Android GNSS HAL, Bionic, Android framework, or stock Android userspace.
- Expose truthful states: Disabled, Starting, Searching, Fix, Stale, Unavailable, Error. Include source provenance, timestamp, accuracy, satellite/observation diagnostics where appropriate. Never label IP/Wi-Fi as GNSS.
- On firmware loss, owner death, suspend/resume, stale epoch or failed transaction, cancel leases and invalidate GNSS fixes; do not serve stale coordinates.

### B2. Settings page: separate source controls
- Keep a master Location switch and independent Satellite/GNSS and Internet/network location switches. Add Assisted GNSS only if assistance is actually implemented and independently enforceable.
- Add Wi-Fi positioning, IP positioning and cellular/network positioning only where GeoClue/provider support exists and each can be independently enabled, disabled and verified. **Mobile data connectivity is not itself cell-tower positioning.**
- Add constellation choices (GPS, GLONASS, Galileo, BeiDou) or accuracy/power modes only if the receiver and service really support the control and its readback. Do not render aspirational/inert toggles.
- Preserve each source preference when another source is switched. Master OFF overrides all, revokes leases and clears all published location. GNSS OFF stops satellite acquisition and clears satellite fixes but preserves network preference and ordinary Internet connectivity. Network-location OFF must not break map tiles, downloads or weather forecasts.
- Make the page display persisted intent separately from effective provider configuration and live receiver state. Fail closed if policy enforcement is not acknowledged. Preserve unsaved edits and avoid stale polling overwriting user changes.

### B3. GPS Quick Setting tile
- ON must request GNSS through the canonical policy/native lifecycle; it must not bypass owner safety or independently power the shared rail.
- OFF must cancel GNSS acquisition, release the GNSS lease, invalidate satellite fixes and prevent GNSS publication. It must not turn off network positioning or disrupt sensor leases.
- Master Location OFF remains authoritative. GPS tile state must be read back from the canonical backend, not optimistic UI-only state.
- Test rapid ON/OFF toggles, toggle during acquisition, owner restart, settings/tile synchronization, stale cache invalidation and re-enabling after firmware generation changes.

### B4. Persistence and provider enforcement
- Audit image packaging, systemd unit dependencies/presets, helper ownership/modes, GeoClue config precedence, service restart completion and permission revocation for native and Flatpak clients.
- Distinguish a queued restart from a completed restart and effective runtime enforcement. Check daemon state and client behavior, not just config file readback.
- Ensure settings persist across reboot while runtime leases and firmware generation correctly reset. No stale fix may survive reboot.
- Keep one canonical policy; remove any remaining competing GPS rail writers. Never give the unprivileged bridge broad write access to system config.

## Work order C — acceptance on the actual handset

Do not mark this complete until every applicable test is recorded with exact build, boot ID, source state and evidence:

1. Install/launch **GNOME Maps** through Nuxel Software (Flatpak `org.gnome.Maps` if available) and use its actual current-location action. Also launch and test **Nuxel Maps** using its actual Locate action. Test Nuxel Weather as a network-location consumer where applicable.
2. In both Maps apps, prove a fresh satellite-origin fix, visible accuracy/age/provenance, repeated fixes and sensible movement after physically moving the phone. Do not accept IP-derived coordinates as GNSS.
3. GNSS-only: disable network location and assistance; disable Internet connectivity after maps are loaded; verify a genuine standalone satellite fix. If assisted-only hardware behavior prevents this, report that honestly and do not claim standalone mode.
4. Network-only: GNSS OFF, network ON; verify approximate network location is available and explicitly labeled network/IP/Wi-Fi, with no satellite fix or GNSS lease.
5. All-off: master OFF; verify both sources disabled, no active lease, no coordinate publication, and no stale location in either Maps app.
6. GNSS OFF while network ON: satellite updates stop and satellite fix is invalidated while network location remains functional. Toggle GNSS ON and verify a new receiver-originated fix.
7. Revoke and restore app permissions; verify both native and Flatpak client behavior and no permission bypass.
8. Test no-sky/search timeout, receiver error, service crash/recovery, owner restart, suspend/resume, sensor/orientation concurrency and normal network/Weather regressions.
9. Perform controlled reboots with GNSS enabled, GNSS disabled/network enabled, and master location disabled. After each boot verify persisted user preferences, correct runtime service/lease state, no stale coordinates, and reacquisition only when enabled.
10. Verify the system survives repeated GNSS toggles and at least three controlled reboots without losing sensor functionality. Record all results. Do not reboot casually; coordinate with the owner and preserve remote recovery.

## Required tests and evidence
- Run `pytest -q services/nuxel-orientation/tests`.
- Run `make -C tools/s10plus/ssp-runtime OUT=/tmp/nuxel-ssp-helpers check`.
- Run `make -C tools/s10plus/ssp-native OUT=/tmp/ssp-offline all check` where applicable.
- Run all GNSS, bridge, policy, GeoClue, Maps integration and Nuxel UI Node suites, including the GPS Quick Setting tests. Add regression tests for every discovered failure.
- Build/package the actual Fedora image/app artifacts and verify source-to-installed parity. A source test is not a handset test; a service-active status is not a fix.
- Record evidence in `docs/hardware/gps/PWN-GNSS-FINAL-RESULTS.md`, update current-state and next-gates docs, and keep a gate table with PASS / FAIL / BLOCKED / NOT TESTED plus evidence references.

## Completion definition
The feature is complete only when: a real BCM47752 acquisition yields a validated satellite-derived fix; the native provider exposes it to both GNOME Maps and Nuxel Maps with correct provenance and permissions; network and GNSS controls are independent; the GPS Quick Setting performs real ON/OFF lifecycle control; source preferences persist and runtime state recovers correctly over three controlled reboots; no stale/fake fixes appear; sensor/rotation/network/Weather regressions pass; and the PR contains reproducible evidence.

Do not spend another session adding only symbol inventories, synthetic fixtures, or status prose. The next meaningful milestone is a real, owner-mediated acquisition trace and first handset fix. If blocked, name the exact unresolved transaction/field or safety prerequisite, attach the bounded evidence, and stop.

# Operation XL — Satellite Finisher Punisher BAMALAM

Finish native Nuxel GNSS and the location experience on the physical Galaxy S10+ SM-G975F beyond2lte. Execute immediately in ~/x/nuxel-pwn-gnss-final on cs/pwn-gnss-final, PR #127. Previous SSH target root@10.11.12.99. Verify identity before changes. Reconcile HEAD, local changes, deployed versions and the newest ledger against Operation XXXIX commits 58637f41, 5fdd7c6c, fd5957a4 and b5dfb933. Preserve newer work and camera hooks. Continue through deployment and live verification for every achievable task.

## 1. Start at the first missing BRI startup event

Carry forward the successful master-OFF reboot test, network-only fresh GeoClue fix, two-client OFF denial with no cached coordinates, and scoped delegate revocation. Original GNSS-only policy was restored. Inspect current effective policy and respect newer owner changes. Record a durable backup before any test change and restore it after tests. Keep test overrides bounded across interruptions. Never bypass master OFF.

The last experiment sent four stuffed BRI records (13, 16, 9, 9 bytes) raw via reliable RPC-30 through the shared SSP owner using --nvram-send --seq 320. Four transport ACKs, 40 incoming bytes, zero drops and zero application replies. The subtype is unknown. The native BRI startup sequence was not exercised. Do not spend the run resending those records unchanged or repeating the parameter dump.

Read the newest state and plan sections, lifecycle model, nuxel_gnss_nvram.py, shared-owner routing and matched DTK9 analysis. First prove what happens below the BRI sender. Trace GetOutOfLegacy (0x489a54) through the 0x48e330 e0-stuffer, [this+136].vtable[+40], the actual transport binding and matching inbound callback. Establish whether raw RPC-30 is correct for this firmware and operating mode. A serializer match and delivery ACK alone cannot establish the endpoint. Check whether BRI belongs before patch load, after it, or is implemented inside the existing loader. Avoid replaying loader or clock operations on a running shared MCU.

Capture bounded pre-filter RX from before an authorized clean startup with the single shared owner. Coordinate with camera and sensors. Compare expected versus actual order for flow control, HW version, patch/retention, ASIC readiness, clocks, application activation and subscriptions. Identify which events are locally generated, already consumed by the loader, or expected from firmware. Prove the first missing transition and select the earliest read-only operation with a known response. Derive request, expected reply, timing, event handler and preconditions from matched evidence. Implement, test, deploy and execute that transition in its correct window. Reconcile boot ID, firmware generation and sequence state through reloads. No second transport reader.

Record one hypothesis, changed variable, expected observation and actual result per experiment. Compare raw input, framing, reliability, RPC demux, unstuffing, reassembly, decoder, callbacks and client delivery. If no reply appears, isolate endpoint, firmware state or RX loss with a discriminating experiment. If raw bytes arrive, follow them to the earliest discard. If transport remains ACK-only, change the experiment. Never infer satellite reception from transport.

## 2. Establish two-way communication and native readiness

When prerequisites are met, run the verified read-only word-7 path, checking parsers 0x487b00 and 0x48e4b0 against observed framing, length and correlation. Establish actual RF subtype and table selection. Never guess subtype, write calibration or force readiness. Distinguish lower-layer BRI responses from decoded GNSS application replies. Award BAM 1 only for a genuine correlated GNSS application reply. Check the actual expected channel before assuming RPC-31.

Implement the remaining event-driven lifecycle from the existing 16-entry dispatch model and 12-detail switch. Map observed callbacks to mask 0x52 plus 0x400 or the verified config exception. Verify RF and DR settings, the 70-slot Pike SAT 6/6 aid/control candidate, and the actual production ordering. Preserve the 271-record boundaries, u16 inner sequence, 1000-byte chunk limit, firmware generation resets and native shared owner. Exercise the corrected startup on hardware. Ensure GNSS holds its own lease, releases it on idle and recovers after reload. Investigate sustained SSP busy polling if observed. Preserve other consumers.

## 3. Complete live UI work immediately after the first targeted experiment

Use the persistent ydotool device or supported compositor input, verify active output geometry and physically exercise the top-edge Quick Settings panel. The previous FIFO quick-settings command left the frame hash unchanged. Check /run/nuxel-home.state and rendered UI alongside backend events. Avoid short-lived nuxel-touch-inject devices that wedged Phoc. Bound screencopy attempts because nuxel-wl-snapshot previously stalled on an EGL fence. Prefer independent UI state evidence when capture fails. Prove tap, long press to Location, no inadvertent toggle on long press, and restoration of selected sources. Repair UI defects in tracked code and on device. Do not repeat the fixed delegate bug investigation unless tests regress.

## 4. Acquire and qualify satellites

Continue directly through receiver ready, start, search, tracking, live satellite IDs, signal strength, navigation data, time, measurements and a valid fresh solution. Use genuine hardware positions or validated native calculations from live measurements. Record satellite count, used satellites, time to first fix, update cadence, accuracy, age and signal loss/reacquisition. Verify standalone GNSS with network positioning and assistance disabled. Test assisted operation separately, proving actual assistance use and expiry. Distinguish offline GNSS from a disconnected SSH session. Keep a working management channel.

Try indoors first. If open sky or movement is genuinely required, arm an unattended local recorder that survives SSH loss, verify it is recording and give the owner one concise movement instruction. Continue independent work. Do not attribute missing application replies to poor sky access. Never promote network, cached or replayed coordinates into satellite evidence.

## 5. Finish independent app and privacy gates in the same run

APP BAM 1 is established. GeoClue returned a fresh network_wifi IP fallback for org.nuxel.Maps with 25,000 m reported accuracy. Backend master OFF and permission denial were exercised. GNOME Maps 51.3 launched. Live graphical and persistence gates remain open. Use the live UI pass in section 3 to verify these gates. Use waits for remaining app work.

- Verify actual Quick Settings tap and long press into Location. OFF cancels GNSS, assistance, network/Wi-Fi/cell/IP providers, active leases, subscriptions and delayed replies. Block cached coordinate delivery and automatic reactivation across bridge, GeoClue, portal and native clients. Preserve normal internet, manual map browsing and manual city selection. ON restores only selected sources. Verify no-method mode, rapid toggles, multiple clients, service restart, suspend and both reboot states. Scope claims to system-managed location.
- Preserve the deployed delegate-revoke fix. Verify a read denial preserves management access, canonical revocation clears the family and re-grant behaves correctly. Prioritize ON-state reboot and suspend/resume. Recheck OFF boot if affected by changes.
- Audit intended GrapheneOS-inspired settings against official upstream documentation, project requirements and hardware capabilities. Recover the actual four intended options. Wire each exposed control to real backend behavior. Cover standalone GNSS, A-GNSS, supported SUPL and predictive assistance, network provider selection, Wi-Fi, cellular, IP fallback and per-app permissions. Verify assistance downloads stop when disabled. Use supported endpoints. Explain genuine platform limitations honestly.
- Exercise Nuxel Maps visibly with network-only mode and later GNSS-only mode. Verify marker, accuracy circle, recentering, movement, freshness, source switching, denial and immediate removal of live status on OFF. Verify GNOME Maps consent, portal and rendering with least-privilege graphics access. Verify Weather automatic forecast and manual city mode. Preserve permission prompts. Capture redacted evidence.

## 6. Execution authority and completion

Owner authorizes scoped source and package fixes, dependencies, root SSH/ADB, deployment, service restarts, normal reboot, TWRP and verified flashing if technically necessary, rollback, scoped commits and pushes to this branch. No repeated permission questions. Prefer userspace deployment while supported by evidence. Coordinate with camera work before shared service changes or reboot. Verify target, power, partition mapping, recovery identity, image compatibility and off-device rollback before flashing. Preserve the current camera/CMA and unrelated fixes. Download Mode is distinct from TWRP. Never wipe user data, alter EFS, weaken security or blindly repeat a failed flash.

Keep production native GNU/Linux with zero Android userspace dependencies. Reproduce fixes in tracked source and packaging. Maintain a compact durable ledger after each experiment with boot ID, deployed hashes, policy to restore, results, evidence paths and next executable command. Avoid huge log dumps and repeated context. Save progress before long tests. If an external limit interrupts execution, the next run must resume without guessing what changed.

Retain the Operation XXXVIII A01–A36 matrix. Mark PASS only with appropriate evidence. Report hardware and app progress separately. Announce decoded reply, initialized receiver, real satellites, fresh fix, visible Maps tracking and verified privacy as they occur. Continue after each milestone. Run regression checks, verify deployed builds and clean up temporary overrides. Commit and push scoped fixes, update PR #127 and redact all personal data.

Do not voluntarily end with an executable next step. If one track blocks, finish every other achievable gate. Report FULL BAM only after all 36 pass. Otherwise identify the exact external dependency, last evidence, unresolved gates and handset state.

## 7. Completion checklist if the prior matrix is unavailable

A01–A08 in order — serialization, handset RF subtype, ASIC/RF initialization, correlated GNSS reply, acquisition, satellite observations, satellite position, fresh repeated updates.
A09–A18 — standalone offline GNSS, assisted GNSS, independent network positioning, source attribution, GeoClue, bridge, permissions, master OFF, master ON, preference persistence.
A19–A28 — GrapheneOS-inspired settings, Nuxel Maps, GNOME Maps, Weather, concurrent clients, cancel/restart, cold start, warm start, signal reacquisition, movement.
A29–A36 — suspend/resume, service restart, normal reboot, OFF boot privacy, idle power, shared SSP/sensors, camera and unrelated regressions, reproducible packaging.

For each record PASS, FAIL, BLOCKED or UNTESTED with relevant evidence. Report hardware and app results separately. Begin with BRI startup tracing now.


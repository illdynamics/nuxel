# OPERATION PWN GNSS FINAL XVII — FIRST REAL FIX

We are continuing Nuxel PR #127.

Repository: `github.com/illdynamics/nuxel`  
Branch: `cs/pwn-gnss-final`  
Baseline: `52bd78ab85ea15ee6b06bde03c60a707ec1e1b5d`  
Device: Samsung Galaxy S10+ SM-G975F / beyond2lte / Exynos 9820.

**Read and follow this document first:**

`docs/hardware/gps/PWN-GNSS-SESSION-XVII-AGENT-HANDOFF.md`

This is not another research-only session. The mission is to turn the current implementation into a working, persistent, genuinely satellite-based GNSS feature.

## Primary objective

Obtain a genuine receiver-originated GNSS fix on the actual handset, publish it through the native Nuxel location stack, and prove that both GNOME Maps and Nuxel Maps can use it.

Then finish the GPS Quick Setting, independent Location Settings, source enforcement, and reboot persistence.

## Mandatory priorities

1. Reconcile the current branch with the two commits missing from main. Preserve the existing work and inspect conflicts carefully.
2. Verify the shared BCM47752 MCU owner, firmware generation, and sensor health. Keep exactly one `/dev/ttyBCM` owner. GNSS must use the shared-owner lease and command queue.
3. Finish the real MEIF acquisition transaction, including actual receiver configuration, search parameters, start/stop, ACK/NACK, clock, ambiguity, measurement and ephemeris handling.
4. Obtain a real outdoor handset acquisition using the existing supervised owner architecture and appropriately scoped hardware authorization. Capture bounded, timestamped evidence.
5. Produce validated satellite observations and a genuine native position solution. Do not substitute IP location, synthetic frames, test RINEX data or fabricated coordinates.
6. Implement and integrate the persistent native GNSS provider through GeoClue/D-Bus/portals. No Android userspace, Bionic, Android HAL or framework dependencies.
7. Make the GPS Quick Setting perform real GNSS ON/OFF lifecycle control:
   - ON requests GNSS through the canonical backend.
   - OFF cancels acquisition, releases the GNSS lease and invalidates satellite fixes.
   - OFF must preserve network location and sensor ownership.
   - The tile must reflect backend readback.
8. Complete Location Settings:
   - Master Location.
   - Independent satellite/GNSS location.
   - Independent Internet/network location.
   - Assisted GNSS only if genuinely implemented.
   - Wi-Fi, IP and cellular positioning only when separately supported and enforceable.
   - Additional constellation or accuracy controls only when the hardware and service actually support them.
9. Test GNOME Maps installed through Nuxel Software and Nuxel Maps independently, using their real current-location actions. Test Weather and network-location behavior as well.
10. Verify GNSS-only, network-only, all-off, permissions, movement, no-sky behavior, suspend/resume and three controlled reboot modes.

## Strict rules

- No second `/dev/ttyBCM` owner.
- No fake GNSS fix or network-derived coordinate presented as satellite location.
- No synthetic `ESW:READY`, speculative reset, unbounded retry or unsafe rail manipulation.
- Preserve the working accelerometer, gyroscope and orientation stack.
- No TWRP, kernel/boot/partition flash or firmware persistence change without separate explicit approval and a demonstrated requirement.
- Do not merge to main, release or bump the version.
- Do not commit proprietary firmware or private location data.
- Do not spend the session merely adding symbols, documentation or synthetic fixtures.

## Required delivery

Implement and test the missing functionality, add regression coverage, build/package the native components, and update the live results and acceptance matrix.

Push the completed work to `cs/pwn-gnss-final` and update PR #127.

Report:

- Exact final commit SHA.
- Tests actually executed and their results.
- Actual handset acquisition evidence.
- GNSS fix provenance, freshness and accuracy.
- GNOME Maps test results.
- Nuxel Maps test results.
- GPS Quick Setting ON/OFF results.
- Independent Settings source-switch results.
- Three reboot-persistence results.
- Remaining blockers, if any.

**Completion means a real satellite-derived fix works in both Maps applications, the controls genuinely operate the receiver, and the system stays working after reboot.**

If blocked, identify the exact unresolved transaction, missing measurement field or hardware prerequisite. Do not claim completion prematurely.

BAM-o-meter target: a real, persistent satellite fix. No simulated penguin GPS.


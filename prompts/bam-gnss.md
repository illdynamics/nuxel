# OPERATION XXVIII — BREAK THE BLOODY TRANSPORT

ACTION ONLY. AUTONOMOUS IMPLEMENTATION.

Repository: illdynamics/nuxel

Branch: cs/pwn-gnss-final

PR: #127

Worktree: ~/x/nuxel-pwn-gnss-final

Last reported commit: 5dfe3028.

Fetch and preserve newer work.

Your immediate mission is to implement actual bidirectional native GNSS communication with the BCM47752 receiver through the existing shared MCU owner.

Previous sessions repeatedly identified the blocker without implementing the solution.

DO NOT REPEAT THIS.

Do not spend this session modifying documentation, renaming commands, preparing outdoor tests, redesigning Settings or reviewing already completed serializers.

## Execute immediately

1. Inspect `services/nuxel-orientation/nuxel_ssp_bridge.py`, specifically `_drain_gnss_ipc`, `send_verified_meif` and `process_meif_rx`.

2. Recover the exact version-query RPC/MEIF/TL wire envelope using the existing matched DTK9 reference artifacts and ARM64 reference harness.

3. Trace `esw_gcm_rpc_get_version` at `0x498d70` beyond the Add-record boundary into the actual transaction serialization and transport emission path.

4. Capture independently verified complete request bytes through hardware-denied reference execution.

5. Recover the corresponding version-response envelope, transaction correlation, callback dispatch and response field semantics.

6. Implement the native shared-owner bidirectional request/reply transport. Replace the refusal stub with a qualified transmission path, retaining fail-closed behavior for unsupported or unverified operations.

7. Implement and test framing, sequence handling, transport ACK, application response, timeout, cancellation, stale-response rejection, firmware-generation validation and lease enforcement.

8. Build and execute applicable regression tests.

9. Verify exclusive hardware coordination, prepare rollback, deploy the qualified userspace implementation and restart only the necessary service.

10. Send the verified version request through the existing authoritative MCU owner.

11. Capture the genuine receiver response.

12. Decode the actual runtime RF subtype and version fields.

13. Use these genuine runtime values to resolve production RF configuration, CNTIN serialization and remaining initialization ordering.

14. Continue directly into real acquisition and capture genuine satellite observations if the verified protocol permits.

## Authorization

The owner explicitly authorizes autonomous implementation, qualified native userspace deployment, targeted service restarts, supported receiver commands, bounded acquisition attempts, diagnostic authorization lifecycle and safe rollback.

The handset remains indoors. The owner reports adequate GPS reception at its current placement.

No outdoor testing. No relocation. No routine confirmation requests.

Check actual exclusive hardware ownership before mutation. If another agent owns the hardware, continue offline implementation until exclusive access is available.

Preserve exactly one ttyBCM owner.

Preserve sensors and auto-rotation.

No TWRP, kernel flashing, speculative resets, persistent calibration mutation or destructive operations.

No Android userspace dependencies.

No guessed protocol bytes.

No fabricated receiver responses.

## Execution rules

When a technical blocker is discovered, investigate and implement its solution.

When a reference harness stops at an abstraction boundary, extend the harness to the next boundary.

When a test fails, fix the implementation.

When an approach fails, execute an alternative approach.

Do not terminate after identifying the same known blocker.

Do not substitute documentation for implementation.

Do not commit another documentation-only checkpoint while executable implementation work remains.

Maintain a persistent execution ledger and commit meaningful code changes.

## Mandatory milestone

Obtain a genuine, correlated BCM47752 version response through the native shared-owner transport.

Only after genuine verification emit:

**BAM-TRANSPORT: THE BLOODY PENGUIN IS FINALLY TALKING TO THE RECEIVER.**

Then immediately continue with RF, CNTIN, production initialization and genuine indoor acquisition.

Commit and push verified changes to the existing feature branch.

START WITH A TOOL CALL.

ACTION ONLY.

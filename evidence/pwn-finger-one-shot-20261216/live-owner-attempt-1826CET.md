# Owner-authorized attempt — 2026-12-16 18:26 CET

Checkpoint: `cs/pwn-finger-breakthrough`, HEAD `a3c0ad8a`. No preparation or regression suite repeated. No code deployment, credential reset, counter modification, or reboot performed in this session.

## Runtime and admission

- Device had booted at approximately 18:20 CET before this session's actions. Runtime active, zero service restarts; property core reported both TEE daemons Ready.
- Deployed fingerprint_provider.py and native_tee_backend.py hashes matched the checkpoint.
- Authenticated Settings recognition-status initially reported idle, active=false, stopped=false. Native session health checks reported READY. These checks do not prove cooldown expiry.
- EFS and the runtime bind started read-only. Existing secure enrollment marker and 58-byte mode-0600 Gatekeeper handle present. Production unlock disabled; fallback failures=0, locked_until=0.
- Prior cooldown deadline had elapsed, but natural expiry was explicitly unconfirmed pending genuine authentication. The earlier handoff's assertion that expiry had been confirmed was not justified.
- Owner explicitly authorized the existing 600-second storage window. Opened at 18:24:04 CET under transient unit nuxel-fp-owner-window-20261216-1824.service, with independent ExecStopPost cleanup. Both EFS views confirmed rw.
- An admission timer removed the operation marker after 150 seconds, reserving storage time for in-flight work. The native path's configured timeouts total 300 seconds (two 30-second readiness probes, 60-second pre-enroll, 90-second Gatekeeper, 90-second identify), within the remaining storage lifetime for timely admission. These are userspace bounds, not a guarantee of interruptible kernel operations.
- Owner invited at 18:24:10 CET to enter the existing credential privately exactly once, with 120 seconds to act. Read-only recognition-status monitor remained active. No credential supplied by the agent.

## Authoritative result

At 18:26:02 CET recognition-status changed to active=true, stage=authorization.
At 18:26:04 CET it changed to active=false, stopped=true:

```text
stage=gatekeeper_verification_failed
detail=gk_verify failed result=0xffff0000 origin=4
```

Secure-world kernel trace for this invocation:

```text
[368.047683] SW> gatekeeper [ERR] (gk_check_throttle:79) timeout-diff = 33569995
[368.047703] SW> gatekeeper [ERR] (gk_ver_curr_pwd:87) throttle remaining_time = 33569995
```

This is a genuine throttle: about 9h 19m 30s remaining as reported at the attempt. Authentication did not succeed. The trace does not establish whether the supplied credential was correct, because throttling precedes credential comparison. No fingerprint recognition was started or qualified.

Do not treat the earlier 12:07/12:30 CET deadline as proof of expiry. The reason its projection differed from this live result remains unresolved. Do not promise another wall-clock expiry, restart the bridge to clear its guard, or reboot/retry around this result.

## Cleanup and preserved state

- No fp-tool or gk-tool remained running after rejection.
- Window unit stopped at 18:26:16 CET; both mounts confirmed ro, nosuid,nodev,noexec. Marker absent. The unit's exit=1 is its shell TERM trap during requested shutdown; ExecStopPost completed and read-only mounts were independently verified.
- Recognition guard remains stopped=true; no additional credential attempt was made.
- Gatekeeper operation token absent. Production unlock remains false.
- Credential handle remains 58 bytes, 0600, mtime 2026-12-15 02:08:40 CET. Enrollment marker remains 274 bytes, 0600, mtime 2026-12-15 03:59:43 CET.
- PIN/pattern fallback remains mode=pattern, failures=0, locked_until=0. Runtime remains active with zero restarts.
- Production secure unlocking is additionally unqualified: the checkpoint's security_provider.unlock_biometric deliberately returns secure_provider_unavailable. A genuine diagnostic match alone would not justify enabling production unlocking.

Next owner action must respect the unresolved throttle and previous-failure guard. No reset, bypass, automatic retry, re-enrollment, or TWRP is authorized as a remedy.

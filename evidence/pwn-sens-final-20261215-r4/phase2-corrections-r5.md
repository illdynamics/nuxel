# PWN-SENS-FINAL R5 — Phase 2 recovery-gap corrections (mock resources only)

Date: 2026-12-15 (Europe/Amsterdam)
Branch: cs/pwn-sens-final (PR #128)
Hosts: MacBook (workstation) + Nuxel handset via ZeroTier SSH (authoritative Linux).

## What was corrected vs R4

The R4 local edits (uncommitted) introduced an ownership lease but left five
specific defects that the R5 qualify_trial_recovery.py checks exposed. Each is
now corrected and independently tested on mock resources (never real sysfs):

1. Recovery lease was discarded after failed cleanup. The supervisor now keeps
   the lease whenever rail restoration OR process-group termination fails, and
   logs "recovery lease retained (cleanup incomplete)". Only a fully successful
   cleanup removes the lease.

2. A pending recovery lease did not block a new trial. The supervisor now
   refuses (exit 2, rail untouched) when an invocation-specific pending lease
   for THE SAME rail exists in the SAME boot, so a subsequent trial cannot
   silently overwrite or preempt an incomplete cleanup.

3. The guard only validated boot_id + rail, not the specific invocation. The
   guard now requires an invocation-specific lease (nonce + pid present), pins
   the expected nonce via GUARD_NONCE, and refuses (NO_ACTION) when the owning
   supervisor pid is still alive (i.e. a subsequent owner is running), when the
   nonce mismatches (stale same-boot lease), or when the pid is missing/invalid.

4. The guard did not restore BBD pass-through. It now writes "BBD:PassThru=0"
   via GUARD_CONTROL after a valid rail restore, and preserves the lease + exits
   74 when either rail or pass-through restoration fails.

5. ROM identity regression merely duplicated its predicate. It now calls
   rom_identity_exit_for_w0() — the SINGLE function main() uses for the S1/S2
   ROM phase — so it exercises the real production decision path.

## systemd deadline qualification (corrected)

- Service type changed from Type=oneshot to Type=exec, so RuntimeMaxSec is a
  genuine runtime deadline rather than a no-op on a oneshot that stops
  immediately after start.
- Qualification sets supervisor DEADLINE_SECS=120 (deliberately LONGER) against
  RuntimeMaxSec=6, and proves the systemd deadline fires FIRST, with
  Result=timeout, main process status 143, and an empty cgroup — even for an
  unresponsive supervisor and a stuck child.
- Detached descendants are spawned with setsid (a truly separate session/process
  group) and reaped by KillMode=control-group.
- External SIGKILL/SIGTERM trigger the ExecStopPost guard and rail restore.
- Preflight refusal (initial rail nonzero) NEVER zeroes the rail.

## Authoritative test results (handset, systemd 258)

| Suite | Result |
|---|---|
| qualify_trial_recovery.py (2) | PASS |
| test_trial_watchdog.py (8) | PASS |
| test_trial_watchdog_lease.py (2) | PASS (SIGKILL lease-remains now runs with live /proc boot_id) |
| test_trial_guard.sh (10 + sub-checks) | PASS (FAIL=0) |
| test_trial_systemd.sh | PASS (FAIL=0) incl. deadline-result-timeout |
| SSH session loss (mock, Mac-orchestrated) | PASS (rail restored, lease CLEAN, cgroup empty after severing disposable SSH) |

## Deployed (reversible) artifacts

- /usr/libexec/nuxel/nuxel_bbd_flash  sha256 eb836cc4… (w0 decision refactored)
- /usr/libexec/nuxel/nuxel_bbd_trial_watchdog.py sha256 5ecc98f1…
- /usr/libexec/nuxel/nuxel_bbd_trial_guard.sh sha256 a11b6bc6…
- Prior binaries preserved as *.bak-r5-pre-identitypath-* / *.bak-r5-*.

No physical hardware action was taken in this phase. Unit is NOT enabled at
boot; ExecStart remains a no-op placeholder until a specific authorized run.

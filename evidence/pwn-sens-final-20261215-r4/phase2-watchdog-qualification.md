# PWN-SENS-FINAL R4 — Phase 2 watchdog & systemd/cgroup qualification

Date: 2026-12-15 (Europe/Amsterdam)
Branch: cs/pwn-sens-final (PR #128) HEAD 49c024c7 + local watchdog hardening (uncommitted)
Hosts: MacBook (workstation), Nuxel handset via ZeroTier SSH (authoritative Linux).

## Scope

Replaced R3 shell watchdog internals with the R4 Python supervisor, added an
ownership lease + independent systemd ExecStopPost guard, and qualified the
complete containment/cleanup matrix on disposable mock rail files ONLY.
No physical hardware action was taken. Fedora VM was skipped (flaky); its
Linux-specific checks were performed directly on Nuxel instead. Fedora-host
tests are NOT marked as passed.

## New/updated artifacts

- tools/s10plus/ssp-native/nuxel_bbd_trial_watchdog.py — supervisor; now writes
  an atomic ownership lease (boot_id, rail, nonce, pid) BEFORE energizing the
  rail and removes it AFTER restoration. Not an independent recovery authority.
- tools/s10plus/ssp-native/nuxel_bbd_trial_guard.sh — independent ExecStopPost
  guard. Restores rail to "0" ONLY when a valid lease proves this trial claimed
  it. Never writes "1"; never touches vdd_mcu_1p8. Ownership-gated refusal.
- tools/s10plus/ssp-native/nuxel-bbd-trial-guard.service — bounded systemd unit:
  KillMode=control-group, RuntimeMaxSec, TimeoutStopSec, Restart=no,
  ExecStopPost=guard. NOT enabled at boot; ExecStart set per authorized run.
- tests/test_trial_watchdog_lease.py — lease lifecycle regression.
- tests/test_trial_guard.sh — guard ownership-gating regression (6 cases).
- tests/test_trial_systemd.sh — on-device systemd containment harness.

## Workstation results (macOS)

| Suite | Result |
|---|---|
| test_trial_watchdog.py (8) | PASS |
| test_trial_watchdog_lease.py | 1 PASS, 1 SKIP (no /proc boot_id; covered on device) |
| tests/test_trial_guard.sh | T1,T2 PASS; T3-T6 SKIP (no live boot_id on host) |
| make -C tools/s10plus/ssp-native clean check | PASS (native C + watchdog + lease + guard) |
| git diff --check | clean |

## Handset results (authoritative Linux, systemd 258)

| Suite | Result |
|---|---|
| unittest test_trial_watchdog + test_trial_watchdog_lease | 10 PASS (incl. lease-remains-on-SIGKILL, guard-restores) |
| tests/test_trial_guard.sh | 6/6 PASS |
| tests/test_trial_systemd.sh (systemd-run mock rail) | see matrix |

### Systemd/cgroup containment matrix (mock rail, FAIL=0)

| Scenario | Result |
|---|---|
| Wrapper SIGKILL -> rail 0 | PASS |
| Wrapper SIGTERM (terminal loss/SSH drop) -> rail 0 | PASS |
| Wrapper SIGINT (Ctrl-C) -> rail 0 | PASS |
| Detached descendant killed (KillMode=control-group) | PASS |
| Deadline expiry (RuntimeMaxSec, stuck child) -> rail 0 | PASS |
| Preflight refusal: nonzero initial rail NOT zeroed | PASS |

## Conclusion

Independent recovery is PROVEN on disposable mock resources: the ExecStopPost
guard survives a supervisor SIGKILL and restores the rail via the surviving
lease, while never altering another owner's rail on preflight refusal. The
Python supervisor alone cannot recover if killed; the systemd guardian closes
that gap. Qualification for physical S1 is now GREEN at the containment layer.
Real hardware trial remains separately owner-authorized and NOT run.

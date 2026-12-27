# BOOTAGEDDON — systemd unit verification evidence

Collected inside a genuine Linux (Fedora 43 aarch64, kernel 6.x, systemd 258)
guest under QEMU — the same systemd major the phone runs (258.11-1.fc43).

Tool: `systemd-analyze verify --man=no <unit>`, one unit at a time, against
the canonical `services/**` unit files from this branch.  Executables that
only exist on the phone are stubbed with `/bin/true` inside the guest; the
remaining diagnostics below are therefore real unit-file findings.

| file | meaning |
| --- | --- |
| `vm-identity.txt` | kernel / systemd version / date of the guest |
| `systemd-verify-raw.txt` | verify output with a stock unit set (no stub executables) |
| `systemd-verify-with-stubs.txt` | verify output with the phone-only executables stubbed |
| `systemd-verify-after-fixes.txt` | the four units changed by this mission, re-verified |
| `systemd-verify-final.txt` | final full pass, `UNITS_WITH_VERIFY_DIAGNOSTICS=0` |

## Findings that were acted on

1. `nuxel-bootmode-oneshot.service`: `ExecStartPre=` was inside `[Unit]` and
   was silently ignored (`Unknown key 'ExecStartPre' in section [Unit]`).
   Moved into `[Service]`; the unit is now clean.
2. `nuxel-bridge.service`: `SystemCallFilter=@system-service @dbus` — `@dbus`
   is not a systemd syscall group (`Unknown system call group, ignoring:
   @dbus`).  The filter was already `@system-service`-only in effect; the
   invalid token is removed so the intent is explicit.
3. `nuxel-bridge.service` / `nuxel-notifications.service`:
   `RestartMaxDelaySec=30` without `RestartSteps=` (`Service has
   RestartMaxDelaySec= but no RestartSteps= setting. Ignoring.`).
   `RestartSteps=5` added so the restart backoff is actually honoured.

Not claimed: physical systemd boot behaviour on the handset (that belongs to
the physical finisher).

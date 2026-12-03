# PERF-04 — Remove permission-daemon reverse ordering cycle — Final Report

Branch: `cs/perf04-systemd-dep-graph`
PR: https://github.com/illdynamics/nuxel/pull/72
Base: `b337154d92844e7090a8514440cf8d7f8bf359fb` (main, v0.9.13-beta, PERF-03 merged)
Final candidate head: `7f2845204e9fdc2cbeb96b8a8c9c165b59cb6d49`

## Root cause (fixed)

`nuxel-permd.service` declared both `After=nuxel-bridge.service` and
`Before=nuxel-portal.service`, while the repository also declares
`nuxel-portal.service` before `nuxel-bridge.service`. Together these formed a
three-node ordering cycle:

```
nuxel-permd.service ──After──▶ nuxel-bridge.service ──After──▶ nuxel-portal.service ──Before──▶ nuxel-permd.service
```

On the device (Fedora 43 / systemd 258.11) this is a real, live boot-time
defect: at every boot systemd reported
`Found ordering cycle … Job nuxel-portal.service/start deleted to break ordering cycle`,
so `nuxel-portal.service` never actually started from its boot transaction (it
ended `inactive (dead)` after boot). The permission daemon starts its local
grant-store HTTP listener (`127.0.0.1:8765`) independently of the bridge, so
the reverse `After=nuxel-bridge.service` edge is unnecessary.

The fix removes only that one `After=` entry. `After=dbus.service`,
`Before=nuxel-portal.service`, and `Wants=nuxel-bridge.service` are preserved
(`Wants` pulls a unit in without imposing ordering). No service settings,
account, sandbox, grant policy, install stanza, audio command, timer schedule
or enablement changed. `Type=simple` is not a readiness guarantee; endpoint and
grant/deny behavior were validated independently.

## Files changed (runtime)

One unit file (plus the source-ordering regression test, the README, a build
dependency fix, and this report).

| Repository path | Target path | Base SHA-256 | Candidate SHA-256 |
|---|---|---|---|
| `shell/nuxel-shell/nuxel-permissions/systemd/nuxel-permd.service` | `/etc/systemd/system/nuxel-permd.service` | `d9894edc7a939b00beca37d5d731e2befa093d8dc66a23b1687624efa67e32dc` | `a5aea3675fe160bbe06211a07ece5a0d5b8a5e057cccca1d9c5014cd12edec0f` |

Both ABOX units are byte-for-byte unchanged from base
(`git diff --exit-code base..HEAD` on
`services/nuxel-s10/systemd/nuxel-abox-firmware-reload.{service,timer}` → 0).
The initial candidate that explored a timer ordering change was rejected after
native verify disproved a mandatory `timers.target` barrier, and was restored
exactly.

## Offline acceptance

- `node tests/perf04/test_dependency_graph.js` → **17/17 PASS** (base modeled
  cycle witness present, candidate zero; reintroducing the reverse edge
  re-detects the cycle; standard `timers.target` is not a fabricated barrier).
- `python3 tools/s10plus/a33/verify-service-graph.py` → reports 7 pre-existing
  `nuxel-console.service` ownership problems (FAIL) that reproduce identically
  on base; its selected 17-unit list excludes permd by design and is out of
  PERF-04 scope (documented in README).
- `python3 tools/s10plus/a33/tests/test-service-graph.py` → mutation suite
  passes; the "repository itself is green" check reports the same pre-existing
  console-ownership verdict as base (not a PERF-04 regression).
- `python3 tests/perf02/test_lock_state.py` → **4 OK**; `node
  tests/perf02/test_lock_state.js` → **PASS**; `node
  tests/perf03/test_mode_startup.js` → **23 PASS**; `python3
  tests/v086/test_lock_security.py` → **6 OK**.

## Build dependency fix

The release CI failed before this mission at
`services/nuxel-incoming-call/incoming-call-watch.c:29: fatal error: gio/gio.h:
No such file or directory` (missing `gio-2.0.pc` / `libpulse-simple.pc` in the
Fedora host build container). Added `glib2-devel pulseaudio-libs-devel` to the
`dnf install` in `images/s10plus/build-phone-rootfs-inside-fedora.sh`. This is
the only build change; it does not alter the installed phone unit set.

## Device evidence (systemd 258.11-1.fc43, kernel 4.14.253)

Baseline `systemd-analyze verify` on the three units → **rc=1** with
`Found ordering cycle …` and `Requested transaction contains an unfixable cyclic
ordering dependency`. The boot journal independently showed the cycle being
broken by deleting `nuxel-portal.service/start`.

Candidate `systemd-analyze verify` (staged `.service` and effective installed
unit) → **rc=0**, no cycle. `verify multi-user.target` → **no cycle**. Two
consecutive candidate boots both show no ordering-cycle diagnostics in the
journal.

Functional acceptance after candidate boot:

| Check | Result |
|---|---|
| `systemctl is-system-running` | `running` |
| `systemctl --failed` | 0 units |
| `nuxel-permd.service` | active (running), listener 127.0.0.1:8765 |
| `nuxel-portal.service` | **active (running)** (was inactive/dead on baseline) |
| `nuxel-bridge.service` | active (running) |
| `nuxel-consent-agent.service` | active |
| `nuxel-http-bridge.service` | active |
| permd `GET /api/v1/health` | `{"status":"ok", …}` |
| permd `GET /api/v1/apps` | `{"apps":[]}` (fail-closed read) |
| permd `POST` without token | HTTP 403 (writes correctly fail-closed) |
| ABOX reload timer/service | unchanged, `active elapsed` (normal oneshot) |

Ordering edge comparison (effective `systemctl show`):

- Base permd `After=` → `… nuxel-bridge.service …` (reverse edge present)
- Candidate permd `After=` → `… dbus-daemon.service … basic.target` (reverse
  edge removed); `Before=nuxel-portal.service` and `Wants=nuxel-bridge.service`
  preserved.

## Boot timing

Baseline: `1min 14.877s` total (`4.647s` kernel + `1min 10.230s` userspace).
Two candidate boots: `1min 14.303s` and `1min 14.756s`. The critical chain is
dominated by `nuxel-abox-keepawake.service` (~53.8s) plus the audio-session
chain, which are unrelated to this change.

**Boot improvement: no measurable difference.** The cycle was already being
broken at runtime by systemd deleting the portal job, so removing the redundant
reverse edge does not shorten the (keepawake-dominated) critical path. The real,
demonstrated benefit is **functional**: `nuxel-portal.service` now starts from
its boot transaction instead of having its start job deleted on every boot.

## Rollback

Protected on-device backup at a unique `/var/lib/nuxel/live-deploy/perf04-*`
path; original SHA-256 `d9894edc…` verified twice against the base blob. Rollback
is a hash-verified atomic restore of that exact file followed by
`systemctl daemon-reload`. Enablement (`enabled`), drop-ins
(`/usr/lib/systemd/system/service.d/10-timeout-abort.conf` for permd) and the
separate `nuxel-bridge.service.d/20-fast-stop.conf` were left untouched. No
credentials, lock state, firmware, radio, audio route or unrelated service was
modified.

## Boundaries preserved

No change to later PERF-05/06 scopes (modem initialization, broader parallel
boot). No drop-in layered on top of ordering lists; the canonical
`/etc/systemd/system/nuxel-permd.service` was replaced only after comparing the
installed blob (byte-identical to base) against the candidate. No broad release
deployment, package reinstall, `dnf upgrade`, D-Bus/network/audio/Wayland restart,
or cache/log clearing was performed.

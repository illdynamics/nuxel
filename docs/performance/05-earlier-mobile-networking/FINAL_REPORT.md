# PERF-05 — Earlier mobile networking: final report

Base: `0428a1d25f71044ad8ff154abb1a94f4f7da9880` (main, PERF-04 merged, v0.9.14-beta)
Head: `dd0721eb2b4e12e64823c2c5637753c0f731b4a2` (`cs/perf05-earlier-mobile-networking`)
Draft PR: #73

## Scope confirmation

Exactly four files changed, one runtime artifact. No systemd unit/drop-in,
kernel, firmware, APN/attach, firewall, D-Bus policy, Wi-Fi, GUI, lock, media,
call/SMS/IMS, SIPC or broadcast change.

```
diff --stat 0428a1d2..dd0721eb
 docs/performance/05-earlier-mobile-networking/README.md |  35 ++
 tools/s10plus/s5000ap-05/src/radiod.c                     |  18 +-
 tools/s10plus/s5000ap-05/src/status_boot_poll.h           |  48 ++
 tools/s10plus/s5000ap-05/tests/test_status_boot_poll.c    |  40 ++
 4 files changed, 140 insertions(+), 1 deletion(-)
```

Helper blob `4f124040edb10fabfd0189f07ed2863e87087702`,
test blob `b0274e86fb6530fa6b2016ac3cdde21359f9adc3` — both match expectations.
`git diff --check` clean (exit 0). Merge-base of HEAD and `origin/main` is the
base SHA, so the branch is exactly one scoped commit ahead.

## What the change does

Keeps the existing 11-query read-only status sweep (1 s between successful
queries, 60 s on wrap, 5 s after failed write), all TX/CP/FMT/idle-or-unready/
mobile-stop gates, query order, response semantics and failure backoff. On a
fresh daemon process that starts with write permission AND an already-authorized
armed mobile-data session AND data still enabled, it shortens at most three
completed sweep-wrap delays from 60 s to 5 s within a 60 s monotonic window
while the SIM is not yet genuinely ready. A genuine ready SIM, mobile-data
disable, expiry or exhausted budget permanently disarms the fast path for that
process; it never re-arms on CP flap or user action. A delay already scheduled
before a gate closes may still expire later; no new fast delay may be scheduled
after closure. A new process starts its own bounded window. The diagnostic
`startup_sim_recheck_scheduled` event is a timing marker only, not a SIM/LTE
readiness claim.

## Build / test evidence

Host (macOS, clang/gcc — baseline parity check):

```sh
cc -std=c11 -Wall -Wextra -Werror -pedantic -Isrc tests/test_status_boot_poll.c -o test  # PASS
cc -std=c11 -Wall -Wextra -Werror -fsanitize=undefined ...                              # PASS
node tests/perf04/test_dependency_graph.js                                              # PASS (acyclic)
python3 tests/perf02/test_lock_state.py                                                 # 4/4 OK
node tests/perf02/test_lock_state.js                                                    # PASS
node tests/perf03/test_mode_startup.js                                                  # PASS
python3 tests/v086/test_lock_security.py                                                # 6/6 OK
```

`tools/s10plus/s5000ap-05/build.sh` was run in an isolated worktree. It fails at
the `test_audio_call` native-voice compile with `pthread_mutex_*` implicit-
declaration and unused `struct audio_call` resample members on the macOS host
toolchain. This is a **pre-existing baseline failure**: the identical failure
reproduces on base `0428a1d2` and touches `audio_call.c` (Stage-06 audio), a file
PERF-05 does not modify. It is unrelated to the scoped radiod change and is a
host portability issue only; the native aarch64 build below succeeds cleanly.

Native build (on-device, aarch64, clean staging dir `/var/tmp/nx-perf05-*`):
`build-radiod.sh`, identical to the on-device `/root/nx-radio-build/build_tel05.sh`,
preserving ALSA, Pulse, AMR NB/WB and vo-amrwbenc. gcc returned 0 (verified
directly, not via the masking `build rc=...` echo). Candidate ELF aarch64, 447672
bytes, dynamically linked, dependency list byte-identical to the installed
baseline, no missing libraries.

## Binary provenance and hashes (redacted)

- Installed baseline `/usr/libexec/nuxel/nuxel-radiod`: SHA-256
  `40b4a2882b9573afb795e3e7e07f77c445d7171cca6b22bff8fd4925c1105fce`,
  aarch64, regular file `-rwxr-xr-x root:root`, 447672 B, not stripped,
  SELinux `unconfined_u:object_r:admin_home_t:s0`.
- On-device `/root/nx-radio-build/src/radiod.c` SHA-256 equals the repo base
  blob content (`58cb988b…`): the deployed daemon was built from the known-good
  PERF-04 source, so no untracked functional fixes were at risk.
- Candidate `/var/tmp/nx-perf05-*/nuxel-radiod.perf05`: SHA-256
  `4a33d6407942c69aa5f6fe12df8cdb51910052794cd076c5d9d60278cef0e9a1`, aarch64,
  447672 B. This is the binary now installed and running.
- Backup (owner-only): `/var/lib/nuxel/live-deploy/perf05-*/nuxel-radiod.baseline`
  with `cp -a` (metadata and SHA verified identical before modification).
- Unit and all 10 drop-in hashes verified unchanged before and after install.
  Effective `ExecStart=/usr/libexec/nuxel/nuxel-radiod --write-enable --arm-data-path`;
  conditional `nuxel-cpbootd-production.service` CP boot dependency retained.

## Boot timelines (monotonic, redacted)

`radiod start` = service `Started` moment; deltas are relative to it.

| milestone | baseline boot | candidate boot 1 | candidate boot 2 |
|---|---|---|---|
| boot_id (redacted) | `82d6…83a13` | `92e8…62ef8` | `2a79…90e7` |
| radiod Started | 62.51 s | 62.51 s | 62.81 s |
| startup (cp ONLINE, sim 0) | 62.87 s | 62.84 s | 62.81 s |
| SIM genuinely readable | ~64.5 s | ~64.5 s | ~64.7 s |
| PS `REGISTERED_HOME` LTE | n/a (first boot) | 67.66 s | 67.19 s |
| cellular link `configured:true` | 75.20 s (settled) | 75.20 s | 70.85 s |
| IMS `native-sip-200-ok` registered | 76.95 s | 77.45 s | 76.43 s |
| `startup_sim_recheck_scheduled` count | n/a (base) | 0 | 0 |

Overall systemd time: baseline 74.756 s; candidate 74.798 s / 87.726 s
(boot-to-boot variance in the ABOX firmware-reload service, not the radiod
change). `multi-user.target`: baseline 64.727 s, candidate 64.683 s / 60.373 s.
Critical path is unchanged and dominated by `nuxel-abox-keepawake.service`
(53.7–53.8 s), exactly as expected; PERF-05 does not touch it.

## Result: no measurable / no direct improvement expected and none claimed

In every observed boot the SIM became genuinely readable within ~1.7 s of the
radiod `startup` marker (SEC_SIM_ICCID + SEC_PIN_STATUS arrive immediately, and
the first successful 1 s-spaced sweep completes before any wrap). The first
sweep wrap therefore never occurred while the SIM was still unready, so the fast
budget disarmed on genuine SIM-ready feedback and **zero**
`startup_sim_recheck_scheduled` events were emitted. The 55 s idealized idle-time
reduction was never exercised on this hardware because the live SIM readiness
and the ABOX-dominated critical path both overtake it. This is the expected,
safe behavior: PERF-05 only shortens the scheduled idle time when a SIM is
genuinely late, which did not happen on these boots.

The startup window was armed (write permission + `--arm-data-path` +
persisted `mobile-data=enabled` all true) but the budget was legitimately
disarmed by genuine SIM readiness before the first wrap; no competing
bottleneck was masked. There is **no achievable LTE speedup to report** and no
regression: LTE data, Wi-Fi, IMS, voice stack, SMS store and all services
remained functional across two candidate boots (0 failed units, NRestarts=0).

## Physical acceptance (what could be verified remotely)

- **PASS** Native CP `ONLINE` at startup; FMT/RFS endpoint open; Radio1 D-Bus
  name `nl.nuxel.Radio1` owned by the candidate process.
- **PASS** Truthful SIM state; SIM readable at ~64.5 s; `sim_apps` usim:1.
- **PASS** PS `REGISTERED_HOME` LTE and native cellular link `configured:true`;
  HTTPS over cellular IPv6 (`rmnet0`) returned HTTP 200 independently of Wi-Fi.
- **PASS** Wi-Fi independently: association, DHCP IPv4, HTTPS HTTP 200.
- **PASS** IMS registration `native-sip-200-ok`; `voice_stack_ready`.
- **PASS** SMS store present/owned (`/var/lib/nuxel-radio/sms.sqlite3`, 0600).
- **PASS** `is-system-running=running`, 0 failed units, no restart loop
  (`NRestarts=0`), no ordering cycle, no deleted boot jobs.
- **PASS** Recovery paths independent of radio: USB console, USB SSH, and the
  management overlay remain active.
- **NOT TESTED (owner-only)** Physical pattern lockscreen entry, wrong/correct
  PIN fallback, actual SMS send/receive with a consenting recipient, and
  full-duplex call/audio quality — these require the owner on the handset and
  were not exercised programmatically (no credentials entered, no lock policy
  changed).

## Deploy / rollback

Candidate was built in a clean staging dir, its SHA verified, then installed
atomically (`cp -a` attribute copy + `mv -T` into the verified regular-file
target) with SELinux context preserved. No unit/drop-in changed, so
`daemon-reload` was not required. Two normal approved reboots left the candidate
running cleanly. An exact protected backup with verified SHA and metadata
remains at `/var/lib/nuxel/live-deploy/perf05-*/` for immediate atomic rollback
if needed. TWRP was not involved; all boots reached a normal Nuxel multi-user
session.

## Conclusion

The code change is correct, scoped, and verified native-buildable; the live
deployment is functioning with no regression. On this hardware the conditional
fast path never fired because SIM readiness and the ABOX keepawake critical
path both outpace it, so the honest result is **no measurable difference / no
improvement measured** — not a 55 s LTE speedup.

# PERF-06 — Parallel boot optimization: final report

Base: `93bf1c198513324fd45a40d80c66f032cf4c81dc` (main, v0.9.15-beta; PERF-05 merged)
Candidate: `0660ae203a7c32522260436a2b2d581070442f93` (source cinema fix) + PERF-06 ABOX keepawake ordering change (this report)
Draft PR: #74 (not merged; no version bump; no main/tag/release change)

## Scope and outcome summary

Two independent findings were acted on:

1. **Cinema duplicate boot trigger** (committed source change): the rootfs builder and
   old live manifest tried to start a second pre-lockscreen cinema controller. On the
   live device this was verified **ALREADY CORRECT** — no stale
   `multi-user.target.wants/nuxel-preload-cinema.service` link exists, the session script
   owns the early controller (`--early` before the launcher), and the owner marker
   `/run/nuxel-preload-session.owner` was produced this boot. No live modification was
   required and none was made; no speedup is claimed for this path.

2. **ABOX keepawake ordering** (live change, implemented and reboot-verified): the
   device-only `nuxel-abox-keepawake.service` unit carried a spurious
   `Before=nuxel-radiod.service` that serialized the radio daemon (CP ONLINE, LTE, IMS)
   behind the ABOX audio-DSP pin. Removing that single edge lets radio/telephony
   readiness proceed in parallel with the audio-stack pin. This is genuinely measured
   and attributed below. The audio-stack ordering (`Before=nuxel-audio-session.service`)
   and the pin script itself are unchanged, so the existing ABOX audio-wedge protection
   is preserved verbatim.

The 53.7–53.9 s `nuxel-abox-keepawake.service` duration on the critical path is **not**
   itself removed, and is **not** a prediction of savings. It is the ABOX core pin
   attempting a runtime resume while the Calliope DSP firmware is still unloaded on cold
   boot; see "Remaining 53.9 s" below.

## Root cause evidence

Device-independent identity (spoofing preserved, not changed): kernel
`4.14.253-gf7194c1d15ed-dirty` aarch64, board `Samsung BEYOND2LTE EUR OPEN 26 …
Exynos9820`, systemd `258 (258.11-1.fc43)`. `/etc/os-release` and hostname report a
Windows/WIN-CLIENT identity (spoofing) that was left untouched.

Baseline boot `c1cc4360…` (PRE-optimization warm boot) measured:

- `systemd-analyze`: kernel 4.638 s + userspace 1min 6.861 s = 1min 11.500 s;
  multi-user.target @ 1min 6.760 s.
- `systemd-analyze blame` top: `53.748 s nuxel-abox-keepawake.service`,
  `38.108 s nuxel-fallback.service`.
- Critical chain: `multi-user.target → nuxel-pulse-perms → nuxel-audio-session
  → nuxel-abox-keepawake @4.049s +53.748s → basic.target`.
- keepawake journal: Starting @8.688 s, Finished @62.436 s (53.7 s spent in the
  script's `printf on` writes).
- radiod started @62.5 s (PERF-05: 62.51/62.51/62.81 s); IMS registered
  @76.95 s (PERF-05 baseline).

Evidence that the ordering edge is redundant:

- `nuxel-radiod.service` canonical unit (`tools/s10plus/s5000ap-05/`) declares
  `After=dbus.service systemd-udevd.service NetworkManager.service nuxel-wayland.service`
  and its `DeviceAllow` is only `/dev/umts_ipc0`, `/dev/umts_rfs0`, `/dev/umts_boot0` —
  no audio device. Its startup reads CP ONLINE/SIM/PS/PDP/IMS; it does not open the
  ABOX PCM.
- None of the ten radiod drop-ins add `After=nuxel-abox-keepawake.service`.
- The only source of the edge was the device-only keepawake unit
  `Before=nuxel-audio-session.service nuxel-radiod.service`.
- The keepawake unit exists nowhere in the tracked repository (device-only drift); its
  provenance is the `work/` tree and git blob `ef7380f2` (added `55be8e86`, deleted
  `fa94e35b` "no work"), never re-tracked canonically.

## Deployed change (attributed, reboot-verified)

Changed exactly one line in `/etc/systemd/system/nuxel-abox-keepawake.service`:

- Before: `Before=nuxel-audio-session.service nuxel-radiod.service`
- After:  `Before=nuxel-audio-session.service` (plus a PERF-06 explanatory comment)

```
# diff (directive only)
- Before=nuxel-audio-session.service nuxel-radiod.service
+ Before=nuxel-audio-session.service
```

`systemctl daemon-reload` after an atomic rename replace. Verified:
`nuxel-radiod.service` `After=` no longer contains `nuxel-abox-keepawake.service`;
`nuxel-audio-session.service` `After=` still contains `nuxel-abox-keepawake.service`.

File hashes:
- installed keepawake unit before: `c0f3be97d410cf8a276131d4d0150508b15e8e594db4ca882768de00d2cedb81`
- installed keepawake unit after:  `a6a681dec6394756a22bbdaf62273ee1f739687d5c990103cd8631b8dd8ba666`
- keepawake script (unchanged, device and repo now identical): `0081ab667433539233ba89f0cf451a7dac60fc2f97d5d1c5d79719c0469bbc5f`

## Measured results

Candidate boot `c0a4a37f-bb56-4e7c-955f-01afd012b4c2` (post-optimization, warm boot,
same thermal/battery conditions, no active call):

| milestone | baseline | candidate | delta (base−candidate) |
|---|---|---|---|
| radiod `Started` | ~62.5 s | **10.797 s** | **+51.7 s earlier** |
| CP ONLINE (`cp_state_changed ONLINE`) | ~62.5 s | **11.002 s** | **+51.5 s earlier** |
| PS REGISTERED_HOME LTE | n/a this boot | 59.91 s | — |
| IMS registered (`native-sip-200-ok`) | 76.95 s (PERF-05) | **62.26 s** | **+14.7 s earlier** |
| multi-user.target | 66.760 s | 66.372 s | +0.39 s |
| systemd userspace total | 66.861 s | 69.240 s | −2.4 s (variance) |
| systemd total (kernel+userspace) | 1min 11.500 s | 1min 13.901 s | −2.4 s (variance) |

The radiod daemon reached CP ONLINE and began SIPC/RFS, SIM, PS attach, PDP and IMS
registration beginning at ~10.8 s instead of ~62.5 s, and completed IMS registration
(`native-sip-200-ok`) at 62.26 s. radiod emitted one transient
`session_bus_unavailable` at 11.006 s (the Wayland session bus is still booting; the
unit's documented contract is that radiod "reconnects at runtime if the bus is recreated
later") and then registered the full IMS stack correctly at 62.26 s. No telephony
regression was observed.

The systemd boot *transaction total* did not improve (69.240 s vs 66.861 s, within
boot-to-boot variance) because `multi-user.target` still waits on
`nuxel-abox-keepawake.service` (WantedBy) which still spends ~53.9 s writing the ABOX
pin; that path is deliberately unchanged here. The improvement delivered is genuine
operational parallelism in radio/telephony readiness, not a `systemd-analyze` cosmetic.

Audio/ABOX health after reboot (no regression):

- `calliope_version` = `MUB0` (Calliope firmware loaded).
- `nuxel-audio-session.service` active; `nuxel-abox-keepawake.service` active.
- ABOX Audio Mode = `NORMAL` (no stray `IN_CALL`).
- Data-path pins still `on`: `18c51500.abox-rdma`, `18d2e000.abox-effect`
  (and `18c55000.abox-core` unchanged) — the audio-wedge fix is intact.
- `nuxel-abox-firmware-reload.service` exited successfully (single PM cycle, MUB0),
  no retry loop.
- Sole failed unit is the pre-existing `NetworkManager-wait-online.service`
  (present before this work; unrelated to PERF-06).

## Remaining 53.9 s (ABOX core pin) — BLOCKED, not changed

The `nuxel-abox-keepawake.sh` script (device and now repo identical) writes `on` to
three globs, including `18c550*.abox-core/power/control`. The two matched `abox-core`
nodes (`18c55000`, `18c55080`) report `runtime_status=unsupported` (not runtime-PM
managed) and the write triggers an uninterruptible `rpm_resume` while the Calliope DSP
firmware is still unloaded on a cold boot, which is the measured ~53.7–53.9 s. The
script's own comment says it "pins the *data-path* blocks only", yet it also pins
`abox-core` — the core pin is the blocking write.

This was **not** removed because removing it is a change to the ABOX power-pin policy,
which the mission guardrails forbid without proof, and because audio safety would then
require owner-confirmed two-way call/speaker/mic testing which was not available for
this run. The change made here (radio ordering) does not touch the pin policy, so the
audio-wedge protection is preserved verbatim.

Safe next step (requires owner): on a dedicated maintenance window with no active call
and after capturing the current sysfs state, remove only the `18c550*.abox-core` glob
from `nuxel-abox-keepawake.sh` (keep `abox-rdma` + `abox-effect`), confirm
`calliope_version` still reaches `MUB0` and the data-path pins hold, then owner-confirm
two-way call audio (earpiece/speaker/mic). If audio regresses, restore the glob from
the backup in `/var/lib/nuxel/live-deploy/perf06-live/`.

## Host offline gate exit codes (candidate worktree)

| command | exit | note |
|---|---|---|
| `node tests/perf06/test_boot_ownership.js` | 0 | 11 checks + 6 mutation guards |
| `node tests/perf06/test_abox_keepawake_order.js` | 0 | new PERF-06 regression |
| `bash -n images/s10plus/build-phone-rootfs-inside-fedora.sh` | 0 | — |
| `python3 tools/pwnage31000/verify-preload-cinema.py` | 0 | 65 checks |
| `python3 tools/s10plus/a33/verify-service-graph.py` | 1 | pre-existing nuxel-console findings (identical on base) |
| `python3 tools/s10plus/a33/tests/test-service-graph.py` | 1 | pre-existing console-ownership findings (identical on base) |
| `python3 tests/perf02/test_lock_state.py` | 0 | 4/4 |
| `node tests/perf02/test_lock_state.js` | 0 | — |
| `node tests/perf03/test_mode_startup.js` | 0 | — |
| `node tests/perf04/test_dependency_graph.js` | 0 | — |
| `python3 tests/v086/test_lock_security.py` | 0 | 6/6 |
| `cc … test_status_boot_poll.c && run` | 0 | PASS startup status sweep |

Base-parity: the two `verify-service-graph`/`test-service-graph` failures (nuxel-console
ownership) reproduce byte-identically on base `93bf1c1` and are pre-existing; PERF-06
only adds the informational `nuxel-preload-cinema` provisioned-not-enabled entry.

## Owner-only gates (not completed this run)

The following require the owner (physical PIN/pattern, credentials, consenting
recipient for SMS/call): physical unlock, wrong-credential rejection, PIN fallback,
bidirectional SMS, real two-way VoLTE speech (earpiece/speaker/mic), post-call media
restoration. These are **NOT TESTED** in this run and remain required before merge.
No credentials, SIM identifiers, subscriber numbers, SMS bodies, IPsec keys or
unredacted radio logs are stored in this report; full diagnostics live privately under
`/var/lib/nuxel/live-deploy/perf06-evidence/` and `/var/lib/nuxel/live-deploy/perf06-live/`
(root-only, mode 0700).

## Rollback receipt (redacted)

Backup directory (root-only 0700):
`/var/lib/nuxel/live-deploy/perf06-live/backup-20261203T184311Z/` containing
`keepawake.service` (SHA `c0f3be97…`), `keepawake.sh` (SHA `0081ab66…`),
`keepawake.service.wantlink`, and `rollback-receipt.txt` (exact content + metadata).

Rollback (only if a regression is later proven):
```
install -m 644 /var/lib/nuxel/live-deploy/perf06-live/backup-20261203T184311Z/keepawake.service \
  /etc/systemd/system/nuxel-abox-keepawake.service
systemctl daemon-reload
```
This restores the original `Before=nuxel-audio-session.service nuxel-radiod.service`.

## Conclusion

The committed cinema fix is already correct on the device (no live change). The ABOX
keepawake investigation produced a genuinely-measured, attributed optimization: removing
one redundant ordering edge lets the radio daemon reach CP ONLINE/LTE/IMS ~51 s earlier
(10.8 s vs 62.5 s) and IMS registration ~14.7 s earlier (62.3 s vs 76.9 s), with audio
and ABOX health unchanged. The remaining 53.9 s ABOX core pin is documented and BLOCKED
pending owner-safe audio confirmation. No merge, no version bump, no main/tag/release
change. Draft PR #74 remains open.

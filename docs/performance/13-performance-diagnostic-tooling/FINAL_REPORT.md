# PERF13 — Performance Diagnostic Tooling: Final Report

**Verdict: PASS** (diagnostic-only change; no production runtime change)

## Identity

- Branch: `cs/perf13-performance-diagnostic-tooling`
- Candidate commit: `ba6cfe517e2212e8e36718253f44ee3818af8695`
- Base reviewed: `5f120dd7faf204a3fa009c42d13b71556fa8dd46` (main at fork time)
- PR: https://github.com/illdynamics/nuxel/pull/86
- Deployed diagnostic artifact: `tools/diagnostics/nuxel-perf-sample.py`
- SHA-256 of deployed script: `617b45794fa897d46e74179118c93b3e7f5afa608d9ec2ea1653d3e21eb17fda`

## Scope and safety

PERF13 is measurement-only. It adds exactly three files and changes **no**
production path:

- `tools/diagnostics/nuxel-perf-sample.py` (+240)
- `tests/perf13/test_perf_sample.py` (+103)
- `docs/performance/13-performance-diagnostic-tooling/README.md` (+42)

Confirmed via `git diff --stat origin/main...HEAD`: **3 files changed, 385 insertions, 0 deletions.**
No kernel, boot image, DTB/DTBO, firmware, Shannon CP, SIPC5, RFS, RadioD, LTE,
IMS, SMS, telephony, NetworkManager, Wi-Fi, routing, DNS, CLAT, lockscreen,
authentication, systemd units, GUI, compositor, framebuffer, GTK, PWA, Nuxel Amp,
audio routing, CPU governor, FPS limit, thermal or power-management path was touched.

No background daemon, timer, service, socket, persistent polling loop, tracing or
Android userspace dependency was introduced. No `systemctl daemon-reload` was run.
No reboot was required by the diagnostic utility itself.

## STAGE 01 — Repository validation

- `python3 -m py_compile tools/diagnostics/nuxel-perf-sample.py` → exit 0
- `python3 tests/perf13/test_perf_sample.py -v` → **9 tests, OK (skipped=1)**
  - The skipped test (`test_live_host_smoke`) requires Linux procfs and is gated
    `@skipUnless(sys.platform.startswith("linux"))`; it ran on the device instead
    (see STAGE 04). All 8 platform-independent tests passed, plus the on-device
    live smoke run covered the 9th.

PERF02/03/04/06/07/08 regression results (all green):

| Suite | Result |
|-------|--------|
| `tests/perf02/test_lock_state.py` | 4/4 OK |
| `tests/perf03/test_mode_startup.js` | PASS |
| `tests/perf04/test_dependency_graph.js` | PASS |
| `tests/perf06/test_abox_keepawake_order.js` | PASS |
| `tests/perf06/test_boot_ownership.js` | PASS |
| `tests/perf07/test_redundant_services.js` | PASS |
| `tests/perf08/test_touch_hotpath.js` | PASS |

Service-graph verifier (`tools/s10plus/a33/verify-service-graph.py`) reports
`verdict=FAILED units=17 problems=7 warnings=6`. This is the **pre-existing
baseline** and is unchanged by PERF13: every failing finding targets
`nuxel-console.service` and `nuxel-wayland.service` (single-owner live-console
guards, VM-only dev paths), none of which PERF13 modifies. Verified via
`git diff --name-status origin/main...HEAD` (no `services/**` file changed).
Per instruction, failures were compared against baseline and **not** silently
suppressed.

## STAGE 02 — Physical device baseline

Captured on the physical Nuxel phone (ZeroTier `root@10.11.12.99`) without
restarting any service:

- Kernel/arch: `Linux 4.14.253-gf7194c1d15ed-dirty #1 SMP PREEMPT aarch64`
- systemd state: `running`, 0 failed units
- Memory: 7419 MiB total, 1565 MiB used, 5874 MiB available
- Disk: `/dev/sda31` 111 GiB total, 64 GiB used (60%)
- Thermal (BIG zone): 45000 millidegrees C (45 °C), all zones nominal
- Compositor: `phoc` (1 instance), framebuffers `/dev/fb0`, `/dev/fb1`
- Display: portrait 360×760 logical (720×1520 physical @ 2.0 scale), brightness 12800
- Radio: `nuxel-radiod` active, LTE registered (3 serving cells), IMS/PDP active,
  CLAT `192.0.0.2/32` UP
- Audio: `nuxel-audio-session` + `nuxel-soundd` + ABox route active
- Wi-Fi: `wlan0` (client, internet 200), `wlan1` (AP "NuxNet"), USB `usb0`,
  ZeroTier `ztly5zthnf`
- DNS: `systemd-resolved` (IPv6 upstreams)
- Bluetooth: soft-blocked (baseline state, unchanged)

Lock state is owned by the `nuxel-bridge` security provider; no credential or
unlock material was read or recorded.

## STAGE 03 — Surgical deployment

- Local SHA-256 computed: `617b45…b17fda`
- Staged to `/tmp/nuxel-perf13.PGmvsd/nuxel-perf-sample.py` (scp)
- Device SHA-256 verified identical: `617b45…b17fda` ✅
- `python3 -m py_compile` → OK (Python 3.14.7)
- Short smoke test → valid JSON, clean exit
- Destination `/usr/local/bin/nuxel-perf-sample` did **not** previously exist
- Installed: `install -m 0755 -o root -g root` → `-rwxr-xr-x. root root 9664`
- Post-install hash re-verified identical ✅
- No `daemon-reload`, no service restart, no reboot.

## STAGE 04 — Diagnostic smoke tests

Both prescribed invocations ran with `umask 077` (mode-600 evidence files):

```text
nuxel-perf-sample --interval 2  --samples 5  --top 15          → exit 0, 5 samples, valid JSON
nuxel-perf-sample --interval 5  --samples 12 --top 30 --systemd --thermal
                                                               → exit 0, 12 samples, valid JSON
                                                               → systemd.state = "running"
                                                               → thermal zones captured before/after
```

Verification checklist:

- Output is valid JSON (schema 1) ✅
- CPU counters plausible (aggregate busy excludes idle/iowait, no double-count) ✅
- Per-process CPU normalized to **one logical core** (max observed ~26% for a
  single-threaded WebKit render; values bounded, no >400% artefacts) ✅
- Process identity = `(pid, start_ticks)`; pid-reuse guarded by start-ticks ✅
- Missing metrics are `null`, never fabricated zeros (counter-reset → `null`) ✅
- RSS plausible and stable (no fabrication, RSS != PSS documented) ✅
- Network counters present per interface (rx/tx bytes+packets+errors+drops) ✅
- Disk counters collected (reads/sectors/writes/io_ms) ✅
- Optional `--systemd` / `--thermal` probes succeed; unavailability is reported
  explicitly (timeout/error fields), never silently skipped ✅
- Collector exits cleanly; **no background diagnostic process remains** ✅

Collector overhead (measured): **max RSS ~1644 KiB (1.6 MiB)**, scan cost
~0.09–0.10 s per snapshot at ~385 visible PIDs. The collector runs only when
invoked and does not perturb normal operation; no persistent daemon is installed.

## STAGE 05 — Full performance profiling

Matched runs (screen brightness 12800 held constant, charger connected, battery
Full, thermal stable ~45 °C):

| Scenario | Samples | Avg CPU busy | Max CPU busy |
|----------|---------|--------------|--------------|
| Screen-on idle (run 1) | 5 | 13.13% | 17.28% |
| Screen-on idle (run 2) | 5 | 11.24% | 13.27% |
| Screen-on idle (run 3) | 4 | 12.46% | 14.06% |
| Screen-on idle (run 4) | 4 | 13.19% | 18.18% |
| Wi-Fi 5 MB transfer | 6 | 13.18% | 20.56% |
| LTE/mobile-data window | 5 | 14.25% | 19.37% |
| 80 s bounded memory watch | 10 | 12.93% | 15.20% |

Dominant process contributions (top stable PIDs):

| Process | RSS | Notes |
|---------|-----|-------|
| `WebKitWebProcess` | ~414 MiB | Largest single consumer; renderer for the PWA host |
| `nuxel-pwa-host` | ~124 MiB | PWA launcher/host |
| `phoc` | ~93 MiB | Wayland compositor (framebuffer owner) |
| `nuxel-radiod` | ~7.6 MiB | Radio daemon |

Memory-growth investigation (10 samples × 8 s = 80 s): WebKit RSS spread
**1672 KiB around ~414 MiB** (min 413832, max 415504), phoc and pwa-host stable,
`MemAvailable` *increased* by ~8.8 MiB. **No monotonic growth ⇒ no leak observed**
over the bounded window. RSS growth alone is not treated as leak proof (RSS is
not PSS and includes shared pages), per the interpretation rules.

Boot timing (read-only `systemd-analyze`, from existing
`tools/diagnostics/nuxel-systemd-graph.py` context):

```text
Startup finished in 4.652s (kernel) + 1min 9.656s (userspace) = 1min 14.308s
multi-user.target reached after 1min 6.379s (userspace)
critical chain: nuxel-abox-keepawake.service @3.832s +53.949s  ← dominant
```

`nuxel-abox-keepawake.service` accounts for ~54 s of the userspace critical path
(DSP runtime-suspend keep-awake). This is a **boot-time** (activation-duration)
bottleneck, not a per-sample CPU case, and is explicitly out of PERF13's
measurement-only scope (recorded as a separate optimization mission).

Physical gesture scenarios (drawer open/close, continuous touch scroll,
Home/back/recents, pattern/PIN, non-emergency call/SMS two-way audio) require
owner presence and are marked **NOT_TESTED**; no fabricated PASS was recorded.

## STAGE 06 — Full functionality regression validation

Post-profiling health (no restart performed by the diagnostics):

- systemd: `running`, **0 failed units**, no unexpected restarts
- Shannon CP / radio: `nuxel-radiod` + `nuxel-radio-bridge` active, LTE registered
- Internet: HTTPS 200 (both Wi-Fi and mobile-data paths up)
- IPv4 (`wlan0`), IPv6 (`rmnet0/rmnet1`), CLAT (`nuxclat 192.0.0.2/32`) present
- DNS/routing: resolved functioning, default routes in place
- SSH (ZeroTier) + USB reachable; Wi-Fi AP "NuxNet" up
- Audio: ABox keep-awake, session, soundd, route services active
- GUI/compositor: phoc + WebKit/PWA host running, framebuffer intact
- Bluetooth: soft-blocked (unchanged baseline)

Owner-acceptance items (correct/incorrect pattern, PIN fallback, screen off/wake,
locked app denial, Home/drawer/recents gestures, native/Flatpak/PWA launching,
SMS and non-emergency calls with explicit owner approval, speaker/mic/audio route
verification) require physical owner participation and are **NOT_TESTED**, not
fabricated.

## STAGE 07 — Root-cause analysis

Prioritized bottlenecks (measurement-derived only; no fix applied in PERF13):

1. **nuxel-abox-keepawake.service — boot critical path**
   - Measured: +53.9 s activation in critical chain (userspace 1 min 9 s total)
   - Workload: cold boot
   - Frequency/duration: every boot
   - Evidence: `systemd-analyze critical-chain`
   - Suspected cause: DSP runtime-suspend keep-awake wait dominates activation
   - Proposed surgical fix: shorten/parallelize DSP bring-up wait; separate mission
   - Est. improvement: potentially ~40–50 s of boot wall-clock (unverified)
   - Risk: audio/DSP suspend-wedge regression — high, needs hardware verification
   - Offline dev: partial; **physical HW required**

2. **WebKitWebProcess — idle memory footprint**
   - Measured: ~414 MiB RSS sustained
   - Workload: screen-on idle Home
   - Frequency: continuous while Home PWA is visible
   - Evidence: PERF13 samples (top_rss, stable across 80 s)
   - Suspected cause: single PWA WebKit renderer retains large working set
   - Proposed surgical fix: investigate renderer process reuse / content-visibility;
     separate mission (PERF11-family memory work)
   - Est. improvement: unknown (RSS≠PSS; may be shared)
   - Risk: moderate (PWA snapshots/caching)
   - Offline dev: possible; physical HW for validation

No leak was observed; no test fabricated GPU load, touch-to-glass latency or
audio-jitter claims (the sampler deliberately does not measure these).

## STAGE 08 — Rollback

Surgical and symmetric; not executed (no regression occurred):

1. Stop the diagnostic process (it is not persistent; none remained running).
2. Remove only `/usr/local/bin/nuxel-perf-sample` (the destination did not exist
   before, so removal fully restores prior state; no prior version to restore).
3. Re-verify original hashes/permissions of any touched path.
4. Re-run connectivity, GUI, lockscreen, systemd health checks.

No unrelated system files are restored; no flash is performed.

## STAGE 09 — Final evidence

- Baseline and candidate commit: as in Identity above.
- Deployed script SHA-256: `617b45794fa897d46e74179118c93b3e7f5afa608d9ec2ea1653d3e21eb17fda`
- All test results and exit codes: STAGE 01, 04 above.
- Before/during/after CPU ~11–14 % busy idle, ~13–14 % under transfer (unchanged).
- Collector overhead: ≤1.6 MiB RSS, ~0.09 s/sample, no residual process.
- systemd: `running`, 0 failed units before and after.
- Networking: Wi-Fi + mobile data + CLAT + ZeroTier + USB all healthy.
- GUI/lockscreen: compositor and bridge healthy; credential tests NOT_TESTED.
- Rollback: STAGE 08.

Raw evidence (JSON samples, baseline) is kept in a private, mode-700 local
directory (`.perf13-evidence/`) and is **not committed**; only sanitized summary
values appear here.

**Final verdict: PASS** — the diagnostic tool is functional, repeatable and
trustworthy, imposes no persistent runtime cost, and changes/degrades no existing
Nuxel functionality.

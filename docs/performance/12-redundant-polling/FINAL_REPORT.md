# PERF-12 — Clock presentation polling — final report

## Scope

Clock PWA only. Independent of PERF-09/10/11 (no Home/PenGuru polling changes).
Not a global timer tuning or alarm-daemon change: alarms, timers, snooze, audio,
RTC and daemon ownership remain with `nuxel-clockd`, and the one-second
scheduler status poll is intentionally unchanged.

## Changes

- `pwa/nuxel-apps/clock/js/clock.js` — dedupe same-second face/world-clock
  renders (retaining the 500 ms check); single periodic timer paint path;
  pause/resume presentation on document visibility; key tracks timezone offset.
- `pwa/nuxel-apps/clock/index.html` — script `clock.js?v=p84000-perf12`.
- `pwa/nuxel-apps/clock/sw.js` — cache `nuxel-clock-v2-p84000-perf12`; activation
  evicts only obsolete `nuxel-clock-*` caches.
- `tools/s10plus/a43/package-live.py` — add `pwa/nuxel-apps/clock` to the live
  payload (previously image-only).
- Whole-repo version lockstep `0.9.18-beta -> 0.9.22-beta`.

## Verification (2026-12-04)

- `node tests/perf12/test_clock_presentation.js` — 14 assertions PASS.
- `python3 -m pytest tests/pwnage84000/test_clock_scheduler.py` — 10 passed.
- `python3 tests/pwnage90000/test_release_assets.py` — 0 failures.
- Live S10+ (ZeroTier `root@10.11.12.99`, spoofed Windows identity, Fedora 43,
  kernel aarch64):
  - deployed `0.9.22-beta` (status-bar and bridge-version agree).
  - Clock served as `clock.js?v=p84000-perf12`, cache
    `nuxel-clock-v2-p84000-perf12`.
  - `clock.js`/`sw.js`/`index.html` SHA-256 = repository bytes.
  - `nuxel-clockd` scheduler ready (`alarms=2 timer=idle`).
  - `nuxel-bridge`, `nuxel-http-bridge`, `nuxel-web`, `nuxel-soundd`,
    `nuxel-clockd`, `nuxel-permd` all active; `systemctl --failed` empty;
    internet HTTP 200.
  - Controlled reboot: boot_id changed, ~48 s uptime at re-check, deployed files
    persisted, all core services re-established, 0 failed units.

## NOT_TESTED / honest caveats

- Owner-gated credential/SMS/voice paths.
- A physical A/B CPU/power measure (the harness proves the reduction of redundant
  same-second/timer paints; no numeric gain is claimed).
- Document visibility may not reflect every kiosk lifecycle (per the change
  doc); verified on the S10+ launcher/browser reopen path where reachable.

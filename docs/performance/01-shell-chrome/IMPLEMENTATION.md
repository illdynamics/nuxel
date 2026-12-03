# Implementation (PERF-01, v0.9.10-beta)

Completed on `cs/perf01-remove-legacy-topbar` beyond the original partial slice.

## Native shell

- `tools/s10plus/a45/nuxel-shell-chrome.sh` — lifetime-held `flock` singleton
  (never a bare PID file), workers close FD 9 before exec, and each worker now
  records its actual renderer child PID into `/run/nuxel/{navdock,topbar,lock-watch}.pid`
  (corroborated against `/proc`). `state()` reports real renderer PIDs.
- `tools/s10plus/a45/nuxel-statusbar.c` — added Bluetooth rune, sound-mode glyph
  and wired-USB glyph using the exact Home `status-bar.css` design tokens
  (green #4CAF50/amber #ffd166/grey #aebdd2 for BT; #7ee29a/#dbeafe/#ffcf5c/#ff4d4d
  for sound). Build: aarch64, gcc 15.3.1, `-O2 -Wall -Wextra`.
- `tools/s10plus/a45/nuxel-navdock.c` — renderer CLOEXEC lock (branch) retained;
  artwork/behavior unchanged.
- `tools/s10plus/a45/nuxel-session.sh` + `release/s10plus/gpu/nuxel-session.sh` —
  removed the degraded direct-navdock fallback; missing supervisor now fails
  closed.
- `tools/s10plus/a45/nuxel-chrome-status` — read-only diagnostic (human + --json)
  reporting real supervisor/topbar/navdock/lock-watcher PIDs and instance counts.

## Home presentation

- `pwa/nuxel-home/js/navigation.js` — handset mode established by the static
  host capability (installed before HTML parsing), browser template isolated,
  cached old HTML defensively removed; no readiness poll/timer.
- `pwa/nuxel-home/index.html` + `css/style.css` + `sw.js` — versioned asset
  contract (`?v=perf01-nav`, cache `v0910-perf01`).

## Deployment

- `tools/performance/01-shell-chrome/deploy.sh`, `rollback.sh`, `verify.sh` —
  build-on-device, coherent rollback manifest, authoritative TERM lifecycle stop
  (never pkill, never unlink the lock inode), one restart, uniqueness + fail-closed
  lock-state verification.

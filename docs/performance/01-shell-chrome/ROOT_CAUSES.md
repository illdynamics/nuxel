# Root cause disposition (PERF-01, v0.9.10-beta)

| Mission root cause | Result |
|---|---|
| 01 two topbar renderers | PARTIAL — native bar now carries Bluetooth/sound/USB icon parity with Home design tokens; Home DOM topbar still renders while Home is foreground |
| 02 DOM navigation readiness/fallback | DONE — host capability installed before parse; browser-only template; no readiness poll/timer; cached pre-PERF-01 HTML removed |
| 03 supervisor PID race | DONE — lifetime-held flock; PID file is diagnostics only; real renderer PIDs tracked in /proc-corroborated pidfiles |
| 04 duplicate launch after timeout | DONE — supervisor waits while a live owner exists; renderers hold CLOEXEC locks; no duplicate mapping |
| 05 duplicated session startup | DONE — direct navdock fallback removed from both session scripts; missing supervisor fails closed |
| 06 deploy resurrection | PARTIAL — safe mission deploy/rollback/verify tooling added; legacy deploy-uifix script not yet formally retired |
| 07 foreground ambiguity | NOT_CHANGED — retained existing foreground.state contract |
| 08 geometry duplication | NOT_CHANGED — retained existing BAR_HEIGHT/dock insets |

## Evidence

- Native build: `gcc -O2 ... -o nuxel-statusbar nuxel-statusbar.c <protocol.c> $(pkg-config cairo pangocairo pango gobject-2.0 wayland-client)` → aarch64 ELF.
- Navdock build: same with wayland-client only → aarch64 ELF.
- `sh -n` passes for both session scripts, supervisor, deploy/rollback/verify, chrome-status.
- `node --check` passes for navigation.js, sw.js, status-bar.js.
- Supervisor fixture (host-only): `python3 tests/performance/01-shell-chrome/test_supervisor.py tools/s10plus/a45/nuxel-shell-chrome.sh` PASS.
- Navigation fixture: `node tests/performance/01-shell-chrome/test_navigation.js` PASS.

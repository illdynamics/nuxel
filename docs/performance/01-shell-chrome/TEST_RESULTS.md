# Verification (PERF-01, v0.9.10-beta)

## Implemented-fixed suites (changed expectations documented)

- PASS `tests/pwnage62000/test_shell_chrome.py` — updated 2 superseded assertions
  (session fail-closed chrome start; navdock lock refused without polling) and
  retained all security/stop-helper assertions. Previously 2 FAIL on the branch.
- PASS `tests/pwnage94000/test_pwnage94000.py` — updated 2 exclusive-zone
  assertions to the standard-mode-only reservation (`bar_level == 1 ? BAR_HEIGHT : 0`).
  Previously 2 FAIL.
- PASS `tests/pwnage96000/test_pwnage96000.py` — updated the single-start
  assertion to account for the `9>&-` lock-FD closure. Previously 1 FAIL.
- PASS `tests/pwnage49000/test_pwnage49000.py::test_cache_version_bumped` — the
  version/cache lockstep now agrees.

## Static syntax

- PASS `sh -n` — supervisor, both session scripts, chrome-status, deploy/rollback/verify.
- PASS `node --check` — navigation.js, sw.js, status-bar.js.
- PASS `json.load` — manifest.json, bridge-version.json.

## Behavioral fixtures

- PASS `node tests/performance/01-shell-chrome/test_navigation.js`
- PASS `python3 tests/performance/01-shell-chrome/test_supervisor.py tools/s10plus/a45/nuxel-shell-chrome.sh`
  (host-only fixture; never run on the live handset)

## Target build

- PASS native aarch64 build on the S10+ (gcc 15.3.1): nuxel-statusbar (79736 B),
  nuxel-navdock (78032 B), both `ELF 64-bit ARM aarch64`.

## Pre-existing failures, out of PERF-01 scope (not introduced by this work)

- `tests/pwnage49000/test_pwnage49000.py::test_radio_icons_use_single_local_mask_artwork`
  (Home DOM Bluetooth CSS pseudo-art — separate radio-icon workstream).
- `tests/pwnage90000/test_pwnage90000.py` — 4 failures (QS layout/systemd report).
- `tests/pwnage110000/test_phone_ui_fixes.py::test_topbar_wifi_is_three_arc_fan_not_quarter_circle`.
- `tests/pwnage110002/test_link_icons.py` — 2 failures (hotspot colour, wifi state-1).

These are recorded as pre-existing (verified to fail on the clean branch) and are
not part of the shell-chrome consolidation scope.

## Device acceptance

NOT_RUN at this checkpoint — prepared, not yet executed.

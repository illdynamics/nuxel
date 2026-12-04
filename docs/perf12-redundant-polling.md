# PERF12 — Clock presentation polling

Base: `5f120dd7faf204a3fa009c42d13b71556fa8dd46`. Independent of PERF09/10/11: do not duplicate Home/PenGuru polling changes. Scope is the Clock PWA only. This is not a global timer tuning or alarm daemon change.

## Findings and changes

- Clock face/world clocks rendered twice per second despite displaying whole seconds; keep the existing 500 ms check, but skip duplicate same-second rendering (including city list reconstruction). The key also tracks timezone offset, and explicit refreshes remain immediate.
- Timer UI was painted by both the 500 ms tick and the 250 ms timer interval, plus authoritative scheduler snapshots. Remove the duplicate periodic path; retain 250 ms paints while running, and immediate paints on state application. Skip idle stopwatch and timer periodic paints. Stopwatch running cadence remains 500 ms.
- Stop both presentation intervals on document hide; recreate exactly once and repaint immediately on visibility restoration. Refresh authoritative status on restore. The existing one-second scheduler status poll remains intentionally unchanged, including when hidden; alarm delivery, timers, snooze, audio, RTC and daemon ownership are not changed. Document visibility may not reflect every kiosk lifecycle; verify on phone.
- Update the Clock script URL and cache name. Clock worker activation now removes only obsolete Clock caches, avoiding eviction of unrelated PWA caches. No persistent user data is cleared.

## Verification

Run `node tests/perf12/test_clock_presentation.js` and `python3 -m pytest tests/pwnage84000/test_clock_scheduler.py`, followed by existing PERF02/03/08 and device tests. Fake DOM/clock harness passed in the connector-side JavaScript runtime; Node checkout execution, actual deployment, service health and physical performance are not verified here. Check world clock changes, stopwatch start/pause/lap/reset, timer set/start/pause/resume/finish/stop, alarm create/enable/delete, snooze/dismiss, background/lockscreen ringing, cache upgrade and browser/launcher close/reopen. Verify Wi-Fi, LTE, incoming/outgoing SMS and voice, audio, lock/unlock methods and systemd baseline after installation. No modifications to networking, lockscreen, kernel, daemon, or units. A/B measure before claiming gains; benefit is limited to Clock while its page is retained.

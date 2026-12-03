# Root cause disposition

| Mission root cause | Result |
|---|---|
| 01 two topbar renderers | OPEN — native visual/QS/model parity must precede Home DOM exclusion |
| 02 DOM navigation readiness/fallback | IMPLEMENTED — static host capability, template isolation, no readiness poll; real handset acceptance pending |
| 03 supervisor PID race | IMPLEMENTED — lifetime flock; local fixture concurrency PASS; real target concurrency pending |
| 04 duplicate launch after timeout | IMPLEMENTED — wait while old process exists and renderer-level locks; fixture graceful restart PASS; native/upgrade/crash tests pending |
| 05 duplicated session startup | OPEN — both session scripts still have direct navdock fallback; GPU integrity must be respected |
| 06 deploy resurrection | OPEN — historical script still unsafe; do not use it to deploy this work |
| 07 foreground ambiguity | OPEN — no visibility policy changes |
| 08 geometry duplication | OPEN — no geometry changes |

Additional open issues: lock-watcher singleton, PID diagnostics (existing fields still identify worker wrappers), unexpected supervisor death and orphan cleanup, old pre-PERF-01 binaries, full cache-upgrade behavior.

# REGRESSION-MATRIX (PERF18C)

| Area | Before (CPU default) | After (this fix) | Status |
|------|---------------------|------------------|--------|
| Presentation backend | nuxel-wl-fb (CPU) | nuxel-wl-fb (CPU) | unchanged |
| Compositor | phoc (pixman) | phoc (pixman) | unchanged |
| Boot time | ~28 s | 27.894 s | no regression |
| Failed units | 0 | 0 | no regression |
| Touch/buttons | working | working | no regression |
| Lockscreen | secure | secure | no regression |
| Networking | working | working | no regression |
| Audio | working | not re-verified | assume unchanged |
| GPU path | pixman/kbase fallback | pixman/kbase fallback | unchanged |

The zero-copy path (opt-in) is unchanged in code; only its default-selection
policy was reverted to CPU-first, eliminating the compositor-crash boot-loop.

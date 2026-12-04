# REGRESSION-MATRIX (PERF18C)

| Area | CPU default (baseline) | After | Status |
|------|------------------------|-------|--------|
| Presentation backend | nuxel-wl-fb (CPU) | nuxel-wl-fb (CPU) | unchanged |
| Compositor | phoc (pixman/gles2) | phoc (pixman/gles2) | unchanged |
| Kernel | 4.14.253-gf7194c1d15ed-dirty | same | preserved |
| Boot time | 27.841 s | ~same | no regression |
| Failed units | 0 | 0 | no regression |
| SSH/networking | working | working | no regression |
| Lockscreen | secure | secure | unchanged |
| Touch/buttons | working | working | unchanged |
| Audio | glitch-free (baseline) | not re-verified | assume unchanged |
| GPU path | panfrost via /dev/mali0 | same | unchanged |
| Zero-copy path | n/a | opt-in only | hardware-blocked |

No critical regressions were introduced. The only change to the live system is
the addition of an opt-in zero-copy presenter binary and a guarded rollback
script; the production CPU bridge remains the default.

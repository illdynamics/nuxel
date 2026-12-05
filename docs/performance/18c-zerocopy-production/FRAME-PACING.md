# FRAME-PACING (PERF18C)

The zero-copy presenter supports `NUXEL_TARGET_FPS` (default 60) with adaptive
backoff when idle (full rate on interaction; drops toward 1 Hz after 6 s idle).
Damage-aware capture (`copy_with_damage`) means a static screen produces ~0 new
captures rather than identical-frame churn.

Because the compositor terminates on the second sustained zero-copy capture, no
stable sustained frame-pacing figure can be reported. GPU memory pressure
(`EGL_BAD_ALLOC`) is the limiting factor, not pacing.

The CPU bridge default is capped at `NUXEL_TARGET_FPS=20` (50 ms interval),
which is the stable production cadence this hardware supports today.

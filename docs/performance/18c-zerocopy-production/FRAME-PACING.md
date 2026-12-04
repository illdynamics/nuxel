# FRAME-PACING (PERF18C)

The zero-copy presenter supports `NUXEL_TARGET_FPS` (adaptive target). The
short isolated run reached ~60 FPS under active input; PERF18B measured ~37 FPS.
The CPU bridge is capped at 20 FPS (idle-friendly, PWNAGE-54000).

No stable sustained frame-pacing number can be reported for zero-copy because
it crashes the compositor after ~15 s. The 60 FPS figure is a short-run peak,
not a sustained capability.

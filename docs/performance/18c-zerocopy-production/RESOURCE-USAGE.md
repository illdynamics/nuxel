# RESOURCE-USAGE (PERF18C)

No sustained zero-copy resource-usage data can be collected because the path
crashes the compositor after ~15 s. The CPU bridge default is unchanged from
the known-good state (20 FPS cap, idle-friendly).

Load average at fresh boot: ~13.68 (1 min) settling from boot; no graphics
regression observed.

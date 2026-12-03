# Performance (PERF-01, v0.9.10-beta)

Structural changes (source-derived, not runtime-measured yet):

- Removed the Home DOM navigation `setInterval(..., 10000)` readiness poll
  (~6 status reads/min) — the handset no longer instantiates the browser nav
  component at all.
- Supervisor `state()` now reads three tiny pidfiles instead of relying on
  worker-wrapper shell PIDs; no added polling.
- Native statusbar render loop remains 1 Hz (unchanged); the added Bluetooth/
  sound/USB glyphs draw on the existing single render pass (no extra subprocess).

CPU/PSS, wakeups, render calls, transition/restart latency, and surface churn:
NOT_RUN. These require identical before/after workloads on the device and are
recorded only with measured values (no invented percentages).

# Performance

- Lock/QS visualization runs only while the surface is visible and display-on;
  the player's lease (`LockVisual`, 1.2 s) stops analysis otherwise.
- QS card polls transport ~1/s while open; progress interpolates locally;
  nothing runs while QS is closed or the display is off.
- The analysis tap is bounded (leaky queue, 1-buffer appsink, ≤4096 samples).
- The gain stage is one extra `volume` element + two stock effects at unity.
- CPU/memory comparison on the running app: **NOT measured conclusively** (the
  analysis tap was silent, so a truthful before/after number is pending).

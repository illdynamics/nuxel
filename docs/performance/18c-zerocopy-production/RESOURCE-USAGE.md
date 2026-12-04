# RESOURCE-USAGE (PERF18C)

No sustained zero-copy resource-usage data is collectable because the path
terminates the compositor after one bounded frame (GPU memory exhaustion).

Measured baseline (CPU bridge default):
- wl-fb RSS ~10.4 MB, PSS ~6.6 MB, 6 fds.
- phoc RSS ~81.8 MB, PSS ~43.5 MB, 65 fds.
- GPU memory ~42 MB; WebKit ~39.6 MB (92%), phoc ~2.8 MB.

The zero-copy presenter's bounded pool (3 buffers at 720x1520x4 = ~4.4 MB each)
would add ~13 MB of LINEAR udmabuf mappings if the GPU could hold them; it
cannot alongside the existing WebKit allocation.

Battery current telemetry is NOT_TESTED (device was USB charging during the
session; a "Full 100%" battery current of 4 is a charging-current reading, not
discharge drain).

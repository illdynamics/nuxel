# Matched 1.6.12 experiment — incomplete, not qualified

2026-12-20. Repository HEAD at start 27e8c9e3605e4f76ce80a0acf92cab891bc96d0d; boot unchanged 25f346df-7bc4-4b4a-b511-b4f7c117e7c7.

Recovered build had dbus and gstreamer disabled. Enabled both with meson configure, built -j2 and installed only into /root/pw1612/inst. Build CPU affinity reduced to 0-3 after BIG reached 84 C; temperature then fell. No production changes, reboot, GNSS modifications or service restart.

Recovered harness3 had consumer INACTIVE without activation. Removed that flag and reduced trigger pacing from 120 to 30 Hz. Explicit pw-link connects h3.prod:capture_1 to h3.cons:playback_1. Native synthetic test delivered all 1749 queued buffers across 60 seconds including initial link delay, no busy returns. This does not qualify physical delivery.

Private daemon uses env2.sh and mini.conf. WirePlumber -p policy with DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus provides linking without hardware monitors. Physical wrapper and mappings included. Two physical front runs: 1816 and 1806 delivered /60 s, source gaps 0 and 11. All but initial consumer PTS invalid (GST_CLOCK_TIME_NONE); reported duplicates and timestamp missing-frame estimates are invalid. Harness ok=true means only nonzero buffers, NOT qualification.

Experimental raw-video timestamp-copy patch compiled and loaded from the private prefix. Both subsequent runs stalled at 480 delivered buffers (~15.7 s), full-window delivery 8 fps. Physical frames 1826/1825, gaps 0/3. Timestamp loss remained. Patch rejected and rolled back in both installed plugin and source. Build output still contains experimental plugin; rebuild before installing again. No root cause established; unpatched newer stack had only two short passes and is NOT qualified.

Stopped only private daemon and policy manager using recorded PIDs. Production audio session active; no ISP/pipecount workers; boot unchanged. Source/build/logs retained at /root/pw1612/astra. Local evidence remains uncommitted.

Next executable discriminating experiment: restart private daemon with env2.sh/mini.conf, run policy-only WirePlumber, then compare physical GStreamer publisher against a native input stream consumer (adapt included harness consumer to target org.nuxel.Camera.main). Record SPA header PTS/sequence and release each buffer immediately. Compare with existing GStreamer consumer on the restored plugin. First verify restored artifact hash against SHA256SUMS. This distinguishes consumer behavior before further ownership patches. Full matrix, ownership proof, permanent fix, production deployment and endurance qualification remain outstanding.

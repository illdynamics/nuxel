# LIVE-DEPLOYMENT-VERIFICATION (PERF18C)

Verified on the physical phone after the boot-loop fix (2026-12-04):

| Check | Result |
|-------|--------|
| SSH reachable | yes (`root@10.11.12.99`) |
| Boot ID changed | yes (`26fd7be0-80bb-4bec-b9c6-207616cb8031`) |
| Kernel unchanged | `4.14.253-gf7194c1d15ed-dirty` |
| Presentation owner | `nuxel-wl-fb` (CPU bridge), PID confirmed |
| Zero-copy presenter | NOT running |
| Compositor (phoc) | running |
| Failed units | 0 (after disabling perf18c rollback watchdog) |
| `/dev/fb0` present | yes |
| Wayland socket | `/run/nuxel-wayland/wayland-0` present |
| Boot time | 27.894 s (no regression) |

The CPU bridge is the primary (not a "fallback"): there is no
`/run/nuxel-present-fallback` marker, and no zero-copy process exists.

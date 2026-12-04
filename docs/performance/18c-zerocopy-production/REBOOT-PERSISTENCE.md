# REBOOT-PERSISTENCE (PERF18C)

## Boot 1 (the fix)

- Date: 2026-12-04
- Boot ID: `26fd7be0-80bb-4bec-b9c6-207616cb8031`
- Result: Nuxel booted into userspace (not TWRP).
- `nuxel-wl-fb` active, `nuxel-present` inactive, phoc active, 0 failed units.
- Boot time: 27.894 s.

## Persistence guarantee

The default presentation backend is determined by the
`multi-user.target.wants` symlink set:

- `nuxel-wl-fb.service` -> ENABLED (CPU bridge, default)
- `nuxel-present.service` -> ABSENT (zero-copy, opt-in only)

This is durable across reboots because it lives on the persistent ext4 rootfs
(`/dev/sda31`), not in `/run` (tmpfs).

The `nuxel-perf18c-rollback-watchdog.timer` that previously fired 2 min after
boot is disabled (`timers.target.wants` symlink removed).

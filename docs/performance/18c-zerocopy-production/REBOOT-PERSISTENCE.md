# REBOOT-PERSISTENCE (PERF18C)

## Persistence guarantee

The default backend is selected by the `multi-user.target.wants` symlink set on
the persistent ext4 rootfs:

- `nuxel-wl-fb.service` -> ENABLED (CPU bridge, default)
- `nuxel-present.service` -> ABSENT (zero-copy, opt-in only)

This survives reboot without TWRP. `/run/nuxel-zero-copy-opt-in` is tmpfs and
cleared on reboot, so the safe CPU default is always re-asserted on a fresh boot.

## Boot log (current test session)

- Boot ID: `1f70f99e-b6a8-4cdb-82ae-7cf3086637c5`
- `nuxel-wl-fb` active, `nuxel-present` inactive, 0 failed units, ~27.8 s boot.

(The prior PERF18C work already recorded a 27.894 s clean boot after reverting
to the CPU default; this mission re-verified the same healthy state via service
restarts and did not require additional full reboots because the zero-copy path
was not promoted to default.)

## Boot-time regression guard

The ButterSmooth boot (~27.7-29.2 s) is preserved. No GPU/EGL boot probe
changes were made; the existing bounded kbase EGL probe and `nuxel-gpu-fallback`
marker remain the per-boot GPU health gate.

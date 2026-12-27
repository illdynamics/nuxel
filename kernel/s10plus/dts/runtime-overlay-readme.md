# Runtime camera DT overlay (Linux 4.14, no S-Boot DTBO rebuild)

S-Boot on the SM-G975F validates its DTBO entry[9] with a proprietary parser
that rejects every dtbo recompiled by any available dtc (including Samsung's
in-tree `scripts/dtc/dtc 1.4.2-Android-build -@ -H both`).  Rebuilding the
DTBO entry therefore hangs the bootloader.

Instead the kernel applies the camera overlay at run time, after boot:

1. Kernel `CONFIG_OF_OVERLAY=y` (selects OF_DYNAMIC + OF_RESOLVE).
   `CONFIG_VIDEO_EXYNOS_FIMC_IS2` is disabled (the vendor FIMC-IS2 stack would
   otherwise own the same CSIS/sensor resources and its OF reconfig notifier
   crashes on teardown); a tiny `camera_class` stub keeps the s2mpb02 LED
   driver linkable.
2. `s10-dt-overlay.ko` reads `/lib/firmware/camera-runtime.dtbo`, unflattens
   it with `of_fdt_unflatten_tree()`, resolves phandles against the live tree
   with `of_resolve_phandles()` and applies it with `of_overlay_create()`.
   Load it with `modprobe s10-dt-overlay`.
3. The runtime overlay differs from `nuxel-camera-v4l2.dtso`:
   - references to labels that exist only in the vendor **DTBO** (regulator
     nodes `__ldoN_reg`/`_ldoN_reg`/`_buck2_reg`, sensor-module nodes
     `fimc_is_sensor_*`) are baked to the live-tree phandle values (the live
     `/__symbols__` does not export them after S-Boot's merge);
   - the five existing vendor I2C sensor node labels are removed (a merged
     node must not carry a phandle);
   - the vendor FIMC platform-node disable fragments are dropped (they trigger
     a vendor-driver teardown crash; FIMC_IS2 is disabled in the kernel).
   `merge/mk_runtime_overlay.py` performs this transformation and prints the
   resulting source for `dtc -I dts -O dtb -@`.

Live phandle map used (from the booted rev-26 tree):

| label | phandle | label | phandle |
|---|---|---|---|
| __ldo1_reg..__ldo6_reg | 0x3aa..0x3af | _buck2_reg | 0x398 |
| _ldo3_reg.._ldo8_reg | 0x39a..0x39f | _ldo11/13/15_reg | 0x3a1/0x3a3/0x3a5 |
| fimc_is_sensor_2l4 | 0x361 | fimc_is_sensor_3m3 | 0x362 |
| fimc_is_sensor_3p9 | 0x363 | fimc_is_sensor_3j1 | 0x365 |
| fimc_is_sensor_4ha | 0x366 | | |

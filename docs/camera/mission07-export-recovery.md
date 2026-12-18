# Mission 07 retained dependency export recovery

2026-12-18, source baseline 4dea78c1, running kernel #16. No installed artifact changed.

The kernel Module.symvers omitted modular provider exports. Retained provider
objects and modules exist in /root/usbc-kernel-candidate. The mux-core, mux-gpio
and v4l2-fwnode modules there exactly match the installed extra/ modules selected
by modinfo. Duplicate kernel/ modules differ: do not select them by filename alone.

Recovery uses the actual kernel modpost, not a handwritten export table. In a new
private directory copy mux-core.o and mux-gpio.o from drivers/mux, plus
v4l2-fwnode.o and videobuf2-dma-contig.o from drivers/media/v4l2-core. Run from
the kernel build tree (replace OUT with that absolute private directory):

```sh
scripts/mod/modpost -m -i Module.symvers -o "$OUT/Module.symvers" \
  "$OUT/mux-core.o" "$OUT/mux-gpio.o" "$OUT/v4l2-fwnode.o" \
  "$OUT/videobuf2-dma-contig.o"
```

This also generates .mod.c files, hence the isolated copies. Preserve original
objects, config, generated headers and kernel Module.symvers. Recovery produced
no warnings. Representative export CRCs match nm __crc_* in retained modules:
mux_control_select=25c2bb99, v4l2_fwnode_endpoint_parse=b9fb09f9,
vb2_dma_contig_memops=d8f0b45f. Installed consumers agree for their imports.

Build a separate copy of the native driver sources with:

```sh
make ARCH=arm64 CROSS_COMPILE= CC=gcc LD=ld OBJDUMP=objdump NM=nm \
  AR=ar STRIP=strip M="$MODULE_SOURCE" \
  KBUILD_EXTRA_SYMBOLS="$OUT/Module.symvers" modules
```

Reject build errors and undefined-symbol diagnostics. Existing compiler type
comparison warnings remain; this is not a warning-free build claim. Run
camera-module-crc-check.py against each candidate with both export tables and
independently check vermagic. The CRC checker is necessary but does not establish
source provenance, running-provider identity, or hardware acceptance by itself.

Evidence is private on device in /root/cam-m07-conquest. Both baseline camera
modules passed all versioned import checks; neither was deployed:

- s5k-cis: f4e9ced420069d8e0cc76ded857cbcff96dffb38c43acc0ad1260baa76f0d6cb
- exynos9820-csis: fdd1083c54669ab621d452b5031efb922e88b5a804028a8b38c2358fdbf88459

Fresh rear-main baseline: 150 delivered buffers (120 requested + 30 warmup),
last sequence 149, gaps 0, 4.992 seconds including warmup (~30.05 delivered FPS).
Driver done=150, sequence=151, dropped=1 at teardown, DMA/receiver errors 0.
Sensor suspended afterward; CMA used=11631, maxchunk=53856 pages, matching the
Mission 06 baseline. rawcap's printed 24.039 FPS divides 120 by a duration that
includes 30 warmup frames and is not the sensor frame rate. Its requested-total
summary also cannot prove completion after timeout; cross-check driver counters.

Remaining: audit all recovered-provider CRCs against selected runtime providers,
implement source-backed 3P9 receiver and power contract, guarded deployment,
chip ID and full physical acceptance, regression and reboot persistence. No
3P9 physical claim. No reboot or flash in this checkpoint.

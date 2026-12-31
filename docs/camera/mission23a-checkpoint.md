# M23A checkpoint — exact next commands

State: **MISSION_23A_OFFLINE_BLOCKED**. The isolated host did not produce
linked kernel camera modules, DTBO or ARM64 nuxel-isp; no handset action is
permitted here (`PHYSICAL_TESTS_RUN=0`, handset access count 0).

On a Linux build host with the pinned Samsung source at
`kernel/s10plus/.build/src` and matching toolchain, first run:

```sh
cd /path/to/nuxel-cam-m23
python3 -m py_compile services/nuxel-bridge/src/api.py services/nuxel-bridge/src/bridge.py \
  shell/nuxel-camera-portal/nuxel_camera_provider.py shell/nuxel-camera-native/nuxel_camera_native.py
node --check pwa/nuxel-apps/camera-gallery/js/camera.js
sh -n shell/nuxel-camera-portal/install-camera-provider.sh
python3 tools/s10plus/tests/test-mission22-mode.py
python3 tools/s10plus/tests/test-mission23a-provider.py
python3 tools/s10plus/tests/test-mission23a-capture.py
python3 tools/s10plus/tests/test-mission23a-wiring.py
python3 tools/s10plus/tests/test-mission23a-optical.py
python3 tools/s10plus/tests/test-mission23a-harness.py
python3 tools/s10plus/tests/test-mission23a-orientation.py
python3 tools/s10plus/tests/test-mission24a-capability.py
python3 tools/s10plus/tests/test-mission24a-switching.py
python3 tools/s10plus/tests/test-mission24a-gtk.py
python3 tools/s10plus/tests/test-mission24a-pwa.py
python3 services/nuxel-bridge/test-camera-bridge.py
```

Then rebuild/pack on Linux only after the pinned source and ABI headers exists,
using the existing kernel module build script and `s5k-cis`/`exynos9820-csis`
sources; record hashes and module verifications. Read the exact physical
prerequisites, scene, guard and rollback checklist in
`docs/camera/mission23b-physical-handover.md` before any separate M23B run.
Do not mark B05 available until read-only EEPROM module identity/compatibility
and explicit matching authorization. Do not start M23B from this checkpoint.

## R2 Flashbang append

Kernel modules for `f7194c1d15ed` built and ABI-verified on the isolated host
(recipe `docs/camera/mission23a-r2-build-recipe.sh`, manifest
`docs/camera/mission23a-r2-build-manifest.md`); commit `docs/camera/mission23a-r2-*`.
All local suites pass (M22 10/10; M23/M24/capture/wiring/provider/orientation
green). Remaining offline blockers: genuinely linked Linux ARM64 `nuxel-isp`
(no aarch64 Linux sysroot on this macOS host) and rev26 runtime DTBO (needs
operator live FDT; S-Boot rejects recompiled DTBO). Next on a Linux build host
with the pinned source + aarch64 pipewire/libcrypto sysroot:

```sh
aarch64-linux-gnu-gcc -O2 -pthread -o /tmp/nuxel-isp shell/nuxel-camera-portal/nuxel-isp.c \
  $(pkg-config --cflags --libs libpipewire-0.3 libcrypto) -I shell/nuxel-camera-portal
aarch64-linux-gnu-readelf -h /tmp/nuxel-isp | grep -E 'Machine|Class'
python3 kernel/s10plus/dts/merged/mk_runtime_overlay.py --live-tree <live.dts> \
  kernel/s10plus/dts/nuxel-camera-v4l2.dtso /tmp/runtime.dtbo
```

Then M23B checks module vermagic against the handset (the host build disabled
only `BCM4375`/`BCMDHD_PCIE` to link `vmlinux`), rebuilds if needed, stages,
and runs `PHYSICAL_TESTS_RUN=0 -> M23B` checklist unchanged.

---

## M23A R3 append (offline finisher, 2026-12-29)

M23A R3 certified all 8 offline gates: `nuxel-isp` linked as genuine
AArch64 ELF (`36614ec7…`, 68832 B); orientation test rewritten without
vacuous assertions and mutation-verified; install certification done in a
fresh temp root (two install defects fixed); reference runtime DTBO built
(S-Boot still requires live-tree M23B). Details:
`docs/camera/mission23a-r3-checkpoint.md`,
`docs/camera/mission23a-r3-build-manifest.md`. Handset access 0;
`PHYSICAL_TESTS_RUN=0`; M23B remains NOT RUN.

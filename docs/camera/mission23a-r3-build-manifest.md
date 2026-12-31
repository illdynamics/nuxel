# M23A R3 — build & artifact manifest (offline, no handset access)

Source pin for kernel work: `Linux4/android_kernel_samsung_exynos9820@f7194c1d15eded1c2a1a4dc63825b26103435cc0`
(Linux 4.14.253 downstream); tree revision for `nuxel-isp` and install
certification: commit `b4b47c44` + R3 working-tree changes.

## Kernel build (R2 recipe reused, unchanged source/config)

- Recipe: `docs/camera/mission23a-r2-build-recipe.sh` (isolated `O=/tmp/m23a-build/out3`).
- The R2 build log `/tmp/m23a-build/kernel3.log` / `kernel4.log` shows the first
  real compiler failure was `wl_android.c:12016 -Werror=address` (host GCC 15)
  followed by `CONFIG_V4L2_FWNODE` downgrade; both were fixed in the R2 recipe
  (`BCM4375`/`BCMDHD_PCIE` disabled in the scratch tree only, camera fragment
  re-applied after defconfig). The build then completed: `vmlinux` linked,
  `Module.symvers` 9990 rows, MODPOST 8 modules, camera MODPOST 4 modules,
  `MODULE_PACKAGING_OK`.
- Verifier: `docs/camera/mission23a-r2-verify-kernel-modules.py` on the 4
  camera `.ko` against `out3/Module.symvers` + `out3/drivers/mux/Module.symvers`
  (`KERNEL_MODULE_ABI_VERIFY_OK`, 0 CRC mismatches, 159 imports).
- Toolchain: Homebrew `aarch64-unknown-linux-gnu` GCC 15.2.0 + native host
  `HOSTCC` (Apple clang 17 / Xcode make), host-only stat shim and
  `kernel/host-tools/include` ELF/UAPI headers.

| Artifact | SHA-256 | Size |
|---|---|---|
| `ak7374.ko` | `4884dddff696697a72ce2c90e8cd5aa66c92fdd5fbec99b412f41c6ae0b05438` | 251240 |
| `exynos9820-csis.ko` | `4e958b2dec617e5f4538643b2723fad3c0e35a1c525626a9c8bbb187575c4d4c` | 330432 |
| `s10-isppre-hold.ko` | `2967b65aaa948e78ab93bacef68c0a902fdff4a9650d9bd78cdf10a66bed1e59` | 174072 |
| `s5k-cis.ko` | `cdb3343002d827e69490ce3f7c0aa921591f38a1d0f691f0a1ad58fa94a629bf` | 378904 |
| `mux-core.ko` | `71300d7f4612f54f1823c5181162e0cf056652cf3908ac474dd38750500f3d48` | 195544 |
| `mux-gpio.ko` | `bfdf8a918377ae075ce5bc2f90cbc0db8788e8da1a3596cefdedcc833fce9e9e` | 168096 |
| `Module.symvers` | (9990 rows, 547776 B) | — |

All modules: ELF64 little-endian AArch64 REL, vermagic
`4.14.253-gf7194c1d15ed-dirty SMP preempt mod_unload modversions aarch64`.
Host scratch tree disabled `BCM4375`/`BCMDHD_PCIE` to link `vmlinux` with GCC 15;
the camera fragment was verified by `camera-stage-kernel.py --verify-config`.
**M23B must verify the deployed handset vermagic/config before loading.**

## `nuxel-isp` (new R3)

Genuine linked Linux ARM64 executable built with
`aarch64-linux-gnu-gcc 15.2.0 -O2 -march=armv8-a+crc -pthread`, target sysroot
`aarch64-unknown-linux-gnu/toolchain/.../sysroot`, `-m`, stripped:

- SHA-256 `36614ec71e26e111e98b33290e9d1de7fd11954bd2fbe072874eabf280d991f8`
- Size 68832 B
- ELF64 LSB executable, AArch64, interpreter `/lib/ld-linux-aarch64.so.1`,
  GNU/Linux 3.7.0 ABI, GNU_STACK RW (non-exec).
- `DT_NEEDED`: `libpipewire-0.3.so.0`, `libcrypto.so.3`, `libEGL.so.1`,
  `libGLESv2.so.2`, `libm.so.6`, `libpthread.so.0`, `libc.so.6`; 143 dynamic
  undefined symbols (84 pipewire/spa/EGL/GL/SHA256 + libc/libm/pthread).
- Host build note: the macOS cross sysroot lacks PipeWire/EGL/crypto dev
  headers and libs, so a compile-only header shim (`/tmp/m23a-build/pwshim`,
  `/tmp/m23a-build/ispdeps`) and stubbed target-ABI shared libs
  (`/tmp/m23a-build/fakelibs`, SONAMEs matching the handset names) were used
  for link resolution only. The shipped ELF imports the real handset sonames;
  no stub code is linked into the binary. This is a provenance limitation:
  target `libpipewire-0.3`/`EGL`/`GLESv2` ABI must be sanity-checked in M23B.
- `arm64` link proof: genuine `PT_INTERP`, dynamic section, real symbol
  relocations — not object-only.
- Also built: `libnuxelisp.so` (AArch64 shared object, SHA-256
  `f700337fc16a1e5ce4e2602388898f3a466c0a3d1a9cc3e84e807c8394f663eb`, 71416 B).

## Runtime DTBO (reference only)

- Generated with the supported `kernel/s10plus/dts/merged/mk_runtime_overlay.py`
  against a **synthetic** rev26 rail tree (documented PMIC names only, not a
  device dump): `beyond2lte-rev26-runtime-camera-REFERENCE.dtbo`, 13102 B,
  SHA-256 `a0f38c54495ea0fc7c26c2fcb6b68be9d89e0bfe4559dbd9f4b36b34fa88849f`.
- Parsed: 60 fragments, `compatible = samsung,beyond2lte / samsung,exynos9820`,
  `dtbo-hw_rev = 0x1a`, `dtbo-hw_rev_end = 0xff`, CSIS 2L4/3P9/3J1/3M3/4HA
  nodes + camera-isppre-hold + subcam-mux present.
- **Not a device DTBO**: S-Boot rejects recompiled DTBO entries and phandles
  are boot-assigned; runtime overlay remains an M23B requirement with the
  operator's read-only live FDT export.

## Install certification (fresh temp root)

Verified via `/tmp/m23a-build/stage-install.sh` (never installs to macOS system
dirs): 61 staged files, modes checked, SHA-256 manifest
`/tmp/m23a-build/install-manifest.json` regenerated and re-verified (0 bad),
`PREFS_PRESERVED_ON_REINSTALL`, `STAGED_MODEL_COUNT=1 COMPETING_SCHEMAS=0`,
`NO_SOURCE_CHECKOUT_IMPORT`, `STAGED_IMPORT_OK modes=71`, staged GTK import OK.
Two install-script defects fixed in R3: helper modules now install mode 0755
(was 0644), and the native GTK camera installs at the registry-declared
`/usr/lib/nuxel/nuxel-camera-native/` with its helpers beside it.

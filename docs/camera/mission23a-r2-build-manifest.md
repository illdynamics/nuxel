# M23A R2 build manifest (isolated host build; no handset access)

- Target: SM-G975F beyond2lte, Exynos 9820, board revision 26
- Source pin: `Linux4/android_kernel_samsung_exynos9820@f7194c1d15eded1c2a1a4dc63825b26103435cc0`
  (Linux 4.14.253 downstream). Matches M22/M24 source pin; no R3 kernel binary/
  generated header/symvers reused.
- Toolchain: Homebrew `aarch64-unknown-linux-gnu` GCC **15.2.0** (aarch64-linux-gnu-*),
  host Apple clang 17 / Xcode make. Host shims only: `stat -c` -> `stat -f %z`
  and kernel `kernel/host-tools/include` ELF/UAPI headers (zero kernel source bytes changed).
- Config: `exynos9820-beyond2lte_defconfig` + VIDEO_S10_CAMERA=m and its
  selects (MEDIA_CONTROLLER=y, VIDEO_V4L2_SUBDEV_API=y, V4L2_FWNODE=m,
  VIDEOBUF2_DMA_CONTIG=m, MULTIPLEXER=y, MUX_GPIO=m). `BCM4375`/`BCMDHD_PCIE`
  disabled in the scratch tree only to let the M1 Max host link `vmlinux`
  (GCC 15 `-Werror=address` in unrelated `wl_android.c`); camera config delta
  verified with `camera-stage-kernel.py --verify-config`. This is a
  host-build-only delta: **the handset config/vermagic must be reconciled in M23B**.
- Commands: `docs/camera/mission23a-r2-build-recipe.sh` (isolated O=/tmp/m23a-build/out3);
  `docs/camera/mission23a-r2-verify-kernel-modules.py <4 ko> --symvers Module.symvers mux/Module.symvers`.
- Result: genksyms + modpost built; `vmlinux` linked -> authoritative
  `Module.symvers` **9990 symbols**; mux-core/mux-gpio MODPOST 2 modules;
  camera MODPOST 4 modules, zero undefined-symbol warnings.
  `KERNEL_MODULE_ABI_VERIFY_OK`: all 4 `.ko` ELF64 little-endian AArch64 REL,
  vermagic `4.14.253-gf7194c1d15ed-dirty SMP preempt mod_unload modversions aarch64`.
  CRC imports (all matched): ak7374 37, exynos9820-csis 32, s10-isppre-hold 7,
  s5k-cis 83 (depends `mux-core`) = **159**. R3's count is historical context only.
- SHA-256 / size (built for this exact scratch configuration; **not proven
  loadable on the current handset — M23B verifies ABI before deployment**):
  - ak7374.ko `4884dddff696697a72ce2c90e8cd5aa66c92fdd5fbec99b412f41c6ae0b05438` (251240 B)
  - exynos9820-csis.ko `4e958b2dec617e5f4538643b2723fad3c0e35a1c525626a9c8bbb187575c4d4c` (330432 B)
  - s10-isppre-hold.ko `2967b65aaa948e78ab93bacef68c0a902fdff4a9650d9bd78cdf10a66bed1e59` (174072 B)
  - s5k-cis.ko `cdb3343002d827e69490ce3f7c0aa921591f38a1d0f691f0a1ad58fa94a629bf` (378904 B)
  - mux-core.ko `71300d7f4612f54f1823c5181162e0cf056652cf3908ac474dd38750500f3d48` (195544 B)
  - mux-gpio.ko `bfdf8a918377ae075ce5bc2f90cbc0db8788e8da1a3596cefdedcc833fce9e9e` (168096 B)
- DTBO: not rebuilt in this pass. The supported runtime recipe
  `kernel/s10plus/dts/merged/mk_runtime_overlay.py --live-tree` needs the
  operator's read-only live FDT export (absent offline);
  `runtime-overlay-readme.md` states S-Boot rejects recompiled DTBO entries
  (boot hang), so no overlay was invented. Camera nodes in
  `drivers/s10-camera-v4l2/s5k-cis.c` and source `dts` inspected; runtime
  overlay remains M23B.
- nuxel-isp: genuinely linked Linux ARM64 binary NOT produced on this macOS
  host (needs an aarch64 Linux sysroot with pipewire-0.3 + libcrypto dev and
  an aarch64 Linux linker; none installed, and no VM/container is permitted).
  `nuxel-isp.c` was modified (rotation crop/clip, c8i/R16 definitions) and
  host-compiled in the orientation test. Staging of provider/helpers/model/
  service config into a fresh temp root passed for Python/JS assets; the
  ARM64 ISP binary remains BLOCKED (gate 7 FAIL).

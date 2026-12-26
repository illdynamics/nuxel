# Mission 22 kernel candidate manifest

Source branch: `cs/pwn-cam-m22`. Exact commit and module hashes: **pending successful offline build and commit**. Firmware candidate `pwn/s5k-firmware-out/s5k2l4.s5k` SHA-256: `ba475c86bd452bcfee0edacc6a04f654ba39967af144652c85514a7caee8ce8c`.

Kernel source pin: `Linux4/android_kernel_samsung_exynos9820@f7194c1d15eded1c2a1a4dc63825b26103435cc0`, config `exynos9820-beyond2lte_defconfig` plus tracked Nuxel camera fragment. The setfile source pin is `LineageOS/android_kernel_samsung_exynos9820@4bcfb0263b21b553760a3bdce542452db3184820`, source hash recorded in the generated table header. Offline build log: `/tmp/m22-kernel-build.log` (local untracked work artifact). No candidate is authorized for deployment until compilation, modpost, CRC/vermagic and physical rollback checks pass.

Expected change: default behavior preserves existing modes. With explicit `rear_main_60=1`, CIS and CSIS accept 4032×2268 RAW10 at source 60.06 FPS, VC1 4032×566. Rollback: restore the previously qualified CIS/CSIS modules and S5K2L4 firmware using the guarded runtime and approved hash manifest after the exclusive handset handover; do not flash or reboot to test this module-only change. Exact known-good device hashes must be reread at handover.

Additional firmware candidate `pwn/s5k-firmware-out/s5k3p9.s5k` SHA-256: `143589d7766865d103a426668a88cd8db83d929ca4a1530565963e01e235c959`. Existing 3P9 2304×1728 table and master data remain byte identical. The full-size mode is gated by `maximum_modes=1` and needs source-to-device hash approval only during exclusive handover.

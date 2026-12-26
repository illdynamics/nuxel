# Mission 22 kernel candidate manifest

Source branch: `cs/pwn-cam-m22`, camera source commit `fdd19128bb3e9deed98b75eda14d9b477603ede8`. Firmware candidate `pwn/s5k-firmware-out/s5k2l4.s5k` SHA-256: `ba475c86bd452bcfee0edacc6a04f654ba39967af144652c85514a7caee8ce8c`.

Kernel source pin: `Linux4/android_kernel_samsung_exynos9820@f7194c1d15eded1c2a1a4dc63825b26103435cc0`, config `exynos9820-beyond2lte_defconfig` plus tracked Nuxel camera fragment. The setfile source pin is `LineageOS/android_kernel_samsung_exynos9820@4bcfb0263b21b553760a3bdce542452db3184820`, source hash recorded in the generated table header. The successful offline [build log](mission22-kernel-build.log) has SHA-256 `3fe386ad0a5f2efcca183ceea164f6383a879df2154109ebecd41737bbc012a3`. Build config SHA-256 `b6c0453b9ec917a6d961a814e56c27d2c4a537f244629e7b512aed525e48290a`; patch application log SHA-256 `e3c89dce0fe4b3342376fbfc2a9f14dca69339c2ad200b307fa1d1dd5ca772a0`.

Expected change: default behavior preserves existing modes. With explicit `rear_main_60=1`, CIS and CSIS accept 4032×2268 RAW10 at source 60.06 FPS, VC1 4032×566. Rollback: restore the previously qualified CIS/CSIS modules and firmware using the guarded runtime and approved hash manifest after the exclusive handset handover. No flash or reboot occurred. Exact known-good device hashes must be reread at handover.

Additional firmware candidate `pwn/s5k-firmware-out/s5k3p9.s5k` SHA-256: `143589d7766865d103a426668a88cd8db83d929ca4a1530565963e01e235c959`. Existing 3P9 2304×1728 table and master data remain byte identical. The full-size mode is gated by `maximum_modes=1` and needs source-to-device hash approval only during exclusive handover.

## Built artifacts and compatibility

| Artifact | SHA-256 |
| --- | --- |
| `Image.gz` | `25e91e7a39cd3bab8842c99e5a782a7d3a05ed2bbfe85f047ad89f43f6755dc9` |
| `s5k-cis.ko` | `10bacb099fe88d7826495c0de1ebc309fca882b55676f04bdda83fde351c7308` |
| `exynos9820-csis.ko` | `c04c7b777707547c979c96324511d886144907b701c150117a1d71c52bd5339d` |
| `ak7374.ko` | `53f8a807f2f93769e3d747de030a773bdf081b6590738ba333f4445f58d4657b` |
| `s10-isppre-hold.ko` | `e41e8be74626b636a7add6ac5a3f01f2982149fb7f96647603c5603b3e90189a` |
| `Module.symvers` | `5906fb3b2b9fe40410a5c7c39abfe599c41b9d74d2b674155b3d06b9212b1fe2` |

Build completed with camera modules, config parity PASS and zero undefined-symbol/modpost warnings. Staged CIS, CSIS and firmware-manifest sources are byte identical to the tracked files. **This build is not loadable on the current handset kernel:** its module vermagic is `4.14.253-gf7194c1d15ed-dirty SMP preempt mod_unload modversions aarch64`, while read-only handset inspection reported `4.14.253-g73727632c863-dirty`. No load, deployment or flash was attempted. ABI-compatible rebuild against the exact running kernel exports or an approved boot-critical Image is required before physical qualification.

Read-only known-good snapshot at boot ID `d824eff0-fff9-4a04-bbbc-b7c4b26b097e`: installed CIS `55c3b031a8ebca266cdd9f11bac341534f9acff36440cdbb1899d7b32718bc0a`, CSIS `854db7db50021227507a16508e52aa91e45527dc969622e969d8a1089468f4e0`, S5K2L4 firmware `b9a47b96c8068aebd0d386c942a53f63c78a17218edb08969374dad395a61239`, S5K3P9 firmware `23632888525d5cb24cf3a4fdb5cede3065eb7f445e291a9aa3f3bf7dde662a9c`. These are rollback identities, not backups; confirm actual rollback files during handover.

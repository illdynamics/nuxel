# Mission 22 kernel candidate manifest

Source branch: `cs/pwn-cam-m22`. Camera source commit at generation time: see
`pwn-cam-final-run-ledger.md`; the tracked driver stack lives in
`drivers/s10-camera-v4l2/` (`s5k-cis.c`, `exynos9820-csis.c`, `ak7374.c`,
`s5k-fw.h`, `s5k-fw-manifest.h`, `s10-compat.h`) and is re-staged byte-identical
into the kernel tree by `tools/s10plus/camera-stage-kernel.py` (fails closed on
divergence).

## Kernel source pins

| Pin | Value | Role |
| --- | --- | --- |
| Kernel build tree | `Linux4/android_kernel_samsung_exynos9820@f7194c1d15eded1c2a1a4dc63825b26103435cc0` | Pinned source used for all M22 builds (config `exynos9820-beyond2lte_defconfig` + tracked Nuxel camera fragment) |
| Setfile source | `LineageOS/android_kernel_samsung_exynos9820@4bcfb0263b21b553760a3bdce542452db3184820` | Stock CIS setfile headers; vendored byte-identical copies in `pwn/camera-tables-src/` |
| Handset running kernel (historical read-only inspection) | `4.14.253-g73727632c863-dirty` | Commit `73727632c863` is absent from every retained object store — see recovery procedure below |
| Historical incompatible build | `4.14.253-gf7194c1d15ed-dirty` | Verbatim f7194 pin vermagic; kept as a documented variant |

## Forced-vermagic build (CURRENT, handset-exact)

The first forced build produced vermagic `4.14.253-g73727632c863-dirty+` with a
trailing `+`. Root cause: `scripts/setlocalversion` AUTO=n branch appends
`${scm:++}` whenever env `LOCALVERSION` is unset and the source tree has a `.git`
directory not sitting on an annotated tag. The handset kernel (AUTO=y build) has
no `+`. Fix (commit `6a37f73a`): export `LOCALVERSION=""` and remove stale
`${KOUT}/include/config/kernel.release` in the NUXEL_LOCALVERSION block of
`kernel/s10plus/build-kernel.sh`.

Reproducible build command:

```sh
NUXEL_DEVICE=s10plus NUXEL_LOCALVERSION=-g73727632c863-dirty \
  bash kernel/s10plus/build-kernel.sh --camera
```

Build log (tracked): `docs/camera/mission22-kernel-build-forced-vermagic.log`,
SHA-256 `12e6ee1af63f4d43cd9e1878b77aeeb75a23f5414801344547d16348d13cee61`.
Config parity: PASS. Zero undefined-symbol/modpost warnings (the 8 log warnings
are the standard `vmlinux has a LOAD segment with RWX permissions` linker notes).

All four modules carry vermagic
`4.14.253-g73727632c863-dirty SMP preempt mod_unload modversions aarch64` — an
exact match to the historically inspected handset release string. `s5k-cis.ko`
contains the MODE_SELECT / pd_tail_w / pd_tail_h control strings.

### Artifact hashes — forced-vermagic variant (deployable candidate)

| Artifact | SHA-256 | Size |
| --- | --- | --- |
| `Image.gz` (`arch/arm64/boot/`) | `e7a1d76ae01bda0e8ff27d8760150280a3a7356c5769b173ff65a98789f68886` | 16,425,710 B |
| `s5k-cis.ko` | `b5e810c44502cee8913be5f323bc68c0797ef0718bece47d39b572823f7d6462` | 376,024 B |
| `exynos9820-csis.ko` | `80076b42b059bccc31a2152abca8ec8ba900af8bb102160cfcbbef694a15942b` | 327,096 B |
| `ak7374.ko` | `9ce8c165480f40109d6e68f6a47d8557b47447cb24c182085087b9b4815ebf98` | 251,536 B |
| `s10-isppre-hold.ko` | `1f3cedaeaad7bf03a05bd133a257a0d505a014a5f5760c94b7c55d0f4948a930` | 174,376 B |
| `Module.symvers` | `5906fb3b2b9fe40410a5c7c39abfe599c41b9d74d2b674155b3d06b9212b1fe2` | (unchanged across both variants) |

### Artifact hashes — historical gf7194 variant (verbatim pin, NOT handset-loadable as-is)

| Artifact | SHA-256 |
| --- | --- |
| `Image.gz` | `25e91e7a39cd3bab8842c99e5a782a7d3a05ed2bbfe85f047ad89f43f6755dc9` |
| `s5k-cis.ko` | `10bacb099fe88d7826495c0de1ebc309fca882b55676f04bdda83fde351c7308` |
| `exynos9820-csis.ko` | `c04c7b777707547c979c96324511d886144907b701c150117a1d71c52bd5339d` |
| `ak7374.ko` | `53f8a807f2f93769e3d747de030a773bdf081b6590738ba333f4445f58d4657b` |
| `s10-isppre-hold.ko` | `e41e8be74626b636a7add6ac5a3f01f2982149fb7f96647603c5603b3e90189a` |
| `Module.symvers` | `5906fb3b2b9fe40410a5c7c39abfe599c41b9d74d2b674155b3d06b9212b1fe2` |

The gf7194-era `.ko` set was also rebuilt with forced vermagic
(`NUXEL_LOCALVERSION=-gf7194c1d15ed-dirty`): ak7374 `97b52407…`, exynos9820-csis
`4ebd0e90…`, s10-isppre-hold `ce5afe20…`, s5k-cis `8660f8c2…` (full hashes in
the session-5 run-ledger record). That variant matches the f7194 pin release, not
the handset; it exists only as a documented cross-check.

## Symbol CRC verification

`python3 -m pytest tools/s10plus/tests/test-camera-module-crc.py -q` → **2 passed**
(re-run after every rebuild to confirm exported/imported CRCs are unchanged).
Bare `python3 tools/s10plus/tests/test-camera-module-crc.py` is a silent no-op —
always invoke via pytest.

## Module vs boot artifact classification

- **Loadable modules (no flash required):** `s5k-cis.ko`, `exynos9820-csis.ko`,
  `ak7374.ko`, `s10-isppre-hold.ko`. All M22 camera driver changes are delivered
  through these four modules plus firmware tables. TWRP is NOT required merely
  because kernel driver code changed.
- **Firmware tables:** the five rebuilt `.s5k` containers (see capability matrix
  `artifacts_sha256`) ship as userspace/firmware payloads; no boot-image change.
- **Boot image (`Image.gz`):** only needed if M22B confirms the live kernel's
  exported symbol CRCs diverge from the f7194-pin Module.symvers, or if the
  running-kernel source cannot be recovered. One consolidated camera-only boot
  candidate is prepared for that contingency; flashing it is an owner action.

## M22B compatibility recovery procedure (live dependency unresolved offline)

The running-kernel commit `73727632c863` is absent from every retained object
store, so exact-tree rebuild against the true running kernel cannot be done
offline without retrieval. Procedure for M22B (read-only handset inspection):

1. Read `/proc/version`, `uname -a`; confirm release string equals
   `4.14.253-g73727632c863-dirty`.
2. Dump installed module identities and CRCs: `sha256sum` of the live
   `s5k-cis.ko` / `exynos9820-csis.ko` / `ak7374.ko` / `s10-isppre-hold.ko`, plus
   `modinfo -F vermagic` and a full `__versions` CRC dump (e.g. via
   `/sys/module/<mod>/sections` + symbol extraction harness prepared in M22A).
3. Rebuild from the pinned f7194 tree with forced LOCALVERSION (scripted above).
4. Compare every imported symbol CRC against the handset dump. Load only if all
   shared symbols match; otherwise fall back to the single consolidated
   camera-only boot image built from the recovered running-kernel source.
5. Never fabricate exact running-kernel compatibility: if step 2 shows divergent
   CRCs, the module path is BLOCKED and the boot-image path is the only option.

## Firmware containers (current rebuilt set)

| Sensor | Container | SHA-256 | Size | Tables | Bursts |
| --- | --- | --- | ---: | ---: | ---: |
| S5K2L4 | `pwn/s5k-firmware-out/s5k2l4.s5k` | `4293e0b9f1f66833368e30739be468509e300882a74479f68aad354a94185f62` | 22,737 B | 13 | 2 |
| S5K3P9 | `pwn/s5k-firmware-out/s5k3p9.s5k` | `496c10f6e4c6b6e85c8b9f3a68212a3244a57d3aca3a8e4019c83b0a29fd9ec7` | 4,796 B | 16 | 1 |
| S5K3M3 | `pwn/s5k-firmware-out/s5k3m3.s5k` | `a81850194e95b5e9f072f16d500a174ad305585af418e1bca00c26dd92422814` | 3,667 B | 10 | 1 |
| S5K3J1 | `pwn/s5k-firmware-out/s5k3j1.s5k` | `882507b778ab9361301e2a45b848c9aef515f0fd5e5db6c11f0560b099eac910` | 33,356 B | 21 (incl. trailing id-1 AF-init) | 1 |
| S5K4HA | `pwn/s5k-firmware-out/s5k4ha.s5k` | `07cb8b887dd8bef20594874d7e37b2ffd07869d5911694978b839536720ac48d` | 2,097 B | 9 | 0 |

All five manifest hashes match the live container bytes (verified by
`scripts/mission22-generate-matrix.py`). The historical `ba475c86…` (2L4) and
`143589d7…` (3P9) hashes are superseded.

## Expected change and rollback

Default behavior preserves existing modes. With explicit `rear_main_60=1`, CIS
and CSIS accept 4032×2268 RAW10 at source 60.06 FPS, VC1 4032×566 QUAD tail.
`maximum_modes=1` arms the gated maximum-resolution and high-speed modes
(3P9-A00 4608×3456@30, 3J1-A12/A00 3648×2736@30, 2L4-A01@60 stays behind the
rear_main_60 gate). Rollback: restore the previously qualified CIS/CSIS modules
and firmware using the guarded runtime and approved hash manifest after the
exclusive handset handover. No flash or reboot occurred in M22A.

Read-only known-good snapshot at boot ID `d824eff0-fff9-4a04-bbbc-b7c4b26b097e`:
installed CIS `55c3b031a8ebca266cdd9f11bac341534f9acff36440cdbb1899d7b32718bc0a`,
CSIS `854db7db50021227507a16508e52aa91e45527dc969622e969d8a1089468f4e0`,
S5K2L4 firmware `b9a47b96c8068aebd0d386c942a53f63c78a17218edb08969374dad395a61239`,
S5K3P9 firmware `23632888525d5cb24cf3a4fdb5cede3065eb7f445e291a9aa3f3bf7dde662a9c`.
These are rollback identities, not backups; confirm actual rollback files during
handover.

Historical build-log reference (gf7194 era): `docs/camera/mission22-kernel-build.log`,
SHA-256 `3fe386ad0a5f2efcca183ceea164f6383a879df2154109ebecd41737bbc012a3`; build
config SHA-256 `b6c0453b9ec917a6d961a814e56c27d2c4a537f244629e7b512aed525e48290a`;
patch application log SHA-256 `e3c89dce0fe4b3342376fbfc2a9f14dca69339c2ad200b307fa1d1dd5ca772a0`.

## R5 actual runtime candidate (2026-12-28)

The historical M22A build and read-only snapshot above are not the deployed
R5 artifacts. Same live boot ID as R4:
`7e55a02b-a982-493d-a48b-a32976b4ed99`; kernel/config `#18`, config SHA
`a68bd686e37fefcf9107b8d18b5c2991385a7dd6570b1fe6b460a081b5e99917`.
R4 §10.4–10.8 records the exact candidate's live CRC/import and physical
verification; R5 re-used byte-identical local files and verified installed
hashes. Fresh rollback: `/root/m22b-r5-rollback-20261228T1604/`.

| Installed candidate artifact | SHA-256 |
| --- | --- |
| `s5k-cis.ko` | `c329e07d496e9d6dbdd51973d975b5be59cb33464ecdfa3756368b250d06c623` |
| `exynos9820-csis.ko` | `29bd4fcdc0c61f259ff466b867a6970df658d67094ddedc8e058a7650a94d01f` |
| `s5k2l4.s5k` | `4293e0b9f1f66833368e30739be468509e300882a74479f68aad354a94185f62` |
| `s5k3p9.s5k` | `496c10f6e4c6b6e85c8b9f3a68212a3244a57d3aca3a8e4019c83b0a29fd9ec7` |
| `s5k3m3.s5k` | `a81850194e95b5e9f072f16d500a174ad305585af418e1bca00c26dd92422814` |
| `s5k3j1.s5k` | `882507b778ab9361301e2a45b848c9aef515f0fd5e5db6c11f0560b099eac910` |
| `s5k4ha.s5k` | `07cb8b887dd8bef20594874d7e37b2ffd07869d5911694978b839536720ac48d` |

The supported runtime switch's approval manifest was backed up in that
rollback directory and updated for these exact installed module/firmware
hashes. It retained the live kernel/config/overlay and other module hashes;
its verification passed during supported rear telephoto switching. No boot
write, reboot or TWRP flash was used.

## R5 final load-order and safe idle configuration

The CSIS driver's DT endpoint selection calls exported CIS policy symbols at
CSIS probe. After unbinding camera clients and unloading both modules, load
`s5k-cis.ko` **before** `exynos9820-csis.ko`. A CSIS-first reload on this
boot omitted the `17050000` and `17090000` receiver nodes with `-EINVAL`,
even with the correct artifact hashes. CIS-first restored all four receiver
nodes and final five baseline 30-frame captures. The final installed hashes
are the R5 candidate table above; the approval manifest pins those exact
module and five firmware hashes. The final CIS load has `rear_main_60=N` and
`maximum_modes=N`; the provider selects baseline roles and idles STREAMOFF
after five seconds. The legacy snapshot remains at
`/root/m22b-r5-rollback-20261228T1604/`, but its CSIS-first restoration
attempt is not credited as a five-sensor baseline pass. See physical
acceptance §11.6. No boot write, reboot or flash.

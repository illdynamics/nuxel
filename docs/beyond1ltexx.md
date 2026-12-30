# Nuxel on the Galaxy S10 (SM-G973F)

**Experimental. No physical boot or recovery write has been verified for this port.**
Do not use the Plus image or any installed-phone capture. The release workflow
publishes the experimental archive alongside the S10+ after both builds pass. An annotated
tag alone does not establish that the build succeeded.

**Use a trusted USB host only.** The current diagnostic initramfs starts an
interactive root console over USB without a login. Keep the phone on a test
bench and keep personal data off it. The separate systemd console stays
disabled on these images. That does not disable the early USB console.

| Phone | Release key | Android device | Stock product | Kernel target |
| --- | --- | --- | --- | --- |
| Galaxy S10, SM-G973F | `beyond1ltexx` | `beyond1lte` | `beyond1ltexx` | `exynos9820-beyond1lte_defconfig` |
| Galaxy S10+, SM-G975F | `beyond2lte` | `beyond2lte` | `beyond2ltexx` | `exynos9820-beyond2lte_defconfig` |

This first port covers the international Exynos SM-G973F only. Stop for
Snapdragon, Korean, S10e, 5G, Plus or unknown variants. The recovery script
requires the exact stock identifiers even when a recovery substitutes its own
product string. A mismatch needs investigation on the handset.

## What can be prepared without a phone

Run **Release** from the branch containing these changes. Leave the tag empty,
choose `beyond1ltexx` and leave publication off. The default matrix includes both
Samsung targets. A push using an existing version still follows the repository's
immutable tag rules. Download the successful run's `candidate-beyond1ltexx`
artifact, compare the inner tarball SHA-256 with that run's build summary and
extract into an empty directory. Use the same source commit for the helper.

The build uses [Linux4 f7194c1](https://github.com/Linux4/android_kernel_samsung_exynos9820/tree/f7194c1d15eded1c2a1a4dc63825b26103435cc0/arch/arm64/boot/dts/samsung).
It builds one S10 kernel with an embedded target marker and a separate Fedora
root filesystem. It packages nine BOOT candidates with different merged
device trees. The driver configuration selects camera BSS V01. The trees
identify the G973 touch firmware and S10 panel. Revisions 17 and 18 also have
different NFC wiring. The 55 MiB limit is an offline build budget only.

| Physical `androidboot.revision` | EUR OPEN overlay suffix |
| --- | --- |
| 17 through 23 | Same number |
| 24 or 25 | 24 |
| 26 through 255 | 26 |
| Missing, ambiguous or outside those ranges | Stop |

The candidate assumes a v1 header, 2048-byte pages, kernel address
`0x10008000`, ramdisk address `0x11000000` and tags address `0x10000100`.
These values are provisional until checked against this handset's BOOT.
The helper confirms the revision against the live tree. Never choose an image
by filename alone. To exercise selection without adb, substitute a sample
revision in this read-only test. The sample says nothing about your phone.

```sh
python3 tests/ci/test_exynos9820.py
python3 boot/beyond1ltexx/flash.py /path/to/beyond1ltexx --offline-revision 25
```

To build locally use the dependency, GPU LFS hydration, asset and SMS preparation
steps in `.github/workflows/release.yml` on a clean Linux build host. From the
checkout root, with the ARM64 compiler and Fedora Podman emulation available, run

```sh
export NUXEL_DEVICE=beyond1ltexx
bash kernel/s10plus/build-kernel.sh --clone
bash images/s10plus/build-a25-boot.sh
NUXEL_REQUIRE_KBASE=1 bash images/s10plus/build.sh --device "$NUXEL_DEVICE" --phone-rootfs
bash tools/verify-artifacts.sh --device "$NUXEL_DEVICE"
bash tools/package-release.sh --device "$NUXEL_DEVICE" --version "$(cat VERSION)"
```

The existing `s10plus/` paths hold shared build code and pinned GPU libraries.
The regular S10 has its own kernel work tree, device files, boot headers,
initramfs marker, partition checks, rootfs identity and artifact directory.
Vendor firmware availability, audio, modem, GPU and peripherals need a real
SM-G973F test. Do not copy calibration, EFS or radio data from another phone.

## What the phone owner must verify

1. While Android still works, back up all personal data off the phone. Use
   `adb shell getprop ro.product.model`, `adb shell getprop ro.product.device`
   and `adb shell getprop ro.product.name` to check the first row above. Record
   the exact model, bootloader version and firmware build. Download matching
   stock restoration files and check access to Download Mode and recovery.
   Do not rely on this phone for emergency calls during testing.
2. Unlocking and installing custom software can erase data and permanently
   trip Knox. Use an already unlocked device with working model-specific TWRP
   and a confirmed custom boot path. Review its firmware and AVB state first.
   This tool does not unlock, modify vbmeta or install recovery.
3. Save independent restorable copies of BOOT, recovery, DTB, DTBO and any
   needed personal or device-specific backups off-device. Keep private dumps
   and the serial outside the repository. Confirm the original BOOT header,
   active tree, partition table and sizes. TWRP must expose the expected root
   shell over USB. Unmount data and stop if a device-mapper holder is active.
4. From the source checkout run the read-only preflight below. It reads BOOT
   and saves it to a new host file. This is **not a USERDATA backup**.

```sh
adb devices
python3 boot/beyond1ltexx/flash.py /path/to/beyond1ltexx --serial YOUR_USB_SERIAL \
  --backup /private/off-repo/original-boot.img
```

Before the build exists, run just the recovery inventory with
`python3 boot/beyond1ltexx/flash.py --serial YOUR_USB_SERIAL --inventory-only`.
It checks the phone and original BOOT without reading a candidate or writing a partition.

The helper checks the Exynos identity, unlocked boot state, board revision,
active DT model, stock header, manifest, selected image hashes, ext4 identity
and named UFS partitions. It checks each block node's major and minor numbers
against sysfs, verifies that BOOT and USERDATA occupy separate ranges within
the disk, and rechecks the layout before each write. Recovery must provide
`stat -c '%t:%T'` and readable partition start and size fields in sysfs.
A refusal is a stop condition. Missing recovery
properties, a different boot header or a conflicting board need review. Never
force a revision, fabricate properties or use the Plus script as a fallback.

## First hardware trial

**This is destructive and remains untested.** Only after reviewing the
preflight, verifying backups and confirming the recovery plan, the device
owner can explicitly add `--write` to the same command with a *new* backup
filename. It prompts for the exact serial and destructive action. It replaces
USERDATA (including internal storage) and checks the written range before
replacing BOOT. It verifies the BOOT readback and leaves the phone in recovery.
It never targets SYSTEM, DTB, DTBO, recovery, modem, EFS or the partition table.

On any failure stay in recovery. If USERDATA was touched, restoring BOOT
alone cannot recover Android data. Use the previously verified model-specific
stock restoration path and the independent backup. Do not relock with custom
images installed. After successful readback, verify first boot, the selected
device tree, display, touch, charging, USB and recovery re-entry before
considering wider use. Record the commit and hashes with the hardware results.

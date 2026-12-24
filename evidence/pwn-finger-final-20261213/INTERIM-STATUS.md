> HISTORICAL REPORT — categorical loader/signing conclusions below are superseded.
> See [2026-12-14 native-client evidence](../pwn-finger-final-20261214/native-teegris-findings.md): startup deployment and native context communication succeed; fingerprint preparation reports trusted storage not ready.

# INTERIM STATUS — 2026-12-13 (owner-facing, honest)

## What is proven live right now
- QBT2000 sensor + kernel driver: working, device nodes present, sysfs reports name=QBT2000 vendor=QCOM.
- TZDev secure-world transport: enabled in kernel, /dev/tzdev + /dev/tziwsock present, /sys/class/tzdev/tzdev.
- Kernel: 4.14.253-g73727632c863-dirty #6, bootloader G975FXXSEFUL1, vbmeta orange.
- PIN fallback: existing infrastructure intact, will remain authoritative.
- Stock firmware artifacts for SM-G975F G975FXXS9DTK9 present on the workstation, matching the units's vendor partition for trustlet binaries (libtzld64, libteecl, libbauthtzcommon...).

## The actual TPP/TEEGris root cause
The QBT2000 driver is not a normal SPI scanner. It routes acquisition through TZDev into a
TrustZone trustlet (TEEGris). The trustlet binary itself is authentic but *loading it* is gated by:
- S-Boot signature check over `/startup.tzar` + `/etc/*` (sborem user daemon, RSA-verify);
- Samsung platform keys inside secure storage (`keystorage.bin`, RPMB) and TrustZone itself;
- production-line rollback counters (`androidboot.rp=14`, vbmeta) enforced by the bootloader.
The stock vendor userspace HAL (`vendor.samsung.hardware.biometrics.fingerprint@2.1-service`
and its libraries) is an OEM-signed Android binary with Bionic, SELinux `bauthserver_service`,
and Samsung platform-key dependencies. It cannot be run as-is on Nuxel's Fedora/Nuxel rootfs
without reimplementing — and nothing we can legitimately compile reproduces the secure
matcher inside the trustlet.

## Therefore
- A genuine secure fingerprint provider is *not currently reachable* from userspace on this
  Nuxel build. No userspace engineering produces one.
- A fake/software matcher, a mocked HAL, or a re-signed trustlet bypass is explicitly
  forbidden and I will not do it.
- The only legitimate way to a working scanner is to (a) get the fingerprint TEEGris trustlet
  loaded by a bootloader that accepts the matching Samsung-signed firmware, and (b) run the
  matching OEM userspace HAL against it, or (c) produce a signed native-compatible client for
  the TEEGris protocol if one becomes available from Samsung/legitimate sources.

## What I have done about it
- Verified the live state above via SSH (read-only).
- Extracted the stock vendor/product images and the QBT2000 driver source.
- Identified the exact stock trustlet set and bootloader gating.
- Recorded all of this in `tee-chain-findings.md`.

## What I will NOT do
- Flash an older/mismatched bootloader or firmware onto the test phone (bricks/anti-rollback).
- Patch sborem, forge signatures, or substitute a trustlet from another device.
- Introduce a software matcher, fake HAL, or mock production auth.
- Reboot or lock the phone based on a non-reachable provider.

## What must happen for the mission to move forward
Owner decision required (pick one):
1. **Provide matching OEM userspace + TEEGris bits for this exact bootloader/firmware** if
   available, so we can run the genuine provider against the live TZDev device. (Best.)
2. **Allow bootloader-level research with a known-good recovery plan** — i.e. boot a certified
   Samsung stable kernel/userspace combo where the fingerprint HAL was signed for, *without*
   bypassing signature checks (i.e. keeping the secure boot chain intact, only changing
   the Linux rootfs). This is high risk and needs your explicit consent.
3. **Accept safe PIN-only** for this device until Samsung-compatible secure bits are available.

The scanner artwork (`assets/nuxel-fingerprint.png`) is already wired into the lockscreen and
Settings. I will keep the truthful UI (scanner visible, "secure provider unavailable") and
guarantee the PIN fallback, but I will not fake an unlock.

# Nuxel boot chain (source-backed reconstruction)

## Confidence key
- **VERIFIED**: read from the running primary handset during rescue.
- **SOURCE-BACKED**: reconstructed from scripts/configuration in this repository or the handset’s documented engineering tooling.
- **OPAQUE**: vendor-controlled firmware/bootloader stage; source is not available.
- **UNVERIFIED**: requires physical qualification or missing evidence.
- **DEVICE-SPECIFIC**: primary vs secondary difference noted explicitly.

## Discoverable chain

1. **Hardware boot ROM — OPAQUE.** Exynos 9820 immutable first stage. No ROM source is present; no extraction was attempted.
2. **Vendor bootloader / verification / unlock — OPAQUE.** Samsung vendor stages and verification policy are not publicly source-backed. The handset’s live bootloader identifier was `G975FXXSEFUL1` (**VERIFIED**).
3. **Download Mode / Odin — SOURCE-BACKED.** Samsung Download Mode is vendor controlled. `scripts/nuxel-adb-flash-pack` and `scripts/s10plus-debug-pack` provide host-side discovery, backup, flashing, verification, and recovery recipes; these are not TWRP/Heimdall substitutes for every operation.
4. **Recovery entry and TWRP — SOURCE-BACKED.** Boot failure diagnostics and TWRP recovery-log capture are implemented by `scripts/s10plus-debug-pack/scripts/04-twrp-recovery-logs.sh` and `scripts/s10plus-debug-pack/docs/BOOTLOOP-DECISION-TREE.md`. Recovery path is separate from the native Linux rootfs; TWRP is not assumed on every boot.
5. **Partition layout — SOURCE-BACKED/DEVICE-SPECIFIC.** The running primary root filesystem is `/dev/sda25` with rootfs PARTUUID `52444E01-494F-2044-7379-7374656D0000` (**VERIFIED**). `/mnt/vendor/efs` is separately identified as `/dev/sda3` by the protected owner-window helper; no EFS data was copied. Partition names/numbers must be discovered on-device and are not assumed identical across `beyond2lte` and `beyond1ltexx`.
6. **Boot image format and kernel loading — SOURCE-BACKED.** The handset runs Linux 4.14.253-g73727632c863-dirty aarch64 (**VERIFIED**). Boot image construction, replacement, unpacking, and inspection are represented by `scripts/s10plus-replace-boot-kernel.py`, `scripts/s10plus-debug-pack/tools/inspect_android_boot.py`, and `scripts/nuxel-adb-flash-pack/scripts/05-preflight.sh`.
7. **DTB/DTBO and command line — SOURCE-BACKED/VERIFIED.** Live `/proc/cmdline` contains `androidboot.bootloader=G975FXXSEFUL1`, `androidboot.hardware=exynos9820`, `init=/init`, `root=/dev/sda25`, and the rootfs PARTUUID above. DT/DTBO sources and runtime variants were recovered from local build history in the vault; per-sensor selection remains device-specific.
8. **Initramfs and early userspace — SOURCE-BACKED.** `init=/init` is the live init entry. Startup guard and boot diagnostics are under `scripts/boot/startup/` and `scripts/boot/inspection/`; exact vendor initramfs content is deliberately not claimed.
9. **Rootfs discovery and mount — VERIFIED/SOURCE-BACKED.** Primary rootfs is mounted from `/dev/sda25`; `/dev/sda31` is the root mount in the live kernel namespace, consistent with the observed filesystem layout. Userdata and rootfs are distinct; userdata was not copied.
10. **Native Linux init and systemd — SOURCE-BACKED.** Nuxel service deployment/rollback and provision helpers live in `scripts/nuxel-provision-services.sh`, `scripts/nuxel-live-install.py`, and `scripts/rollback-restore-nuxel.sh`. Unit files are catalogued but not blindly installed.
11. **Hardware initialization, firmware, and networking — SOURCE-BACKED.** Subsystem diagnostics in `scripts/{camera,gnss,nfc,audio,telephony,gpu,sensors,networking,power}/` and `scripts/boot/startup/` cover firmware/controller bring-up; broad hardware completeness is unverified.
12. **Session, Wayland compositor, shell, and emergency paths — SOURCE-BACKED.** `nuxel-session.sh`, display/compositor helpers, `nuxel-console`, `nuxel-live-deploy.sh`, and the debug pack implement graphical startup and emergency recovery. `scripts/recovery/` documents host-side recovery; no recovery action was executed.

## Device-specific notes
- Primary `beyond2lte` / SM-G975F is the only device physically inspected.
- Secondary `beyond1ltexx` support is preserved from source/history only; no physical boot, partition, or recovery claim is made.
- Bootloader and hardware boot-ROM remain opaque; no source or protected stage was fabricated or extracted.

## Artifact policy
Raw partition images and large/proprietary firmware remain in the private vault. Git contains scripts, source, manifests, hashes, documentation, and small fixtures only. Evidence and limitations are recorded in `scripts/manifests/boot-chain-inventory.json` and the private vault report.

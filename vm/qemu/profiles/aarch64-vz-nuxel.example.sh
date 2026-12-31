#!/usr/bin/env bash
# Placeholder-only QEMU launch profile. Do not run until DISK_IMAGE is supplied.
set -euo pipefail
: "${DISK_IMAGE:?set DISK_IMAGE to a legal aarch64 guest disk image}"
: "${FIRMWARE:?set FIRMWARE to an ARM64 UEFI firmware path}"
: "${SSH_FORWARD_PORT:=2222}"
exec "${QEMU_BIN:-qemu-system-aarch64}" \
  -machine virt -accel hvf -cpu host -smp 4 -m 4096 \
  -bios "$FIRMWARE" \
  -drive "file=${DISK_IMAGE},if=virtio,format=qcow2" \
  -netdev "user,id=net0,hostfwd=tcp:127.0.0.1:${SSH_FORWARD_PORT}-:22" \
  -device virtio-net-pci,netdev=net0 \
  -display none -serial mon:stdio

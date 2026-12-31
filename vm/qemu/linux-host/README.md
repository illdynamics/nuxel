# Fedora QEMU user-mode host profile

Read-only facts captured from the source host:

- Package: `qemu-user-static` `2:10.1.5-1.fc43` and
  `qemu-user-static-aarch64`
- `qemu-aarch64-static --version`: `10.1.5 (qemu-10.1.5-1.fc43)`
- `binfmt_misc` status: enabled
- Registration `/proc/sys/fs/binfmt_misc/qemu-aarch64`:
  - interpreter `/usr/bin/qemu-aarch64-static`
  - flags `F`
  - ELF aarch64 magic
- `qemu-system-x86_64`, `qemu-system-aarch64`, `qemu-img`, `libvirt` and
  `buildah` were not installed.

## Reproducible use

This host can execute aarch64 user-space binaries via binfmt (`linux/arm64`
containers and cross-built test binaries). It cannot boot an ARM64 guest with
KVM/QEMU system emulation without installing the missing system emulator,
firmware and VM frontend packages.

No emulation test or container build was executed during rescue.

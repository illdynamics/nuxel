# QEMU rescue area

The Fedora source host had `qemu-user-static` 10.1.5 and registered
`qemu-aarch64-static` binfmt support, but **no QEMU system emulator** and no
`qemu-img` binary. No user-created QEMU launchers or QEMU system VM profiles were
found in the scoped locations.

- `linux-host/` records the verified user-mode/binfmt host configuration.
- `profiles/` is intentionally empty of profiles because none were recovered.

Do not treat the Mac `HVF` profiles in the parent `vm/` files as KVM QEMU
profiles. Do not treat x86_64 VirtualBox profiles as ARM64 equivalent.

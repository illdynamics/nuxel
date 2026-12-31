# QEMU rescue area

## Fedora R3 host

The Fedora source host had `qemu-user-static` 10.1.5 and registered
`qemu-aarch64-static` binfmt support, but **no QEMU system emulator** and no
`qemu-img` binary. No Fedora user-created QEMU launcher was found.

- `linux-host/` records the verified Fedora user-mode/binfmt configuration.
- `profiles/` now contains the concurrent Mac R2 placeholder/HVF template; no
  Fedora system profile was recovered.

## Mac R2 host

R2 recorded QEMU 11.2.0 with `qemu-system-aarch64` and `qemu-system-x86_64`,
plus Lima 2.3.2 and UTM 4.7.4. `profiles/aarch64-vz-nuxel.example.sh` is an
explicit placeholder template requiring a legal ARM64 image and UEFI firmware;
it is **not** a recovered original launch command.

Do not treat Mac `-accel hvf` templates as Fedora KVM profiles, and do not treat
x86_64 VirtualBox profiles as ARM64 equivalents.

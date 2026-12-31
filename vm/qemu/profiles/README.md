# QEMU profiles

This Mac has QEMU 11.2.0 for both `qemu-system-aarch64` and
`qemu-system-x86_64`, but no user-created QEMU VM launch script was found in the
bounded discovery pass. The supplied launch profile is a **template**, not a
claimed reconstruction of an existing VM. It requires a developer-supplied
legal ARM64 guest image and matching ARM64 UEFI firmware.

The original Mac-specific acceleration is Apple HVF (`-accel hvf`) with a
host CPU on Apple Silicon. Keep it in Mac profiles only; use `-accel tcg` for
portable emulation and validate the chosen guest architecture instead of
assuming HVF supports it.

R3 Fedora discovery found no system profile either; Mac and Fedora profiles stay separate.

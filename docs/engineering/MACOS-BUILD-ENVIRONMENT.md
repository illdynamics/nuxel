# macOS build environment

The Mac's build-chain evidence is recorded in `vm/inventory/toolchains.json`.
The observed host uses macOS 15.7.9 on Apple Silicon, Xcode CLT 26.3.0.0.1,
Apple Clang 17.0.0, GCC/GCC aarch64-elf 16.2.0, Rust 1.100.1, CMake 4.5.2,
Ninja 1.13.2, Meson 1.12.0, DTC 1.8.1, and ShellCheck 0.12.0.

For a fresh developer host, install Xcode Command Line Tools, Homebrew, Python
3.11/3.12, and the reviewed formulae listed in
`vm/provisioning/macos-host/README.md`. Guest-side package pins and SDK versions
cannot be reconstructed from the stopped VMs without a separate approved boot
and inspection. Do not copy compiler installs or SDK trees into Git.

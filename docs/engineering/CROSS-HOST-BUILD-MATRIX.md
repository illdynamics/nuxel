# Cross-host build compatibility matrix

**Evidence base:** Fedora R3 host capture, R1 handset manifests (`a3b66cfd`),
and R2 Mac VM/toolchain inventories (`00caae94`). R3 did not re-audit the Mac or
handset hardware and did not boot any guest.

## Host profiles and non-equivalence

| Property | Fedora R3 (captured) | Mac R2 (captured) | Handset R1 (captured) | Equivalence |
|---|---|---|---|---|
| Host architecture | x86_64 | Apple M1 Max, aarch64 | Galaxy S10+ Exynos 9820, aarch64 | **different** |
| Host OS | Fedora 43 Workstation, kernel 6.17.1 | macOS 15.7.9, Darwin 24.6.0 | Nuxel Fedora 43 ARM64 + Samsung Linux 4.14.253 | **different** |
| Native compiler | GCC 15.3.1 / Clang 21.1.8 | Apple Clang 17.0.0; GCC 16.2.0; aarch64-elf GCC 16.2.0 | on-device/project toolchains documented by R1 | **different** |
| ARM64 compiler | cross GCC/binutils 15.2.1/2.45 | native ARM64 + aarch64-elf GCC 16.2.0 | on-device source build paths | **not equivalent** |
| Build tools | CMake 3.31.11, Ninja 1.13.1, Meson/DTC absent | CMake 4.5.2, Ninja 1.13.2, Meson 1.12.0, DTC 1.8.1 | project scripts; R1 syntax/qualification checks passed | shared concepts, different versions |
| ARM64 execution | qemu-user-static 10.1.5 binfmt; no system emulator | native M1 Max; QEMU 11.2.0 system binaries | physical ARM64 device, read-only rescue | **different** |
| Virtualization | VirtualBox/Vagrant x86_64 only; no libvirt/KVM | Lima 2.3.2/VZ, UTM 4.7.4, QEMU/HVF; no VirtualBox/libvirt | none claimed | **not equivalent** |
| Containers | Podman 5.8.9/Docker 29.10.1 x86_64 + qemu-user | Podman 6.2.1/Docker 29.10.2 ARM64 | device rootfs/container paths not re-audited | different performance/SELinux behavior |
| GPU compute | RTX 3060, CUDA 13.2, driver 580.142 | Apple M1 Max GPU/Metal; no CUDA | Exynos/Mali device target | **not equivalent** |
| Device transport | Heimdall 2.2.2, ADB 37, udev rules | Mac R2 discovery did not qualify physical USB deployment | R1 read-only handset connection; no flash/reboot | shared protocol, host-specific access |
| VM recreation evidence | 2 unrelated VirtualBox/Vagrant configs excluded; 0 Nuxel guests | 3 records: 2 Lima partial, 1 stale UTM incomplete | n/a | partial/incomplete; no full reconstruction |

An x86_64 VirtualBox guest is never an ARM64 substitute. Mac `-accel hvf`
profiles are not Fedora KVM/QEMU profiles, and a cross-compiled x86_64 host
binary is not a target ARM64 build.

## Capability matrix

| Capability | Fedora R3 | Mac R2 | Handset R1 | Shared / reusable | Host-specific requirement or gap |
|---|---|---|---|---|---|
| Nuxel repo build scripts | full checkout + Podman/Docker | full checkout + Docker/Podman + Lima profiles | recovered tools and boot scripts | shell/Python logic, manifests, tests | explicit path/architecture adapters |
| Native x86_64 tools | GCC/Clang/CMake/Ninja/RPM | n/a (ARM64 host) | n/a | source tests | artifacts are host-specific |
| Native ARM64 builds | cross GCC/binutils + qemu-user | native ARM64, GCC/aarch64-elf, DTC, Meson | on-device build paths | package manifests, rootfs verifier | Fedora lacks aarch64 C++ cross compiler and DTC |
| ARM64 VM validation | **not runnable locally**: no QEMU system/libvirt | QEMU 11.2 + Lima/VZ; 2 Lima profiles partial, UTM bundle missing | physical target only | guest bootstrap and verification scripts | Fedora needs QEMU system/firmware; Mac stopped guests were not booted |
| Kernel cross-build | `aarch64-linux-gnu-gcc`, kernel CI script; no DTC/signing | aarch64-elf GCC 16.2, DTC 1.8.1; exact kernel build command not recovered | boot-chain and device-config sources; 12 stages documented | Kconfig/DT/evidence conventions | Mac guest package state and Fedora signing tools unavailable |
| Device-tree work | pyfdt 0.3 tools; DTC absent | DTC 1.8.1 | R1 boot/DT artifacts and stages | DTS/DTB transforms and verification | macOS/Fedora binary/tool differences |
| RPM packaging | rpm-build/rpmdevtools, no Mock/signing | container/Homebrew environment; no Mock evidence | target rootfs is Fedora 43 RPM-based | specs and Fedora container recipes | no Mock on Fedora; signing keys must never be imported |
| Container/OCI builds | Podman 5.8.9, Docker 29.10.1, Buildx | Podman 6.2.1, Docker 29.10.2 | image deployment history in evidence | Dockerfiles, Fedora 43 pins | Fedora lacks Buildah; no registry credentials imported |
| GPU/local compute | RTX 3060 + CUDA 13.2 + llama.cpp | Apple GPU/Metal only | target Mali/Exynos runtime | model-agnostic launch parameters | keep CUDA and Metal profiles separate |
| Hardware diagnostics | udev rules, Heimdall/ADB, device-tree, GPU smoke | Mac discovery did not qualify physical deployment | 41 tools across camera/fingerprint/gnss/nfc/audio/telephony/power | evidence schemas and diagnostic CLI conventions | host transport and permissions differ |
| Monitoring/profiling | ABRT/gdb/strace; perf/bpftrace/valgrind absent | Podman/Docker/QEMU tooling; profiling suite not reported | `r9_monitor.py` + diag pack | normalized diagnostic output | install/qualify profiling tools separately |
| VM reconstruction | 2 non-Nuxel configs inventoried; 0 Nuxel guests | 2 Lima partial + 1 UTM incomplete; no full profile | n/a | machine-readable inventory/profile schemas | guest package inventories and UTM bundle unavailable |

## Reusable inputs

- Repository-owned build/test/verification scripts and package manifests.
- Device-tree transforms and DTB inspection conventions.
- Kernel CI workflow/script pattern and explicit Nuxel Kconfig checks.
- R1 diagnostic tools and boot-chain stage model.
- R2 machine-readable VM/toolchain inventories and sanitized Lima/QEMU templates.
- Shared evidence, provenance, hash and validation schemas.

## Required host adapters

1. **Compiler:** Fedora uses `aarch64-linux-gnu-`; Mac uses Apple Clang or
   `aarch64-elf-`; on-device builds use target toolchains. Do not globalize one
   prefix.
2. **Execution/emulation:** Fedora qemu-user binfmt is user-mode; Mac QEMU/HVF
   and Lima/VZ are system virtualization; handset is physical ARM64. Keep
   separate profiles.
3. **Device access:** Fedora uses udev + Heimdall/ADB; Mac and handset paths need
   explicit platform checks and owner authorization.
4. **GPU:** CUDA on Fedora, Metal on Mac, Mali/Exynos on handset; never share one
   compiled GPU artifact.
5. **Paths:** repository root, model directory, VM image/firmware and shared
   workspace must be environment variables or placeholders.

## Compatibility verdict

- **Reusable:** Nuxel source/build/test logic, rootfs/package manifests,
  diagnostic protocols, DTB tooling, kernel CI pattern, VM/toolchain inventory
  schemas and validation scripts.
- **Not interchangeable:** x86_64 Fedora vs ARM64 Mac/handset, QEMU/VZ/HVF vs
  Fedora qemu-user/VirtualBox, CUDA vs Metal vs Mali, macOS vs Fedora vs handset
  device access.
- **Reproducibility status:** Mac R2 Lima profiles are partial (stopped guest
  package state unavailable), its UTM record is incomplete (bundle absent), and
  Fedora R3 recovered no Nuxel guest profile. No full three-host VM
  reconstruction was executed or claimed.

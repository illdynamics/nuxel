# Fedora 43 build environment

**Source host:** Fedora engineering laptop (local read-only source)
**Capture date:** 2026-12-31 UTC
**Machine-readable inventory:** [`vm/inventory/fedora-toolchains.json`](../../vm/inventory/fedora-toolchains.json)
**Reconstruction guide:** [`vm/provisioning/fedora-host/README.md`](../../vm/provisioning/fedora-host/README.md)
**Private raw evidence:** `~/x/nuxel-scavenge-vault/fedora/inventory/`

## Host baseline

| Property | Captured value |
|---|---|
| Distribution | Fedora Linux 43 (Workstation Edition), x86_64 |
| Running kernel | `6.17.1-300.fc43.x86_64` |
| Installed kernel packages | `6.17.1-300.fc43`, `6.18.8-200.fc43`; headers `6.18.3-200.fc43` |
| CPU | 11th Gen Intel Core i7-11800H, 16 logical CPUs |
| RAM | 33,376,059,392 bytes (~31 GiB) |
| GPU | NVIDIA GeForce RTX 3060 Laptop GPU, 6144 MiB, compute capability 8.6 |
| NVIDIA driver / NVML | `580.142` (NVML reports CUDA capability 13.0) |
| Root filesystem | XFS on `/dev/mapper/vg-lv`, 464 GiB, 93% used at capture |
| Virtualization | VirtualBox 7.2.22, Vagrant 2.4.9, QEMU user-static 10.1.5, Podman 5.8.9, Docker CE 29.10.1 |
| Missing virtualization | libvirt, virt-manager, virt-install, QEMU system emulators, `qemu-img`, cloud-init, Multipass, GNOME Boxes |

The hostname, `/proc/loadavg`, VM UUIDs/MACs and private registry data were
kept only in the private vault and are not committed.

## Native and cross toolchains

| Component | Installed identity | Notes |
|---|---|---|
| GCC / G++ | `15.3.1-1.fc43` | native x86_64 |
| Clang / LLVM | `21.1.8-6.fc43` | native x86_64 |
| GNU binutils | `2.45.1-5.fc43` | native x86_64 |
| AArch64 GCC | `gcc-aarch64-linux-gnu 15.2.1-1.fc43` | cross compiler present |
| AArch64 binutils | `binutils-aarch64-linux-gnu 2.45-1.fc43` | cross linker present |
| AArch64 G++ | **not installed** | `aarch64-linux-gnu-g++` absent |
| Make / CMake / Ninja | `4.4.1`, `3.31.11`, `1.13.1` | build systems present |
| Meson / DTC | **not installed** | required for some kernel/DT workflows |
| RPM build | `rpm 6.0.2`, `rpm-build 6.0.2`, `rpmdevtools 9.6` | present |
| Mock / Buildah | **not installed** | gaps for reproducible RPM/OCI builds |
| Rust / Cargo | `1.100.0-1.fc43` | rustup `1.29.3` also on PATH |
| Python | RPM `3.14.10`; PATH asdf `3.11.8` | dual interpreter risk documented |
| pip packages | `pyfdt 0.3`, NumPy `1.26.4`, Pillow `12.3.0`, torch `2.10.0`, `bpy 5.0.1` | PATH Python 3.11.8 |
| Git / Git LFS | `2.56.1`, `3.7.1` | global config was not exported |
| ShellCheck | `0.11.0` (asdf) | used for offline validation |
| GDB / strace | `18.1`, `7.3` | present |
| perf / bpftrace / valgrind | **not installed** | monitoring/profiling gaps |
| pesign / sbsigntools | **not installed** | signing workflows cannot be claimed reproducible |
| Vulkan/VA info tools | **not installed** | Mesa Vulkan drivers present; `vulkaninfo`/`vainfo` absent |

`gcc-aarch64-linux-gnu` plus QEMU user-static enable ARM64 user-space builds and
binfmt execution. They are **not** a native ARM64 host and do not provide a
bootable ARM64 VM.

## Container, emulation and virtualization

- **Podman** `5.8.9`; no Podman machine directory content and zero container
  metadata entries at capture. `buildah` was absent.
- **Docker CE** `29.10.1` with Buildx `0.39.1` and Compose `5.8.0`.
- **QEMU user-static** `10.1.5`; `qemu-aarch64-static` was registered in
  `/proc/sys/fs/binfmt_misc/qemu-aarch64` with flags `F`.
- **QEMU system** absent (`qemu-system-x86_64`, `qemu-system-aarch64`,
  `qemu-img` missing); no user QEMU launch profiles were found.
- **Libvirt/KVM** absent; no domain, network or storage-pool XML existed.
- **VirtualBox/Vagrant** present. Two unrelated security-lab configurations
  were inventoried and excluded from Nuxel reconstruction:
  `AutoWonQNet-v7` (poweroff VirtualBox guest with private disks/shared folders)
  and `phackinux` (unregistered Vagrantfile). See `vm/inventory/fedora-vms.json`.

## Kernel, boot, device and firmware tooling

Installed packages include:

- kernel/core/modules/devel/headers/tools for Fedora 43
- `dracut 107-8.fc43` with rescue, live, network and squash modules
- `kmod 34.2`, `kmod-nvidia` builds for running and installed kernels
- `flashrom 1.4.0`, `heimdall 2.2.2`, `heimdall-frontend`, `android-tools`
  `37.0.0p1`
- udev rules for Samsung/ADB (`51-android.rules`) and Heimdall `6601/685d/68c3`
- recovered software-only kernel CI script and workflow in
  `scripts/fedora/nuxel-variants/x-nuxel-old/`

No signing key, Secure Boot private key, bootloader change or firmware dump was
read or copied. `pesign`, `sbsigntools`, `dtc`, `perf` and `bpftrace` were not
installed, so exact signing/profiling parity is not demonstrated.

## GPU and local compute

- CUDA Toolkit `13.2.2`, `cuda-compiler-13-2`, `nvcc 13.2.86`
- NVIDIA driver `580.142`, Nsight Compute `2026.1.1`, Nsight Systems `2025.6.3`
- `/usr/local/bin/llama-server`: `0.4.0-dev (build 10811, commit 1863ac033)`,
  SHA-256 `b18b955c8183c8f2038e1cda5ad71b0c1c39e9e01097be6dfa20e5cb36722c61`
- `/x/llama.cpp` checkout:
  `1863ac0333fdf84b66c02bed947f066fa290b316`
- Relevant CMake cache: `Release`, `GGML_CUDA=ON`, `GGML_NATIVE=ON`,
  `BUILD_SHARED_LIBS=ON`, server/tests/examples enabled. Explicit
  `GGML_AVX*` switches were `OFF`; native CPU detection controlled features.
- Eight sanitized model launch profiles are in
  `scripts/fedora/gpu/llama-profiles/`; no GGUF weights or runtime state were
  recovered.

## Repositories and package identities

`/etc/yum.repos.d/` contained 19 files. Eleven relevant public definitions were
sanitized into `vm/provisioning/fedora-host/dnf-repositories/`: Fedora base,
updates and OpenH264; RPM Fusion free/nonfree and NVIDIA driver; CUDA Fedora 43;
Docker CE; and VirtualBox. Personal/container-credential-related repository
files (for example ZeroTier and unrelated vendor repos) were not imported.
No repository credentials or query tokens were present in the selected files
after sanitization.

The complete 679-line relevant package table is
`vm/provisioning/fedora-host/packages-relevant.tsv`; the private vault retains
the full RPM inventory (`rpm-all.tsv`, 197 KiB).

## Reproducibility limitations

1. Rolling Fedora/RPM Fusion/CUDA/Docker/VirtualBox repositories may no longer
   serve the exact EVR values captured here; use the TSV as the source-of-truth
   snapshot and re-benchmark newer packages.
2. Missing packages block exact parity for DTC/Meson/Mock/Buildah/pesign/sbsigntools,
   QEMU system/libvirt, perf/bpftrace/valgrind and Vulkan/VA info.
3. Kernel packages for 6.18.8 coexist with the running 6.17.1 kernel and carry
   different kmod-NVIDIA builds.
4. Python 3.14 RPM and Python 3.11.8 asdf environments differ; the recovered
   `pyfdt` tools were validated against the latter environment's package, not
   by execution.
5. No package refresh, install, removal, repository change, service restart or
   VM operation was performed during capture.

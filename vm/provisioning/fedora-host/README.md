# Fedora 43 engineering-host reconstruction

This profile reconstructs the **x86_64 Fedora development/GPU host** used for
Nuxel cross-builds, device tooling and local compute. It is not an ARM64 target
VM and it is not a phone rootfs recipe.

> Do not run these provisioning steps on the rescued Fedora source host. They
> are recorded for building a fresh replacement host. No package was installed,
> removed or updated during rescue.

## Captured host profile

See `host-fingerprint.json`, `../../inventory/fedora-toolchains.json` and
`packages-relevant.tsv`.

- Fedora Linux 43 Workstation, x86_64
- Running kernel `6.17.1-300.fc43.x86_64` (kernel 6.18.8 packages also installed)
- Intel i7-11800H, 16 logical CPUs, ~31 GiB RAM
- NVIDIA GeForce RTX 3060 Laptop GPU, 6 GiB, driver 580.142
- CUDA Toolkit 13.2.2, `nvcc` 13.2.86
- GCC 15.3.1, GCC aarch64 cross 15.2.1, Clang/LLVM 21.1.8, binutils 2.45.1
- CMake 3.31.11, Ninja 1.13.1, RPM 6.0.2, Podman 5.8.9, Docker CE 29.10.1
- QEMU user-static 10.1.5 (aarch64 binfmt enabled); no QEMU system/libvirt
- VirtualBox 7.2.22, Vagrant 2.4.9
- Git 2.56.1, Git LFS 3.7.1, Rust/Cargo 1.100.0, Python RPM 3.14.10
- PATH Python 3.11.8 (asdf) with `pyfdt 0.3`, NumPy 1.26.4, Pillow 12.3.0,
  torch 2.10.0 and Blender `bpy` 5.0.1
- Heimdall 2.2.2, Android tools 37.0.0p1, Flashrom 1.4.0, Dracut 107, kmod 34.2

## 1. Base repositories

The selected public repository definitions are in `dnf-repositories/`:
Fedora 43, updates, Cisco OpenH264, RPM Fusion free/nonfree and NVIDIA driver,
CUDA Fedora 43, Docker CE and VirtualBox. They were derived from
`/etc/yum.repos.d/` with only safe keys retained and credentials/query tokens
stripped.

Review the `.repo` files and install them on a **new** host, then import RPM
signing keys according to the repository instructions before installing
packages.

## 2. Build and device package set

The original relevant package identities are recorded verbatim in
`packages-relevant.tsv` (name, EVR, architecture, source RPM). A fresh host can
start from these package names; exact EVR pins may no longer be available from
rolling repositories:

```bash
# Review first. Run only on a fresh reconstruction target.
sudo dnf install -y   gcc gcc-c++ clang llvm binutils make cmake ninja-build pkgconf   autoconf automake libtool patch flex bison bc cpio   gcc-aarch64-linux-gnu binutils-aarch64-linux-gnu   glibc-devel openssl-devel elfutils-devel sqlite-devel   rpm-build rpmdevtools rpm-sequoia   podman docker-ce docker-ce-cli docker-ce-rootless-extras   docker-buildx-plugin docker-compose-plugin   qemu-user-static qemu-user-static-aarch64 qemu-guest-agent   VirtualBox-7.2 vagrant   kernel-devel kernel-headers dracut kmod   heimdall heimdall-frontend android-tools flashrom   xorg-x11-drv-nvidia-cuda nvidia-persistenced nvidia-settings   nvidia-gpu-firmware cuda-toolkit-13-2 cuda-compiler-13-2   nsight-compute-2026.1.1 nsight-systems-2025.6.3   mesa-vulkan-drivers bluez firewalld   python3 python3-devel python3-pip rust cargo   git git-lfs jq gdb strace abrt abrt-cli
```

Check the exact NVIDIA driver/CUDA compatibility with the replacement GPU and
kernel before installing. The source host used driver 580.142 with CUDA 13.2.2.

## 3. Python and device-tree dependencies

Install `pyfdt==0.3` into the Python environment used by
`scripts/fedora/device-tree/bin/*.py`, for example:

```bash
python3 -m pip install pyfdt==0.3
```

The source host's default PATH Python was 3.11.8 via asdf, while Fedora RPM
provided Python 3.14.10. Record which interpreter is active.

## 4. llama.cpp / GPU worker

`gpu-worker-profile.json` records the RTX 3060 profile and exclusions.
`scripts/fedora/gpu/llama-cpp-build-config.txt` contains the recovered CMake
cache values. A source-backed CMake invocation is:

```bash
cmake -S llama.cpp -B build -G Ninja   -DCMAKE_BUILD_TYPE=Release   -DGGML_CUDA=ON -DGGML_NATIVE=ON   -DBUILD_SHARED_LIBS=ON   -DLLAMA_BUILD_SERVER=ON -DLLAMA_BUILD_TESTS=ON -DLLAMA_BUILD_EXAMPLES=ON
cmake --build build --target llama-server -j"$(nproc)"
sudo install -m 0755 build/bin/llama-server /usr/local/bin/llama-server
```

Source snapshot: `/x/llama.cpp` commit
`1863ac0333fdf84b66c02bed947f066fa290b316`; resulting `/usr/local/bin/llama-server`
reported `0.4.0-dev (build 10811, commit 1863ac033)`.
Do not copy GGUF model files into Git.

## 5. Virtualization

- VirtualBox + Vagrant were present; two non-Nuxel persistent configs were
  inventoried and excluded from rebuild (`../../inventory/fedora-vms.json`).
- Libvirt, virt-manager, virt-install, GNOME Boxes, Multipass and cloud-init
  were not installed.
- QEMU system emulator and `qemu-img` were not installed. Only user-mode static
  emulation and aarch64 binfmt were available.

## Known gaps for exact parity

- No aarch64 C++ cross compiler (`aarch64-linux-gnu-g++`)
- No Meson, DTC, Mock, Buildah, pesign, sbsigntools
- No QEMU system emulators, qemu-img, libvirt, cloud-init, Multipass, boxes
- No perf, bpftrace, valgrind, vulkan-tools or libva-utils
- GPU AVX/AVX2/AVX512 CMake flags were explicitly OFF while `GGML_NATIVE=ON` was
  used; reproduce with matching compiler/target or re-benchmark
- Boot/signing workflows cannot be claimed reproducible without the missing
  signing/inspection tools and private keys (keys must never be imported)

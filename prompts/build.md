# OPERATION PENGUIN FACTORY
## Dual native ARM64 WebKitGTK buildstreets on Apple Silicon

## 1. Mission

Build and configure two complete, reusable, production-grade local WebKitGTK buildstreets on my MacBook Pro M1 Max with 32 GB RAM.

These buildstreets will be used for future Nuxel WebKitGTK releases so that we no longer need to perform enormous multi-hour compilations directly on the Samsung Galaxy S10+.

Prepare the infrastructure now. Do not start another full WebKitGTK compilation unless explicitly authorized.

Repository:

https://github.com/illdynamics/nuxel

Local repository:

`/Users/wicked/x/nuxel`

Required build targets:

- Buildstreet 01: WebKitGTK GTK3 / API 4.1.
- Buildstreet 02: WebKitGTK GTK4 / API 6.0.

Initial source baseline: WebKitGTK 2.54.1, subject to verification against the actual Nuxel source versions and patches.

Both buildstreets must produce native Linux AArch64 binaries compatible with their respective Nuxel target environments.

This is an action mission. Install, configure, implement and validate the infrastructure rather than merely writing a proposal.

## 2. ABSOLUTE NON-INTERFERENCE GUARDRAILS

Another agent is currently completing the WebKitGTK GTK4 compilation and Stremio qualification on the physical Samsung Galaxy S10+.

DO NOT INTERRUPT IT.

- Do not reboot the phone.
- Do not launch any compilation on the phone.
- Do not terminate any existing processes.
- Do not modify the live device.
- Do not deploy anything to the phone.
- Do not modify its build directories.
- Do not change its swap configuration.
- Do not change its graphics configuration.
- Do not switch branches in an existing active Git worktree.
- Do not modify files being used by another agent.
- Do not interrupt existing tmux sessions.
- Do not merge or modify PR #108.
- Do not interfere with the current PERF18W mission.

Read-only inspection of repository configuration and existing build receipts is allowed.

If necessary, use a separate temporary Git worktree or independent clone for inspecting source code.

This mission runs entirely on the Mac.

## 3. Local-only infrastructure

Create the local buildstreet entry point under:

`/Users/wicked/x/nuxel/.buildstreets/`

Keep the entire directory gitignored.

Use the repository-local Git exclusion file obtained through:

`git rev-parse --git-path info/exclude`

Add:

```gitignore
/.buildstreets/
```

Do not modify the tracked `.gitignore` unless explicitly authorized.

Verify the exclusion with `git check-ignore`.

Do not commit or push this infrastructure during this mission.

The buildstreet scripts, configuration, local manifests, logs, caches, virtual machine data and generated artifacts must remain local.

Large VM disks and compiler caches may live outside the repository in a dedicated local directory, referenced by the buildstreet configuration.

Provide a documented backup/export mechanism for the local buildstreet configuration so it can be recovered independently of the repository.

## 4. Inspect the existing Nuxel implementation

Inspect the latest relevant repository state, including:

- Main branch.
- Current PERF18W feature branch.
- Existing native WebKitGTK build scripts.
- Existing GTK3 and GTK4 build receipts.
- Existing WebKitGTK source patches.
- Custom Mesa/Kbase integration.
- Existing deployment scripts.
- Existing graphics artifact manifests.
- Git LFS artifact conventions.
- Target Fedora package versions.
- Target GNOME Flatpak runtime versions.

Relevant locations include:

```text
tools/s10plus/a67/webkit/
tools/s10plus/a67/stage-webkitgtk6-gpu-flatpak.sh
tools/s10plus/a67/gen-gpu-manifest.py
services/nuxel-bridge/src/flatpak_provider.py
release/s10plus/gpu/
docs/perf18w/
```

Discover actual filenames and configurations rather than assuming these paths are exhaustive.

Pay particular attention to:

- The Kbase DMA-BUF patch.
- AcceleratedSurface.cpp.
- AcceleratedBackingStore.cpp.
- Surfaceless EGL integration.
- EGL DMA-BUF export.
- GBM handling.
- WebKit GPUProcess behavior.
- The corrected WTF Vector FillWith constructor.
- The GTK4 Flite dependency failure.
- Existing compiler and memory-related workarounds.

Do not freeze the buildstreets to an obsolete patch revision while the current PERF18W agent is still applying fixes.

Implement a controlled source synchronization mechanism so future builds can consume the final qualified Nuxel commit.

## 5. Native Apple Silicon virtualization

Inspect the Mac's existing development environment.

Determine whether a suitable native ARM64 Linux virtualization solution is already installed, such as:

- Lima.
- Colima.
- UTM.
- OrbStack.
- Another Apple Virtualization Framework-based solution.

Prefer an existing suitable installation.

If none exists, install and configure an appropriate lightweight, hardware-virtualized ARM64 Linux environment.

Prefer native Apple Silicon virtualization over QEMU CPU emulation.

Requirements:

- Linux AArch64 guest.
- Native ARM64 execution.
- Persistent Linux filesystem.
- Persistent compiler caches.
- Sufficient virtual disk capacity.
- Reliable host-to-guest file transfer.
- Reproducible provisioning.
- CLI-accessible build execution.
- Clean shutdown and restart support.

Do not compile macOS ARM64 Mach-O binaries for Nuxel.

The resulting binaries must be Linux AArch64 ELF binaries.

Apple Silicon is the build machine, not the target graphics platform.

The Mac's Apple GPU is not a substitute for the Samsung Mali-G76 during runtime qualification.

## 6. Resource allocation

Inspect actual CPU, memory and disk availability.

Suggested initial configuration for the M1 Max:

- VM CPUs: 8.
- VM memory: 22–24 GiB.
- Persistent virtual disk: 120–160 GiB, expandable and preferably sparse.
- Initial Ninja parallelism: 4–6.
- Increase parallelism only after measured memory qualification.
- Reserve sufficient memory and CPU resources for macOS.

Do not blindly allocate all host RAM.

Do not run both full WebKitGTK builds simultaneously unless resource measurements demonstrate that it is safe.

Implement a shared build lock to prevent accidental concurrent heavyweight builds.

Use the Linux guest filesystem for active source trees, compiler caches and build directories.

Avoid performing thousands of compilation operations directly on slow host-mounted shared filesystems.

Export only required artifacts, logs and metadata back to macOS.

## 7. Buildstreet directory structure

Create a clean local structure similar to:

```text
.buildstreets/
├── README.md
├── config/
│   ├── common.env
│   ├── gtk3.env
│   └── gtk4.env
├── scripts/
│   ├── bootstrap.sh
│   ├── doctor.sh
│   ├── sync-sources.sh
│   ├── preflight.sh
│   ├── build-gtk3.sh
│   ├── build-gtk4.sh
│   ├── resume.sh
│   ├── package.sh
│   ├── verify.sh
│   ├── status.sh
│   └── export-artifacts.sh
├── gtk3/
├── gtk4/
├── manifests/
├── logs/
├── artifacts/
└── state/
```

Adapt this layout if necessary.

Maintain independent GTK3 and GTK4 build directories, configuration, staging directories and receipts.

Source archives may be shared.

Patched source trees must be isolated when their patch sets differ.

Compiler caches may be shared where compiler identity, target environment and cache keys make reuse safe.

## 8. Buildstreet 01 — GTK3 / WebKitGTK 4.1

Create the complete GTK3 build environment.

Target:

- WebKitGTK API 4.1.
- GTK3.
- Linux AArch64.
- Nuxel's native Fedora-based userspace.
- Existing Nuxel Kbase/DMA-BUF implementation.

Start with the exact source version and build flags from the currently qualified native Nuxel GTK3 build.

Use:

```bash
-DUSE_GTK4=OFF
```

Determine all other configuration flags from the verified existing implementation.

Match the target device's:

- Fedora release.
- GLIBC ABI.
- GLib ABI.
- GTK3 ABI.
- GStreamer ABI.
- libsoup ABI.
- ICU ABI.
- C++ runtime ABI.
- Graphics-related dependencies.

Use a matching Fedora ARM64 build environment or pinned compatible sysroot.

Do not assume that compiling against the latest Fedora release produces binaries compatible with the phone.

Preserve all existing Nuxel-specific hardware acceleration and zero-copy patches.

The expected output includes:

- libwebkit2gtk-4.1.
- libjavascriptcoregtk-4.1.
- WebKit helper processes.
- Injected bundles.
- Runtime resources.
- Required symbolic links.
- Complete runtime dependency metadata.

## 9. Buildstreet 02 — GTK4 / WebKitGTK 6.0

Create the complete GTK4 build environment.

Target:

- WebKitGTK API 6.0.
- GTK4.
- Linux AArch64.
- Stremio's actual GNOME Flatpak runtime.
- Nuxel's custom Kbase/DMA-BUF implementation.

Initial runtime target:

`org.gnome.Platform/aarch64/50`

Verify the actual runtime version used by Stremio before building.

Prefer the matching GNOME SDK ARM64 environment for compilation, or an equivalently pinned and verified runtime-compatible sysroot.

Do not compile against arbitrary Fedora host dependencies and assume they will exist inside Flatpak.

Use the matching SDK branch and record its exact OSTree commit or equivalent immutable identifier.

Use:

```bash
-DUSE_GTK4=ON
-DUSE_FLITE=OFF
-DENABLE_SPEECH_SYNTHESIS=OFF
```

Verify that these options are recognized and effective in the selected WebKitGTK source version.

The Flite and speech synthesis settings are mandatory for the current Stremio-specific profile unless a future compatible runtime explicitly provides the required dependencies.

Preserve the distinction between this Stremio-compatible profile and any future general-purpose GTK4 build requiring speech synthesis.

Derive remaining options from the final qualified PERF18W configuration.

Do not silently enable dependencies absent from the target runtime.

Expected output includes:

- libwebkitgtk-6.0.
- libjavascriptcoregtk-6.0.
- WebKitWebProcess.
- WebKitNetworkProcess.
- WebKitGPUProcess, where applicable.
- Injected bundles.
- Required typelibs.
- Runtime resources.
- Complete runtime dependency metadata.

## 10. Prevent another Flite fiasco

The previous Samsung GTK4 build took many hours and then failed inside Stremio because the compiled WebKitGTK library linked against:

`libflite.so.1`

GNOME Platform 50 did not provide that dependency.

This must never happen again.

Implement mandatory pre-build dependency qualification.

Before starting a full compilation:

1. Inventory the actual target runtime libraries.
2. Inventory the build environment libraries.
3. Compare expected dependency versions.
4. Validate configured optional features.
5. Check CMake configuration results.
6. Reject unsupported or unexpected enabled dependencies.
7. Compile and link lightweight dependency probes.
8. Test those probes against the target runtime environment.
9. Record the results in a machine-readable preflight receipt.

After compilation:

1. Inspect ELF DT_NEEDED entries.
2. Inspect SONAMEs.
3. Inspect GLIBC and GLIBCXX symbol version requirements.
4. Resolve the complete transitive dependency closure.
5. Inspect RPATH and RUNPATH.
6. Verify all helper executables.
7. Verify dynamically loaded dependencies where practical.
8. Run runtime loader and process-startup smoke tests in the matching target environment.

A matching SONAME alone is insufficient.

A successful compilation alone is insufficient.

A host-side `ldd` result alone is insufficient.

Never execute untrusted binaries merely to inspect their dependencies.

Use static ELF inspection and controlled target-runtime loader tests.

Fail closed if runtime compatibility cannot be established.

## 11. Source and patch management

Implement reproducible source synchronization.

Requirements:

- Download official WebKitGTK source archives.
- Verify source hashes.
- Pin exact source versions.
- Pin exact Nuxel Git commits.
- Preserve the applied patch inventory.
- Verify patch checksums.
- Apply patches deterministically.
- Reject unexpected patch fuzz or failed hunks.
- Detect already-applied patches.
- Detect source tree modifications.
- Record complete build provenance.

Do not automatically download and build the latest upstream version without checking patch compatibility.

Support explicit source version and Nuxel commit selection.

Example:

```bash
./scripts/sync-sources.sh \
  --webkit-version 2.54.1 \
  --nuxel-ref <qualified-commit>
```

Do not treat the current incomplete PERF18W branch as the final qualified source until its agent finishes the mission.

## 12. Incremental compilation and compiler caching

Configure a persistent compiler cache using ccache or an equivalent suitable tool.

Suggested cache capacity:

30–50 GiB, adjusted to actual available disk space.

Use appropriate CMake compiler launcher settings.

Implement:

- Persistent source archives.
- Persistent patched source trees.
- Persistent build directories.
- Persistent CMake configuration.
- Persistent Ninja state.
- Persistent compiler cache.
- Incremental rebuild support.
- Automatic resume after interrupted builds.
- Explicit clean-build mode.
- Safe handling of changed feature flags.
- Build configuration fingerprints.

Normal builds must reuse compatible previous compilation outputs.

Never clean a successful build directory automatically.

Do not reuse incompatible objects between GTK3 and GTK4 configurations.

Changing ABI, compiler, source version, sysroot or feature configuration must be handled correctly.

Do not use `-march=native` or `-mcpu=native` on the Apple Silicon build host.

Generate instructions supported by the Samsung Exynos 9820 CPU architecture.

Preserve the qualified Nuxel target optimization flags or use a conservative compatible AArch64 baseline.

## 13. Build orchestration

Provide simple commands from the Mac terminal.

Desired interface:

```bash
cd /Users/wicked/x/nuxel/.buildstreets

./scripts/bootstrap.sh
./scripts/doctor.sh
./scripts/preflight.sh gtk3
./scripts/preflight.sh gtk4

./scripts/build-gtk3.sh
./scripts/build-gtk4.sh

./scripts/status.sh
./scripts/resume.sh gtk3
./scripts/resume.sh gtk4

./scripts/package.sh gtk3
./scripts/package.sh gtk4

./scripts/verify.sh gtk3
./scripts/verify.sh gtk4

./scripts/export-artifacts.sh
```

These are desired interfaces; implement them or provide an equally simple documented CLI.

Support:

- Configurable Ninja job counts.
- Build logs.
- Timestamped build receipts.
- Progress reporting.
- Elapsed time.
- CPU and RAM monitoring.
- Disk-space monitoring.
- Cache hit statistics.
- Graceful cancellation.
- Resume without unnecessary recompilation.
- Reliable exit-code handling.

Ensure that piping output through `tee` or `tail` never masks compilation or installation failures.

Use proper shell error handling and pipeline status verification.

## 14. Packaging

Prepare a complete packaging pipeline for both runtime variants.

Suggested outputs:

```text
nuxel-webkitgtk-4.1-aarch64-2.54.1.tar.zst
nuxel-webkitgtk-6.0-aarch64-2.54.1.tar.zst
```

Use actual verified source versions in filenames.

Include:

- Runtime shared libraries.
- Required helper processes.
- Injected bundles.
- Runtime resources.
- Symbolic links.
- Required metadata.
- Licenses.
- SHA256SUMS.
- Build manifest.
- Runtime compatibility receipt.
- Patch inventory.

Keep development headers, debug symbols and compiler objects separate from the production runtime payload.

Preserve executable permissions and relative symbolic links.

Generate Git LFS-ready archives without automatically adding them to Git.

Provide a separate explicit export operation that prepares qualified artifacts for the existing Nuxel release directory structure.

Do not overwrite the current PERF18W artifacts.

Do not push any artifacts during this setup mission.

## 15. Build provenance

Generate a machine-readable manifest for every future build.

Include:

- WebKitGTK source version.
- API version.
- GTK major version.
- Nuxel source commit.
- Source archive SHA-256.
- Patch SHA-256 values.
- Compiler version.
- Linker version.
- CMake version.
- Ninja version.
- Target architecture.
- Target CPU baseline.
- Build flags.
- Target Fedora release or GNOME SDK/runtime commit.
- Dependency inventory.
- Artifact SHA-256.
- Artifact size.
- Build duration.
- Compiler cache statistics.
- Build completion status.
- ABI qualification status.
- Live hardware qualification status.

Do not mark an artifact as hardware-qualified merely because it compiled successfully on the Mac.

Actual Mali-G76, EGL, DMA-BUF, compositor and DECON qualification must eventually happen on the Samsung.

## 16. Validate infrastructure WITHOUT full compilation

The immediate objective is to have both buildstreets READY.

Do not spend hours compiling WebKitGTK during this setup mission.

Validate both environments through:

- Successful VM startup.
- Native Linux AArch64 execution.
- Successful dependency installation.
- Successful source archive retrieval.
- Source hash verification.
- Patch dry runs.
- CMake configuration.
- Ninja build graph generation.
- Ninja dry-run execution.
- Lightweight C and C++ compilation.
- ELF architecture verification.
- Target runtime dependency probes.
- Compiler cache functionality.
- Artifact packaging smoke tests.
- Resume mechanism checks.
- Build locking checks.
- Git exclusion verification.

A small compilation smoke test is authorized.

A complete WebKitGTK compilation is NOT authorized during this setup mission.

If CMake configuration requires a small amount of generated code or dependency compilation, that is acceptable.

Clearly distinguish:

- Infrastructure ready.
- Preflight passed.
- Full build not yet executed.
- Hardware qualification not yet executed.

## 17. Future hardware qualification

Prepare, but do not execute, the future workflow:

```text
Mac M1 Max
    ↓
Native ARM64 Linux build
    ↓
Target ABI qualification
    ↓
Runtime packaging
    ↓
SHA-256 verification
    ↓
Nuxel artifact integration
    ↓
Git LFS preservation
    ↓
Samsung deployment
    ↓
Live Mali-G76 / DMA-BUF qualification
```

The phone should only need to install and validate the completed runtime artifacts.

No multi-hour on-device compilation should be necessary for normal future WebKitGTK updates.

Do not claim this until the first Mac-built artifacts have passed actual Samsung deployment and runtime testing.

## 18. Documentation

Create a complete local README under `.buildstreets/`.

Explain:

- Architecture.
- VM setup.
- Resource allocation.
- GTK3 buildstreet.
- GTK4 buildstreet.
- Target runtime compatibility.
- Source synchronization.
- Patch management.
- Dependency preflight.
- Compilation.
- Incremental rebuilds.
- Resume behavior.
- Compiler caching.
- Packaging.
- Artifact verification.
- Git LFS integration.
- Future phone deployment.
- Backup and restoration.
- Troubleshooting.
- Updating WebKitGTK versions.
- Updating GNOME SDK versions.
- Updating Fedora target versions.

Include a short quick-start section showing exactly which commands I need to run for the next Nuxel WebKitGTK build.

## 19. Definition of DONE

- [ ] Existing Samsung compilation completely untouched.
- [ ] Existing agents and worktrees untouched.
- [ ] Native ARM64 Linux virtualization operational on Mac.
- [ ] GTK3 build environment provisioned.
- [ ] GTK4 build environment provisioned.
- [ ] Correct target ABIs identified.
- [ ] GNOME SDK/runtime compatibility established.
- [ ] Flite dependency protection implemented.
- [ ] Source synchronization implemented.
- [ ] Nuxel patch management implemented.
- [ ] Both CMake configurations validated.
- [ ] Both Ninja build graphs generated.
- [ ] Compiler caching configured.
- [ ] Incremental build support implemented.
- [ ] Resume support implemented.
- [ ] Build locking implemented.
- [ ] Dependency preflight implemented.
- [ ] Packaging scripts implemented.
- [ ] Artifact verification implemented.
- [ ] Lightweight ARM64 compilation smoke tests passed.
- [ ] Local documentation completed.
- [ ] Entire buildstreet directory gitignored.
- [ ] No unintended tracked repository modifications.
- [ ] No full WebKitGTK compilation started.
- [ ] No phone deployment performed.
- [ ] No Git commits or pushes performed.

## 20. Final report

Provide:

- Buildstreet location.
- VM technology selected.
- Guest Linux distribution.
- VM CPU allocation.
- VM RAM allocation.
- VM disk allocation.
- Actual target Fedora ABI.
- Actual target GNOME SDK/runtime.
- GTK3 configuration status.
- GTK4 configuration status.
- Compiler cache configuration.
- Dependency preflight results.
- Smoke test results.
- Git exclusion verification.
- Estimated future build durations, clearly marked as estimates.
- Exact commands for future builds.
- Remaining limitations.
- Confirmation that the existing Samsung compilation was not interrupted.

## FINAL DIRECTIVE

Build the factory, not another batch of products.

Prepare both buildstreets completely.

Make them reproducible, persistent, incremental and runtime-compatible.

Prevent another eight-hour compilation from failing because of one missing dependency.

Keep everything local and gitignored.

Leave the Samsung alone.

The next time we need WebKitGTK for Nuxel, our M1 Max Penguin Factory should be ready to do the heavy lifting.

EXECUTE NOW.

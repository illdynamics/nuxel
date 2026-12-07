NUXEL PERF18V — THE ABSOLUTE FINAL BOSS: M1 MAX BUILD OFFLOAD EDITION
OPERATION PERSISTENT BUTTERSMOOTH PENGUIN — FULL NATIVE WEBKIT DMA-BUF, SYSTEM-WIDE GRAPHICS ACCELERATION AND v0.9.41-beta PRODUCTION RELEASE
Repository: https://github.com/illdynamics/nuxel

Working branch: cs/perf18v-butter-smooth-final

Historical offline baseline: 740dc7b75af71c5277354c86df87850184642ce3 (not a reset target).

Latest owner-supplied live checkpoint commit: a0a0c9ec (verify against current local and remote HEAD; preserve all newer work).

Development/build host: Apple MacBook Pro M1 Max, 32 GB RAM, Apple Silicon ARM64, macOS.

Primary compilation environment: hardware-virtualized ARM64 Linux on the Mac, matching the actual Nuxel target userspace and build ABI.

Physical deployment and qualification target: the connected Samsung S10+. All changed production components must be installed and exercised on this device. Mac-side success is not device-side success.

Previous implementation branch: cs/perf18u-final-boss-offline

Final pull request: https://github.com/illdynamics/nuxel/pull/104

Merge destination: main

Mandatory final release: v0.9.41-beta

Device: Samsung Galaxy S10+ SM-G975F / beyond2lte

SoC: Exynos 9820

GPU: Mali-G76 MC12
PRIMARY DIRECTIVE — ONE MISSION, ONE RESULT
FINISH THE ENTIRE NUXEL GRAPHICS IMPLEMENTATION.

This is an autonomous execution mission, not a research assignment, audit, planning exercise or partial implementation request.

The owner authorizes all necessary repository changes, local ARM64 Linux VM/container provisioning on the Mac, native ARM64 Linux compilation on the Mac, package installation, dependency resolution, controlled service restarts, live deployment, device rebooting, regression testing, performance testing, Git commits, pushes, PR finalization, main integration and release publication required to accomplish this mission. Use existing tools or reputable free tooling; do not purchase software or bypass platform permissions.

The owner explicitly changes the previous build-on-phone requirement: all substantial new or remaining compilation must run on the Mac in a target-compatible ARM64 Linux environment, not on the phone. This supersedes any older handoff or script instruction requiring a phone-local build. Native here means native AArch64 Linux target code, not macOS binaries. The phone remains the authoritative hardware acceptance target.

Do not turn this into a build infrastructure-only project. Establish the minimum reliable build environment, use it immediately to finish the complete graphics mission, and leave a reproducible build path behind. The final deliverable is the working, persistently accelerated live phone and qualified release, not a VM or a successful compiler log.

The owner authorizes the use of the existing SSH connection, USB SSH connection and USB serial console for device management and recovery.

Execute all necessary authorized actions without repeatedly requesting permission for ordinary implementation steps.

Respect actual execution permissions and security boundaries. Do not bypass authentication, disable security protections or expose credentials.

Do not optimize for token consumption or mission duration at the expense of successful completion.

Do not stop after writing code.

Do not stop after compiling code.

Do not stop after deploying code.

Do not stop after a successful EGL probe.

Do not stop after obtaining the first smooth frame.

Do not stop after producing a status report.

The objective is a fully implemented, genuinely hardware-accelerated, zero-copy-capable, persistent and stable production Nuxel installation that remains ButterSmooth during normal use and after reboot.

Every implementation failure encountered must be corrected and retested.

Preserve durable execution checkpoints, especially during long compilation stages, so interrupted agent sessions can resume without repeating completed work.
ACTION 00 — RECONCILE THE IMPLEMENTATION AND CONNECT
Start from cs/perf18v-butter-smooth-final.

Fetch the latest repository state.

Preserve all newer legitimate commits and reconcile with the current main branch before final qualification.

Do not force-push or discard existing work.

Read the actual implementation and these existing handoffs:
- docs/perf18s/perf18v-offline-handoff.md
- docs/perf18s/perf18v-finalization.md
- docs/perf18s/live-checkpoint.md
- docs/perf18s/perf18v-live-checkpoint.md (including the PERF19 reconciliation and the latest WebKit/wlroots checkpoint, if present).
- status.md
- perf18s.md
- PR #104.
- The previous PERF18 implementation reports.
The physical phone is reachable using:
ssh -i ~wicked/.ssh/wicked_wqn_id_rsa root@10.11.12.99
Use established host-key verification.

USB is physically connected and available for management and recovery.

Verify the device using actual hardware information, not hostname alone.

Preserve:
- Current working kernel.
- Recovery images.
- TWRP access.
- Existing credentials.
- Installed applications and application data.
- Current network configuration.
- Existing modem implementation.
- Current graphics rollback generation.
- Current boot-performance baseline.
Do not unnecessarily flash BOOT, DTB or DTBO. If a verified kernel-side blocker makes a rebuild indispensable, build the target kernel on the Mac using the existing canonical toolchain and exact target configuration. Use the established recovery/TWRP procedure, preserve rollback images, and require safe battery/thermal conditions and any unavoidable physical owner interaction before flashing.

Capture a rollback manifest before changing production binaries.

Immediately inspect the current phone-local WebKit compilation and existing Mac build infrastructure. Establish a single deployment owner; coordinate with any previous agent still running so it cannot overwrite the final generation or restart the old build.

The owner has confirmed that charging is currently working and the observed warmth coincided with heavy native compilation. Treat the earlier apparent charging fault as unconfirmed, not a reason to rewrite charger drivers. Verify battery status, temperature and net charging before migration and during device tests. Preserve thermal protections and the reconciled PERF19 work. Do not expand this mission into unrelated thermal or charging implementation; correct only verified blockers or regressions necessary for safe completion.
ACTION 01 — OFFLOAD AND FINISH WEBKITGTK ON THE MAC M1 MAX
This is the principal critical path. Execute it immediately, not as a separate research assignment.
01A — Preserve and reconcile the existing phone build
A previous agent already resolved:
- Corrupted zero-byte JavaScriptCore objects.
- JavaScriptCore linker failures.
- WebCore PCH out-of-memory compilation failure.
- Excessive compilation concurrency.
The build was resumed at -j2. A historical checkpoint recorded approximately 189/1264 steps. The latest owner-supplied checkpoint recorded approximately 31/685 steps in the current Ninja invocation. These are historical invocation counters, not a reliable global completion percentage.

Inspect the actual current state:
tail -n 40 /work/perf18s/webkit-build.log
free -m
df -h
ps -eo pid,ppid,ni,pcpu,pmem,args
Inspect the running Ninja process, compilation workers, lock ownership and /work/perf18s/webkit-completion-state.txt. Verify that any completion marker belongs to the current source/configuration generation, not a stale invocation.

Relevant existing phone directories:
/work/perf18s/
/work/perf18s/webkit-source/
/work/perf18s/webkit-source/build-gtk3/
/work/perf18s/webkit-source/stage-gtk3/
Authoritative repository build inputs:
tools/s10plus/a67/webkit/build-webkit-native.sh
tools/s10plus/a67/webkit/webkitgtk-2.54.1-kbase-dmabuf.patch
tools/s10plus/a67/gpu-build-pins.env
Record the exact source archive, patch hashes, compiler/linker versions, build configuration, CMake cache, Ninja command lines, dependency versions, object validity, ccache state and existing staged artifacts.

Do not clean the phone build directory. Do not kill a healthy build blindly. Do not start another Ninja against the same directory.

While establishing the Mac environment, preserve the current phone build and allow it to continue only if thermal, battery and system conditions are safe. Once the Mac path is ready, coordinate a graceful stop of the phone compilation and its supervisor, let workers exit, verify the build lock is free, and preserve a consistent incremental snapshot. Prevent old completion hooks from automatically deploying a stale generation.

If the phone build has already completed before migration, validate and reuse the completed artifacts if they exactly match the required generation; do not rebuild a qualified binary merely to change its build host. All further substantial builds run on the Mac.

If the phone is excessively hot, has unsafe battery conditions or is losing charge under load, stop the intensive phone workload immediately and allow it to cool. Preserve kernel thermal and charging protection. Do not increase phone build concurrency.
01B — Provision a real ARM64 Linux build environment on the Mac
Inspect the Mac's available disk space, memory, CPU architecture and installed virtualization/container tooling. Reuse an existing compatible ARM64 Linux environment if available.

Preferred route: an ARM64 Fedora Linux VM using Apple Silicon hardware virtualization, with a guest matching the actual Nuxel Fedora userspace. A hardware-virtualized ARM64 Linux container environment is also acceptable if it can reproduce the required toolchain, dependencies, filesystem semantics and target runtime ABI.
- Prefer existing Apple Virtualization.framework-backed tooling, or an available supported equivalent.
- Do not use x86-64 Linux emulation or compile WebKit as a macOS application.
- Verify uname -m reports aarch64 inside the Linux build environment; verify hardware virtualization and the Linux toolchain.
- Use an initial allocation of approximately 8 vCPUs and 18–20 GiB guest RAM, adjusted to actual host pressure and available memory.
- Use guest-local Linux storage (for example ext4) for source, objects and ccache, not a slow macOS shared-folder build tree. Preserve Linux permissions, symlinks, case sensitivity and timestamps.
- Check actual source, object, staging and linking space requirements; provision adequate expandable disk space and headroom (100 GiB or more if required by measured usage).
- Use a reproducible, pinned guest/container configuration. Do not install an arbitrary newer Fedora release and assume compatibility.
- If host security settings or a virtualization approval require owner interaction, request only that specific interaction; continue all independent work.
Start executing the actual build as soon as the compatible environment is ready. Do not spend hours evaluating alternative virtualization products.
01C — Reproduce the exact target ABI and build inputs
Capture from the live Nuxel phone and canonical repository:
- Fedora release and architecture, package inventory and relevant package NEVRAs.
- glibc, libstdc++, compiler, binutils/linker, CMake, Meson, Ninja, Python and Rust versions as applicable.
- GTK3/GTK4, GLib, GStreamer, ICU, libsoup, graphics and all other build/runtime dependency versions.
- Exact WebKitGTK 2.54.1 source, canonical patch series and build options.
- Canonical pinned wlroots, Phoc and Mesa sources and patches.
- Target Linux kernel UAPI headers, including Nuxel/Samsung Kbase and DECON interfaces where required.
- Existing EGL vendor configuration, library layout, install prefixes, libexec paths, SONAMEs, pkg-config metadata, and target graphics environment.
Use matching guest packages, a target-compatible build root/sysroot or an equivalent reproducible environment. Do not copy private user data, account tokens, SSH keys, device identity files or application credentials into the build guest. Use authorized SSH transport and established host-key verification.

Match the target runtime, not the Mac's CPU capabilities. Use the existing validated target compiler flags or a verified compatible ARMv8-A baseline. Do not introduce -march=native, -mcpu=native, Apple-specific instruction sets, or unverified ARM extensions. Check generated code and runtime CPU feature dispatch, including JavaScriptCore JIT behavior where applicable. An AArch64 ELF header alone does not establish compatibility.

Verify that produced binaries require no GLIBC, GLIBCXX, CXXABI or other symbol versions unavailable on the target. Check dynamic loader, NEEDED entries, RUNPATH/RPATH, package dependencies and actual target library resolution. Use the matching target sysroot for link-time checks and validate again on the phone.

Adapt the existing canonical build scripts to support this host/target split. Separate build root, target staging root and live deployment root. Do not let build scripts install into macOS or accidentally modify the production phone during compilation. Preserve existing script behavior where needed and document the new supported invocation. Inspect real arguments before using them.
01D — Reuse progress safely and maximize Mac throughput
Reuse the phone's already completed work where it is genuinely compatible.
- Prefer verified matching ccache entries and completed artifacts.
- If transferring the incremental build tree, use a quiescent snapshot, preserve symlinks, permissions and timestamps, and reproduce absolute paths where required.
- Inspect CMake/Ninja path assumptions, compiler identity, flags, generated headers, dependency files, PCH state, object integrity and target ABI before reusing objects.
- Do not blindly copy CMakeCache.txt or .ninja_log into a different environment and declare it compatible.
- Do not reuse zero-byte, incomplete, incompatible or stale objects.
- If safe reuse is impossible, keep the phone snapshot intact and start a clean, correctly pinned Mac-side build. Prefer correctness over a misleading incremental shortcut.
- Enable ccache where compatible without invalidating existing useful artifacts; record cache statistics.
- Use an initial safe Ninja concurrency of approximately -j6 to -j8 on the Mac, subject to measured memory and CPU pressure. Increase or reduce only when justified. Large WebKit unified translation units, PCH and linking may require lower concurrency.
- Preserve the previously resolved PCH/OOM and JavaScriptCore fixes. Do not undo them merely because the Mac has more RAM.
- Use one writer per build directory and enforce locks.
- Run the build in a durable guest-side session or supervised job with logs and explicit completion state. Record PID, source generation, build path, command, status and last successful checkpoint.
- Avoid busy polling or repeatedly restarting builds. Monitor useful progress, actual throughput, memory, disk and errors. Do not promise a fixed completion time based on Ninja counters alone.
- Fix actual build failures and resume incrementally.
Once the compatible Mac environment exists, build or validate independent wlroots/Phoc components in parallel with WebKit where dependency ordering and available memory permit. Do not let competing jobs cause WebKit OOM or mix generations. Phoc must be linked against the final selected wlroots; final deployment remains gated on a complete coherent generation.
01E — Finish WebKitGTK and stage a complete Linux generation
Finish all WebKitGTK and JavaScriptCore compilation, linking and staging on the Mac, using the canonical build script adapted to the ARM64 Linux environment.

Ensure the staged generation contains:
- Actual WebKitGTK 4.1 shared libraries.
- Matching JavaScriptCore shared libraries.
- Matching WebKitWebProcess executable.
- Matching WebKitNetworkProcess executable.
- Necessary supporting process binaries.
- Required injected bundles.
- Required resources.
- Correct SONAME symlinks.
- Correct dependencies.
- Build receipts.
- Complete checksums.
Stage into a clean target generation using the supported install/staging mechanism (such as DESTDIR where appropriate). Never mix old and new WebKit components. Never deploy an incomplete build. Preserve WebKit sandboxing and the multiprocess architecture.

Record build host/guest architecture, target ABI, toolchain and dependency versions, source revisions, patch hashes, flags, build IDs, artifact hashes and staging paths. Verify the actual patch is included, not merely present in the checkout.

Use canonical release packaging, transfer the complete validated ARM64 Linux generation to the phone via authorized SSH, verify hashes again after transfer, and deploy in ACTION 06. All hardware-dependent runtime checks remain mandatory on the real phone.
01F — Leave a reusable Nuxel Mac build route
Add or extend a canonical entrypoint under ./scripts (choose a name consistent with the actual repository, e.g. nuxel-build-arm64-mac) for reproducible Mac-side ARM64 Linux builds, staging and artifact handoff. Avoid duplicating the canonical component builders. Include preflight, pinned environment setup, resume, logging, manifests, artifact verification and documented deployment handoff.

Do not claim a new script works without executing it. Do not commit VM disk images, build trees, credentials or arbitrary large intermediates. Use the repository's supported binary distribution mechanism for required release artifacts.

This is a build-host migration in service of PERF18V, not a new unrelated mission. Continue immediately into the final graphics implementation.
ACTION 02 — IMPLEMENT THE FINAL NATIVE PHOC DMA-BUF PATH
Newly identified architectural correction:

Phoc initializes its own Linux DMA-BUF manager in src/server.c.

The previous implementation relied too heavily on wlroots-side initialization.

The new offline patch is:
tools/s10plus/a69-nuxel-zc-present/phoc-integration/phoc-server.c-kbase-dmabuf.diff
This patch is integrated into:
tools/s10plus/a67/build-phoc-native.sh
tools/s10plus/a67/gen-gpu-manifest.py
It establishes:
- Explicit Kbase Linux DMA-BUF v3 initialization.
- Supported format-based negotiation.
- No fake DRM feedback device.
- No reliance on VGEM as a hardware GPU.
- No inappropriate per-surface DRM feedback for the Kbase v3 path.
- Actual renderer-backed DMA-BUF import validation.
Build the new implementation on the Mac in the matching ARM64 Linux environment, against the final selected wlroots generation from ACTION 03. ACTION 02 defines the required Phoc integration; execute the actual dependency build in wlroots → Phoc order.

Verify the patch against the exact pinned Phoc source archive.

Do not silently remove the new patch if compilation fails.

Correct actual API, include, ABI or source integration defects.

The expected production compositor advertises:
zwp_linux_dmabuf_v1
with the supported protocol version and correct LINEAR format/modifier pairs.

Verify the actual running Wayland compositor with a real protocol client.

Do not accept an extension string in a source file as runtime proof.

Verify:
- The new Phoc binary is running.
- The expected patched wlroots library is mapped.
- The Kbase renderer is active.
- The Linux DMA-BUF protocol is advertised.
- Actual applications negotiate it.
- Valid application buffers are accepted.
- Unsupported modifiers and invalid buffers are rejected.
Never modify VGEM permissions as a substitute for implementing real Mali GPU access.
ACTION 03 — COMPLETE THE FINAL WLROOTS BUILD
Use the canonical pinned wlroots build infrastructure:
tools/s10plus/a67/gpu-build-pins.env
tools/s10plus/a67/build-wlroots-kbase-linear.sh
tools/s10plus/a67/build-wlroots-kbase.sh
Apply the complete canonical patch stack, including the applicable:
- Kbase surfaceless integration.
- LINEAR DMA-BUF advertisement.
- FD-hoist corrections.
- EGL FD-hoist corrections.
- Native producer synchronization.
- Native DECON backend.
- Final native panel-state corrections.
Verify patch ordering from the build scripts.

Do not apply mutually superseding historical patches indiscriminately.

The latest owner-supplied checkpoint reports wlroots 0.19.3 at 88a86985, Phoc 0.54.0 and Mesa a5010bb4. Verify these against the current canonical pins rather than treating historical values as immutable.

The existing phone-side /work/perf18s/wlroots-canonical/build/libwlroots-0.19.so (resolve the actual path) reportedly exports wlr_linux_dmabuf_v1_create_with_formats, wlr_linux_dmabuf_v1_create, wlr_linux_dmabuf_v1_create_with_renderer, wlr_renderer_get_drm_fd and wlr_nuxel_decon_authorize. Symbol presence is promising but does not prove that the complete finalized five-patch stack is compiled or deployed.

Verify its source/patch provenance, ABI, build ID and full hash, and compare it with the actual mapped library of the running Phoc process. Reuse it only if it is demonstrably the exact final qualified generation. Otherwise rebuild wlroots on the Mac using the complete canonical stack.

Build Phoc on the Mac against that exact selected wlroots generation. Stage both together. Use the format-only v3 path for surfaceless Kbase when the renderer DRM FD is -1, with real supported LINEAR format/modifier advertisement and renderer-backed import validation. Do not require a fictitious DRM render node.

Verify all required native symbols and ABI relationships.

The new Phoc builder must successfully resolve:
wlr_nuxel_decon_authorize
wlr_linux_dmabuf_v1_create_with_formats
Verify the actual renderer import callback.

The pinned wlroots implementation normally returns success from its default import check when no DRM FD is present.

The new Phoc callback deliberately replaces that assumption with a real renderer import check.

Qualify:
- Supported LINEAR buffers.
- Invalid modifiers.
- Invalid file descriptors.
- Invalid buffer dimensions and strides.
- Invalid plane layouts.
- Repeated buffer creation.
- Repeated reuse.
- FD ownership and cleanup.
- Temporary texture cleanup.
The validation import must not introduce a CPU pixel copy or unbounded allocation overhead.

Measure its impact on initial buffer creation.

Ensure it does not unnecessarily repeat for every frame when a valid buffer is being reused.

Correct any import synchronization or resource-lifetime defects.
ACTION 04 — FULL WEBKIT DMA-BUF INTEGRATION
The final target is not merely GPU-rendered SHM presentation.

The final target is genuine production DMA-BUF transport from application rendering through compositor presentation wherever supported.

Required architecture:
Nuxel Home / WebKit WebProcess
              |
              v
Hardware-accelerated WebKit rasterization
              |
              v
Mesa Panfrost / Kbase
              |
              v
Shareable GPU-backed allocation
              |
              v
DMA-BUF export
              |
              v
WebKit UIProcess / GTK consumer
              |
              v
DMA-BUF-backed Wayland client presentation
              |
              v
Phoc / wlroots GLES2 composition
              |
              v
Native DECON output buffer
              |
              v
Physical AMOLED display
Prove each boundary independently.

Specifically distinguish:
1. WebKit hardware rasterization.
2. WebKit internal accelerated buffer exchange.
3. GTK-to-Wayland client buffer transport.
4. Wayland DMA-BUF import.
5. GPU composition.
6. Native compositor output allocation.
7. Native DECON scanout.
8. Direct application scanout where physically supported.
WebKit may successfully exchange DMA-BUF internally while GTK still presents SHM buffers to Wayland.

That is NOT full completion.

If this remains the case, implement the necessary GTK/Wayland/EGL integration corrections.

Inspect and correct the actual GTK accelerated backing-store path.

Ensure the renderer and consumer can access the same underlying buffer without an intermediate CPU pixel copy.

Verify the production application's actual buffer submission, not merely a standalone probe.

Use actual runtime evidence of:
- Buffer allocation.
- DMA-BUF FD creation.
- Cross-process FD transfer.
- Backing-storage identity where observable.
- EGLImage import.
- Format and modifier.
- Producer completion.
- Consumer release.
- Actual Wayland buffer commits.
- Native presentation completion.
Retain a legitimate recovery fallback, but no production success claim while the fallback is active unexpectedly.

Do not falsely equate GPU composition with direct client scanout.

GPU composition is a legitimate operation and is compatible with a zero-CPU-copy rendering pipeline.
ACTION 05 — QUALIFY THE COMPLETE MESA GENERATION
Preserve the existing qualified Mesa coherency fixes.

Relevant files:
tools/s10plus/a67/mesa-kbase-wayland-wsi.patch
release/s10plus/gpu/libgallium_dri.so
release/s10plus/gpu/libEGL_mesa.so.0.0.0
release/s10plus/gpu/gpu-manifest.json
release/s10plus/gpu/SHA256SUMS
The previously qualified Mesa generation used a libgallium_dri.so SHA256 prefix of 98b7bb62.

Verify the complete hash and current implementation.

Preserve the corrected:
- Kbase imported-memory coherency.
- WB_MMAP metadata.
- BASE_MEM_COHERENT_LOCAL handling.
- Panfrost transfer-cache synchronization.
- Exportable allocation flags.
- Shared buffer ownership.
- Producer/consumer synchronization.
Execute the actual two-process EGL DMA-BUF export/import pixel qualification.

Test thousands of operations.

Use production launcher dimensions and smaller controlled test buffers.

Use changing test patterns and sequence markers.

Verify exact pixel contents, correct color ordering and buffer freshness.

Require:
- No SMMU faults.
- No unexplained EGL_BAD_ALLOC.
- No black or white unexpected surfaces.
- No stale textures.
- No pixel corruption.
- No descriptor leaks.
- No unbounded GPU allocation growth.
- No fence leaks.
If additional Mesa corrections are required, implement and rebuild the affected native ARM64 Linux components on the Mac. Keep the existing qualified Mesa artifacts if they match the required source and patch generation; perform the actual EGL, GPU, cache coherency and two-process pixel qualification on the S10+.

Do not unnecessarily replace a qualified component simply to create a different binary.
ACTION 06 — DEPLOY A COMPLETE COHERENT PRODUCTION GRAPHICS GENERATION
Use the existing canonical deployment infrastructure:
scripts/nuxel-deploy-live.py
scripts/nuxel-live-install.py
tools/s10plus/a43/package-live.py
tools/s10plus/a43/verify-live.py
tools/s10plus/a67/sync-gpu-release-assets.sh
tools/s10plus/a67/gen-gpu-manifest.py
Inspect the actual supported arguments.

Do not invent deployment flags.

Mandatory Mac-to-phone handoff: use the canonical packaging and live deployment infrastructure, extended where necessary to consume the Mac-built target staging tree. Transfer complete artifacts over the established SSH connection to an isolated staging directory on the phone, verify checksums and compatibility on arrival, and switch production consumers only after the entire generation is validated. Keep the Mac and phone staging paths distinct. Never treat a successful VM installation as a live phone deployment.

Maintain a component ledger for every changed production component: source commit/patch hash → Mac build or verified reusable artifact → staged checksum/build ID → release payload → transferred checksum → installed path/hash → running process mapping or equivalent runtime evidence → live test result. Include noncompiled changes (scripts, services, profiles, launcher assets, manifests, Flatpak metadata) as well as binaries. Every correction made after a failed test must be rebuilt or repackaged on the Mac as applicable, redeployed to the phone, and retested there. Do not leave fixes only in the Git checkout or VM.

Extend the canonical installer where necessary to package and deploy the complete native WebKit/JSC generation.

Ensure the native build is not merely installed manually on the development phone while release images continue shipping old stock libraries.

The new production generation must include:
- Mesa/Panfrost.
- EGL vendor.
- wlroots.
- Phoc.
- Native DECON.
- WebKitGTK.
- JavaScriptCore.
- WebKit supporting process binaries.
- Correct systemd configuration.
- Graphics profiles.
- Flatpak vendor staging.
- Native watchdog.
- Corrected launcher code.
- Required diagnostics.
- Release manifests and checksums.
Handle the WebKit/JSC release artifacts using the repository's supported binary distribution mechanism and limits.

Do not omit necessary assets because they are large.

Keep source, staged artifacts, release artifacts and running process mappings consistent.

Stage and validate everything before switching production consumers.

Verify ELF architecture, dependencies, SONAMEs, complete checksums and build IDs.

Preserve previous working artifacts.

Deploy transactionally.

Restart affected services in the correct dependency order.

Verify actual live /proc/PID/maps evidence.

Do not assume that replacing a library file causes an existing process to use it.

If deployment fails, restore the working generation, correct the defect and repeat.
ACTION 07 — ACTIVATE PERSISTENT PRODUCTION GRAPHICS PROFILES
Correct all canonical graphics profile selection paths.

Inspect:
configs/nuxel/graphics/graphics-profile.json
release/s10plus/gpu/graphics-profile.json
tools/s10plus/a45/nuxel-graphics-profile
tools/s10plus/a67/nuxel-gpu-status
The existing profile was:
gpu-rendered-shm-presented
The final profile should truthfully represent the fully qualified hardware-accelerated DMA-BUF path.

Promote the production profile only after actual evidence demonstrates:
- Mali hardware rendering.
- WebKit DMA-BUF exchange.
- Real Wayland DMA-BUF presentation.
- Hardware compositor composition.
- Native DECON output.
- Zero-CPU-copy presentation.
Do not make an unavailable profile appear available simply by editing JSON.

Ensure actual applications inherit the correct profile through all canonical launch paths.

Ensure:
- No stale software fallback latch.
- No stale environment override.
- No unexpected LIBGL_ALWAYS_SOFTWARE=1.
- No unexpected llvmpipe.
- No unintended pixman.
- No fake DRM GPU.
- No manual environment setup required after boot.
Preserve correct recovery behavior if the GPU genuinely fails.

The new offline GTK4 correction ensures the recovery profile does not accidentally re-enable GL after a failed GPU probe.

Test both the production hardware profile and deliberate recovery selection.
ACTION 08 — FINALIZE SYSTEM-WIDE APPLICATION GRAPHICS ACCELERATION
This mission covers the entire Nuxel application ecosystem, not only Home.

Enumerate the actual installed applications through the canonical registry and installed-package inventory.

Create an application graphics qualification matrix.

For each installed application, identify:
- Application ID.
- Toolkit.
- Process architecture.
- Native or Flatpak or PWA implementation.
- Actual GPU renderer.
- Actual composition backend.
- Actual client transport.
- DMA-BUF support where applicable.
- Video decoding backend where applicable.
- Active fallback, if any.
- Launch correctness.
- Input responsiveness.
- Window presentation correctness.
- Stability.
Test every installed application that is safe and practical to launch.

Include all applicable categories:
- Nuxel Home and Settings.
- All installed Nuxel PWAs.
- Native GTK3 applications.
- Native GTK4 applications.
- Browser applications.
- File Manager.
- Gallery.
- Media Player.
- Nuxel Amp.
- Book Player, if installed.
- Performance Center.
- Device Management.
- Terminal.
- Native games.
- SDL/OpenGL applications.
- Qt applications.
- Electron applications.
- Flatpak applications.
- Stremio.
- Firefox, VLC and other installed third-party applications.
Do not blanket-force renderer flags intended for one toolkit onto all applications.

Use the correct supported rendering backend for each application class.

Where an application can genuinely use the hardware-accelerated path, enable and qualify it.

Where an application renders through CPU software by design or does not support DMA-BUF presentation, report that accurately.

Static software-rendered applications may still benefit from hardware-accelerated compositor composition.

Do not misrepresent that as GPU-accelerated application rasterization.

The target is maximum correct system-wide acceleration, not fabricated 100% compatibility.

Do not break functioning applications to force a particular graphics label.
ACTION 09 — THE ULTIMATE STREMIO IMPLEMENTATION
Stremio is the mandatory real-world multimedia acceptance application.

The previous agent identified the following failures:
- The Flatpak runtime tries to open /dev/dri/renderD128.
- That device is VGEM, not Mali.
- EGL initialization fails.
- The GTK4/WebKitGTK 6.0 webview fails.
- Production playback is not qualified.
The new offline implementation improves:
- Shared renderer options between bridge and desktop launch.
- Exportable WSI allocation.
- Read-only exposure of the staged Mesa vendor.
- Manifest verification of the vendor files.
- Correct runtime ICD paths.
- Removal of inherited incompatible renderer overrides.
- Persistent Flatpak vendor packaging.
Relevant code:
services/nuxel-bridge/src/flatpak_provider.py
services/nuxel-s10/bin/nuxel-flatpak-stremio
shell/config/com.stremio.Stremio.desktop
tools/s10plus/a67/stage-gpu-egl-flatpak.sh
The installed Flatpak vendor staging helper is:
/usr/lib/nuxel/stage-gpu-egl-flatpak.sh
Stage the vendor from the final installed, manifest-qualified Mesa generation.

Stop consuming applications before replacing their graphics vendor generation.

Verify the actual staged checksums.

Verify that the runtime ICD points to the correct library inside the Flatpak namespace.

Investigate the actual nested Flatpak and WebKit process namespaces.

Verify:
- Mali device accessibility under the legitimate application security policy.
- Custom EGL vendor selection.
- Library dependencies.
- Runtime ABI compatibility.
- Panfrost driver selection.
- Actual GTK4 GSK renderer.
- Actual WebKitGTK accelerated backing-store path.
- Actual libmpv rendering backend.
- Wayland surface presentation.
Important: Stremio's Flatpak uses WebKitGTK 6.0 and GTK4. The completed host GTK3 WebKitGTK 4.1 build does not automatically replace or repair that runtime.

If additional Flatpak-specific WebKitGTK 6.0 compilation or packaging is genuinely required, implement it on the Mac in an ARM64 Linux environment matching the exact installed Flatpak runtime/SDK branch and architecture. Use the appropriate pinned SDK and supported Flatpak build/extension packaging route; do not substitute the Fedora host ABI for the Flatpak runtime ABI.

Build and stage the runtime-compatible artifacts on the Mac. Transfer, install and verify the resulting Flatpak app/runtime/extension generation on the physical phone. Confirm actual namespace library resolution and process mappings on the phone. Do not perform a second giant WebKit build on the phone.

Do not inject incompatible host libraries into the Flatpak runtime blindly.

Do not disable the Flatpak sandbox or WebKit sandbox.

Do not grant unnecessarily broad device or filesystem permissions.

Do not modify VGEM permissions to masquerade as real Mali GPU support.

Fix the actual application rendering integration.
ACTION 10 — THE ULTIMATE PARKS AND RECREATION PLAYBACK TEST
Launch Stremio through the normal Nuxel Home application entrypoint.

Also verify the direct desktop launch path separately.

Use the owner's existing authorized account and media sources.

Open Parks and Recreation.

Resume the existing episode or select an available authorized episode.

Play the actual episode.

Prefer 1080p where the available stream and device capabilities permit.

Do not stop after the application opens.

Do not stop after the player initializes.

Do not stop after the first video frame.

Play for at least 30 minutes as part of the final endurance test.

Verify:
- Actual moving video.
- Correct colors.
- Stable frame cadence.
- Audio continuity.
- Audio/video synchronization.
- No recurring rendering corruption.
- No recurring black or white screens.
- No recurring application crashes.
- Responsive playback controls.
- Smooth seeking.
- Pause/resume.
- Fullscreen.
- Leaving fullscreen.
- Returning Home.
- Reopening the player.
- Screen-off and wake.
- Authenticated resume after locking.
Collect:
- Actual video resolution.
- Video source frame rate.
- Presented frame rate.
- Dropped-frame counters where available.
- CPU utilization.
- GPU utilization.
- Memory usage.
- GPU allocations.
- DMA-BUF activity.
- Thermal behavior.
- Video decoding backend.
Distinguish GPU-accelerated video presentation from hardware video decoding.

If the Exynos MFC hardware decoder remains unsupported, report that independently.

Do not claim hardware decoding because the video is displayed through an accelerated GPU surface.

Correct supported remaining decoding integration where practical without destabilizing the graphics stack.

If owner authentication or legitimate content selection is unavoidable, request only that specific interaction and continue all independent implementation and testing.

Do not bypass authentication, content access restrictions or install unauthorized media sources.
ACTION 11 — PERMANENTLY FIX THE FIVE-SECOND DISPLAY-OFF LOCK
The native watchdog has already been implemented, corrected, packaged and deployed in the previous mission.

Relevant files:
services/nuxel-bridge/src/display_lockd.py
services/nuxel-bridge/src/security_provider.py
services/nuxel-bridge/src/api.py
pwa/nuxel-home/js/app.js
tests/perf18d/test_display_lockd.py
tests/perf18d/test_display_off_race.js
The actual HTTP bridge service is:
nuxel-http-bridge
Do not confuse it with an unrelated service name.

The required functionality:
- Screen off for less than five seconds: preserve the unlocked session.
- Screen off for five seconds or longer: lock securely.
- Wake after locking: show the lockscreen correctly.
- Authenticate with pattern or fallback PIN.
- Return to Home without unsolicited blanking.
Ensure native ownership of the security deadline.

Expose reliable native watchdog readiness.

Retire the competing JavaScript lock timer in the positively established native-authority configuration.

Never disable the only functional security deadline.

Correct stale publication handling, generation fencing and actual display-state transitions.

Distinguish genuine panel-off from pending wake, secure black retirement and display-controller failures.

Do not introduce a lock/wake feedback loop.

Verify authentication before previously authorized application content becomes visible.

Test bridge restart, launcher restart, compositor restart, rapid power toggles and failed provider operations.

Preserve all previously functioning authentication modes and the owner's credentials.
ACTION 12 — PERMANENTLY FIX DISAPPEARING HOME ICONS
The previous implementation could temporarily lose icons during incomplete Flatpak inventory refreshes.

The earlier fix preserved last-known dynamic entries, but the provider could still report incomplete discovery as successful.

The new offline implementation propagates inventory completeness from both Flatpak installation scopes.

Deploy this implementation.

Verify that:
- A failed system inventory does not unregister installed apps.
- A failed user inventory does not unregister installed apps.
- A successful confirmed uninstall still removes an app.
- Stable app identity is preserved.
- Unchanged icon resources are retained.
- Real artwork updates remain visible.
- Drawer and Home state are not reset unnecessarily.
The remaining disappearing-icon defect must be tested on the real device.

Distinguish:
- DOM disappearance.
- CSS visibility changes.
- Authentication overlays.
- Image decode failures.
- Registry refresh failures.
- GPU backing-store corruption.
- Compositor damage errors.
- Physical presentation failures.
Correct the actual remaining trigger.

Do not mask the defect with continuous repainting or periodic Home reloads.

Leave Home visible for at least 30 minutes.

Require zero unexplained disappearing icons, blank rows or visual flashes.
ACTION 13 — ELIMINATE THE INITIAL ONE-SECOND DRAWER STALL
Measure actual input-to-visible-frame latency.

Do not confuse JavaScript execution time with physical presentation time.

Correlate the full sequence:
Touch event
→ JavaScript event
→ Drawer state transition
→ Layout
→ Rasterization
→ Texture allocation
→ DMA-BUF submission
→ GPU composition
→ DECON presentation
Identify and eliminate the actual remaining stall.

Check:
- Unnecessary registry requests.
- Forced layout.
- DOM reconstruction.
- Lazy icon decoding.
- Initial texture uploads.
- Service-worker revalidation.
- Shader compilation.
- GPU frequency ramp-up.
- Buffer allocation/import.
- Fence waits.
- Backing-store eviction.
- Frame scheduling.
Use existing stable keyed nodes.

Avoid rebuilding unchanged drawer contents.

Where measurements justify it, perform bounded idle preparation of immediately visible resources.

Do not preallocate unlimited buffers.

Do not permanently force maximum GPU frequency.

Do not disable thermal protection.

Target:
- Responsive first visible frame, preferably within 100 ms.
- No approximately one-second initial stall.
- Smooth repeated scrolling.
- Near-native 60 Hz presentation cadence where workload permits.
- No periodic performance collapse.
Record actual p50, p95 and p99 timings.
ACTION 14 — ELIMINATE LONG-TERM PERFORMANCE DEGRADATION
The owner previously observed extremely smooth operation for several seconds, followed by sluggishness.

This must not return.

Run tests after compilation workloads have ended.

Investigate performance over time.

Measure:
- CPU usage.
- GPU usage.
- CPU/GPU frequency.
- Thermal throttling.
- RAM usage.
- Process RSS/PSS.
- GPU allocations.
- DMA-BUF pool size.
- Outstanding frame releases.
- EGLImage lifetime.
- FD growth.
- Fence growth.
- WebKit garbage collection.
- WebKit backing-store lifetime.
- GTK main-loop blocking.
- Phoc scheduling.
- DECON retirement queues.
Verify that the accelerated implementation does not silently fall back to SHM or CPU rendering after an initial successful period.

Correct actual allocation, synchronization and resource-lifetime problems.

Do not implement periodic restarts to hide leaks.

Do not implement periodic cache purges to hide broken buffer ownership.

The implementation must remain smooth naturally.
ACTION 15 — COMPLETE ALL REGRESSION TESTING
Run the complete applicable test suites.

Include:
python3 -m pytest -q tests/perf18d
python3 -m pytest -q tests/pwnage85000/test_flatpak_launch_perf.py
python3 -m pytest -q tests/pwnage60000/test_graphics_profile_60000.py
Execute the applicable JavaScript regressions:
node tests/perf18d/test_registry_noop.js
node tests/perf18d/test_display_off_race.js
node tests/perf18d/test_drawer_viewport_noop.js
node tests/perf18d/test_drawer_scroll_guard.js
Compile all applicable native C graphics tests on the Mac through their actual supported build paths, using the target-compatible toolchain. Execute portable tests in the matching ARM64 Linux guest where useful, then transfer and execute all hardware-dependent graphics tests on the actual S10+. A passing guest-side software renderer test is not a substitute for a physical Mali/Kbase/DECON test. Lightweight phone-local diagnostics are permitted; substantial production compilation is not.

Include:
- Native DECON tests.
- DMA-BUF negative tests.
- Low-numbered FD tests.
- Fence tests.
- Producer ownership tests.
- Frame retirement tests.
- Boot handoff tests.
- Runtime evidence tests.
- Packaging tests.
- Flatpak vendor staging tests.
Fix every regression introduced by this implementation.

Do not weaken assertions to make tests pass.

Do not remove failing tests.

Do not replace real implementation tests with mocked success.
ACTION 16 — PRESERVE EVERY EXISTING NUXEL SUBSYSTEM
The graphics implementation must be surgical.

Do not regress the existing functional baseline of:
- Mobile networking.
- S5000AP modem initialization.
- Wi-Fi.
- USB networking.
- SSH.
- Bluetooth.
- DNS.
- Firewall.
- ABOX.
- Audio playback.
- Microphone functionality.
- Touch input.
- Pattern authentication.
- Fallback PIN.
- Notifications.
- Navigation dock.
- Native applications.
- PWA applications.
- Flatpak applications.
- Camera and sensor work already present.
Preserve all functioning systemd services.

Compare service failures before and after deployment.

Do not attempt unrelated architectural rewrites.

Maintain Nuxel's zero-Android-userspace-dependencies objective.

No Android SurfaceFlinger or Android graphics userspace workaround.

Preserve existing boot and recovery mechanisms.
ACTION 17 — COMPLETE THE FINAL ENDURANCE AND REBOOT MATRIX
Perform a minimum one-hour mixed-use endurance test.

The test must occur after all heavy phone-local build workloads have stopped and the phone has returned to a safe, representative thermal baseline. Keep the Mac as the build host; avoid running phone compilation, artifact transfers or other intrusive background jobs during measured endurance tests. Record battery temperature, charging status, CPU/GPU temperatures and throttling using verified sensor units. Stop or cool down if conditions become unsafe; never bypass protection.

Include:
- Home idle.
- Drawer opening and scrolling.
- Quick Settings.
- Native GTK applications.
- PWAs.
- Browser navigation.
- Flatpak applications.
- Stremio playback.
- Media controls.
- Foreground/background switching.
- Lock/wake cycles.
- Application switching.
- Return to Home.
Perform at least 100 mixed display and authentication transitions.

Perform:
- Three normal reboots.
- Two full cold-boot cycles.
- Repeated application launch and rendering after every boot.
- Repeated lock/wake after every boot.
- Stremio requalification after reboot.
Every boot must automatically select the final qualified graphics stack.

Verify no historical boot script overwrites the new libraries.

Verify no obsolete graphics-safe latch activates unintentionally.

Verify no competing framebuffer writer starts.

Verify no old service-worker generation restores outdated Home code.

Verify the correct WebKit and JavaScriptCore binaries are loaded after reboot.

Verify persistent Flatpak graphics vendor availability.

Preserve the approximately 28-second boot baseline wherever possible.

Explain and correct material regressions.

A working SSH connection alone is not proof of working physical presentation.
ACTION 18 — FINAL TRUTHFUL GRAPHICS DIAGNOSTICS
Update the canonical graphics status tool:
tools/s10plus/a67/nuxel-gpu-status
Update Nuxel Device Management and Performance Center wherever their graphics reporting depends on these capabilities.

Report independent, evidence-backed states for:
- Mali-G76 hardware GPU.
- Panfrost/Kbase.
- EGL/GLES.
- WebKit GPU rasterization.
- WebKit internal DMA-BUF.
- GTK/Wayland client DMA-BUF.
- Linux DMA-BUF protocol.
- GPU composition.
- Native DECON.
- Zero-CPU-copy output.
- Direct compositor output.
- Direct client scanout.
- Hardware video decoding.
- Current graphics profile.
- Active recovery fallback.
Evidence must correspond to the current process generation and current boot.

Do not use stale proof files.

Do not classify VGEM as a physical GPU.

Do not promote candidate DMA-BUF status based solely on FD presence.

Make the diagnostics accurate enough that the owner can immediately see whether the complete graphics architecture remains active.
ACTION 19 — PERMANENT RELEASE PACKAGING
Ensure the production graphics implementation survives:
- Normal reboot.
- Cold boot.
- Live updates.
- Fresh rootfs construction.
- Complete installation from release artifacts.
- Service restart.
- Launcher reload.
- Application restart.
Every production dependency must have a canonical installation path.

Every production binary must have documented provenance, including the Mac ARM64 Linux build environment or the exact verified reused artifact, target ABI, source/patch hashes, toolchain and dependency pins, build ID and checksums. Reproduce the complete payload from the canonical build and packaging route, not from ad hoc files on the development phone.

Reconcile:
release/s10plus/gpu/gpu-manifest.json
release/s10plus/gpu/SHA256SUMS
Regenerate manifests using the actual final qualified binaries.

The existing binary manifest intentionally describes the prior generation. Do not merely alter its source hashes to pretend the new Phoc patch has already been compiled.

Include the final WebKit/JSC artifacts in persistent deployment and fresh release image construction.

Verify the actual release payload.

Do not leave the final implementation dependent on /work/perf18s/ or another development build directory.
ACTION 20 — VERSION BUMP, DOCUMENTATION, PR FINALIZATION AND MAIN MERGE
Once mandatory implementation and live-device acceptance have passed, version-bump Nuxel to:
v0.9.41-beta
Update all applicable canonical version sources and metadata.

Build or repackage the final versioned generation on the Mac and deploy the version bump, updated production assets and every final runtime-affecting correction to the live phone. Ensure the live device reports the same version (including the canonical installed VERSION file and applicable UI surfaces). Recheck installed hashes, actual process mappings and the persistent graphics profile after the final deployment. Do not leave the live phone on a pre-release candidate while publishing different binaries.

Update:
- README.
- Changelog.
- Release notes.
- Graphics architecture documentation.
- Final PERF18 reports.
- Device compatibility information.
- Graphics profile documentation.
- GPU manifests.
- Binary provenance.
- Build instructions, including reproducible Mac M1 Max ARM64 Linux offloading, safe incremental migration and resume, target ABI checks and Flatpak SDK handling.
- Deployment instructions, including Mac-to-phone artifact transfer, generation verification, transactional installation and rollback.
- Regression documentation.
- Performance results.
- Known hardware limitations.
Review and correct relevant release workflow defects.

Inspect wf.md if present.

Validate .github/workflows/release.yml.

Ensure the release workflow does not accidentally package obsolete graphics libraries.

Run all applicable release preflight checks.

Commit all intentional changes.

Push to:
cs/perf18v-butter-smooth-final
Finalize PR #104.

Resolve legitimate conflicts against current main.

Ensure earlier PERF18 work is incorporated without creating redundant or conflicting merges.

Do not independently merge an obsolete intermediate PR.

Update PR #104 with actual test results and qualification evidence.

Mark it ready for review after completion.

The owner authorizes the final qualified PR merge into main.

Merge the final PR using the repository's normal supported merge procedure once required acceptance and CI gates pass.

If main integration or CI packaging changes any runtime-affecting source, dependency or binary, rebuild/repackage on the Mac, redeploy and repeat the affected live qualification gates before publishing. Verify the qualified main payload matches the phone's final production generation.

Run or verify the canonical release workflow.

Ensure the final release and tag:
v0.9.41-beta
refer to the correct qualified main revision.

Verify successful workflow completion.

Verify the published release assets and their checksums.

Do not overwrite an existing published tag with different content.

Do not bypass failing required CI checks.

Correct failures and continue.
MANDATORY FINAL ACCEPTANCE SCOREBOARD
All mandatory production requirements must pass before declaring success.
Graphics architecture
- [ ] Native Mali-G76 acceleration verified.
- [ ] Qualified Mesa/Panfrost generation deployed.
- [ ] GPU cache coherency verified.
- [ ] Mac ARM64 Linux build environment provisioned and target ABI verified.
- [ ] Existing phone build progress preserved; any reused objects/artifacts verified compatible.
- [ ] Native ARM64 Linux WebKitGTK compilation completed on the Mac (or already-completed exact generation verified and reused).
- [ ] Matching JavaScriptCore completed.
- [ ] Complete WebKit/JSC generation deployed.
- [ ] Final wlroots generation deployed.
- [ ] Final Phoc generation deployed.
- [ ] Linux DMA-BUF protocol operational.
- [ ] Supported LINEAR buffer negotiation verified.
- [ ] Real Kbase DMA-BUF import validation working.
- [ ] Actual WebKit internal DMA-BUF transport verified.
- [ ] Actual GTK-to-Wayland DMA-BUF transport verified for the production launcher.
- [ ] Hardware compositor composition verified.
- [ ] Native DECON presentation verified.
- [ ] Zero-CPU-copy production output verified.
- [ ] No unintended software fallback.
- [ ] No fake VGEM acceleration claims.
User experience
- [ ] Home icons permanently stable.
- [ ] Initial drawer stall eliminated.
- [ ] Repeated drawer opening remains smooth.
- [ ] Repeated scrolling remains smooth.
- [ ] No recurring periodic sluggishness.
- [ ] No unexpected white screens.
- [ ] No unexpected red flashes.
- [ ] Correct colors and alpha.
- [ ] Correct brightness.
- [ ] Correct display sleep and wake.
- [ ] Five-second screen-off lock verified.
- [ ] No unsolicited repeated screen-off.
- [ ] Pattern authentication works.
- [ ] Fallback PIN works.
- [ ] No authentication bypass.
Applications
- [ ] Complete installed-application qualification matrix.
- [ ] Native GTK3 applications qualified.
- [ ] Native GTK4 applications qualified.
- [ ] PWAs qualified.
- [ ] Supported Qt/Electron/SDL applications qualified.
- [ ] Supported Flatpak graphics acceleration qualified.
- [ ] Stremio production launch works.
- [ ] Stremio WebKitGTK rendering works.
- [ ] Stremio video presentation works.
- [ ] Parks and Recreation actual playback qualified.
- [ ] Sustained playback and A/V synchronization verified.
- [ ] Unsupported hardware decoding accurately identified.
Persistence and release
- [ ] No DMA-BUF descriptor leaks.
- [ ] No fence leaks.
- [ ] No unbounded GPU memory growth.
- [ ] One-hour endurance test passed.
- [ ] 100-transition matrix passed.
- [ ] Three normal reboots passed.
- [ ] Two cold boots passed.
- [ ] Networking baseline preserved.
- [ ] Audio baseline preserved.
- [ ] Complete regression suite passed.
- [ ] All changed production binaries and noncompiled assets built/staged on the Mac as applicable and actually deployed to the live phone.
- [ ] Complete Mac-build → release → live-install → runtime evidence ledger verified.
- [ ] Reusable Mac ARM64 build entrypoint executed and documented.
- [ ] Release artifacts match live binaries.
- [ ] Fresh rootfs packaging verified.
- [ ] Version v0.9.41-beta deployed.
- [ ] All documentation updated.
- [ ] All changes committed.
- [ ] All changes pushed.
- [ ] PR #104 finalized.
- [ ] Main integration completed.
- [ ] Release workflow passed.
- [ ] v0.9.41-beta release published and verified.
Do not mark untested requirements as passed.

Do not invent performance measurements.

Do not conceal legitimate unsupported capabilities.

If an unavoidable external dependency blocks a specific acceptance gate, preserve the working implementation, complete every independent action and report the exact unresolved dependency. Do not falsely certify full completion or publish an unqualified release.
FINAL EXECUTION DIRECTIVE
START IMMEDIATELY.

Preserve the existing phone-local WebKit build and migrate the remaining compilation safely to the Mac M1 Max.

Provision the target-compatible hardware-virtualized ARM64 Linux environment immediately.

Finish WebKitGTK and JavaScriptCore on the Mac, reusing verified progress wherever possible.

Build or verify the exact final wlroots generation.

Build final Phoc against it on the Mac.

Build any additional required Mesa, GTK, Flatpak WebKitGTK 6.0 or other production components on the Mac in their correct target environments.

Package the complete coherent ARM64 Linux generation.

Transfer it to the real Samsung S10+.

DEPLOY EVERY REQUIRED CHANGE TO THE LIVE PHONE. VERIFY INSTALLED HASHES AND RUNNING PROCESS MAPPINGS.

If a live test fails, fix the actual cause, rebuild/repackage on the Mac, redeploy to the phone and retest. Repeat until all mandatory gates pass or a genuine external blocker is proven.

Activate genuine production DMA-BUF.

Fix every remaining renderer, allocation, synchronization and presentation failure.

Make Home permanently smooth.

Fix the disappearing icons.

Eliminate the initial drawer choppiness.

Complete the native five-second lock.

Make Stremio work.

Play Parks and Recreation.

Qualify every applicable installed application.

Test sustained performance.

Reboot repeatedly.

Prove persistence.

Version-bump everything to v0.9.41-beta.

Update all documentation.

Commit and push.

Finalize PR #104.

Merge the qualified implementation into main.

Publish and verify the release.

ONE MISSION.

ONE COMPLETE IMPLEMENTATION.

FULL NATIVE GRAPHICS ACCELERATION.

REAL DMA-BUF.

ZERO UNNECESSARY CPU PIXEL COPIES.

PERSISTENT BUTTERSMOOTH NUXEL.

BUILD ON THE BEAST. DEPLOY TO THE PENGUIN. QUALIFY ON THE REAL HARDWARE.

OPERATION PERSISTENT BUTTERSMOOTH PENGUIN SMARTPHONE LINUX OS.

FINISH THE FINAL BOSS.

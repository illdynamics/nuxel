# PERF18N — ZEROCOPY: THE FINAL FRONTIER
## OPERATION NUXEL v0.9.40-beta

Repository: https://github.com/illdynamics/nuxel

Feature branch: `cs/perf18d-zerocopy-break-the-wall`

Current verified remote HEAD: `3dcb953f283a9b200a7ca0e18fdbbe841d7b22bb`

Pull request: https://github.com/illdynamics/nuxel/pull/100

Target version: `v0.9.40-beta`

Production device: Samsung Galaxy S10+ SM-G975F, beyond2lte, Exynos9820, Mali-G76.

Final report: `./zc-report.md`

Previous workflow failure: `./wf.md`

---

# 00 — MISSION ORDER

WE HAVE BROKEN THE WALL.

The owner has physically confirmed that the real Nuxel desktop is now extremely smooth after eliminating the competing boot-animation framebuffer writer.

The primary graphics architecture is working.

This mission must finish the remaining production implementation, preserve the current smooth experience, and deliver Nuxel v0.9.40-beta as a successfully published GitHub release.

This is an execution mission.

Not an audit. Not a feasibility study. Not another report describing what somebody should implement later.

Implement the remaining corrections, compile them natively on the physical phone, deploy them, test them, repair failures, reboot and verify persistence.

Do not stop after completing only D1, D2 or D3.

Do not stop because of time or token consumption.

Do not replace working components with unproven alternatives without a specific technical reason.

The owner authorizes completing the implementation and the subsequent release process, including merging the qualified feature branch into main and triggering the release workflow, subject to all acceptance gates passing.

---

# 01 — PROTECT THE BREAKTHROUGH

The following functionality has already been achieved and must not regress:

- Mali-G76 hardware graphics acceleration through Panfrost on kbase.
- Native Phoc GLES2 rendering.
- Persistent compositor DMA-BUF swapchain.
- Native Samsung DECON/DPP presentation.
- No CPU framebuffer copy in the production compositor-to-panel path.
- Correct boot-animation termination.
- Exclusive physical framebuffer ownership.
- Owner-confirmed smooth desktop.
- Three consecutive normal warm boots.
- Zero failed systemd units.
- Working Wi-Fi and USB networking.
- Active modem and audio services.

The previous root cause was definitively proven:

The surviving initramfs `nuxel-anim-player` was issuing FBIOPAN_DISPLAY approximately 24 times per second while native Phoc simultaneously submitted WIN_CONFIG transactions.

That defect has been repaired.

DO NOT reintroduce it.

The latest recorded native presentation state contains:

```json
{
  "backend": "native-decon",
  "buffers_seen": 2,
  "reuse": 751,
  "submitted": 753,
  "completed": 753,
  "display_owned": 1,
  "fence_timeouts": 0,
  "failed_commits": 0,
  "display_on": true,
  "secure_authorized": true,
  "wake_pending": false,
  "fatal": false
}
```

The owner confirms that the actual desktop feels extremely smooth.

Treat this working state as the new protected accelerated baseline.

Before making further changes, capture the complete working baseline and prepare verified rollback artifacts.

---

# 02 — RECONCILE THE REPOSITORY SAFELY

Fetch origin and inspect the latest branch and main.

At briefing time:

- Feature branch is 21 commits ahead of main.
- Feature branch is 2 commits behind main.
- PR #100 is open and draft.
- GitHub currently reports the PR as not mergeable.
- VERSION is v0.9.38-beta.

Verify these facts again rather than assuming they have not changed.

Reconcile main into the feature branch using a safe, non-destructive integration.

Do not force-push.

Do not discard the current native GPU binaries, source patches, handoff corrections or successful deployment history.

Resolve any conflicts surgically.

Review any changes arriving from main for potential regressions.

Keep development on the feature branch until the complete implementation and release candidate have passed qualification.

---

# 03 — CAPTURE THE CURRENT GOLDEN ACCELERATED BASELINE

Before modifying the device:

Capture the actual:

- Boot ID.
- Kernel identity.
- Installed Nuxel version.
- GPU manifest.
- Mesa, EGL, gallium, wlroots and Phoc hashes.
- Actual loaded library BuildIDs.
- Graphics environment.
- Graphics profile.
- Native DECON telemetry.
- Systemd service graph.
- Display ownership.
- Memory usage.
- CPU/GPU utilization.
- Thermal state.
- Networking state.
- Existing lockscreen and authentication state.
- Existing recovery artifacts.

Confirm the currently working wlroots handoff build.

Previously verified hashes include:

```text
libwlroots-0.19.so: 8e77e2bd
libgallium_dri.so: 2fc4bcf5
libEGL_mesa.so.0.0.0: 51911a45
phoc: dede2878
```

These are historical baseline prefixes, not mandatory final hashes.

Any changed build must have its own correctly regenerated manifest.

Preserve a rollback to this accelerated, smooth baseline.

Do not make the legacy slow renderer the only available rollback.

---

# 04 — FINISH D1: REAL FRAME PACING

The previous 18–20 FPS measurement was obtained before eliminating the competing framebuffer writer.

It is not a valid measurement of the corrected production desktop.

First repeat the sustained benchmarks against the actual healthy single-writer configuration.

Test:

- Real app-drawer scrolling.
- Home animations.
- Application transitions.
- GPU-rendered animations.
- Native DECON full-frame presentation.
- Continuous browser scrolling.
- Representative GTK and WebKit applications.

Measure actual completed presentation cadence.

Collect:

- FPS over the complete measurement window.
- Frame-time p50, p95 and p99.
- Maximum frame gap.
- Producer-fence duration.
- GPU execution duration.
- DECON submission duration.
- Retire/release fence duration.
- Event-loop responsiveness.
- Panel TE timing.
- CPU/GPU utilization.

Do not use idle CPU utilization as a substitute for sustained frame-pacing measurements.

The owner's observation of smoothness is important, but it does not establish an exact FPS.

Target sustained presentation near the panel's configured 60 Hz refresh rate under representative workloads.

If the current implementation already meets the production target, preserve it.

If it does not, identify and fix the remaining bottleneck.

Inspect the pinned wlroots patch:

```text
tools/s10plus/a67/wlroots-kbase-linear-dmabuf.patch
```

It introduces a synchronous producer-fence wait inside:

```text
render/gles2/pass.c
render_pass_submit()
eglClientWaitSync()
```

The existing wait protects correctness because kbase/udmabuf does not automatically provide the normal DRM implicit synchronization contract.

If this still blocks the event loop:

Implement safe asynchronous producer completion or an appropriate explicit acquire-fence mechanism supported by the actual kernel and driver.

Preserve:

- Correct producer completion.
- EGL context ownership.
- GPU buffer lifetime.
- DMA-BUF descriptor lifetime.
- Buffer locks.
- Front-buffer preservation.
- DECON retire and release synchronization.
- Bounded recovery.
- Power-transition ordering.

Never remove synchronization merely to obtain higher FPS.

Do not introduce a CPU pixel copy.

Do not introduce busy polling.

Do not blindly transfer EGL work between threads.

Investigate the actual kbase fence implementation and the Samsung WIN_CONFIG acquire-fence semantics before implementing the final path.

Keep the proven finite client-side WSI synchronization unless an equally correct replacement has been implemented and qualified.

The target is genuinely smooth, correct rendering, not artificially inflated benchmark counters.

---

# 05 — FINISH D2: RELIABLE POWER TRANSITIONS

The previous implementation passed individual power transitions but stalled under rapid toggling.

This must now be resolved completely.

First reproduce the previous defect against the healthy single-writer baseline.

If the defect disappeared with the ghost-frame correction, prove that with the full regression test rather than assuming it.

If it remains, fix the actual GPU-fence or power-state interaction.

Execute at least 50 rapid power-cycle transitions, plus realistic physical power-button usage.

Test:

- Screen off while idle.
- Screen off during active animation.
- Screen off with a GPU submission pending.
- Screen off with DECON retirement pending.
- Immediate screen wake.
- Repeated rapid off/on commands.
- Extended screen-off duration.
- Brightness restoration.
- Wake into the lockscreen.
- Wake while applications are running.
- Pattern unlock.
- PIN fallback.
- Repeated locking and unlocking.

The following must never happen:

- Deadlocked event loop.
- Permanent black screen.
- Stuck display_on=false.
- Invalid enabled/powered state.
- Incorrect brightness restoration.
- Ghost frames.
- Boot animation resurrection.
- Stale unlocked desktop content on wake.
- Leaked framebuffer or DMA-BUF resources.

Retain secure black-before-authorized-wake behaviour.

Verify actual secure lockscreen lifecycle integration rather than trusting telemetry flags alone.

No private desktop content may appear before successful authentication.

---

# 06 — FINISH D3: REAL END-TO-END CLIENT DMA-BUF TRANSPORT

Compositor-to-panel zero-copy is already working.

Client-to-compositor transport remains the missing architectural component.

The intended production path is:

```text
GTK / WebKit / native application
        ↓
Mali-G76 GPU rendering
        ↓
Exportable DMA-BUF allocation
        ↓
Wayland DMA-BUF transport
        ↓
Phoc / wlroots GLES2 import
        ↓
GPU composition
        ↓
Persistent compositor DMA-BUF swapchain
        ↓
Samsung DECON / DPP
        ↓
Physical AMOLED
```

Inspect:

```text
tools/s10plus/a67/mesa-kbase-wayland-wsi.patch
tools/s10plus/a67/wlroots-kbase-linear-dmabuf.patch
tools/s10plus/a67/wlroots-kbase-fd-hoist.patch
tools/s10plus/a67/wlroots-kbase-egl-fd-hoist.patch
tools/s10plus/a45/nuxel-graphics-profile
configs/nuxel/graphics/graphics-profile.json
```

The existing graphics helper still contains outdated statements that CONFIG_DRM_VGEM is unset and /dev/dri does not exist.

The running kernel now exposes VGEM.

However, VGEM is NOT the Mali GPU.

Never use it as a fake hardware rendering device.

The actual GPU is the Mali-G76 through `/dev/mali0`.

Use real kbase-backed rendering and real exportable DMA-BUF allocations.

The existing helper selects:

```bash
NUXEL_KBASE_WSI=1
MESA_KBASE_NODE=/dev/mali0
MESA_LOADER_DRIVER_OVERRIDE=panfrost
WEBKIT_DMABUF_RENDERER_DISABLE_GBM=1
WEBKIT_WEBGL_DISABLE_GBM=1
```

Investigate the actual implications of these variables for the installed WebKit version and hardware transport selection.

Do not assume that hardware WebGL implies hardware DMA-BUF presentation.

Inspect the actual WebKit rendering path.

If WebKit's hardware transport requires a DRM/GBM discovery contract that kbase cannot currently provide, implement the appropriate supported kbase/surfaceless export path rather than impersonating a DRM GPU.

Patch and build the necessary component if required.

All affected production components must be reproducible from committed sources and pinned revisions.

---

# 07 — QUALIFY REAL APPLICATIONS, NOT JUST EGL PROBES

Use and improve the existing probes:

```text
tools/s10plus/a67/nuxel-gtk3-gl-probe.c
tools/s10plus/a67/nuxel-gtk4-gsk-probe.c
tools/s10plus/a67/nuxel-webkit-probe.c
tools/s10plus/a67/nuxel-wayland-egl-probe.c
```

The minimal Wayland EGL probe previously used a bare wl_surface without a normal configured xdg_toplevel.

Correct that probe.

Give it a valid surface role, process configure events, acknowledge configuration and perform normal presentation.

Verify real EGL swap behaviour.

Test:

- GTK3 GLArea.
- GTK4 GSK GL rendering.
- Native EGL Wayland clients.
- WebKitGTK accelerated compositing.
- WebGL workloads.
- Nuxel Home.
- Nuxel app drawer.
- Settings.
- Native applications.
- Multiple simultaneously running applications.
- Existing supported Flatpak applications.
- Browser scrolling and animations.
- Stremio 1080p playback.

Prove the actual client transport by correlating:

- Wayland protocol transactions.
- Client buffer creation.
- DMA-BUF export.
- SCM_RIGHTS descriptor transfer.
- Compositor import.
- Format, stride, offset and modifier.
- Buffer allocation identity.
- Producer completion.
- Buffer release and reuse.

Counting open file descriptors alone is insufficient proof of successful presentation.

If a particular application intentionally uses software rendering or SHM, report that accurately.

Do not require every individual application to bypass GPU composition through direct scanout.

Normal GPU composition is compatible with the intended zero-copy architecture.

Hardware video decoding is a separate capability; qualify it independently and do not claim it merely because video presentation is accelerated.

---

# 08 — PROMOTE THE PRODUCTION GRAPHICS PROFILE

The repository configuration currently has stale presentation properties:

```json
{
  "mode": "current-wl-fb",
  "target_fps": 20,
  "allow_dma_path": false,
  "zero_copy_scanout": false,
  "backend": "nuxel-wl-fb"
}
```

The installed device may also retain an older software-safe profile.

Meanwhile the real runtime is already using native DECON.

Reconcile all these discrepancies.

Update the canonical graphics profile and helper.

After actual qualification, promote the appropriate accelerated profiles:

```text
gpu-rendered-dmabuf-presented
fully-accelerated
```

Ensure:

- Runtime presentation status reflects actual measured capabilities.
- Native DECON is correctly identified.
- Compositor-to-panel zero-copy is accurately represented independently of client transport.
- The target FPS reflects the intended native display configuration.
- Accelerated applications use the qualified environment.
- Graphics-safe recovery remains functional.
- Unavailable hardware capabilities are not advertised as working.
- No software fallback is silently labelled fully accelerated.

Inspect and update graphics status displays in Settings and other relevant Nuxel applications.

Do not change a JSON boolean merely to make a qualification test pass.

The actual implementation must satisfy the declaration.

---

# 09 — PRESERVE THE BOOT-ANIMATION HANDOFF

Retain the completed PERF18M ghost-frame correction.

Verify:

- The original boot animation starts.
- Native DECON requests both stop markers.
- The initramfs animation terminates.
- The first-light hold painter terminates.
- All old framebuffer resources are released.
- Phoc becomes the exclusive physical display owner.
- No old painter can reclaim the framebuffer.
- Preload cinema terminates correctly.
- The PWA boot cover disappears correctly.
- The lockscreen appears normally.

Preserve original Nuxel branding and animation.

Do not hide a surviving competing writer using an overlay.

Check the full Linux preload-cinema regression suite.

The previous agent reported 16 macOS fake-mpv IPC failures while only validating the specific native-readiness assertions on Linux.

Run the complete relevant suite in the authoritative Linux environment and resolve any genuine failures.

Do not dismiss a failed production-relevant test because a subset passed.

---

# 10 — NATIVE ON-DEVICE BUILD REQUIREMENT

The physical Galaxy S10+ contains its own build toolchain.

Build all affected target components natively on the device.

Use the existing pinned infrastructure:

```text
tools/s10plus/a67/build-mesa-kbase-wayland.sh
tools/s10plus/a67/build-wlroots-kbase-linear.sh
tools/s10plus/a67/build-phoc-native.sh
tools/s10plus/a67/gpu-build-pins.env
tools/s10plus/a67/gen-gpu-manifest.py
tools/s10plus/a67/sync-gpu-release-assets.sh
tools/s10plus/a67/nuxel-gpu-image-verify.sh
```

If an additional patched WebKit, GTK or graphics dependency becomes necessary, introduce a proper pinned reproducible build recipe and corresponding release packaging.

Do not depend on untracked files inside /work.

Do not reuse unverified old binaries.

Do not ship developer-only patches that are missing from the repository.

Do not cross-compile target graphics binaries on the Mac as a substitute for the requested native phone builds.

Host-side tooling, packaging and CI image generation may run on their appropriate hosts.

Preserve enough free space for rollback and package installation.

Regenerate:

```text
release/s10plus/gpu/gpu-manifest.json
release/s10plus/gpu/SHA256SUMS
```

Synchronize all canonical GPU helper and policy sources into the release asset directory.

Record actual artifact hashes and BuildIDs.

---

# 11 — DEPLOY EVERY PRODUCTION CHANGE LIVE

Use the repository deployment infrastructure:

```text
scripts/nuxel-deploy-live.py
scripts/nuxel-live-install.py
scripts/rollback-restore-nuxel.sh
scripts/s10plus-debug-pack/nuxel-live-deploy.sh
```

Inspect their actual arguments and deployment mappings.

Ensure any newly introduced production files are included in:

- Live deployment mappings.
- Safe installation target validation.
- Fresh rootfs construction.
- GPU release manifests.
- Live userspace packaging.
- Release verification.

Deploy every necessary changed file.

Verify:

- Installed file hashes match the final build.
- Actual loaded library hashes and BuildIDs match.
- No stale process retains an obsolete library.
- The EGL guardian reads the correct current manifest.
- The installed graphics profile matches the qualified profile.
- Required systemd drop-ins exist.
- The legacy framebuffer bridge exits cleanly when native DECON owns the panel.
- Recovery fallback remains available.
- No unexpected systemd units fail.

No manual ad hoc fixes may be required after reboot.

Every required live correction must be represented in the repository and reproducible.

---

# 12 — FULL REGRESSION AND ENDURANCE QUALIFICATION

Execute all relevant existing and newly added tests.

Include:

```text
tests/perf18d/
tests/pwnage31000/test_preload_cinema.py
tests/pwnage50000/test_graphics_profile.py
tests/pwnage52000/test_graphics_status.py
tests/pwnage53000/test_graphics_linear_dmabuf.py
tests/pwnage60000/test_graphics_profile_60000.py
```

Compile and execute the native C tests for:

- DECON.
- Fence handling.
- Presentation state.
- DMA-BUF lifetime.
- Low-numbered file descriptors.
- Boot ownership handoff.

Test failure paths, not only successful rendering.

Run sustained:

- 60-second benchmarks.
- 10-minute animation test.
- 30-minute endurance test.
- 60-minute endurance test.

Check:

- Frame pacing.
- Memory growth.
- Descriptor growth.
- GPU allocation growth.
- CPU utilization.
- GPU utilization.
- Thermals.
- Power behaviour.
- Fence failures.
- Failed commits.
- Input responsiveness.
- Application stability.

Use bounded diagnostic logging.

Disable excessive debug instrumentation in the production configuration.

Do not leave expensive tracing, screenshot capture or GPU readback running permanently.

The production phone must retain its smooth and responsive operation.

---

# 13 — PHYSICAL OWNER ACCEPTANCE

The owner already confirms that the corrected desktop feels extremely smooth.

Preserve that achieved result.

Request specific physical interaction when needed rather than abandoning the remaining implementation.

Physically confirm:

- Red, green, blue and white correctness.
- Black, cyan, magenta and yellow correctness.
- Correct brightness.
- No colour inversion.
- No blue tint.
- No old frames.
- No overlapping icons.
- No flickering.
- No tearing.
- Smooth app drawer.
- Smooth scrolling.
- Smooth transitions.
- Responsive touch.
- Reliable lockscreen.
- Pattern unlock.
- PIN fallback.
- Power-button reliability.
- Normal screen timeout.
- Normal wake behaviour.

Perform at least three consecutive normal boots after the final implementation, including a physically verified cold boot from the fully powered-off device.

All graphics functionality must activate automatically.

No manual latch removal, service restart or stop-file creation may be required.

---

# 14 — NON-REGRESSION REQUIREMENTS

Do not break any existing Nuxel functionality.

Preserve and verify:

- Mobile networking and modem initialization.
- Existing LTE/SMS/voice capabilities.
- Wi-Fi.
- Bluetooth.
- USB networking.
- SSH.
- USB serial.
- Audio.
- Microphone.
- Existing telephony audio functionality.
- Existing supported audio outputs.
- PenGuru services.
- Application framework.
- NuXtore.
- Existing Flatpak functionality.
- Lockscreen and all supported unlock methods.
- Touch and navigation.
- Boot performance.
- Systemd startup.
- Recovery tools.

Do not claim currently unsupported hardware capabilities have been completed as part of this mission.

The existing approximately 28-second ButterSmooth boot baseline should be preserved where possible.

Measure actual boot time after the final implementation.

Do not introduce unrelated subsystem changes.

Do not add Android userspace dependencies.

---

# 15 — TWRP RECOVERY AGREEMENT

Whenever the phone appears in TWRP following an attempted normal boot, treat that as a FAILED NUXEL BOOT.

The owner may have manually placed the device into TWRP after observing a bootloop.

Retrieve the actual crash or boot evidence.

Preserve:

- Recovery environment.
- Known-good BOOT images.
- Accelerated rollback baseline.
- Existing root filesystem data.
- Existing DTB/DTBO where possible.

Identify the cause, implement the correction, rebuild, verify the artifact and reflash the appropriate target only when necessary.

Do not repeatedly flash an unchanged failing artifact.

Do not overwrite EFS, RADIO, TWRP or unrelated partitions.

Do not modify DTB/DTBO without a proven requirement.

If native builds cannot be performed while in TWRP, restore the verified working Nuxel baseline and resume native compilation from there.

Repeat the repair and verification cycle.

Returning to the legacy slow display is recovery, not mission completion.

---

# 16 — FIX THE RELEASE WORKFLOW PROPERLY

Read:

```text
./wf.md
.github/workflows/release.yml
images/s10plus/build-phone-rootfs-fedora.sh
images/s10plus/build-phone-rootfs-inside-fedora.sh
tests/ci/test_rootfs_pip_network.py
```

There are TWO distinct known failures.

## 16A — Latest GitHub Actions failure: missing pytest

Latest verified failed run:

https://github.com/illdynamics/nuxel/actions/runs/47628937280

The prepare job fails with:

```text
pwnage90000 release-asset gate: 0 failure(s)
/usr/bin/python3: No module named pytest
```

The prepare runner invokes pytest before the build matrix has installed python3-pytest.

Install and verify all prepare-job dependencies before their first use.

Ensure the Python interpreter executing the tests is the same environment in which pytest is installed.

For Ubuntu runners, an appropriate implementation may use the distribution package or an isolated explicitly provisioned Python environment.

Add regression coverage so the prepare job cannot fail this way again.

Do not delete the pytest gate.

## 16B — Recurring Fedora chroot DNS failure

The wf.md failure contains:

```text
Temporary failure in name resolution
ERROR: Could not find a version that satisfies the requirement onnxruntime==1.32.0
ERROR: No matching distribution found for onnxruntime==1.32.0
```

The rootfs builder currently installs:

```text
onnxruntime==1.32.0
tokenizers==0.22.2
numpy==2.5.5
```

The log shows a DNS failure. It does not establish that the dependency pins are invalid.

Independently verify that all required versions have compatible Linux aarch64 wheels for the actual target Fedora Python version and ABI.

The existing resolver copying and retry mechanism is insufficient.

Implement a robust production solution.

Preferred architecture:

1. Determine the actual target Python ABI and supported ARM64 wheel tags.
2. Resolve and download all required compatible wheels and transitive dependencies in a verified network-capable build environment.
3. Validate wheel hashes, compatibility and dependency completeness.
4. Stage the complete wheelhouse into the target rootfs.
5. Install into the target virtual environment using offline installation.

Conceptually:

```bash
pip install \
  --no-index \
  --find-links=/path/to/verified-wheelhouse \
  -r /path/to/locked-requirements.txt
```

Adapt this to the actual build architecture.

Do not download x86_64 wheels for an ARM64 rootfs.

Do not assume a particular Python version.

Do not disable TLS verification.

Do not expose private index credentials.

Do not silently remove inference dependencies.

Do not silently downgrade runtime versions.

Support the configured package index where required.

Verify the resulting ARM64 runtime by importing and exercising the actual installed packages.

Preserve PenGuru functionality.

Move dependency availability checks before expensive kernel and rootfs compilation whenever feasible.

Add a meaningful functional preflight test, not only string-matching assertions.

Ensure local builds and CI builds use the same production dependency installation mechanism.

## 16C — Additional checkout warning

The latest workflow also reports:

```text
fatal: No url found for submodule path '.tmp-emu/wenv' in .gitmodules
```

Investigate the tracked Git index and actual gitlink.

If this is an accidentally committed temporary development checkout, remove that exact unintended tracked reference and prevent recurrence.

Do not delete unrelated legitimate submodules.

Update deprecated GitHub Actions versions where appropriate and compatible, without introducing unrelated workflow changes.

## 16D — Workflow integrity

Preserve fail-closed release gates.

No continue-on-error shortcuts.

No fake artifact creation.

No publishing after failed tests.

No release from an unqualified feature branch.

Manual feature-branch workflow runs must remain nonpublishing.

Only the qualified main commit may produce the new release.

---

# 17 — VERSION-BUMP THE ENTIRE OS TO v0.9.40-beta

After completing the functional implementation, update the canonical version:

```text
VERSION
```

Required value:

```text
v0.9.40-beta
```

Perform the complete repository version-lockstep update.

Inspect:

```text
tests/pwnage90000/test_release_assets.py
```

This test verifies many version-sensitive surfaces.

Update all current production version declarations, including where applicable:

- VERSION.
- README.
- CHANGELOG.
- PWA common package.json.
- Bridge version JSON.
- Home manifest.
- Settings manifest.
- NuXtore manifest.
- Firewall manifest.
- Permissions manifest.
- Status bar version.
- Bridge systemd environment.
- HTTP bridge systemd environment.
- Notification service version.
- Service-worker cache version.
- Device APKBUILD versions.
- Meson project versions.
- Native Home Python version.
- Native Home startup banner.
- Settings About version.
- Browser user agent version.
- VM snapshot version declarations.
- AppStream metainfo.
- OTA builder default version.
- Rootfs-installed VERSION.
- Generated runtime manifests.
- Release notes.

Search for all active references to older versions.

Do not blindly replace historical version references inside archived documentation or old evidence.

Preserve historical changelog entries.

Do not change separately versioned projects such as Nuxel Amp unless an actual compatibility requirement exists.

Correct outdated test descriptions where they misleadingly print an old hard-coded version.

Run the complete version-lockstep gate.

Deploy the version bump to the physical phone.

Verify:

```bash
cat /usr/share/nuxel/VERSION
```

Expected:

```text
v0.9.40-beta
```

Verify the actual Settings/About display and bridge runtime version agree.

---

# 18 — REFRESH THE INSTALLED-IMAGE RELEASE ARTIFACTS

IMPORTANT: the current captured image manifest is stale.

At briefing time:

```text
release/s10plus/INSTALLED-IMAGES.json
```

still references:

```text
repository_version: v0.9.27-beta
installed_version: v0.9.27-beta
captured_kernel: 4.14.253-gf7194c1d15ed-dirty
```

This is not the final ZeroCopy release.

The release workflow verifies the captured installed phone image and installed userspace inventory against the intended release version.

It must not publish the stale capture.

After the final v0.9.40-beta candidate is actually deployed and accepted, use:

```text
tools/release/capture-installed-image.sh
tools/release/update-installed-manifest.py
tools/release/verify-installed-image.py
```

Capture the actual installed BOOT partition using the existing read-only, device-identity-verified procedure.

Capture the actual installed userspace inventory.

Refresh:

```text
release/s10plus/nuxel-installed-s10plus-boot.img.gz
release/s10plus/nuxel-installed-s10plus-userspace-files.txt.gz
release/s10plus/INSTALLED-IMAGES.json
```

Verify actual device identity, kernel identity, complete partition size, boot header, raw arm64 kernel, payload hashes and captured version.

Record the deployed source commit/tree identity accurately.

Do not invent provenance by changing JSON version strings.

Distinguish the accepted source commit from subsequent capture/documentation commits to avoid circular provenance.

Do not publish private keys, personal user data, credentials or sensitive live-device files.

Do not publish a live read-write rootfs block copy as a consistent filesystem image.

The existing exact installed BOOT image plus verified userspace inventory model is appropriate.

Build and verify the corresponding live userspace payload using:

```text
tools/s10plus/a43/package-live.py
tools/s10plus/a43/verify-live.py
```

Then validate the payload against the captured installed inventory through:

```text
tools/release/verify-installed-image.py --runtime-payload
```

Any mismatch must be investigated and resolved before publication.

Ensure a fresh rootfs build contains the same qualified accelerated graphics stack, boot handoff implementation, profile and systemd configuration.

A working development phone alone is insufficient if the downloadable release would install the old slow or broken graphics stack.

---

# 19 — UPDATE ALL DOCUMENTATION

Update all relevant current documentation.

At minimum inspect and update:

```text
README.md
CHANGELOG.md
zc-report.md
docs/architecture.md
docs/build-guide.md
docs/driver-status.md
docs/roadmap.md
docs/milestones.md
docs/interface-state.md
docs/verification-report.md
docs/service-graph.md
docs/s10plus-bringup.md
docs/s10plus-daily-driver-checkpoint.md
docs/perf18d/
docs/performance/
```

Also update relevant graphics, recovery, release and deployment documentation.

Document:

- Original graphics architecture.
- Native kbase/Panfrost implementation.
- DMA-BUF export/import architecture.
- Native DECON presentation.
- Persistent swapchain.
- Buffer lifetime and synchronization.
- Ghost-frame root cause.
- Permanent boot-animation handoff.
- Frame-pacing improvements.
- Power-state handling.
- Client transport qualification.
- Actual benchmark results.
- Known limitations.
- Recovery procedures.
- On-device build procedure.
- Live deployment procedure.
- Release workflow corrections.
- Release versioning procedure.

Do not exaggerate unsupported capabilities.

Include a meaningful v0.9.40-beta changelog describing this as the ZeroCopy graphics milestone.

Preserve the historical record of previous defects and how they were solved.

---

# 20 — FINAL STATUS REPORT

Complete:

```text
./zc-report.md
```

Include clear PASS, FAIL or BLOCKED results for every remaining objective.

Required sections:

1. Final architecture.
2. Original ghost-frame cause and permanent solution.
3. D1 sustained frame pacing.
4. D2 rapid power-cycle qualification.
5. D3 client DMA-BUF qualification.
6. Physical drawing and colour acceptance.
7. Secure lockscreen verification.
8. Native compilation receipts.
9. Deployed binaries and hashes.
10. Release asset and manifest verification.
11. Endurance measurements.
12. Before/after performance comparison.
13. Networking/audio/modem regression results.
14. Boot timing and boot IDs.
15. Cold-boot confirmation.
16. Workflow root causes and corrections.
17. Version-lockstep verification.
18. Release provenance.
19. Remaining limitations.
20. Final production acceptance verdict.

Do not mark FULL_SUCCESS until the graphics acceptance gates have genuinely passed.

If an application or hardware capability remains unsupported, describe it accurately.

Keep graphics qualification distinct from the final GitHub publication result.

---

# 21 — COMMIT AND PUSH THE FEATURE BRANCH

After completing the implementation, tests, live deployment, documentation, version bump and release captures:

Review all changes.

Run:

```bash
git diff --check
git status --short
```

Review the actual intended staging set.

Do not accidentally commit:

- SSH keys.
- Private signing keys.
- Credentials.
- Temporary mission prompts.
- Unrelated local files.
- Debug captures containing personal data.
- Build caches.
- Unintended binary artifacts.

Stage all intended production changes.

Commit them with meaningful commit messages.

Push:

```bash
git push origin cs/perf18d-zerocopy-break-the-wall
```

Verify local HEAD matches the remote feature branch.

Update PR #100 with:

- Final implementation summary.
- Native build receipts.
- Live deployment evidence.
- Physical owner acceptance.
- Regression results.
- Version bump.
- Workflow fixes.
- Release artifact verification.
- Link to zc-report.md.

Mark the draft PR ready for review only after the complete implementation is qualified.

---

# 22 — VALIDATE CI BEFORE MERGING

Run the corrected release workflow in nonpublishing mode against the feature branch where supported.

For example, after verifying the actual workflow interface:

```bash
gh workflow run release.yml \
  --ref cs/perf18d-zerocopy-break-the-wall \
  -f devices=s10plus \
  -f publish=false
```

Do not supply a nonexistent release tag.

The workflow supports building the current branch VERSION when no explicit tag is requested.

Run all required checks.

Verify that the prepare job successfully executes pytest.

Verify that the Fedora ARM64 dependency installation succeeds.

Verify the kernel and rootfs artifacts.

Verify native GPU assets and the installed userspace payload.

Verify release provenance.

Resolve every actual failure.

Do not merge a broken release candidate merely to see whether it works on main.

---

# 23 — MERGE THE QUALIFIED FEATURE BRANCH

Once the complete implementation is accepted:

- Feature branch synchronized with main.
- Merge conflicts resolved.
- Required CI checks green.
- Native graphics working.
- Full required regression suite passed.
- Owner physical acceptance obtained.
- Normal reboot persistence proven.
- Version v0.9.40-beta deployed.
- Documentation complete.
- Installed release artifacts verified.
- Release workflow repaired.

Merge PR #100 into main using the repository's normal protected-branch process.

Do not force-push main.

Do not bypass required review or branch protection.

The owner has authorized the final merge as part of this mission, but any actual required review must still be obtained through the normal process.

Record the exact resulting main commit SHA.

Do not delete the feature branch prematurely.

---

# 24 — TRIGGER THE OFFICIAL GITHUB RELEASE

The current release workflow is:

```text
.github/workflows/release.yml
```

Its normal trigger is:

```yaml
on:
  push:
    branches: [main]
```

The merge into main should automatically trigger the official Release workflow.

The workflow itself creates the annotated version tag after successful build and verification gates.

Therefore:

Do not create the tag on the feature branch before merging.

Do not manually push a premature v0.9.40-beta tag.

Do not publish a release before the build completes successfully.

Verify the expected tag is available and does not already point to an unrelated commit.

The official workflow must:

1. Resolve VERSION as v0.9.40-beta.
2. Build the exact accepted main commit.
3. Build the S10+ kernel and images.
4. Verify the fresh rootfs.
5. Verify the live userspace payload.
6. Verify captured installed-image artifacts.
7. Assemble release archives.
8. Generate checksums and release notes.
9. Create annotated tag v0.9.40-beta.
10. Push the tag referencing the accepted main commit.
11. Publish the GitHub release.
12. Mark the release Latest, retaining the repository's current beta-tag release convention.

Monitor the actual workflow until it completes.

Use GitHub CLI to inspect runs, jobs, logs and final status.

If it fails:

- Identify the actual failing step.
- Implement the necessary correction through the normal branch/PR process.
- Ensure the corrected source is the one being built.
- Re-run or trigger the appropriate corrected workflow.
- Preserve existing successful release tags.

Do not rerun an obsolete commit expecting newly committed fixes to appear.

Do not force-move or delete an existing published tag to conceal a failure.

If the release tag was created successfully but publication failed afterward, use the existing safe recovery mechanism against that exact tagged commit, when appropriate.

Final verification:

```bash
gh release view v0.9.40-beta \
  --json tagName,name,isDraft,isPrerelease,url,assets,publishedAt
```

Verify that:

- The release exists.
- It is not a draft.
- Its publication state matches repository policy.
- Its tag points to the exact qualified main commit.
- Expected release archives are attached.
- Installed BOOT image is attached.
- Installed userspace inventory is attached.
- INSTALLED-IMAGES.json is attached.
- SHA256SUMS.txt is attached.
- Release notes are accurate.
- All downloadable assets are nonempty and verified.

The final expected release URL is:

https://github.com/illdynamics/nuxel/releases/tag/v0.9.40-beta

Only report it as published after GitHub confirms it exists.

Record the actual release URL, tag commit, workflow run ID and final publication status.

Keep the final publication receipt in the PR and delivery summary; do not rewrite the already published release commit merely to insert the subsequently generated run ID.

---

# FINAL ACCEPTANCE CONTRACT

The mission is fully completed only when:

- Mali-G76 hardware acceleration is operational.
- Native GLES2 composition is operational.
- Compositor-to-panel zero-copy is qualified.
- Accelerated client DMA-BUF transport is qualified.
- Frame pacing is measured and optimized.
- Rapid power cycling works reliably.
- Ghost frames are permanently eliminated.
- Physical colours and drawing are correct.
- The desktop remains extremely smooth.
- Secure locking and unlocking work correctly.
- Normal reboot persistence is proven.
- No existing supported subsystem regresses.
- All affected target components are built natively on-device.
- All required changes are deployed live.
- The physical phone runs v0.9.40-beta.
- Documentation is complete.
- zc-report.md is complete and truthful.
- Release workflow failures are fixed.
- The feature branch is committed and pushed.
- PR #100 is successfully merged.
- The official main release workflow completes.
- Annotated tag v0.9.40-beta exists.
- The GitHub release is successfully published and verified.

Do not stop at another partial milestone simply because the remaining implementation is difficult.

If physical interaction is required, request that specific interaction and continue afterward.

If a genuinely unavoidable technical or authorization blocker remains, report it accurately and do not publish an unqualified release.

Execute:

IMPLEMENT → NATIVE BUILD → LIVE DEPLOY → TEST → FIX → REBOOT → VERIFY → VERSION-BUMP → DOCUMENT → COMMIT → PUSH → CI → MERGE → TAG → RELEASE

WE HAVE KILLED THE GHOST FRAME.

NOW FINISH THE ENTIRE GRAPHICS IMPLEMENTATION.

NUXEL v0.9.40-beta — THE ZEROCOPY RELEASE.

BREAK THE FINAL WALL.

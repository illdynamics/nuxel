# MISSION — NUXEL DEVMGMT 1.1.0: ULTIMATE NATIVE HARDWARE INSPECTOR

## 00 — Mission objective

Complete, validate, build, package and deploy the upgraded Nuxel Device Management application, DevMgmt, into a fully working production-quality hardware and graphics inspection utility.

Repository: `https://github.com/illdynamics/nuxel`

Feature branch: `feature/devmgmt-hardware-inspector`

Original base branch: `cs/perf18o-persistent-zerocopy`

Pull request: https://github.com/illdynamics/nuxel/pull/102

Existing offline implementation commit: `9f68fa146ac85f35c9390a25caee24fb4b9e29eb`

The offline implementation has already been committed and pushed. Do not start over. Finish the actual implementation, close every applicable outstanding gap, perform live hardware validation, and deliver the working application to the phone.

The application must become our equivalent of CPU-Z, GPU-Z and a comprehensive Linux graphics-stack diagnostic utility combined into one existing Nuxel application.

This is an implementation and deployment mission, not an audit-only mission.

## 01 — Mandatory safety and regression guardrails

Preserve the current working Nuxel installation and all successfully implemented PERF18 graphics improvements.

The following must not regress:

- Native DECON presentation.
- Hardware-accelerated graphics.
- DMA-BUF and zero-copy presentation.
- Asynchronous acquire-fence synchronization.
- Smooth scrolling and application drawer performance.
- Display wake, sleep, lock and unlock.
- Pattern authentication and PIN fallback.
- Brightness and touchscreen functionality.
- Mobile networking, LTE, modem and SIM functionality.
- Wi-Fi, Bluetooth, SMS and telephony.
- Audio, microphone, USB-C and 3.5 mm audio paths.
- Systemd services and boot performance.
- NuxTore, application registry and launcher functionality.

Do not modify the kernel, Mesa, wlroots, Phoc rendering implementation or native DECON implementation merely to collect statistics.

Prefer passive existing telemetry. Never open `/dev/fb0` from DevMgmt, take display ownership, submit DECON commits or allocate GPU buffers for passive monitoring.

Do not open `/dev/video*` as part of passive detection. The Samsung MFC firmware and driver path has previously been guarded against blocking initialization.

No Android userspace dependencies. No ADB dependency. No Android HAL requirement. No proprietary Windows utility dependency.

Do not use TWRP for this application deployment.

## 02 — Integrate the existing offline implementation

Inspect the committed changes and finish them in place.

Relevant files include:

- `pwa/nuxel-apps/devmgmt/index.html`
- `pwa/nuxel-apps/devmgmt/js/devmgmt.js`
- `pwa/nuxel-apps/devmgmt/js/hardware-inspector.js`
- `pwa/nuxel-apps/devmgmt/css/devmgmt.css`
- `pwa/nuxel-apps/devmgmt/sw.js`
- `pwa/nuxel-apps/devmgmt/app.json`
- `pwa/nuxel-apps/devmgmt/tests/test-hardware-inspector.js`
- `services/nuxel-bridge/src/api.py`
- `tools/s10plus/a67/nuxel-gpu-status`
- `release/s10plus/gpu/nuxel-gpu-status`
- `pwa/nuxel-apps/nuxtore/catalog/package-sources.json`
- `pwa/nuxel-apps/nuxtore/catalog/nuxtore-catalog.json`
- `pwa/nuxel-apps/nuxtore/catalog/bundles/org.nuxel.DevMgmt-1.1.0.bundle.json`
- `docs/devmgmt/HARDWARE_INSPECTOR.md`

Preserve application identity `org.nuxel.DevMgmt`, its current icon, launcher entry and existing functionality.

Keep all existing DevMgmt tabs. Extend the application, do not replace it with a duplicate.

Check whether the latest live phone contains newer PERF18 commits than the branch baseline. Reconcile only the required application and telemetry changes against the currently working device. Do not deploy older graphics binaries over newer working binaries.

## 03 — Connect to the live device

Use the established SSH connection:

```bash
ssh -i ~wicked/.ssh/wicked_wqn_id_rsa root@10.11.12.99
```

Use the available native aarch64 build chain on the device and existing repository deployment scripts under `./scripts`.

The device may present a spoofed Windows-style hostname or identity. Ignore this spoofed identity for hardware detection.

Confirm the actual device using kernel information, architecture, device tree, hardware interfaces and existing Nuxel deployment information.

Capture a pre-deployment baseline:

- Git revision and installed Nuxel version.
- Active graphics provider and presenter.
- Native DECON ownership and telemetry.
- Current services.
- Boot-performance baseline.
- CPU, memory and GPU state.
- Networking and lockscreen functionality.
- Existing DevMgmt application state.

Back up only the files and components being modified and establish a reliable rollback procedure.

## 04 — Complete CPU-Z-style CPU & RAM tab

Complete all applicable processor identification and monitoring features.

Processor identification:

- Manufacturer.
- SoC name and model.
- CPU architecture and microarchitecture.
- CPU codename.
- Manufacturing process.
- CPU implementer, part, variant and revision.
- MIDR identification where exposed.
- Physical cores and logical processors.
- Number and composition of CPU clusters.
- CPU instruction-set extensions.
- Hardware platform and device-tree identification.

For the Samsung Exynos platform, correctly identify the individual heterogeneous CPU clusters from real CPU part identifiers and topology.

Provide a properly sourced hardware-reference metadata table for immutable specifications that the kernel cannot directly expose. Select metadata using verified hardware identification. Clearly label reference specifications separately from live measurements.

Per-core monitoring:

- Online and offline states.
- Current frequency.
- Minimum and maximum supported frequencies.
- Policy frequency limits.
- Effective CPU utilization.
- CPU capacity.
- Core and cluster identifiers.
- Frequency governor.
- CPUFreq driver.
- Idle statistics where safely available.
- Temperature and thermal-throttling state where exposed.

Discover caches through the actual Linux CPU topology.

Report cache levels, type, size, cache-line size, associativity and shared CPU lists.

Avoid double-counting shared caches.

Implement comprehensive memory information:

- Physical installed RAM when reliably identifiable.
- Kernel usable RAM.
- Available, free and used RAM.
- Cached and buffered RAM.
- Shared memory.
- Reclaimable and unreclaimable memory.
- Swap usage.
- Zram usage, compression and actual physical backing.
- CMA total, free and allocated memory.
- Reserved memory where properly identifiable.
- LPDDR memory generation.
- Memory speed, channels, bus width and timings when verified.

Never guess inaccessible memory-controller information.

Do not pretend that Linux MemTotal equals the marketed physical RAM capacity.

Where information is inaccessible, explicitly report Not exposed, Unsupported, Permission denied or Not measured.

## 05 — Complete GPU-Z-style GPU & VRAM tab

Build upon the existing GPU collector.

Implement accurate graphics processor identification:

- GPU vendor.
- GPU model.
- Architecture.
- GPU core count and execution-unit information when supported.
- Manufacturing process.
- Device and driver identifiers.
- Integrated versus dedicated GPU.
- Kernel graphics driver.
- Userspace graphics driver.
- Mesa version.
- EGL version and vendor.
- OpenGL and OpenGL ES versions.
- Vulkan capabilities and driver identity where supported.
- Driver firmware information where safely available.
- Relevant supported graphics extensions.

Discover the actual vendor Mali interfaces on the running device.

Validate GPU monitoring through the real kernel ABI:

- Current GPU clock.
- Minimum and maximum frequency.
- Available frequencies.
- GPU governor.
- GPU utilization.
- GPU temperature.
- Thermal limits and throttling.
- GPU power state.
- GPU voltage, if safely exported.

Do not assume frequency or utilization units. Verify them against the corresponding kernel driver implementation and convert correctly.

Complete the graphics memory section:

- Dedicated VRAM capacity and usage on supported discrete GPUs.
- Unified/shared-memory architecture for integrated GPUs.
- GPU-allocated shared memory.
- Resident GPU memory where exposed.
- GPU memory accounting.
- DMA-BUF allocation accounting where safely available.
- GPU memory allocation counters.
- Memory heap or pool details.
- Memory technology, speed and bus width when known.
- Memory bandwidth only when measured or explicitly labelled as a verified theoretical specification.

Investigate the actual Mali kbase GPU memory accounting ABI.

The offline collector already includes candidate vendor sysfs and debugfs sources.

Verify the correct interfaces on the phone and against the kernel source. If the driver reports GPU memory in pages, determine the correct accounting page size before converting to bytes.

Do not use the total system RAM as the GPU's allocated VRAM.

Do not double-count imported DMA-BUF memory or shared allocations across processes.

Do not expose sensitive per-context pointers or unrelated process information.

Do not mount debugfs or weaken security permissions merely to populate a statistic.

## 06 — Complete the live graphics-stack dashboard

Make the Device tab the main overview of the currently active Nuxel graphics stack.

The dashboard must expose the full chain:

APPLICATION → TOOLKIT → WINDOW SYSTEM → COMPOSITOR → RENDERER → GPU DRIVER → BUFFER TRANSPORT → DISPLAY BACKEND → DISPLAY CONTROLLER → PHYSICAL PANEL

Report live, verified information for each stage.

Include:

**Application and toolkit**

- GTK3 acceleration.
- GTK4 acceleration.
- GSK renderer.
- WebKit rendering and transport.
- Software versus hardware rendering.
- Client buffer types.

**Window system and compositor**

- Wayland session and protocol information.
- Wayland display.
- Phoc version.
- wlroots version.
- Compositor PID.
- Active compositor renderer.
- Requested renderer versus verified active renderer.
- Compositor backend.
- Software fallback state.

**GPU**

- Mali kbase driver.
- Panfrost and Mesa.
- GLES renderer.
- EGL implementation.
- GPU context ownership.
- Hardware rendering evidence.
- Software rendering and llvmpipe detection.

**Buffer transport**

- SHM.
- DMA-BUF.
- linux-dmabuf protocol version.
- Buffer formats and modifiers.
- GBM.
- DRM and render nodes.
- VGEM.
- udmabuf.
- EGLImage import/export.
- GPU buffer allocation and reuse.
- Actual producer/consumer synchronization.

Distinguish the presence of a library, device node or protocol from its actual active use.

A mapped GBM library does not prove a successful GBM buffer import.

A VGEM node does not prove GPU acceleration.

DMA-BUF protocol availability does not prove zero-copy presentation.

**Physical display path**

- Native DECON.
- External DMA-BUF presenter, if used.
- CPU framebuffer bridge.
- Active framebuffer owner.
- Direct compositor output.
- Zero CPU copy.
- Extra GPU blits.
- Direct scanout versus composited output.
- Pixel format.
- Buffer stride.
- Resolution and display mode.
- Refresh rate.
- Rotation.
- Panel power.
- Brightness.
- Display ownership.
- Current fallback status.

Use the existing telemetry:

`/run/nuxel-zc-present.json`

And the existing canonical provider:

`/usr/lib/nuxel/nuxel-gpu-status --json --no-probe`

Use the DevMgmt-specific passive RPC already implemented offline.

Verify that the collected information matches the current native presentation implementation, including newer PERF18 telemetry fields.

Report:

- Submitted and completed frames.
- Frame-time p50, p95 and p99.
- FPS.
- Frame gaps.
- Buffer reuse.
- Acquire fences.
- Synchronous producer fallback.
- Fence timeouts.
- Failed display commits.
- Wake state.
- Secure authorization state.
- Fatal presenter state.
- Display ownership.
- Telemetry freshness.

Do not calculate panel refresh rate from application FPS. Do not treat idle presentation frequency as a performance failure.

Expired, missing, unauthorized or inconsistent telemetry must not be shown as an active hardware or zero-copy success.

Correct any remaining hardcoded legacy graphics statements in DevMgmt.

## 07 — Hardware video decoding and encoding

Implement separate, truthful hardware video diagnostics.

Identify the available:

- Samsung MFC hardware codec.
- V4L2 codec device inventory.
- Kernel codec driver.
- Firmware availability.
- GStreamer backend.
- FFmpeg hardware acceleration interfaces.
- Supported decode and encode capabilities.
- Active video decoding backend.
- Active video encoding backend.
- Hardware-to-GPU buffer transport when proven.
- CPU software fallback.

Distinguish these states:

AVAILABLE, ACTIVE, INACTIVE, SOFTWARE, BLOCKED, UNSUPPORTED, NOT TESTED and UNKNOWN.

Test supported playback using an existing safe media pipeline and local test media.

When possible, verify the actual backend during 1080p playback.

Do not remove the existing MFC guard or open guarded hardware nodes merely to make a field green.

If hardware video decoding remains blocked by missing firmware or an unverified ABI, accurately report that blocker. This mission must not become an unsafe unrelated codec-driver modification.

## 08 — Complete the Nuxel-style user interface

Make the new tabs feel like CPU-Z and GPU-Z adapted to a modern touchscreen phone and the established Nuxel visual language.

Use:

- Dense, well-organized hardware information.
- Existing Nuxel styling.
- Responsive layouts.
- Expandable technical details.
- Per-core utilization meters.
- CPU cluster grouping.
- Live GPU monitoring.
- RAM and GPU memory usage meters.
- Minimum, maximum and average sensor readings where useful.
- Optional bounded history graphs.
- Source paths and measurement timestamps.
- Clear unavailable and unsupported indicators.
- Copyable diagnostics.

Add an optional Copy Hardware Report function and local JSON export if compatible with the existing application permissions.

Exclude secrets, unrelated personal information, tokens and sensitive process data from exported reports.

Do not introduce a second application, new heavy frontend framework or unnecessary runtime dependency.

Keep existing navigation and functionality intact.

## 09 — Performance and lifecycle requirements

DevMgmt must not cause another performance regression while monitoring graphics performance.

The offline implementation already includes lifecycle-aware polling.

Finish and validate:

- No overlapping requests.
- No polling when the application is closed.
- Pause updates when hidden or suspended.
- Only monitor the currently relevant tab.
- Cache static hardware identification.
- Separate static hardware data from changing sensor values.
- Use bounded background collection.
- Avoid repeatedly scanning the entire process table.
- Avoid unnecessary subprocess creation.
- Avoid repeated expensive EGL or graphics probes.
- Keep graph history bounded.
- Preserve scroll position.
- Preserve expanded technical sections during refresh.
- Prevent stale responses from overwriting newer results.

Prefer a lightweight fast sensor path for utilization and clocks, and a slower refresh interval for comprehensive graphics inventory.

Measure application CPU use, RSS/PSS, bridge overhead and effect on presentation frame times.

Perform at least 30 application open/close cycles and verify that timers, requests, subprocesses and memory are properly released.

Do not merely claim negligible overhead. Measure it.

## 10 — Security and bridge validation

Use the existing `system:inspect` capability and application identity.

The fixed DevMgmt RPC must accept only explicitly defined operations and sections.

No arbitrary filesystem path parameter.

No arbitrary command execution.

No generic privileged sysfs access.

No register poking.

No permission widening.

No GPU, CPU, display or memory tuning from this read-only inspector.

Confirm that unauthorized application identities cannot invoke the new privileged inspection endpoints.

Confirm that denied, malformed, missing or truncated data is correctly handled.

Test the actual live HTTP bridge and D-Bus permission mechanism. Do not bypass authorization if the existing grant is misconfigured; correct the integration surgically.

## 11 — NuxTore packaging

Finish the existing DevMgmt 1.1.0 NuxTore package.

The offline implementation has already generated:

- Updated package-source metadata.
- Updated catalog entry.
- SHA-256 bundle manifest for 20 committed files.
- Ed25519 signature using the existing published development fixture.
- Updated service-worker cache version.

After all final source modifications, regenerate the package using the actual repository tools.

Run:

```bash
python3 pwa/nuxel-apps/nuxtore/tools/nuxtore-stage.py
python3 pwa/nuxel-apps/nuxtore/tools/nuxtore-stage.py --check
```

Run the repository's NuxTore verifier and catalog tests with the correct arguments.

Inspect generated differences carefully. Do not introduce unrelated package changes.

Retain the established signature-verification requirements.

The published beta fixture is not a production trust anchor. Never misrepresent it as production signing.

Verify:

- DevMgmt appears in NuxTore.
- Existing DevMgmt installation can be upgraded.
- Fresh installation works.
- Reinstallation works.
- Package hashes match.
- Signature verification passes.
- Tampered packages are rejected.
- Launcher integration works.
- Existing application ID is preserved.
- Old service-worker caches are properly replaced.
- Other applications' caches remain untouched.
- The upgraded app loads the correct assets.

Ensure the required bridge and graphics-provider integration is deployed alongside the application. Do not assume the PWA package alone updates system-level providers.

## 12 — Build and execute tests

Execute the existing and new tests.

At minimum:

```bash
node pwa/nuxel-apps/devmgmt/tests/test-parsers.js
node pwa/nuxel-apps/devmgmt/tests/test-hardware-inspector.js

node --check pwa/nuxel-apps/devmgmt/js/devmgmt.js
node --check pwa/nuxel-apps/devmgmt/js/hardware-inspector.js
node --check pwa/nuxel-apps/devmgmt/sw.js

python3 -m py_compile services/nuxel-bridge/src/api.py
python3 -m py_compile tools/s10plus/a67/nuxel-gpu-status
python3 -m py_compile release/s10plus/gpu/nuxel-gpu-status

git diff --check
```

Run existing graphics provider and bridge regression tests.

Add missing tests for:

- CPU topology parsing.
- CPU counter reset and hotplug.
- CPU guest-time accounting.
- Memory-unit conversions.
- GPU memory accounting.
- GPU sensor unit conversions.
- Missing and denied interfaces.
- Invalid RPC arguments.
- Unauthorized callers.
- Stale graphics telemetry.
- Native DECON ownership.
- CPU fallback.
- Screen-off and wake-pending states.
- Invalid signatures and package hashes.
- Application visibility and polling lifecycle.

Do not declare success based solely on parser tests. Perform the actual live-device tests.

## 13 — Deploy to the live Nuxel phone

Use the repository's existing scoped deployment mechanisms.

Build all necessary components with the available native toolchain.

Deploy only the changed application, HTTP bridge integration, passive graphics telemetry provider and NuxTore package files.

Do not replace unrelated graphics binaries.

Do not rebuild or flash the kernel for this mission.

Restart only the strictly necessary affected services using their established service names.

Verify deployed file hashes against the intended build.

Launch DevMgmt through the real Nuxel launcher.

Verify every existing and new tab on the actual device.

Compare CPU, RAM, GPU and graphics dashboard readings against independent source reads on the phone.

Verify the dashboard reacts correctly to:

- CPU activity.
- GPU activity.
- Application switching.
- App drawer scrolling.
- Idle states.
- Video playback.
- Screen lock and unlock.
- Display sleep and wake.
- Application closure and reopening.

If a human interaction is genuinely required, identify that specific acceptance gate. Never falsely claim it was performed.

## 14 — Persistence and regression verification

Perform a controlled reboot when rollback readiness has been confirmed.

Verify that the new application and provider changes survive reboot.

Confirm:

- DevMgmt launches successfully.
- NuxTore recognizes the installed version.
- CPU and GPU readings remain available.
- Graphics telemetry is current.
- Native DECON remains operational.
- Zero-copy performance remains intact.
- No new CPU fallback was introduced.
- Pattern and PIN authentication still function.
- Mobile networking and Wi-Fi still work.
- Audio and telephony remain intact.
- Existing boot performance is preserved.
- No new failed systemd services exist.

Capture actual before-and-after performance evidence.

## 15 — Documentation and final delivery

Update `docs/devmgmt/HARDWARE_INSPECTOR.md`.

Document:

- All implemented hardware fields.
- Exact sources.
- Measurement units.
- Static reference specifications.
- Live sensor values.
- Unsupported or inaccessible hardware information.
- Graphics telemetry interpretation.
- NuxTore packaging.
- Installation and rollback.
- Test results.
- Live-device performance measurements.

Create a detailed final report at:

`docs/devmgmt/FINAL_REPORT.md`

Include actual screenshots of the new Device, CPU & RAM, GPU & VRAM and Graphics tabs.

Include a redacted diagnostic JSON sample and reproducible acceptance evidence.

Commit and push all completed changes to:

`feature/devmgmt-hardware-inspector`

Update PR #102 with actual results and evidence.

Mark it ready for review only after mandatory acceptance gates pass.

Do not automatically merge to main. The PR targets the current PERF18O development branch.

## Final definition of done

DevMgmt must become a real, accurate, lightweight CPU-Z/GPU-Z-style hardware inspection application for Nuxel.

The application must be working on the live device, persist after reboot, and be installable and upgradeable through NuxTore.

Every displayed value must originate from a real measurement, verified runtime evidence or clearly labelled hardware-reference metadata.

No fabricated GPU utilization.

No invented VRAM capacity.

No stale zero-copy success indicators.

No fake hardware acceleration claims.

No unnecessary performance overhead.

No graphics, networking, lockscreen or audio regressions.

Execute the implementation, tests, build, deployment and verification. Do not stop at an implementation plan.

Deliver the working result, commit it, push it and update the PR.

also please make sure the Stremio app opens up properly its now showing a black screen.
and check what happened to the 250% volume upgrades we had before it looks like its gone now I can only up the volume to 100% now.
can you check git history and see what happened?
are we missing any otrher things ? if so add those to ./missing.md please do not fix all of them now just this 250% volume tihng now (and the unplug jack pausing the media player and replugging jack back in should resume it).

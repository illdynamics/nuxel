# OPERATION SMOOTHAGEDDON — SYSTEM-WIDE MAXIMUM OVERDRIVE

## FLASHBANG — GLOBAL GPU, ZERO-COPY, DMA-BUF AND MEMFD EXTERMINATOR

Repository: illdynamics/nuxel

Branch: cs/daily-driver-gpu-zerocopy-dmabuf-memfd

Worktree: ~/x/nuxel-daily-driver-gpu-zerocopy-dmabuf-memfd

Target: Samsung Galaxy S10+ SM-G975F, beyond2lte, Exynos 9820, Mali GPU, native Linux userspace.

Objective: Prepare every justified offline system-wide graphics, rendering, shared-memory and buffer-transport optimization required for a smooth Nuxel daily driver.

## 1. Execution mandate

ACTION ONLY.

Complete all actionable offline engineering, implementation, tests, builds, documentation and delivery.

Do not stop after creating an optimization report.

Implement source-backed improvements.

All necessary offline modifications, commits, pushes and draft PR creation are authorized within this feature branch.

No handset access, deployment, SSH to the phone, reboot, TWRP, flashing, production release, force push or PR merge.

No Android userspace dependencies.

Do not modify other active worktrees.

## 2. Discover the actual graphics architecture

Inspect current origin/main.

Inventory:

- Kernel DRM and GPU drivers.
- Panfrost.
- Mesa.
- EGL.
- GBM.
- DRM PRIME.
- DMA-BUF.
- GPU memory allocation.
- Wayland.
- wlroots.
- Phoc.
- GTK.
- WebKitGTK.
- PWA runtime.
- PipeWire.
- GStreamer.
- Camera ISP.
- Camera provider.
- Portal services.
- Home.
- Native applications.
- Media playback.
- Gallery.
- Video recording.
- Screen capture.
- Application launch and transition paths.

Record actual versions and capabilities.

Do not assume that upstream features are supported by the installed Exynos 9820 graphics stack.

## 3. Preserve CAMAGEDDON achievements

Inspect the latest authoritative camera branch and M21 evidence read-only.

Historical M21 certification checkpoint: 5dc64040.

Preserve the completed camera GPU pipeline, including:

- Native sensor DMA-BUF export.
- EGL import.
- Panfrost shader processing.
- GPU Bayer conversion.
- NV12 output.
- PipeWire DMA-BUF transport.
- MemFd compatibility.
- Five-sensor switching.
- Application lifecycle.
- Privacy.
- Recording.
- Idle power management.

Do not duplicate the camera implementation.

Do not replace working camera GPU paths.

Camera consolidation may still be underway. Record the exact camera source revision used during this investigation.

Prepare final integration checks for the future consolidated main.

## 4. Find every meaningful CPU-copy hotspot

Perform a source-level audit of high-bandwidth data paths.

Identify:

- Repeated memcpy and memmove operations.
- CPU pixel-format conversion.
- GPU readback.
- Repeated texture upload.
- Redundant image decoding.
- Intermediate image buffers.
- Repeated serialization of large binary data.
- Base64 media transport.
- Unnecessary JPEG encode/decode cycles.
- Repeated frame allocation.
- Excessive process-to-process frame copying.
- Redundant framebuffer composition.
- Synchronous GPU waits.
- Unnecessary application redraws.

Distinguish high-value optimizations from insignificant small control-message copies.

For each candidate, document the current producer, consumer, format, ownership, synchronization and copy count.

Prioritize high-bandwidth recurring paths.

## 5. Global DMA-BUF interoperability

Audit all legitimate DMA-BUF producers and consumers.

Investigate:

- DRM PRIME export/import.
- EGL_EXT_image_dma_buf_import.
- EGL_EXT_image_dma_buf_import_modifiers.
- Wayland linux-dmabuf protocol.
- PipeWire SPA_DATA_DmaBuf.
- GStreamer DMA-BUF memory.
- GBM buffer allocation.
- Format negotiation.
- Modifier negotiation.
- Multi-plane buffers.
- Strides and offsets.
- Explicit and implicit synchronization.
- DMA_BUF_IOCTL_SYNC for appropriate CPU access.
- Fence handling.
- Buffer release semantics.
- Buffer reuse.

Implement missing compatibility and negotiation logic where justified.

Do not assume every producer and consumer supports identical formats or modifiers.

Do not advertise DMA-BUF transport unless actual DMA-BUF descriptors are delivered.

Preserve functional fallback paths.

Never compromise application permissions or buffer isolation.

## 6. MemFd shared-memory optimization

Audit CPU-accessible media transport.

Investigate:

- memfd_create.
- mmap.
- File descriptor passing.
- Shared buffer pools.
- Reusable allocations.
- Appropriate sealing.
- SPA_DATA_MemFd.
- Buffer ownership.
- Producer and consumer synchronization.
- Descriptor lifecycle.
- Process restart recovery.
- Allocation limits.
- Backpressure.

Replace avoidable repeated copies with shared-memory transport where supported and beneficial.

MemFd is not automatically GPU zero-copy.

Do not misrepresent shared CPU memory as DMA-BUF.

Avoid unnecessary GPU uploads and downloads.

Preserve compatibility with consumers that cannot import DMA-BUF.

## 7. Compositor and Wayland optimization

Audit Phoc and wlroots integration.

Investigate:

- GPU rendering backend selection.
- Accidental software rendering.
- DMA-BUF feedback.
- Buffer import compatibility.
- Direct scanout eligibility.
- Damage tracking.
- Frame scheduling.
- Presentation timing.
- Output refresh handling.
- Surface lifecycle.
- Unnecessary compositing passes.
- Texture caching.
- Hidden application rendering.
- Idle frame production.
- Screen-off rendering.
- Suspend/resume resource handling.

Implement supported optimizations.

Do not force direct scanout when overlays, transformations, lockscreen, privacy or hardware constraints require composition.

Preserve correct rendering and synchronization.

## 8. Native application optimization

Audit all Nuxel native graphical applications.

Prioritize:

- Home.
- Settings.
- Phone.
- Camera.
- Gallery.
- Maps.
- Weather.
- Media player.
- System indicators.
- Lock screen.
- Application launcher.

Investigate:

- GPU renderer selection.
- CPU-heavy rendering.
- Excessive redraws.
- Repeated texture creation.
- Unnecessary animation timers.
- Image scaling.
- Thumbnail generation.
- Synchronous image decoding.
- Blocking UI operations.
- Repeated hardware status polling.
- Expensive layout recalculation.

Implement safe improvements where supported.

Do not rewrite stable applications unnecessarily.

Maintain accessibility, input responsiveness and correct application lifecycle.

## 9. PWA and WebKit acceleration

Inspect the actual installed WebKitGTK build and application runtime.

Investigate:

- Hardware compositing.
- Accelerated rendering.
- WebGL.
- Video presentation.
- Shared-buffer support.
- Excessive JavaScript timers.
- Repeated image decoding.
- Unnecessary canvas readback.
- Repeated base64 frame conversion.
- Hidden-page rendering.
- Application suspension.

Use supported configuration and APIs.

Do not blindly enable undocumented environment variables.

Do not disable browser sandboxing or security features to improve performance.

Maintain compatibility with existing Nuxel PWAs.

## 10. Media pipeline optimization

Audit:

- GStreamer.
- PipeWire.
- Media playback.
- Gallery preview.
- Thumbnail generation.
- Camera recording.
- Audio/video synchronization.
- Screen capture.
- Portal media delivery.

Identify opportunities for:

- DMA-BUF negotiation.
- Shared CPU-accessible buffers.
- Reusable buffer pools.
- Reduced format conversion.
- Reduced frame copying.
- Efficient GPU-assisted scaling and presentation.
- Bounded queues.
- Correct backpressure.
- Asynchronous processing.

Preserve software video decoding and encoding functionality.

MFC hardware video encoding/decoding and FIMG2D implementation are explicitly outside this mission.

Do not introduce a dependency on either.

## 11. Memory, synchronization and resource ownership

Audit:

- DMA-BUF descriptor leaks.
- MemFd descriptor leaks.
- GPU allocation leaks.
- Buffer-pool growth.
- EGLImage lifetime.
- Texture lifetime.
- Fence lifetime.
- Stale buffer references.
- Use-after-free.
- Unbounded queues.
- Process disconnect.
- Service restart.
- Application backgrounding.
- Suspend/resume.
- Screen-off behavior.

Implement robust cleanup and bounded resource usage.

Add failure injection and lifecycle tests.

Preserve correct privacy enforcement.

No shared buffer may become accessible to an unauthorized application.

## 12. Power and thermal optimization

Investigate:

- Unnecessary GPU wakeups.
- Continuous rendering of static content.
- Hidden application rendering.
- Excessive polling.
- Repeated texture uploads.
- Busy waiting.
- Excessive GPU synchronization.
- Idle media pipelines.
- Resource retention after application exit.

Prepare safe optimizations.

Do not disable thermal protection.

Do not overclock.

Do not force permanent maximum GPU frequency.

Do not trade unacceptable battery consumption for benchmark improvements.

## 13. Performance measurement infrastructure

Create a reusable native Nuxel performance toolkit.

Collect where supported:

- GPU utilization.
- GPU frequency.
- CPU utilization.
- CPU frequency.
- Frame presentation timing.
- Frame-time percentiles.
- Dropped frames.
- Input-to-presentation latency where measurable.
- Process RSS and PSS.
- File descriptor counts.
- DMA-BUF allocation statistics.
- Shared-memory allocation statistics.
- Thermal readings.
- Battery discharge and power measurements where available.
- Application startup times.
- Compositor performance.
- Media playback performance.
- Idle resource usage.

Provide comparable baseline and candidate reports.

Distinguish real measurements from estimates.

Include instrumentation that can identify actual transport type and copy behavior.

Do not collect private application content.

## 14. Offline qualification

Create or extend regression tests covering:

- Format negotiation.
- Modifier negotiation.
- Multi-plane buffers.
- Invalid descriptors.
- DMA-BUF import failure.
- MemFd fallback.
- Buffer ownership.
- Synchronization.
- Backpressure.
- Consumer disconnect.
- Producer restart.
- Descriptor cleanup.
- Buffer pool limits.
- Hidden application lifecycle.
- Privacy enforcement.
- GPU fallback behavior.

Build affected native components.

Run relevant C, Python, JavaScript and packaging regressions.

Use ASan and UBSan where supported.

Validate native ARM64 artifacts where infrastructure permits.

If kernel changes are genuinely required, prepare and compile the candidate.

Prefer userspace-only improvements where they provide equivalent functionality.

Do not claim physical performance improvements from host-only tests.

## 15. Final daily-driver integration

Inspect BOOTAGEDDON, CAMAGEDDON, USBAGEDDON, EARAGEDDON and TELEPHONAGEDDON dependencies read-only.

Identify potential integration conflicts.

Preserve telephony responsiveness and audio scheduling.

Do not restart shared audio services unnecessarily.

Do not introduce camera regressions.

Do not introduce additional boot-critical work.

Prepare a final combined regression checklist.

Do not merge the other feature branches.

## 16. Prepare the physical finisher

Create a standalone SMOOTHAGEDDON physical qualification prompt.

Include:

- Baseline performance measurements.
- Candidate deployment.
- Source/runtime parity.
- Rollback.
- Home and application transitions.
- Scrolling.
- Application startup.
- GTK rendering.
- PWA rendering.
- Gallery.
- Full HD video playback.
- Existing camera functionality.
- GPU transport verification.
- DMA-BUF verification.
- MemFd fallback verification.
- Concurrent applications.
- Incoming calls during GPU load.
- Audio playback during GPU load.
- Screen-off behavior.
- Suspend/resume.
- Thermal endurance.
- Battery behavior.
- Long-running memory and descriptor stability.

Use frame-time consistency, responsiveness and energy efficiency rather than FPS alone.

Require no unexplained functional regressions.

## 17. Delivery

Create:

docs/performance/SMOOTHAGEDDON-OFFLINE-LEDGER.md

docs/performance/SMOOTHAGEDDON-BUFFER-ARCHITECTURE.md

docs/performance/SMOOTHAGEDDON-PHYSICAL-FINISHER.md

Document every identified optimization opportunity and its disposition.

For every implemented optimization, record:

- Original architecture.
- New architecture.
- Expected benefit.
- Source evidence.
- Compatibility requirements.
- Test evidence.
- Remaining physical qualification.
- Rollback procedure.

Commit and push validated changes incrementally.

Create a draft PR targeting main.

Verify remote HEAD and PR identity.

## 18. Final acceptance gates

GLOBAL_GRAPHICS_AUDIT=COMPLETE_OR_BLOCKED

CPU_COPY_HOTSPOT_AUDIT=COMPLETE_OR_BLOCKED

DMABUF_OPTIMIZATIONS=IMPLEMENTED_OR_JUSTIFIED

MEMFD_OPTIMIZATIONS=IMPLEMENTED_OR_JUSTIFIED

COMPOSITOR_OPTIMIZATIONS=IMPLEMENTED_OR_JUSTIFIED

APPLICATION_OPTIMIZATIONS=IMPLEMENTED_OR_JUSTIFIED

MEDIA_OPTIMIZATIONS=IMPLEMENTED_OR_JUSTIFIED

BUFFER_LIFECYCLE_TESTS=PASS_OR_FAIL

PRIVACY_REGRESSIONS=PASS_OR_FAIL

NATIVE_BUILDS=PASS_OR_BLOCKED

ARM64_ARTIFACTS=VERIFIED_OR_BLOCKED

PERFORMANCE_TOOLKIT=READY_OR_BLOCKED

PHYSICAL_FINISHER_READY=YES_OR_NO

REMOTE_BRANCH_VERIFIED=YES_OR_NO

DRAFT_PR_CREATED=YES_OR_NO

MFC_IMPLEMENTATION_CHANGED=NO

FIMG2D_IMPLEMENTATION_CHANGED=NO

HANDSET_ACCESSED=NO

PHYSICAL_PERFORMANCE_QUALIFICATION=PENDING

Report exact offline completion percentage, total mission completion percentage, BAM-O-METER, expected benefits, remaining blockers and whether kernel flashing is required.

Do not fabricate benchmark numbers.

Do not claim universal zero-copy where the hardware or software cannot support it.

FLASHBANG — MAKE NUXEL SMOOTH AS HELL. EXECUTE NOW.

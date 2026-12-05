# First implementation checkpoint — 2026-12-05

This is an implementation checkpoint, not FULL_SUCCESS or production promotion.

## Built and exercised

The canonical cumulative wlroots patch now bypasses DRM/VGEM discovery only
when MESA_KBASE_NODE is configured. The ordinary DRM path, LINEAR advertisement,
and v3 linux-dmabuf fallback remain. Both build entrypoints use the pinned
cumulative builder. The builder no longer resets or cleans an existing source
tree, and explicitly supplies Meson its source directory.

The library was built natively on the Fedora 43 aarch64 phone at pinned
88a869855742281c98c22cab9641b317b8d065ef. A second pristine extraction plus
patch application was byte-compared against all five modified build sources.
The first rebuilt library was deployed and the normal Phoc session changed
from Pixman to GLES2 with three /dev/mali0 descriptors. An isolated startup
logged GL renderer `Mali-G76 MC12 (Panfrost)`. Normal Home remained running.
The final panel path still uses the CPU presenter at this checkpoint.

Upstream GLES2 submit only glFlushes before screencopy ready. The cumulative
patch now waits on an EGL 1.5 producer fence with a 200 ms deadline for kbase,
failing the render pass on timeout/error. That version builds successfully;
its release artifact hash is recorded in gpu-manifest.json. It must be
installed/qualified in the normal session before the new presenter is admitted.

The rewritten diagnostic compiles/links real shaders, draws a deterministic
RGB pattern into imported DMA-BUF render targets, samples those textures into
a separate FBO, waits on a bounded EGL fence, and verifies every output pixel.
At 720×1520, both 100 persistent cycles and 100 fresh-import cycles passed on
Mali-G76. Persistent mode retained exactly three allocations/imports and reused
97 times, with 11 FDs throughout its steady-state checks and four after EGL
cleanup. Fresh mode completed 100 imports and returned to four FDs after
cleanup. No import failure was observed in those tests. These are rendering
and sampling tests; DECON consumption and sustained GUI acceptance remain.

The first pixel test exposed mediump gl_FragCoord rounding above row 1024.
Using explicitly highp interpolated coordinates fixed the diagnostic's pattern
calculation; full pixel comparison remains enabled.

## Implemented and compiled; hardware qualification pending

The canonical presenter now has persistent DMA-BUF/wl_buffer slots, async
import failure handling, damage-aware capture, explicit ownership transitions,
checked retire/release fences, a bounded Wayland prepare-read/poll loop with
control and signal processing, capture cancellation barriers, wake generations,
and fail-closed security-generation admission. The secure compositor
acknowledgment producer is NOT integrated yet, so the presenter must not be
promoted or described as a working secure display stack at this checkpoint.

The shared DPU20 ABI is extracted from the installed kernel #5 source and
checked against its vmlinux DWARF: 200-byte windows, 1440-byte ioctl data,
compression at byte 193, HDR word at 196. Pitch is 64-byte aligned; allocation
size is page aligned; src.f_w is pitch/4 and the crop uses logical dimensions.
The retire model keeps the new front owned until the next replacement's fence
completes. Missing/skipped/error fences never release storage for reuse.

Production and CPU presenters share a lifetime-held flock implementation.
Boot/emergency writers still need coordinated integration and physical handoff
verification. The new CPU bridge build also needs live deployment.

Rootfs and native deployment now select prod2 and the canonical runtime name.
The live payload includes the complete source/header/protocol inputs and GPU
release assets; installation allows only the exact additional GPU library
paths. GPU policy/source/release copies are synchronized and unavailable
capabilities remain unpromoted. Diagnostics use current completion telemetry,
process identity, panel ownership and the actual kernel flock holder.

## Validation and remaining work

Behavioral C tests passed on host and phone: 10,000 buffer rotations, producer
and display ownership, stale generations, cancellation, delayed wl_buffer
release, quarantine, and real process contention on flock. Linux fence tests
cover pending, EINTR, invalid fd, poll errors/hangup, ioctl errors, negative
fence status and successful completion. Python packaging/runtime evidence and
existing graphics regressions are run with this checkpoint.

No kernel flash was performed. Boot ID remained unchanged. Known-good userspace
is backed up on phone and host outside Git. The prepared independent rollback
still needs execution verification. Native DECON output, compositor-secure
acknowledgment, application transport, extended stress, performance comparison,
security/owner checks, production promotion, three reboots, PR and Stremio
acceptance remain open in 02-IMPLEMENTATION-TASKS.md.

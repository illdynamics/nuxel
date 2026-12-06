# PERF18K live investigation — incomplete qualification

FULL_SUCCESS has not been achieved. Owner reported stale overlapping content,
then slower red-tinted output. Physical color/motion and lock/wake acceptance
remain required. No normal reboot or partition write has been performed.

## Identity and recovery

Work starts at branch cs/perf18d-zerocopy-break-the-wall, commit
2d83d6430792900ba7b52ad3e18fc033086efd6b. Running kernel is
4.14.253-g73727632c863-dirty #6, boot ID
f19221b7-31ab-4af0-be74-5392c7b25e9b. Its matching source is the on-device
usbc-kernel-candidate tree, with the 0032 audit capability present. Independent
known-good recovery archive was SHA256 verified on both device and host.
All C compilation so far was native ARM64 on the physical phone.

## Confirmed presentation conflict

Live ioctl trace shows WIN_CONFIG, fence status queries, GET_VSCREENINFO,
then PAN_DISPLAY. In this running kernel, decon_pan_display explicitly programs
info->fix.smem_start into the default DPP and starts DECON. That allocation is
the persistent legacy fb backing retained by patch 0030. Native WIN_CONFIG's
register update worker already configures DPP, window masks, shadow update and
DECON start. The post-submit pan therefore replaces native scanout with legacy
backing; it is not merely a trigger. The candidate removes both per-frame and
startup pan operations. Wake uses FBIOBLANK followed by native transactions.
Physical elimination of all stale overlays is still awaiting owner acceptance.

DPP idma_reg_set_coordinates programs src.f_w into IDMA_SRC_SIZE independently
of cropped IDMA_IMG_SIZE. Candidate uses byte stride / 4 for full width while
preserving logical crop dimensions. All non-compositor window slots are disabled.

## Confirmed WIN_CONFIG color translation

The running kernel's decon_prepare_win_config copies the userspace configuration
and calls dpu_translate_fmt_to_dpp (helper.c:167). This reverses byte-name enums:
BGRX becomes XRGB, RGBX becomes XBGR. Native fbdev pan bypasses this translation.
Consequently DRM XRGB/ARGB buffers (B,G,R,X/A bytes) must use WIN_CONFIG BGRX,
and DRM XBGR/ABGR (R,G,B,X/A bytes) must use WIN_CONFIG RGBX. The earlier candidate
used the register enum directly and was incorrect. Regression tests now model the
kernel translation before asserting hardware format. The corrected library hash is
1173e500e2a4a5966a2addf346600857d4579049b8bf26046d916078092c9b67,
deployed with scripts/nuxel-live-install.py and a verified transactional backup.
Owner physical confirmation remains pending.

## Ownership and scheduling

Confirmed nonqueued remained_frames=0 and 0032 EHOSTDOWN paths release the rejected
pending lock and unused fence descriptors, retain the previous front buffer,
and retry with bounded backoff and an explicit wake attempt. Other failures
quarantine ownership. Deferred fence completion is retained. The permanent 4 ms
kick loop is removed; completion and damage events schedule work.

Native regression execution passed with 2,000 consecutive skipped submissions,
2,000 EHOSTDOWN rejections, bounded descriptors/locks, subsequent recovery,
padded/tight stride, fourcc selection, exclusive windows, deferred ready fences,
and existing persistent reuse cases. These tests are not physical acceptance.

## fd 0: actual lifetime defect reproduced

Mesa kbase imported BO allocation used zero initialization for export_fd. Destroying
an imported BO consequently closed fd 0, even though the import descriptor was
borrowed. Native allocation initialized export_fd twice; imports never initialized
it. Candidate initializes imports to -1 and removes the duplicate initialization.
The real device test transfers a valid DMA-BUF into fd 0 through SCM_RIGHTS,
checks inode/size, imports and destroys EGL images, and tests both fd 0 and hoisted
copies. Before the fix, import destruction closes fd 0 (strace evidence). After
fix: 1,000 transfers / 2,000 EGL imports pass without descriptor loss or growth.
Canonical wlroots patch order now includes received-fd and EGL defensive hoists;
low fd values are legal and are not themselves the root cause.

## Readback trap, isolated experimentally

Direct glReadPixels from an imported buffer returned scattered black cache-line
streaks (thousands of incorrect pixels) despite completed producer fences. Reading
the same frame after a diagnostic GPU blit into a private Mesa allocation passes
pixel validation. This is diagnostic only and never feeds scanout. Testing the
kbase COHERENT_LOCAL import flag did not fix direct readback and is excluded from
the production candidate. Both flag variants pass the GPU-mediated readback.
Do not treat the direct-readback screenshot as proof of physical corruption.
The imported CPU mapping/cache-maintenance defect remains separately unqualified.

## Power and security

The existing button manager writes /run/nuxel-wl-fb.cmd; native output previously
had no consumer. Candidate accepts root-only FIFO commands and requests output
state through Phoc, without creating a second framebuffer writer. Remote off/wake
tests show native black retirement and actual kernel panel OFF/ON transitions.
Physical power-button and authentication acceptance remain outstanding.

Security generation metadata alone does not establish trusted lock content.
Existing foreign-toplevel enforcement is outside the compositor; wiring actual
lock lifecycle and secure admission is still unfinished. Current telemetry must
not be used as evidence of complete secure lock/wake qualification.

## Performance status

One earlier GTK GPU animation reported 3,834 frames over 64.867 seconds
(59.105 FPS) with Mali-G76 and matching native completion activity. This is a
client/compositor result, not a measured physical visible-frame rate. Active
kernel TE intervals include approximately 16.7 ms; idle sparse events do not
prove a 1 Hz panel limitation. A debug-heavy native test timed out before its
requested frame count and is a failed run, not endurance evidence.

Equivalent healthy CPU-bridge baseline comparison, full endurance, three accepted
normal boots, canonical packaging, and final Stremio demonstration remain pending.

The 65-second native diagnostic completed 2,498 presentations (38.513 FPS),
with first three GPU-mediated pixel checks passing. This used the pre-correction
color UAPI, so it is not color acceptance. No compilation ran during measurement.

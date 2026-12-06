# PERF18V — production finalization handoff

Starting revision: f0f80791c64800bf609db1c608726f2749304dc3. Target: v0.9.41-beta.

Offline implementation changes: canonical Kbase launch options for bridge and direct
Stremio desktop launch; exportable WSI allocations; read-only vendor stage;
manifest-qualified Mesa staging rather than incidental build output; partial
Flatpak inventory is not an uninstall; GTK4 fallback honors failed GPU probes;
clean WebKit staging and required paired GTK3 WebKit/JSC shared libraries;
live payload verification checks the native watchdog and Flatpak launch paths.

These source changes are NOT on-device acceptance. Do not restart the currently
healthy Ninja build just to pick up the revised staging script. Complete it,
stage cleanly, and verify the actual WebKit/JSC generation. Native compilation,
runtime ABI compatibility, Wayland protocol advertisement and actual buffer
transport remain mandatory. In particular inspect pinned Phoc server startup:
the existing wlroots v3 format-only constructor is not reached if Phoc itself
gates DMA-BUF on a DRM FD. Do not turn VGEM into a fake GPU or fabricate a DRM
feedback device. The staged Flatpak GPU path must be tested separately against
the runtime's GTK4/WebKitGTK 6.0 and libmpv, without disabling sandboxing.

Do not mark fully-accelerated available until production transport and secure
native DECON output are proven. Run source regressions and physical endurance,
100-cycle lock/wake and cold/reboot qualification before v0.9.41-beta main merge.
Version bump and release manifest regeneration belong to the qualified native
generation, not this offline commit.

The release rootfs now stages the qualified pair into the Flatpak-visible path,
with the ICD referencing the runtime path. Live payload ships the stage helper;
rerun it explicitly after a coherent Mesa deployment with consumers stopped.

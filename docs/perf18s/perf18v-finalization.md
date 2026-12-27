# PERF18V — native Phoc DMA-BUF and release persistence follow-up

Offline changes on top of 9325b180. Target v0.9.41-beta. No physical qualification is claimed.

* Pinned Phoc v0.54.0 initializes its own Linux DMA-BUF manager in src/server.c, independent of wlr_renderer_init_wl_display. Explicitly initialize the Kbase v3 format-only global, skip legacy DRM advertisement and per-surface DRM feedback for that path. The native builder checks the linked symbol; rebuild Phoc against final patched wlroots. The currently committed release binary and manifest are intentionally unchanged until a real qualified rebuild. Regenerate the manifest after the rebuild.
* Clear inherited conflicting software or render-device overrides in both canonical Flatpak launch entrypoints.
* Stage the matching Flatpak EGL vendor into new required-GPU rootfs images with the correct sandbox path. A stage lock prevents concurrent vendor staging. Stop consumers before updating.
* Serialize canonical native WebKit builds and verify a relocatable hash receipt for the complete staged generation. Existing manual Ninja runs do not hold the new lock; do not interrupt a healthy build or start a competing one.

Mandatory live work: finish the existing WebKit GTK3 and JSC build; rebuild Phoc/wlroots; prove v3 advertisement AND real imports; resolve any wlroots check-import or synchronization defect; verify actual WebKit internal and GTK/Wayland transports separately. Package complete native WebKit/JSC artifacts into the live installer and fresh rootfs, including correct symlinks and helpers. Restage matching Flatpak EGL; separately qualify Stremio GTK4/WebKitGTK 6.0/libmpv and all supported application classes. Keep existing secure fallback, device access and owner credentials. Complete lock/watchdog authority, 100 transitions, Home/drawer and mixed endurance, normal and cold reboots. Publish v0.9.41-beta only after evidence and acceptance, not after compilation alone.

The pinned wlroots 0.19.3 check_import_dmabuf returns true without a DRM FD. Phoc now replaces that default with a format/LINEAR check and a real temporary renderer texture import at wl_buffer creation. Run the existing negative DMA-BUF probe and validate bounded allocations, FD lifetime, rejected imports and steady buffer reuse on the physical phone. This is not a producer synchronization proof.

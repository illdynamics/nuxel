# PERF18S live implementation checkpoint — 2026-12-06

Status: implementation in progress; full success is **not qualified**.

Device identity: beyond2lte, Exynos 9820, kernel
4.14.253-g73727632c863-dirty. The existing renderD128 node is VGEM, not Mali.
Installed Fedora WebKitGTK/JavaScriptCore: 2.54.1-1.fc43.

## Recovery generation

Initial mixed graphics libraries and boot/service/network evidence were saved
under `/var/backups/nuxel/perf18s-live-20261206T204858Z`. Existing recovery
artifacts were retained. The scoped live installer transaction has rollback
directory `/var/lib/nuxel/live-deploy/rollback-20261206T205107Z`.

The production DECON regression tests passed natively, including transient and
permanent panel errors and secure black-before-content ordering. Rebuilt wlroots
and asynchronous Phoc were activated with the preserved Mesa baseline. The
compositor was restarted once. Subsequent telemetry showed 1161 completed frames,
1161 acquire fences, zero synchronous producers, zero fence timeouts, zero failed
commits, and wake_pending=false. These counters do not establish physical visual
acceptance or sustained frame cadence. The compositor capture was readable;
physical display acceptance remains outstanding.

## Isolated candidate builds

The exact Fedora source RPM SHA256 is
`a4a39bc93a8200ef09bc336fc28ca68da6a91254eb01e37b876df049b144a756`.
The canonical build script and patch are in `tools/s10plus/a67/webkit/`.
Native compilation runs in `nuxel-perf18s-webkit-build.service`, with durable
source/build directories at `/work/perf18s/webkit-source`, and log
`/work/perf18s/webkit-build.log`. It has not completed or been installed.

WebKit's existing `AcceleratedSurface::RenderTargetTexture` already exports
surfaceless EGL images through its DMA-BUF IPC. The patch corrects the GTK
consumer's unconditional DRM requirement for that path, validates exports, and
requires producer completion where no fence is available. The process model and
sandbox remain enabled.

The isolated Mesa candidate allocates render targets with shared layout from
resource creation. The two-process probe exports a real linear buffer and imports
it successfully, but pixel verification currently fails, including producer-local
readback. This candidate is **not qualified and not deployed**. Investigation
found that Kbase forces CPU-cached imported mappings while Mesa's import metadata
omits WB_MMAP, suppressing cache maintenance. A native candidate rebuild tests
this correction. An earlier COHERENT_LOCAL experiment did not resolve corruption.

## Stremio

The WebProcess crash log explicitly reports opening renderD128 denied followed
by EGL_BAD_PARAMETER and abort. The hardware-kbase app profile now carries the
same WebKit GBM-disable settings as Home; it does not disable sandboxing.
Scoped installer transaction: 20261206T211053Z. Ten existing Flatpak launch tests
passed locally. Launch and playback qualification remain outstanding.

## Outstanding acceptance

No end-to-end launcher DMA-BUF, resource endurance, sustained smoothness,
100-transition matrix, reboot matrix, cold boots, media playback, or owner visual
acceptance is claimed. Reboots are now authorized, but none have been performed
in this implementation session. User-authored status/perf documents are retained
separately from these implementation changes.

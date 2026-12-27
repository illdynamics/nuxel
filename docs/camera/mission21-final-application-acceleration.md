# Mission 21 — final application acceleration

Status: live ISP deployed; graphical application acceptance pending.

Source audit shows the provider offers linear NV12 DMA-BUF and plain NV12
MemFd. A MemFd-only application enters CPU demosaic and CPU MemFd publication
even when RAW capture uses exported DMA-BUF. The corrected callback reads the
actual mapped RAW frame and releases its V4L2 reference. This needs a deployed
graphical test before any application gate can pass.

The PWA currently uses an authenticated MJPEG bridge for WebKitGTK preview;
its JPEG encode and image decode are compatibility conversions. Photo capture
uses canvas JPEG and base64 transfer. No browser DMA-BUF import is claimed.

GTK, PWA, independent Snapshot and other consumers still need measured
negotiated buffer types, visible preview, photo, recording and shutdown
results from the updated artifact. Historical direct `pipewiresrc` evidence
does not establish graphical acceptance.

## 2026-12-26 R4 live checkpoint

The verified ISP candidate was deployed (SHA-256 `031947ef7b3650809996726f42ff9484216b5ab18e44a3a7dbf4be78c4be802c`). A fresh generic PipeWire client consumed 60 DmaBuf buffers, but a client connecting after idle STREAMOFF received none. This does not qualify GTK, PWA or Snapshot graphical preview, photo or recording. Their buffer negotiation, visible FPS and application-side copies remain PENDING. Preserve the existing supported fallback and authorization paths; do not infer universal zero-copy from the generic client result.


## 2026-12-26 — R5 installed artifact `18d0e5e8…`: MemFd-fallback consumer hang

The DmaBuf path is sustained at 60.0 FPS over 600 s. The plain-NV12
MemFd-fallback path (used by Nuxel Camera GTK preview and the Camera Web
recorder helper) negotiates MemFd-fallback but the GStreamer `pipewiresrc`
consumer never leaves PAUSED (`rc=124`); `record/start` succeeds but the
`.part` stays 0 bytes and `record/stop` reports `recorder_finalize_timeout`.
GTK/PWA/Snapshot/recording graphical acceptance therefore remains BLOCKED
pending a MemFd-fallback negotiation fix (consumer-allocated pool vs
producer `PW_STREAM_FLAG_ALLOC_BUFFERS`).

## R7 reconnect qualification

The installed R5 ISP still blocks repeat MemFd NV12 use: the first one-buffer `nuxel` GStreamer client reached EOS, the immediate second timed out while its PipeWire link stayed `init` without a format. GTK, PWA, Snapshot, recording and application copy counts remain unqualified on this artifact. Evidence: target `/tmp/m21-r7-repro-20261226/`.
# R8 PWA capture correction — 2026-12-27

The PWA photo routine referenced `previewSession`, `roleAtStart` and `runtimeGenerationAtStart` after JPEG encoding although those variables were scoped in `stopMjpegPreview()`. They are now captured inside `capturePhoto()`, together with the active stream and local generation. Both pre-save and post-save checks reject a replaced session before publishing a UI success. Installed PWA `camera.js` SHA-256 `1b4f18d6cd81dd7238540e8be618566e190d349229ac7f60cf95501a903c9bde`; physical graphical capture and visible moving-preview verification remain pending. A bridge save that completes concurrently with revocation may already persist a file; server-side authorization remains authoritative.

A standalone WebKitGTK test window was tried after this fix. It loaded the page but could not use the Home/native launcher relay that supplies authority tokens, and the PWA correctly displayed permission denied. The stored app grant and a direct authorized app-bound RPC were both granted. This standalone window cannot qualify the production PWA; launch through the normal application host for the next physical photo test. Evidence: `evidence/mission21-r8/pwa-photo.log`.

The normal `nuxel-pwa-host` launcher subsequently yielded visible, changing rear-ultrawide preview and a decoded 1080×1920 JPEG after a normal shutter tap. Two preview screenshots and measured image difference are indexed in `evidence/mission21-r8/checkpoint.md`. Home backgrounding left a camera PipeWire link and CSIS active, while forced app close released both. PWA gate 06 is partial; privacy and lifecycle release remain failed. Three unsuccessful PWA-local release experiments were reverted, preserving the photo-qualified `1b4f18d6…` artifact.

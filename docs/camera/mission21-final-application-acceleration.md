# Mission 21 — final application acceleration

Status: pending physical application qualification.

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
Status: live ISP deployed; graphical application acceptance pending.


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

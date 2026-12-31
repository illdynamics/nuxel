# GPU / graphics tooling

Recovered EGL, Panfrost, Wayland, Phoc, DMA-BUF, MemFd, zero-copy, and display
diagnostic material.

## Tools

- `nuxel-fb-snap.py` — read-only framebuffer-to-PNG snapshot helper; pass explicit source device and output path. It does not select a default live device for rescue use.
- `expbuf-egl.c`, `expbuf-probe.c`, and related camera/GPU buffering sources live in `scripts/camera/`.
- Existing GPU/display source and qualification helpers are referenced in the repository inventory.

## Safety

The rescue did not inspect a VM, present a frame, modify a GPU service, or restart Wayland. Hardware helpers require explicit target paths and authorization.

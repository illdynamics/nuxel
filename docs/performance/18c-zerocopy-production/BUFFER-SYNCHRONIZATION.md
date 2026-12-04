# BUFFER-SYNCHRONIZATION (PERF18C)

The zero-copy presenter implements retire-fence based buffer lifetime:

- `S3CFB_WIN_CONFIG` returns a sync_file `retire_fence`; the kernel import path
  holds its own DMA-BUF reference.
- The presenter uses a bounded buffer pool and waits on the retire fence before
  reusing a DMA-BUF.
- fd ownership: `alloc_udmabuf` -> `dup(cfd)` into `create_immed` (compositor
  takes ownership of the dup'd fd); the presenter closes its own `cfd` after
  present while the compositor and kernel keep independent references.

This is correct. The failure mode observed is NOT a buffer/fd lifetime bug: it
is the compositor's panfrost `eglCreateImageKHR` import of the udmabuf
DMA-BUF degrading under sustained load.

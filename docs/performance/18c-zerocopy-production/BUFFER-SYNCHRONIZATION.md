# BUFFER-SYNCHRONIZATION (PERF18C)

`nuxel-zc-present-prod2.c` implements the required acquire/release + retire
fence model correctly; the remaining failure is NOT a synchronization bug.

## Acquire (producer completion)

The compositor's `zwlr_screencopy` `ready` event IS the producer-completion
signal (the GPU blit into the client DMA-BUF is finished). The presenter does
not present until `ready` is observed.

## Release / retire

`S3CFB_WIN_CONFIG` returns `win_data.retire_fence` (a sync_file) signaled by
DECON when the frame has been scanned out. The presenter polls this fence with
a bounded timeout (200 ms) before releasing the buffer. The kernel import path
holds its own `dma_buf` reference via `fd_idma`, so an early userspace close is
safe, but the fence is still honored to prove display completion.

## fd ownership

- `alloc_udmabuf` -> cfd (presenter-owned).
- `dup(cfd)` -> wlfd, consumed by `zwp_linux_buffer_params_v1.create_immed`
  (compositor takes ownership of the dup'd fd).
- After present, the presenter closes cfd; the compositor and kernel each hold
  independent references.

## Bounded pool

A pool of N (default 3, clamp 2..6) DMA-BUFs is allocated once and cycled on
the retire fence (double/triple buffering). Non-blocking reap avoids busy-wait.
This eliminates the per-frame allocation churn of the earlier PoC.

## Why it still fails

Even with correct synchronization, the compositor must `eglCreateImageKHR`
import the client LINEAR udmabuf DMA-BUF to blit into it. That import returns
`EGL_BAD_ALLOC` under the constrained GPU memory (see ZERO-COPY-PROOF.md) and
phoc then terminates the connection. This is a panfrost/kbase import limitation,
not a buffer/fd lifetime bug.

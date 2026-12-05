# Reproduced DECON → fbdev recovery panic

2026-12-05. This is a captured kernel failure, not a watchdog-origin diagnosis.

After an isolated native-output diagnostic submitted hardware black, returning
to the CPU presenter caused a kernel exception. The earlier diagnostic rejected
wlroots' implicit initial-enable buffer before rendering any pattern. Its event
loop still completed a black commit, retiring the initial display allocation.

The first exception in `last_kmsg` is:

```
Unable to handle kernel NULL pointer dereference at virtual address 00000038
pc : ion_mmap+0x24/0x120
ion_mmap -> dma_buf_mmap -> decon_mmap -> fb_mmap -> mmap_region
Kernel panic - not syncing: Fatal exception
```

The watchdog panic notifier runs after this exception. No GPU job timeout or
EGL allocation failure precedes this captured failure. This does not establish
that every historical unexpected reboot had the same cause.

Kernel #5 has `CONFIG_FB_TEST` disabled. In that configuration `decon_mmap()`
uses `win->dma_buf_data[0].dma_buf`. That is replaceable scanout state, while
`decon_release_old_bufs()` retires the previous state. `FBIOPAN_DISPLAY` also
continues using the original `fix.smem_start` IOVMM address. A new fbdev mmap
therefore does not have a stable allocation/mapping after WIN_CONFIG.

Patch 0030 transfers ownership of the initial allocation and its IOVMM mapping
to `decon->fb_backing`. The initial window borrows that mapping. Retirement
recognizes the exact borrowed attachment and leaves the framebuffer owner
intact. Other imports, including separate attachments to the same DMA-BUF,
still release normally. mmap uses the persistent backing, with a missing-buffer
guard. Framebuffer teardown releases the backing once. This adds no second
full-frame allocation and leaves the framebuffer pitch and pan address intact.

The patch is included in the canonical required kernel patch series. Native
compilation uses the existing kernel tree with all previous modifications
preserved, and an exact match between its `.config` and `/proc/config.gz`.
The current BOOT partition backup is verified on both device and host:
`36b4241173ee059451a16f8199da61e66025a0a950b8e3e7a8cd59a7e5d2f3f5`.
Private backups and raw crash logs are outside Git.

Qualification remains pending: successful kernel build, recovery verification,
installation, normal boot, and repeated native-output → fbdev transitions.
Until those pass, this is a source fix for a demonstrated defect, not a claim
that the phone's reboot problem has been resolved.

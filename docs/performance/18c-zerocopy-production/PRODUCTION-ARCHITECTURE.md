# PRODUCTION-ARCHITECTURE (PERF18C)

## Active production path (post-fix)

```
Native apps -> GPU render -> phoc (pixman) -> nuxel-wl-fb (CPU SHM screencopy
+ NEON 2x scale + XRGB->ABGR) -> /dev/fb0 (AMOLED 1440x3040)
```

## Opt-in zero-copy path (bounded)

```
Native apps -> GPU render -> phoc -> zwlr_screencopy linux_dmabuf ->
nuxel-zc-present -> S3CFB_WIN_CONFIG (DECON import + DPP 2x) -> AMOLED
```

The zero-copy path is not the default because sustained use crashes the
compositor (panfrost udmabuf import limitation).

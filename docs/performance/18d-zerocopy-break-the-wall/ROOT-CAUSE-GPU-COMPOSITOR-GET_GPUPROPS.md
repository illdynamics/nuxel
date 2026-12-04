# ROOT-CAUSE: GPU compositor fails GET_GPUPROPS (err=25/ENOTTY) → pixman fallback

Date: 2026-12-04 ~22:40 CET. Kernel #5 (kbase import instrumentation) booted clean.

## Definitive live evidence (journal -b nuxel-wayland.service)
```
22:33:43 MESA: error: kbase: GET_GPUPROPS size query failed (ret=-1, err=25) -- not a kbase node?
22:33:43 MESA-EGL: failed to create dri2 screen
22:33:43 phoc: [EGL] eglInitialize EGL_NOT_INITIALIZED "DRI2: failed to create screen"
22:33:43 phoc: [render/gles2/renderer.c] Could not initialize EGL
22:33:43 phoc: Failed to create server: Could not create renderer
22:33:43 wrapper: GPU phoc exited rc=1; next start uses pixman
22:33:47 wrapper: GPU fallback marker present; using pixman
```

## What this proves
The **GPU (gles2) compositor is NOT currently active**. phoc/wlroots currently
runs `WLR_RENDERER=pixman` (software). The GPU-first wrapper
(nuxel-wayland-gpu-wrapper.sh) tries gles2 → Mesa kbase Wayland WSI →
`GET_GPUPROPS` ioctl returns ENOTTY → phoc renderer init fails → falls back to
pixman for the whole boot.

The kbase EGL path ITSELF works (nuxel-kbase-egl-probe, surfaceless EGL:
GL_RENDERER=Mali-G76 MC12 (Panfrost), rc 0). The failure is ON THE WAYLAND WSI
PATH (`dri2_initialize_wayland_drm` → `wayland_kbase_probe` → dri2 screen
create → pan_kmod gpuprops query), NOT the surfaceless path.

## Distinction from the two prior blockers
1. EGL_BAD_ALLOC (PERF18C/18D): compositor-side panfrost import of a LINEAR
   udmabuf under sustained load → kbase_mem_import -ENOMEM. (instrumented in
   kernel #5, not yet reproduced because the GPU compositor never starts.)
2. Watchdog panic / reboot (separate): DECON per-frame present loop stalls CPU.
3. NEW/PRIMARY: GET_GPUPROPS ENOTTY prevents the GPU compositor from EVER
   initializing, so neither #1 nor #2 can even be reached in production.

## Likely cause directions
- Mesa kbase kmod `KBASE_IOCTL_GET_GPUPROPS` size-query ioctl number/struct
  mismatch vs this kernel (r26p0, ioctl type 0x80, nr 3, struct
  {u64 buffer; u32 size; u32 flags} = 16 bytes).
- The surfaceless path works because it uses a different/older kmod query
  or the same query but a different fd/context setup; the Wayland WSI path
  opens /dev/mali0 via wayland_kbase_probe() but the subsequent pan_kmod
  gpuprops size query hits ENOTTY.

## NEXT (primary)
1. Locate the exact Mesa kbase_kmod gpuprops query ("size query failed") and
   the ioctl it issues; confirm the ioctl number and struct size match
   mali_kbase_ioctl.h (KBASE_IOCTL_GET_GPUPROPS = _IOW(0x80, 3, {u64,u32,u32})).
2. Rebuild Mesa (or the patched panfrost kbase WSI bits) against the current
   r26p0 uapi, deploy, and confirm phoc gles2 initializes.
3. Only then does the instrumented EGL_BAD_ALLOC reproduction (§6) and the
   native DECON backend (§9) become reachable.

## Device state
- Kernel #5 active, 0 failed units, phoc pixman + nuxel-wl-fb CPU bridge
  (known-good recovery state). Recovery verified (known-good da02faee..., host
  + on-device).

## Mesa-level root cause (pinned source inspected: mesa-unified-drivers @ a5010bb447)

kbase_kmod.c kbase_kmod_query_props() first queries GET_GPUPROPS with
{size=0}, expecting the ioctl RETURN VALUE to be the stream byte count. The
live error "GET_GPUPROPS size query failed (ret=-1, err=25)" is errno ENOTTY
from the raw ioctl(fd, KBASE_IOCTL_GET_GPUPROPS, &{0}) failing.

Two distinct Mesa builds exist and they are NOT interchangeable:
- build-mesa-kbase.sh        -> -Dplatforms=      (surfaceless only)
  = /usr/lib64/libgallium_dri.so (Nov 3). This is what nuxel-kbase-egl-probe
    uses and it WORKS (kbase handshake + GET_GPUPROPS succeed).
- build-mesa-kbase-wayland.sh -> -Dplatforms=wayland (Wayland WSI)
  staging build (Nov 1, /usr/local/lib/nuxel-gpu). This ALSO errors GET_GPUPROPS
  ENOTTY (seen in nuxel-wsi-canary), and so does the wrapper's GPU attempt.

The phoc GPU wrapper (nuxel-wayland-gpu-wrapper.sh) points LIBGL_DRIVERS_PATH
at /usr/lib64/dri (the SURFACELESS build, no wayland platform). phoc
--no-xwayland with WLR_RENDERER=gles2 therefore runs dri2_initialize_wayland_drm
against a library whose wayland WSI path cannot complete the kbase handshake
(and/or the per-open VERSION_CHECK/SET_FLAGS handshake is re-run on a dup'd fd
and refused), so GET_GPUPROPS returns ENOTTY and EGL init fails.

## Immediate remediation
Deploy a REAL Wayland-WSI Mesa build (build-mesa-kbase-wayland.sh output,
-Dplatforms=wayland, patched with mesa-kbase-wayland-wsi.patch) AS THE SYSTEM
driver, or point the GPU wrapper at the correct wayland-WSI staging lib. The
surfaceless build was never able to drive phoc gles2.

This requires the aarch64 podman build container (llvm/clang + meson) — not
present on the phone. The pinned commit + patch are already in-repo
(tools/s10plus/a67/). Rebuild, redeploy, then re-verify phoc gles2 boots before
returning to EGL_BAD_ALLOC (§6) / watchdog (§7) / native DECON (§9).

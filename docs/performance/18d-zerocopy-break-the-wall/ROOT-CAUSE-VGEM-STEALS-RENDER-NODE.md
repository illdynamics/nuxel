# ROOT-CAUSE (definitive, strace-verified): VGEM render node steals /dev/mali0

Date: 2026-12-04 ~22:42 CET, kernel #5.

## strace proof (isolated headless phoc gles2)
```
openat("/dev/dri", O_DIRECTORY) = 7 ... = 10   (render node enumeration)
openat("/dev/dri/renderD128", O_RDWR) = 8       (VGEM render node chosen)
openat("/dev/dri/card0", O_RDWR) = 8            (VGEM primary)
ioctl(10, _IOC(READ|WRITE, 0x80, 0, 4))  = ENOTTY   (kbase VERSION_CHECK on VGEM)
ioctl(10, _IOC(WRITE, 0x80, 3, 0x10))   = ENOTTY   (kbase GET_GPUPROPS on VGEM)
```
The kbase handshake ioctls (VERSION_CHECK=0x80/0, GET_GPUPROPS=0x80/3) are issued
against the VGEM DRM node (renderD128/card0), which does NOT implement them, so
they return ENOTTY and the GPU (gles2) compositor fails to initialise.

## Mechanism
Adding CONFIG_DRM_VGEM (Stage 05) introduced /dev/dri/renderD128 + /dev/dri/card0.
Mesa's wayland WSI path (platform_wayland.c wayland_kbase_probe) opens
MESA_KBASE_NODE=/dev/mali0 correctly, BUT the subsequent dri2_create_screen /
panfrost screen init calls loader_get_user_preferred_fd() / render-node
enumeration, which now DISCOVERS the VGEM render device and prefers it over the
kbase node. The kbase kmod handshake is then attempted on the VGEM fd and fails.

So the same VGEM render node that satisfied WebKitGTK drmMainDevice() (Stage 05)
now BREAKS the GPU compositor renderer by winning device selection and shadowing
/dev/mali0.

## Why this was not caught earlier
Stage 05 only ran nuxel-kbase-egl-probe (SURFACELESS platform) and
nuxel-drm-main-device-probe. The surfaceless probe does not go through
wayland_kbase_probe / render-node enumeration, so it still uses /dev/mali0 and
passes. It never tested phoc WLR_RENDERER=gles2 on the wayland path, which is
where the VGEM node wins and the kbase handshake fails.

## Fix directions (Mesa patch, authorised)
1. Harden wayland_kbase_probe + the kbase screen create so that when
   MESA_KBASE_NODE is set, MESA KEEPS fd_render_gpu=mali0 and NEVER re-runs
   loader_get_user_preferred_fd / render-node enumeration (force kbase).
2. Or gate VGEM node off the render-node enumeration (e.g. only satisfy
   WebKitGTK drmMainDevice via a different mechanism), but this regresses Stage 05.
3. Rebuild the Experimental Wayland-WSI Mesa (build-mesa-kbase-wayland.sh,
   -Dplatforms=wayland, pinned a5010bb447 + mesa-kbase-wayland-wsi.patch) with
   the hardened kbase device selection, deploy, and verify phoc gles2 boots.

Prefer (1)+(3): keep VGEM for WebKitGTK's drmMainDevice, but make the compositor's
kbase path immune to the newly-present render node.

## Device state (safe)
Kernel #5, phoc pixman + nuxel-wl-fb (CPU bridge), 0 failed units. Recovery
verified. No further kernel flash required for this fix (it is a Mesa userspace
change).

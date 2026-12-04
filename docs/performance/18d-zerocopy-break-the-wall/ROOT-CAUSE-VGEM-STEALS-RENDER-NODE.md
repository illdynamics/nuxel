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

## Conclusive strace detail (kernel #5, headless phoc gles2)
```
openat("/dev/dri/renderD128") = 7 / 8     (VGEM render node)
openat("/dev/dri/card0")      = 8          (VGEM primary)
ioctl(10, DRM_IOCTL_VERSION)  = 0          (VGEM answers DRM ioctl)
ioctl(10, kbase VERSION_CHECK 0x80/0) = ENOTTY
ioctl(10, kbase GET_GPUPROPS 0x80/3)  = ENOTTY
```
`/dev/mali0` is NEVER opened (grep 'mali' == 0) even with MESA_KBASE_NODE=/dev/mali0
set. The kbase handshake ioctls are issued against the VGEM DRM node (fd 10),
which implements DRM_IOCTL_VERSION but NOT the kbase 0x80 ioctls, so they fail
ENOTTY and panfrost screen init aborts.

The "nuxel: kbase=..." _eglLog emitted by the patched wayland_kbase_probe() is
ABSENT from stderr, i.e. the patched kbase Wayland WSI path in
dri2_initialize_wayland_drm() is not being taken by this build at all. The
deployed EGL library is very likely the SURFACELESS build (-Dplatforms=,
build-mesa-kbase.sh), which lacks the Wayland platform registration, so
wlroots' GLES2 renderer falls through to ordinary DRM render-node discovery and
picks the VGEM node.

## Corrected remediation (concrete)
Rebuild the Experimental Wayland-WSI Mesa via build-mesa-kbase-wayland.sh
(-Dplatforms=wayland + mesa-kbase-wayland-wsi.patch), deploy it as the driver
libgallium/libEGL that phoc loads (or point the GPU wrapper at it), and verify
/dev/mali0 is opened and kbase GET_GPUPROPS succeeds. This is a userspace Mesa
rebuild in the aarch64 podman container, NOT a kernel change.

## Correction of the "surfaceless build" sub-hypothesis
Both /usr/lib64/libEGL_mesa.so and /usr/local/lib/nuxel-gpu/libEGL_mesa.so
DO advertise EGL_EXT_platform_wayland / EGL_KHR_platform_wayland (verified via
strings), so the Wayland platform IS compiled in. The patched
wayland_kbase_probe() is present in both.

The reason mali0 is never opened is thus not a missing Wayland platform: phoc
with WLR_BACKENDS=headless + WLR_RENDERER=gles2 drives wlroots' GLES2 renderer
through the SURFACELESS EGL platform (wlr_egl uses EGL_PLATFORM_SURFACELESS_MESA
on headless), which does NOT go through dri2_initialize_wayland_drm /
wayland_kbase_probe at all. The surfaceless EGL kbase detection path — which
worked before VGEM existed (no /dev/dri) — now discovers /dev/dri/renderD128 and
favours it over MESA_KBASE_NODE=/dev/mali0, then issues the kbase 0x80 ioctls
against the VGEM node (ENOTTY).

The standalone nuxel-kbase-egl-probe also uses the surfaceless platform but
succeeds: it passes MESA_KBASE_NODE and does not hit the render-node-enumeration
that wlroots' EGL device selection triggers.

## Precise fix target
Make the surfaceless (and/or wlr_egl) kbase detection honour MESA_KBASE_NODE and
NEVER fall through to DRM render-node enumeration when that env is set, so
/dev/mali0 wins over /dev/dri/renderD128. This is a Mesa (loader/surfaceless
device selection) patch + rebuild, not a kernel change.

## Final refinement: the fix is in wlroots device selection, not (only) Mesa

dri2_initialize_surfaceless() DOES call surfaceless_probe_kbase_node(disp)
FIRST (platform_surfaceless.c:284), honouring MESA_KBASE_NODE, and that is why
nuxel-kbase-egl-probe opens /dev/mali0 and succeeds. But phoc on the headless
backend does NOT take that path: wlroots 0.19 wlr_egl uses
wlr_egl_create_with_drm_fd(), passing a DRM fd that wlroots itself opened by
enumerating /dev/dri and picking the (now-present) VGEM renderD128. EGL then
runs panfrost against that VGEM fd (kbase 0x80 ioctls -> ENOTTY).

So the concrete defect to fix is wlroots: when WLR_RENDERER=gles2 + kbase
(MESA_KBASE_NODE set) on headless, wlr_renderer_autocreate / wlr_egl must use
/dev/mali0 (surfaceless kbase), NOT auto-discover the VGEM render node.
Relevant patches: tools/s10plus/a67/wlroots-kbase-surfaceless.patch /
wlroots-kbase-dmabuf.patch / wlroots-kbase-linear-dmabuf.patch. This keeps VGEM
for WebKitGTK drmMainDevice while making phoc's GPU renderer use mali0.

Both a wlroots device-selection fix AND the already-pinned Mesa Wayland-WSI are
on the critical path; neither is a kernel change.

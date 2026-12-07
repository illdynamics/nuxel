# PERF18W RESUME CHECKPOINT — Operation Buttersmooth Everywhere

Resumed: 2026-12-07 (committed from branch cs/perf18w-buttersmooth-final-qualification @ b25f541d)

## Live device state (physical Samsung S10+, ZeroTier 10.11.12.99)

- Kernel: 4.14.253-g73727632c863-dirty aarch64 (Mali-G76 MP12 / Exynos 9820)
- Deployed version: v0.9.42-beta
- Level 4 Home: QUALIFIED (8725 DMA-BUF commits, 0 SHM, 0 import failures,
  Mali-G76 MC12 Panfrost renderer, single phoc writer, DECON pan OK)

## Stremio black-screen root cause (CONFIRMED, live capture)

Launching com.stremio.Stremio (Flathub 1.2.2, GNOME Platform 50 / aarch64/50)
fails with the final log line:

    Could not create default EGL display: EGL_BAD_PARAMETER. Aborting...

Chain captured:
  nuxel-bwrap-compat: rewrote 33 fd-bind options   (bwrap compat fix active)
  MESA-EGL: warning: nuxel: kbase=1 fd=19 driver=panfrost   (custom Mesa loaded)
  MESA-LOADER: failed to retrieve device information
  MESA-EGL: warning: nuxel: kbase screen up        (surfaceless screen up)
  (stremio): Gdk-WARNING: Vulkan ... renderD128 (incompatible / permission denied)
  Cannot load libcuda.so.1
  Could not create default EGL display: EGL_BAD_PARAMETER. Aborting...

Root cause: Stremio's GNOME Platform 50 runtime ships an UNPATCHED
WebKitGTK 6.0 (libwebkitgtk-6.0.so.4.19.4).  The canonical Nuxel
kbase-dmabuf patch (WEBKIT_DMABUF_RENDERER_DISABLE_GBM surfaceless-EGL path)
is set as an env var but ignored by the unpatched runtime, so WebKitGTK/GTK4
still probes GBM/DRM (VGEM/renderD128 denined in the Flatpak sandbox) and
EGL init aborts with EGL_BAD_PARAMETER.

## Fix plan (in progress)

Port the existing webkitgtk-2.54.1-kbase-dmabuf.patch to the WebKitGTK 6.0
(USE_GTK4=ON) build.  WebKitGTK 2.54.1 is a single source tree generating
both ABI variants; with -DUSE_GTK4=ON it emits libwebkitgtk-6.0.so.4.19.4
(the EXACT SONAME of the GNOME 50 runtime).  The same patch applies cleanly
(fuzz=0) to both AcceleratedBackingStore.cpp and AcceleratedSurface.cpp.

Native build launched: /work/perf18s/webkit-source/build-gtk4 (ninja -j4,
8926 targets, clang 21, USE_GTK4=ON, USE_GBM=ON, USE_VULKAN=OFF).
Receipt: build-gtk4-receipt.txt.  Log: build-gtk4.log.

Next: stage the patched libwebkitgtk-6.0.so.4 + libjavascriptcoregtk-6.0.so.1
+ helper processes, deploy as a scoped Flatpak extension (do NOT overwrite the
runtime in place), re-launch Stremio, and verify Mali-G76 rendering + DMA-BUF.

## Sandbox isolation verification (item #2) — PASS, 2026-12-07

Inside the Stremio Flatpak sandbox:
- /dev/dri/card0 and /dev/dri/renderD128 are mapped but owner=nfsnobody,
  mode=0600 -> the sandbox process (uid 1000) cannot open them; Mesa logs
  "Opening /dev/dri/renderD128 failed: Permission denied". DRM render-node
  isolation is INTACT after the bwrap socket-fd fix.
- /dev/mali0 is crw-rw-rw- (0666) and openable by the sandbox -> the custom
  kbase Mesa (driver=panfrost) receives it via MESA_KBASE_NODE, rendering
  through Mali-G76 without weakening sandbox boundaries.

The bwrap shim fix (keep sockets on /proc/self/fd/N) does not grant device
access; it only repairs fd-based bind resolution on the 4.14 kernel.

## WebKitGTK 6.0 native build (in progress)

- Build: /work/perf18s/webkit-source/build-gtk4 (USE_GTK4=ON, USE_GBM=ON,
  USE_VULKAN=OFF, clang 21, ninja -j4, 8926 targets).
- Patch applied fuzz=0 to the shared 2.54.1 source (AcceleratedBackingStore.cpp,
  AcceleratedSurface.cpp). Receipt: build-gtk4-receipt.txt.
- Deployment tooling staged in repo: tools/s10plus/a67/stage-webkitgtk6-gpu-flatpak.sh,
  and flatpak_provider.py updated to prepend WEBKITGTK6_LIB to LD_LIBRARY_PATH and set
  WEBKIT_EXEC_PATH + WEBKIT_INJECTED_BUNDLE_PATH for com.stremio.Stremio.
- Regression test test_stremio_hardware_kbase_policy extended; passes (11/11).

## libmpv / hardware video decode investigation (items #11/#12)

Stremio bundles libmpv 2.5.0 + libplacebo 360 (files/lib/libmpv.so.2.5.0).
Its server.js exposes hardware-decode profiles:
- "vaapi-renderD128": h264_vaapi/hevc_vaapi/... via /dev/dri/renderD128 —
  unavailable: the sandbox has no renderD128 (nfsnobody 0600, verified), and the
  native stack is kbase/Mali, not VAAPI/Intel.
- "v4l2m2m": -hwaccel drm + h264_v4l2m2m/hevc_v4l2m2m — the Exynos MFC path,
  firmware-guarded (BLOCKED_GUARDED per mission); not safely available.

Achievable today: CPU decode + GPU render (libmpv + Mali-G76 + DMA-BUF). Never
labelled as hardware decode. Also note h264_v4l2m2m is an ENCODING helper;
Stremio's playback decode uses vaapi or MFC, both blocked in this environment.

## Build resilience note (OOM + PCH fix)

First build attempt at -j4 hit OOM (exit 137 / SIGKILL) generating the
WebCoreJSBindings precompiled header on the 7.2G no-swap device. Mitigated by
reconfiguring with -DCMAKE_DISABLE_PRECOMPILE_HEADERS=ON and -j3.  The 82%
already-built objects are retained (ninja cache), leaving ~1755 steps. PCH
off lowers per-compile peak memory at the cost of more total compile work;
acceptable to finish the native build without weakening sandbox or release code.

## Build progress (as of ~18:40 CET)

- PCH disabled + -j3 → OOM again at WebCore UnifiedSource-JSBindings-1.cpp
  (code=137; these unified sources bundle hundreds of DOM bindings, >3G RAM).
- Serialized via -j1, then -j2 after the JSBindings files completed. Currently
  compiling WebCore UnifiedSource-Modules-*.cpp at -j2 (memory 4.1G used /
  3.2G avail). No compile errors; only OOM interrupts, mitigated by parallelism
  reduction. ~1068 build steps remaining (WebCore + WebKit + linking).

## Build resilience fix #2: swap

WebCore UnifiedSource-dom-7.cpp OOM'd even at -j2 (clang -O3 on unified
DOM bindings needs 3-5G RAM per unit). Added a 6 GiB /swapfile (reversible;
`swapoff /swapfile && rm /swapfile` to undo). The heavy unified-source
compiles now spill to swap instead of being SIGKILLed. Build resumed at -j2,
currently through WebCore UnifiedSource-page-*.cpp with ~500 MiB swap in use.
No compile errors; only memory-capacity interrupts, all mitigated.

## Build fix #3: flite dependency

The native 2.54.1 GTK4 build defaulted USE_FLITE=ON (matching the host Fedora
build), which links libflite + its full pulseaudio/dbus/sndfile dependency tree.
The GNOME Platform 50 runtime does not ship flite, so the patched
libwebkitgtk-6.0.so.4.19.4 failed to load in the Stremio sandbox
("libflite.so.1: cannot open shared object file"). Reconfigured with
-DUSE_FLITE=OFF -DENABLE_SPEECH_SYNTHESIS=OFF (Stremio needs no TTS) and
rebuilding; this invalidates the feature header so a broad relink occurs.

Also: first real compile error found and fixed in the patch port —
WTF::Vector<int>(size, value) is not a valid constructor in 2.54.1; the
FillWith { } tag form is required (Forward.h:83). Patch updated to
Vector<int> fdsOut(FillWith { }, planeCount, -1); and re-hashed.

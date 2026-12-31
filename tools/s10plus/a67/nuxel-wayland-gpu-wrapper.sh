#!/bin/sh
# Nuxel phone Wayland session launcher with a safe GPU-first policy.
#
# The S10+ vendor kernel has no DRM node.  Mesa panfrost drives the Mali-G76
# through ARM kbase (/dev/mali0) on an EGL surfaceless display, and wlroots is
# patched (wlroots-kbase-surfaceless.patch) to accept that when MESA_KBASE_NODE
# is set.  wlroots then uses the UDMABUF allocator for GPU-renderable output
# buffers, which the Nuxel kernel provides through the backported CONFIG_UDMABUF.
#
# If that path fails on a live boot, the wrapper leaves /run/nuxel-gpu-fallback
# and systemd's next attempt runs the proven pixman path.  /run is per-boot, so
# the device re-tries GPU acceleration on the next boot instead of staying
# permanently downgraded.
set -u
FALLBACK=/run/nuxel-gpu-fallback
# PERF18D recovery: honor a persistent software-safe latch so a bad GPU path
# does not re-crash on every boot.  Present during recovery, removed after
# the hardware renderer is proven stable.
PERSISTENT_SAFE=/var/lib/nuxel/graphics-safe
if [ -e "$PERSISTENT_SAFE" ]; then
  : > "$FALLBACK"
fi

export XDG_RUNTIME_DIR=/run/nuxel-wayland
export XDG_SESSION_TYPE=wayland
export XCURSOR_THEME=nuxel
export XCURSOR_SIZE=32
# Nuxel native Level 4: when the GPU path is active and no software-safe
# latch/fallback is armed, use the native DECON backend so Phoc owns the
# physical AMOLED directly (no external screencopy, no CPU bridge). The
# headless/Pixman path remains the diagnostic/recovery fallback.
export WLR_BACKENDS=nuxel-decon,libinput
export WLR_HEADLESS_OUTPUTS=0
export LIBSEAT_BACKEND=noop
export WLR_LIBINPUT_NO_DEVICES=1
export LD_PRELOAD=/usr/lib/nuxel/libnuxel-libinput-path.so

# Local GPU nodes: /dev/mali0 is normally 0666, /dev/udmabuf is created 0600
# by the misc driver.  User-session apps (the PWA host) need the latter for
# DMA-BUF allocations when they opt into GL.
for node in /dev/mali0 /dev/udmabuf; do
  [ -e "$node" ] && chmod 0666 "$node" 2>/dev/null || true
done

if [ -e "$FALLBACK" ]; then
  # M23B-R6 dead-decon recovery: the marker means the nuxel-decon backend is
  # unusable this boot (kernel display stack never came up), but the kbase EGL
  # GPU may still be alive.  Keep the headless backend, yet composite with the
  # gles2 renderer on udmabuf so dmabuf app surfaces (COSMIC/wgpu, GTK-GL apps)
  # are visible in screencopy -- pixman cannot import them and leaves those
  # windows invisible.  Stay on pixman only when EGL is not ready this boot.
  export NUXEL_GPU=0
  export WLR_BACKENDS=headless,libinput
  export WLR_HEADLESS_OUTPUTS=1
  # The profile helper treats the compositor fallback marker as not-ready by
  # design; point it at a dummy path so it evaluates the live kbase EGL stack.
  if [ -x /usr/lib/nuxel/nuxel-graphics-profile ] &&
     NUXEL_GPU_FALLBACK_MARKER=/run/nuxel-fallback-marker-dummy      timeout 8 /usr/lib/nuxel/nuxel-graphics-profile probe --refresh >/run/nuxel-gpu-fallback-probe.json 2>&1 &&
     grep -q '"ready": true' /run/nuxel-gpu-fallback-probe.json; then
    export WLR_RENDERER=gles2
    export MESA_LOADER_DRIVER_OVERRIDE=panfrost
    export MESA_KBASE_NODE=/dev/mali0
    export __EGL_VENDOR_LIBRARY_FILENAMES=/etc/nuxel/egl-kbase.json
    export LIBGL_DRIVERS_PATH=/usr/lib64/dri
    echo "nuxel-wayland: GPU fallback marker present; headless + kbase gles2 renderer" >&2
  else
    export WLR_RENDERER=pixman
    echo "nuxel-wayland: GPU fallback marker present; using pixman headless" >&2
  fi
else
  export NUXEL_GPU=1
  export WLR_RENDERER=gles2
  export MESA_LOADER_DRIVER_OVERRIDE=panfrost
  export MESA_KBASE_NODE=/dev/mali0
  export LIBGL_DRIVERS_PATH=/usr/lib64/dri
  # Mesa shader cache: enabled, but pinned to a dedicated directory so it can
  # never pick up a stale or unwritable location (that was the reason it used
  # to be disabled).  Recompiling every panfrost shader on every launch -- the
  # PWA host, WebKit, every GTK/Flatpak app -- is the dominant first-paint
  # cost on this GPU.  A missing/unwritable dir simply falls back to no cache.
  export MESA_SHADER_CACHE_DISABLE=0
  export MESA_SHADER_CACHE_DIR=/var/cache/nuxel-shader
  mkdir -p "$MESA_SHADER_CACHE_DIR" 2>/dev/null || true
  chmod 1777 "$MESA_SHADER_CACHE_DIR" 2>/dev/null || true
  # PWNAGE-60000: prove the kbase EGL path BEFORE handing the panel session to
  # phoc.  The helper runs the bounded probe and records a per-boot cache.  A
  # failure arms the same marker the old crash path used, so this boot runs the
  # proven pixman compositor and every app gets software-safe from the helper.
  # /run is a tmpfs: a later boot retries the GPU.
  if [ -x /usr/lib/nuxel/nuxel-graphics-profile ]; then
    if ! timeout 8 /usr/lib/nuxel/nuxel-graphics-profile probe          >/run/nuxel-gpu-boot-probe.json 2>&1; then
      : > "$FALLBACK"
      export NUXEL_GPU=0
      export WLR_RENDERER=pixman
      export WLR_BACKENDS=headless,libinput
      export WLR_HEADLESS_OUTPUTS=1
      echo "nuxel-wayland: kbase EGL boot probe failed; using pixman headless" >&2
    fi
  fi
fi

/usr/sbin/phoc --no-xwayland -C /etc/nuxel/phoc-phone.ini \
  -E /usr/lib/nuxel/nuxel-session.sh
rc=$?

if [ "$rc" -ne 0 ] && [ ! -e "$FALLBACK" ]; then
  : > "$FALLBACK"
  echo "nuxel-wayland: GPU phoc exited rc=$rc; next start uses pixman" >&2
fi
exit "$rc"

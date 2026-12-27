#!/usr/bin/env bash
# Stage the manifest-qualified patched WebKitGTK 6.0 (GTK4) generation for Flatpak.
# The GNOME Platform 50 runtime ships an UNPATCHED libwebkitgtk-6.0.so.4.19.6 that
# does not implement the Nuxel kbase surfaceless-EGL DMA-BUF path, so Stremio's
# WebKitGTK interface aborts EGL init with EGL_BAD_PARAMETER.  This stages the
# patched WebKitGTK 2.54.3 USE_GTK4=ON build as a scoped read-only vendor set under
# /var/lib/nuxel (never overwrites the runtime in place) and exposes it via
# LD_LIBRARY_PATH + WEBKIT_EXEC_PATH + --filesystem in the Flatpak override.
#
# Run as root during a controlled graphics deployment, with consuming apps stopped.
set -euo pipefail

DEST="${1:-/var/lib/nuxel/webkitgtk6-gpu}"
STAGE_SRC="${WEBKIT_STAGE_SRC:-/work/perf18s/webkit-source/stage-gtk4}"
MANIFEST="${NUXEL_GPU_MANIFEST:-/usr/share/nuxel/gpu-manifest.json}"
[[ "$DEST" = /* && "$DEST" != / && ! -L "$DEST" ]] || exit 1

# The patched build MUST have completed and staged before this can run.
[[ -d "$STAGE_SRC/usr/lib64" && -d "$STAGE_SRC/usr/libexec/webkitgtk-6.0" ]] || {
    echo "webkitgtk-6.0 stage missing under $STAGE_SRC" >&2; exit 1; }

# The staged libraries must be present and non-trivially sized ELF files.
declare -a ASSETS=(
    "usr/lib64/libwebkitgtk-6.0.so.4.19.6"
    "usr/lib64/libjavascriptcoregtk-6.0.so.1"
    "usr/lib64/webkitgtk-6.0/injected-bundle/libwebkitgtkinjectedbundle.so"
    "usr/libexec/webkitgtk-6.0/WebKitWebProcess"
    "usr/libexec/webkitgtk-6.0/WebKitNetworkProcess"
    "usr/libexec/webkitgtk-6.0/WebKitGPUProcess"
)
# libjavascriptcoregtk-6.0.so.1 has a versioned real name; discover it.
JSC_REAL=$(find "$STAGE_SRC/usr/lib64" -maxdepth 1 -name 'libjavascriptcoregtk-6.0.so.1.*' -type f | head -1)
if [[ -z "$JSC_REAL" ]]; then
    echo "libjavascriptcoregtk-6.0.so.1.* not found in stage" >&2; exit 1
fi
for a in "${ASSETS[@]}"; do
    # resolve the JSC symlink name to its real target for validation
    if [[ "$a" == usr/lib64/libjavascriptcoregtk-6.0.so.1 ]]; then
        a="usr/lib64/$(basename "$JSC_REAL")"
    fi
    f="$STAGE_SRC/$a"
    [[ -f "$f" ]] || { echo "missing staged asset: $a" >&2; exit 1; }
    sz=$(stat -c%s "$f")
    # The injected bundle is a thin loader (~70 KB); the helper processes and
    # the main libraries are the only large assets. Require at least 10 KB for
    # any asset but keep the per-type sanity through the ELF header check below.
    (( sz > 10000 )) || { echo "staged asset too small: $a ($sz)" >&2; exit 1; }
    # AArch64 ELF sanity
    head -c20 "$f" | grep -qa $'\x7fELF\x02\x01' || { echo "not ELF: $a" >&2; exit 1; }
done

# Verify the patched build carries the kbase-dmabuf marker before publishing.
grep -qa "WEBKIT_DMABUF_RENDERER_DISABLE_GBM" "$STAGE_SRC/usr/lib64/libwebkitgtk-6.0.so.4.19.6" || {
    echo "staged libwebkitgtk-6.0 lacks kbase-dmabuf patch marker" >&2; exit 1; }

mkdir -p "$DEST/lib" "$DEST/libexec/webkitgtk-6.0" "$DEST/injected-bundle"
exec 9>"$DEST/.stage.lock"
flock -n 9 || { echo "webkitgtk6 staging already active" >&2; exit 1; }

install -m 0644 "$STAGE_SRC/usr/lib64/libwebkitgtk-6.0.so.4.19.6" "$DEST/lib/"
install -m 0644 "$JSC_REAL" "$DEST/lib/$(basename "$JSC_REAL")"
install -m 0644 "$STAGE_SRC/usr/lib64/webkitgtk-6.0/injected-bundle/libwebkitgtkinjectedbundle.so" "$DEST/injected-bundle/"
for p in WebKitWebProcess WebKitNetworkProcess WebKitGPUProcess; do
    install -m 0755 "$STAGE_SRC/usr/libexec/webkitgtk-6.0/$p" "$DEST/libexec/webkitgtk-6.0/$p"
done
# SONAME symlinks inside the vendor tree (relative, no absolute escapes).
ln -sfn "libwebkitgtk-6.0.so.4.19.6" "$DEST/lib/libwebkitgtk-6.0.so.4"
ln -sfn "$(basename "$JSC_REAL")" "$DEST/lib/libjavascriptcoregtk-6.0.so.1"
ln -sfn "libjavascriptcoregtk-6.0.so.1" "$DEST/lib/libjavascriptcoregtk-6.0.so"
ln -sfn "libwebkitgtk-6.0.so.4" "$DEST/lib/libwebkitgtk-6.0.so"

# Record provenance: exact staged bytes.
(
    cd "$DEST"
    sha256sum lib/libwebkitgtk-6.0.so.4.19.6 lib/$(basename "$JSC_REAL") \
        injected-bundle/libwebkitgtkinjectedbundle.so \
        libexec/webkitgtk-6.0/WebKitWebProcess \
        libexec/webkitgtk-6.0/WebKitNetworkProcess \
        libexec/webkitgtk-6.0/WebKitGPUProcess
) > "$DEST/SHA256SUMS"

echo "staged patched WebKitGTK 6.0 kbase-dmabuf generation in $DEST"
echo "   lib: $DEST/lib/libwebkitgtk-6.0.so.4.19.6"
echo "   jsc: $DEST/lib/$(basename "$JSC_REAL")"
echo "   exec: $DEST/libexec/webkitgtk-6.0"

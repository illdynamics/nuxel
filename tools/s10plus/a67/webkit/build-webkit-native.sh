#!/usr/bin/env bash
# Incremental native build. No live install and no sandbox/security overrides.
set -euo pipefail
[[ $(uname -m) == aarch64 && -c /dev/mali0 ]] || exit 1
HERE=$(cd "$(dirname "$0")" && pwd)
WORK=${WORK:-/work/perf18s/webkit-source}
SOURCE_RPM=webkitgtk-2.54.1-1.fc43.src.rpm
SOURCE_SHA=a4a39bc93a8200ef09bc336fc28ca68da6a91254eb01e37b876df049b144a756
mkdir -p "$WORK"
cd "$WORK"
# Serializes canonical builds. Before using this script on a legacy/manual
# build tree, independently confirm its previously started Ninja has exited.
exec 9>"$WORK/.webkit-native-build.lock"
flock -n 9 || { echo "WebKit build already active" >&2; exit 1; }
if [[ ! -f $SOURCE_RPM ]]; then
    curl --fail --location "https://kojipkgs.fedoraproject.org/packages/webkitgtk/2.54.1/1.fc43/src/$SOURCE_RPM" -o "$SOURCE_RPM.part"
    mv "$SOURCE_RPM.part" "$SOURCE_RPM"
fi
printf '%s  %s\n' "$SOURCE_SHA" "$SOURCE_RPM" | sha256sum --check
if [[ ! -f webkitgtk.spec ]]; then rpm2cpio "$SOURCE_RPM" | cpio -idm; fi
if [[ ! -d webkitgtk-2.54.1 ]]; then tar xf webkitgtk-2.54.1.tar.xz; fi
SRC=$WORK/webkitgtk-2.54.1
# Exact Fedora downstream patch, followed by canonical Nuxel changes.
for patchfile in "$WORK/skia-s390x.patch" "$HERE/webkitgtk-2.54.1-kbase-dmabuf.patch"; do
    if patch --dry-run --reverse --batch -d "$SRC" -p1 < "$patchfile" >/dev/null 2>&1; then continue; fi
    patch --batch --forward --fuzz=0 -d "$SRC" -p1 < "$patchfile"
done
# Keep the owner session responsive: one compile worker, no LTO or debug-info
# inflation. Native release code, sandbox and all default security features.
JOBS=${BUILD_JOBS:-1}
BUILD=$WORK/build-gtk3
cmake -S "$SRC" -B "$BUILD" -GNinja -DPORT=GTK \
    -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr \
    -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ \
    -DUSE_GTK4=OFF -DUSE_LIBBACKTRACE=OFF -DENABLE_WEBDRIVER=OFF \
    -DENABLE_DOCUMENTATION=OFF
{
    printf 'source_rpm_sha256=%s\n' "$SOURCE_SHA"
    sha256sum "$HERE/webkitgtk-2.54.1-kbase-dmabuf.patch" "$WORK/skia-s390x.patch"
    cmake --version
    clang --version
    rpm -qa | sort
} > "$WORK/build-receipt.txt"
nice -n 10 ninja -C "$BUILD" -j "$JOBS"
# Stage only after the complete build succeeds. WebKit and JavaScriptCore come
# from this same build; never install a partly built library into the session.
# Never mix an earlier partial install with a freshly built generation.
STAGE=$(mktemp -d "$WORK/stage-gtk3.new.XXXXXX")
trap 'rm -rf -- "$STAGE"' EXIT
DESTDIR="$STAGE" cmake --install "$BUILD"
test -n "$(find "$STAGE" -type f -name 'libwebkit2gtk-4.1.so*' -print -quit)"
test -n "$(find "$STAGE" -type f -name 'libjavascriptcoregtk-4.1.so*' -print -quit)"
if [[ -e "$WORK/stage-gtk3" ]]; then
    PREVIOUS=$(mktemp -d "$WORK/stage-gtk3.previous.XXXXXX")
    rmdir "$PREVIOUS"
    mv "$WORK/stage-gtk3" "$PREVIOUS"
fi
cp "$WORK/build-receipt.txt" "$STAGE/build-receipt.txt"
( cd "$STAGE" && find . -type f -print0 | sort -z | xargs -0 sha256sum ) > "$WORK/stage-gtk3.SHA256SUMS.new"
( cd "$STAGE" && sha256sum --check "$WORK/stage-gtk3.SHA256SUMS.new" )
mv "$STAGE" "$WORK/stage-gtk3"
mv "$WORK/stage-gtk3.SHA256SUMS.new" "$WORK/stage-gtk3.SHA256SUMS"
printf 'Native staging complete. Runtime qualification and packaging required.\n'

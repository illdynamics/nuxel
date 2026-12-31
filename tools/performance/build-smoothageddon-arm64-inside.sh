#!/usr/bin/env bash
# Executed inside the isolated linux/arm64 Fedora 43 container by
# build-smoothageddon-arm64.sh.  Mirrors the production rootfs recipe.
set -Eeuo pipefail
[ "$(uname -m)" = "aarch64" ] || { echo 'ERROR: container is not aarch64' >&2; exit 2; }
ROOT=/nuxel
OUT=/out
VERSION="${NUXEL_VERSION:?}"
COMMIT="${NUXEL_SOURCE_COMMIT:?}"
EPOCH="${NUXEL_SOURCE_DATE_EPOCH:?}"

# A stock fedora:43 image needs the exact target-compatible build/runtime
# packages.  A prebuilt local image with these packages skips the DNF step.
if ! command -v sway >/dev/null 2>&1 || ! command -v wayland-scanner >/dev/null 2>&1 \
   || ! pkg-config --exists wayland-client cairo pangocairo pango; then
  dnf -y --setopt=install_weak_deps=False install \
    gcc pkgconf-pkg-config wayland-devel wayland-protocols-devel \
    cairo-devel pango-devel glib2-devel file binutils findutils coreutils \
    python3 python3-pillow sway util-linux tar gzip >/tmp/smoothageddon-dnf.log 2>&1 || {
      tail -80 /tmp/smoothageddon-dnf.log >&2; exit 1; }
fi

B="$(mktemp -d /tmp/nuxel-smoothageddon-arm64.XXXXXX)"
cp -a "$ROOT/tools/s10plus/a45" "$B/a45"
NUXEL_NAVDOCK_SKIP_FALLBACK=1 python3 "$B/a45/gen-navdock-art.py"
wayland-scanner client-header "$B/a45/wlr-layer-shell-unstable-v1.xml" \
  "$B/wlr-layer-shell-unstable-v1-client-protocol.h"
wayland-scanner private-code "$B/a45/wlr-layer-shell-unstable-v1.xml" \
  "$B/wlr-layer-shell-unstable-v1-protocol.c"
wayland-scanner client-header "$B/a45/xdg-shell.xml" "$B/xdg-shell-client-protocol.h"
wayland-scanner private-code "$B/a45/xdg-shell.xml" "$B/xdg-shell-protocol.c"

CFLAGS_COMMON="-O2 -Wall -Wextra -Wno-unused-parameter -std=gnu11 -I$B -I$ROOT/tools/s10plus/a33"
gcc $CFLAGS_COMMON -I "$B/a45" $(pkg-config --cflags wayland-client cairo pangocairo pango) \
  -o "$B/nuxel-statusbar" "$B/a45/nuxel-statusbar.c" \
  "$B/wlr-layer-shell-unstable-v1-protocol.c" "$B/xdg-shell-protocol.c" \
  $(pkg-config --libs wayland-client cairo pangocairo pango) -lm
gcc $CFLAGS_COMMON -I "$B/a45" $(pkg-config --cflags wayland-client) \
  -o "$B/nuxel-navdock" "$B/a45/nuxel-navdock.c" \
  "$B/wlr-layer-shell-unstable-v1-protocol.c" "$B/xdg-shell-protocol.c" \
  $(pkg-config --libs wayland-client)
gcc $CFLAGS_COMMON $(pkg-config --cflags wayland-client cairo pangocairo) \
  -o "$B/nuxel-osd" "$B/a45/nuxel-osd.c" \
  "$B/wlr-layer-shell-unstable-v1-protocol.c" "$B/xdg-shell-protocol.c" \
  $(pkg-config --libs wayland-client cairo pangocairo)
gcc $CFLAGS_COMMON -o "$B/nuxel-foreign-toplevel" \
  "$ROOT/tools/s10plus/a59/nuxel-foreign-toplevel.c" -ldl

for b in nuxel-statusbar nuxel-navdock nuxel-osd nuxel-foreign-toplevel; do
  file "$B/$b" > "$B/$b.file"
  grep -q 'ARM aarch64' "$B/$b.file" || { echo "ERROR: $b is not aarch64" >&2; exit 1; }
  install -m 0755 "$B/$b" "/out/bin/$b"
done

# Stage exactly the changed deployable userspace payload.
install -m 0755 "$B/nuxel-statusbar" /out/stage/usr/lib/nuxel/nuxel-statusbar
install -m 0644 "$ROOT/services/nuxel-bridge/src/pwa_store.py" \
  /out/stage/usr/lib/nuxel/nuxel-bridge/pwa_store.py
install -m 0644 "$ROOT/services/nuxel-bridge/src/api.py" \
  /out/stage/usr/lib/nuxel/nuxel-bridge/api.py
install -m 0644 "$ROOT/services/nuxel-bridge/src/bridge.py" \
  /out/stage/usr/lib/nuxel/nuxel-bridge/bridge.py
install -m 0644 "$ROOT/services/nuxel-bridge/src/media_store.py" \
  /out/stage/usr/lib/nuxel/nuxel-bridge/media_store.py
install -m 0644 "$ROOT/pwa/nuxel-apps/photos/js/photos.js" \
  /out/stage/usr/share/nuxel/pwa/nuxel-apps/photos/js/photos.js
install -m 0755 "$ROOT/tools/performance/nuxel-smooth-sample.py" \
  /out/stage/usr/lib/nuxel/nuxel-smooth-sample.py

# Syntax-validate the staged Python/JS text inputs (JS check is host-side;
# Python compile is done without writing bytecode into the checkout/stage).
python3 - <<'PY'
from pathlib import Path
for rel in ("usr/lib/nuxel/nuxel-smooth-sample.py",
            "usr/lib/nuxel/nuxel-bridge/pwa_store.py",
            "usr/lib/nuxel/nuxel-bridge/api.py",
            "usr/lib/nuxel/nuxel-bridge/bridge.py",
            "usr/lib/nuxel/nuxel-bridge/media_store.py"):
    p = Path("/out/stage") / rel
    compile(p.read_text(), str(p), "exec")
PY

# ELF ABI/dependency/symbol evidence.
EVID="/out/evidence/native-arm64-evidence.txt"
{
  echo "uname: $(uname -a)"
  echo "gcc: $(gcc --version | head -1)"
  echo "pkg-config wayland-client: $(pkg-config --modversion wayland-client)"
  echo "pkg-config cairo: $(pkg-config --modversion cairo)"
  echo "pkg-config pangocairo: $(pkg-config --modversion pangocairo)"
  echo "pkg-config pango: $(pkg-config --modversion pango)"
  echo "rpm build packages: $(rpm -q gcc wayland-devel cairo-devel pango-devel glib2-devel sway 2>/dev/null | tr '\n' ' ')"
  echo "source_commit: $COMMIT"
  echo "version: $VERSION"
  for b in nuxel-statusbar nuxel-navdock nuxel-osd nuxel-foreign-toplevel; do
    readelf -h "/out/bin/$b" > "$B/$b.header"
    readelf -l "/out/bin/$b" > "$B/$b.phdr"
    readelf -d "/out/bin/$b" > "$B/$b.dynamic"
    readelf -W --dyn-syms "/out/bin/$b" > "$B/$b.symbols"
    ldd "/out/bin/$b" > "$B/$b.ldd" 2>&1 || true
    echo
    echo "== /usr/lib/nuxel/$b =="
    file "/out/bin/$b"
    grep -E 'Class:|Data:|Machine:|Type:' "$B/$b.header"
    echo "-- program interpreter --"
    grep -E 'Requesting program interpreter' "$B/$b.phdr" || true
    echo "-- NEEDED/RPATH/RUNPATH --"
    grep -E 'NEEDED|RPATH|RUNPATH' "$B/$b.dynamic" || true
    echo "-- dynamic symbols count --"
    awk '$8 != "" { n++ } END { print n + 0 }' "$B/$b.symbols"
    echo "-- ldd --"
    cat "$B/$b.ldd"
    echo "-- sha256 --"
    sha256sum "/out/bin/$b"
    if grep -Eq 'RPATH|RUNPATH' "$B/$b.dynamic"; then
      echo "ERROR: $b unexpectedly carries RPATH/RUNPATH" >&2; exit 1
    fi
    if grep -q 'not found' "$B/$b.ldd"; then
      echo "ERROR: unresolved shared dependency in $b" >&2; exit 1
    fi
  done
  for sym in wl_display_connect wl_proxy_marshal_flags wl_surface_interface pango_cairo_show_layout cairo_paint; do
    if ! awk -v s="$sym" '$8 == s { found=1 } END { exit !found }' "$B/nuxel-statusbar.symbols"; then
      echo "ERROR: statusbar missing dynamic symbol $sym" >&2; exit 1
    fi
  done
  echo "-- required statusbar symbols present: wl_display_connect wl_proxy_marshal_flags wl_surface_interface pango_cairo_show_layout cairo_paint --"
  strings /out/bin/nuxel-statusbar > "$B/nuxel-statusbar.strings"
  if ! grep -Fq 'sig=2 L%d W%d H%d S%d land%d t=%s' "$B/nuxel-statusbar.strings"; then
    echo 'ERROR: statusbar build lacks the SMOOTHAGEDDON render-signature format string' >&2; exit 1
  fi
  echo
  echo "PASS: all native targets are aarch64 ELFs; statusbar dependencies resolve; signature code present"
} > "$EVID" 2>&1
cat "$EVID"

# Real aarch64 binary smoke under a headless Wayland compositor (software
# pixman only: this validates protocol/lifecycle, never GPU/kbase behavior).
bash "$ROOT/tests/smoothageddon/smoke_statusbar_arm64.sh" \
  /out/stage/usr/lib/nuxel/nuxel-statusbar 2>&1 | tee /out/evidence/statusbar-smoke.log

python3 "$ROOT/tools/performance/package-smoothageddon-userspace.py" \
  --stage /out/stage --out-dir /out --version "$VERSION" \
  --source-commit "$COMMIT" --source-date-epoch "$EPOCH"

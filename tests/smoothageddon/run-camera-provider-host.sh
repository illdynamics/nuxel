#!/usr/bin/env bash
# Reproducible host runner for the native camera-provider regression suite.
#
# The provider tests are structural (no /dev/video*, no frame capture), but two
# of them require the real PyGObject/GStreamer stack and the repository's two
# native ISP plugins.  It intentionally uses the system Python interpreter so a
# development-shell Python without GI cannot silently turn the tests into skips.
set -Eeuo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
PY="${NUXEL_HOST_PYTHON:-/usr/bin/python3}"
CC="${CC:-cc}"
OUT="${NUXEL_HOST_GST_PLUGIN_DIR:-$ROOT/build/host-gst}"
SRC="$ROOT/shell/nuxel-camera-portal"

deps() {
  cat >&2 <<'DOC'
Host camera-provider test dependencies:
  Fedora:
    sudo dnf install -y python3-gobject gstreamer1 gstreamer1-devel \
      gstreamer1-plugins-base gstreamer1-plugins-base-devel \
      gstreamer1-plugins-good gstreamer1-plugins-bad-free pipewire-gstreamer
  Debian/Ubuntu:
    sudo apt-get install -y python3-gi gir1.2-gstreamer-1.0 \
      gstreamer1.0-plugins-base gstreamer1.0-plugins-good \
      gstreamer1.0-plugins-bad gstreamer1.0-pipewire \
      libgstreamer1.0-dev libgstreamer-plugins-base1.0-dev
  The correct interpreter is usually /usr/bin/python3 (not an asdf/venv Python);
  override with NUXEL_HOST_PYTHON=/path/to/python3 if necessary.
DOC
}

if [ ! -x "$PY" ] || ! command -v "$CC" >/dev/null 2>&1 \
   || ! command -v pkg-config >/dev/null 2>&1; then
  echo "ERROR: system python, compiler or pkg-config missing" >&2
  deps
  exit 2
fi

if ! "$PY" - <<'PY'
import sys
try:
    import gi
    gi.require_version("Gst", "1.0")
    from gi.repository import Gst
    Gst.init(None)
except Exception as exc:
    print("ERROR: PyGObject/GStreamer unavailable: %s" % exc, file=sys.stderr)
    raise SystemExit(1)
required = ("appsrc", "bayer2rgb", "videoconvert", "videoscale",
            "jpegenc", "pipewiresink")
missing = [name for name in required if Gst.ElementFactory.find(name) is None]
if missing:
    print("ERROR: missing GStreamer plugins: %s" % ", ".join(missing), file=sys.stderr)
    raise SystemExit(1)
PY
then
  deps
  exit 2
fi

if ! pkg-config --exists gstreamer-1.0 gstreamer-video-1.0; then
  echo "ERROR: GStreamer development headers are unavailable to pkg-config" >&2
  deps
  exit 2
fi

mkdir -p "$OUT"
"$CC" $(pkg-config --cflags gstreamer-1.0 gstreamer-video-1.0) \
  -shared -fPIC -O2 -o "$OUT/libgstnuxelbayer.so" "$SRC/gstnuxelbayer.c" \
  $(pkg-config --libs gstreamer-1.0 gstreamer-video-1.0)
"$CC" $(pkg-config --cflags gstreamer-1.0 gstreamer-video-1.0) \
  -shared -fPIC -O2 -o "$OUT/libgstnuxelnv12.so" "$SRC/gstnuxelnv12.c" \
  $(pkg-config --libs gstreamer-1.0 gstreamer-video-1.0)

LOG="$OUT/camera-provider-test.log"
"$PY" - "$OUT/registry.bin" <<'PY'
from pathlib import Path
import sys
Path(sys.argv[1]).unlink(missing_ok=True)
PY
set +e
GST_PLUGIN_PATH="$OUT${GST_PLUGIN_PATH:+:$GST_PLUGIN_PATH}" \
GST_REGISTRY="$OUT/registry.bin" \
  "$PY" "$SRC/test-camera-provider.py" -v >"$LOG" 2>&1
rc=$?
set -e
cat "$LOG"
if [ "$rc" -ne 0 ]; then
  echo "ERROR: camera-provider tests failed (exit $rc)" >&2
  exit "$rc"
fi
if grep -Eq 'skipped|FAILED|ERROR' "$LOG"; then
  echo "ERROR: camera-provider tests skipped or failed; this gate requires all tests to execute" >&2
  exit 1
fi
count=$(awk '/^Ran [0-9]+ tests in / {print $2}' "$LOG")
if [ "${count:-0}" -lt 16 ] || ! grep -q '^OK$' "$LOG"; then
  echo "ERROR: expected at least 16 executed camera-provider tests with OK result" >&2
  exit 1
fi
echo "PASS camera-provider host suite: $count executed, 0 skipped, 0 failed"

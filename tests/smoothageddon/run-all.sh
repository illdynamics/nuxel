#!/bin/sh
# SMOOTHAGEDDON offline regression gate (no device, no /dev/fb0, no /dev/video*).
set -eu
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
cd "$ROOT"
fail=0
run() { echo; echo "==== $* ===="; "$@" || fail=1; }
run python3 tests/smoothageddon/test_statusbar_idle_redraw.py
run python3 tests/smoothageddon/test_perf_toolkit.py
run python3 tests/smoothageddon/test_dmabuf_negotiation_lifecycle.py
run python3 tests/smoothageddon/test_gallery_waveform_cache.py
run python3 tests/smoothageddon/test_gallery_lookup_range.py
run python3 tests/smoothageddon/test_userspace_packaging.py
run bash tests/smoothageddon/run-camera-provider-host.sh
if [ "$fail" -eq 0 ]; then echo; echo 'SMOOTHAGEDDON OFFLINE TESTS: ALL PASS'; else echo; echo 'SMOOTHAGEDDON OFFLINE TESTS: FAILURES'; fi
exit "$fail"

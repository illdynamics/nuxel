#!/bin/sh
# nuxel-present-select.sh — pick the Nuxel phone presentation backend.
#
# PERF18C: the zero-copy DMA-BUF presenter (nuxel-zc-present) is available but
# is NOT the default on this hardware. Sustained use of the panfrost
# `eglCreateImageKHR` udmabuf import path crashes the compositor after ~15 s
# (compositor-side DMA-BUF import failure), which drops the whole graphics
# session. The known-good CPU bridge (nuxel-wl-fb) is therefore the default;
# the zero-copy path is opt-in via /run/nuxel-zero-copy-opt-in so it can only
# run when the operator explicitly selected it for a bounded test.
#
# A genuine zero-copy initialization failure falls back to the CPU bridge and
# publishes an explicit fallback marker so diagnostics never mislabel CPU
# presentation as zero-copy.
set -u

ZCBIN=/usr/lib/nuxel/nuxel-zc-present
WLBIN=/usr/lib/nuxel/nuxel-wl-fb
MARKER=/run/nuxel-present-fallback
OPTIN=/run/nuxel-zero-copy-opt-in

run_cpu() {
  echo "nuxel-present: FALLBACK -> nuxel-wl-fb (CPU bridge)" >&2
  : > "$MARKER"
  exec "$WLBIN"
}

# Safe default: CPU bridge unless the operator explicitly opted in to the
# zero-copy path for a bounded test.
if [ ! -e "$OPTIN" ]; then
  echo "nuxel-present: zero-copy not opted-in; default CPU bridge" >&2
  run_cpu
fi

# Feature gate files required at runtime.
if [ ! -e /dev/fb0 ]; then echo "nuxel-present: no /dev/fb0" >&2; run_cpu; fi
if [ ! -e /dev/udmabuf ]; then echo "nuxel-present: no /dev/udmabuf" >&2; run_cpu; fi
if [ ! -x "$ZCBIN" ]; then echo "nuxel-present: zc-present binary missing" >&2; run_cpu; fi
if [ -e "$MARKER" ]; then echo "nuxel-present: fallback marker present" >&2; run_cpu; fi

# Run the zero-copy presenter. It exits non-zero on a hard init failure.
"$ZCBIN"
rc=$?
echo "nuxel-present: zero-copy presenter exited rc=$rc" >&2

# rc=2..9 are initialization failures (WL connect, missing globals, fb0 open).
# They mean the zero-copy path is unusable this boot: fall back to CPU.
# rc=0 is a clean stop (SIGTERM from systemd) — do NOT fall back in that case.
case "$rc" in
  0) exit 0 ;;                       # clean stop; systemd decides restart
  2|3|4|5|9) run_cpu ;;              # init failure (incl. no Wayland v3 globals) -> CPU bridge
  *) exit "$rc" ;;                   # other (signal/panic) -> let systemd restart
esac

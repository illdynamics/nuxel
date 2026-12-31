#!/bin/bash
# bench.sh <label> <engine-binary> <gst-extra> <role> <dur> -- engine args...
LABEL="$1"; ENG="$2"; GSTEXTRA="$3"; ROLE="$4"; DUR="$5"; shift 5
[[ "$1" == "--" ]] && shift
export XDG_RUNTIME_DIR=/run/nuxel-wayland PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland MESA_KBASE_NODE=/dev/mali0
OUT=/root/m21-isp-build/run-${LABEL}.log
: > "$OUT"
/usr/lib/nuxel/nuxel-camera-runtime --switch "$ROLE" --command "$ENG" "$@" >> "$OUT" 2>&1 &
RT=$!
for i in $(seq 1 60); do
  if pw-cli ls Node 2>/dev/null | grep -q "org.nuxel.Camera.main"; then break; fi
  sleep 0.25
done
gst-launch-1.0 -q pipewiresrc target-object=org.nuxel.Camera.main $GSTEXTRA ! fakesink sync=false > "$OUT.consumer" 2>&1 &
GST=$!
sleep "$DUR"
# SIGTERM the engine directly (the runtime wrapper does not forward TERM),
# then the runtime.
EPID=$(pgrep -f "^$ENG " | head -1)
[ -n "$EPID" ] && kill -TERM "$EPID" 2>/dev/null
for i in $(seq 1 40); do kill -0 $EPID 2>/dev/null || break; sleep 0.25; done
kill -TERM $RT 2>/dev/null; wait $RT 2>/dev/null
kill $GST 2>/dev/null; wait $GST 2>/dev/null
echo "=== $LABEL ==="
grep -E "^isp:|camera-gpu: mean|pub:|negotiated" "$OUT" | tail -8

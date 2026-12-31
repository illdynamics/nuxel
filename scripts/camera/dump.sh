#!/bin/bash
# dump.sh <label> <engine> <role> <secs> -- args
LABEL="$1"; ENG="$2"; ROLE="$3"; SECS="$4"; shift 4; [[ "$1" == "--" ]] && shift
export XDG_RUNTIME_DIR=/run/nuxel-wayland PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland MESA_KBASE_NODE=/dev/mali0
OUT=/root/m21-isp-build/dump-${LABEL}
rm -f "$OUT.bin" "$OUT.log"
/usr/lib/nuxel/nuxel-camera-runtime --switch "$ROLE" --command "$ENG" "$@" >> "$OUT.log" 2>&1 &
RT=$!
for i in $(seq 1 60); do pw-cli ls Node 2>/dev/null | grep -q "org.nuxel.Camera.main" && break; sleep 0.25; done
sleep 1.5
gst-launch-1.0 -q pipewiresrc target-object=org.nuxel.Camera.main ! filesink location="$OUT.bin" > /dev/null 2>&1 &
G2=$!
sleep "$SECS"
kill $G2 2>/dev/null; wait $G2 2>/dev/null
EPID=$(pgrep -f "^$ENG " | head -1)
kill -TERM $EPID 2>/dev/null
for i in $(seq 1 40); do kill -0 $EPID 2>/dev/null || break; sleep 0.25; done
kill -TERM $RT 2>/dev/null; wait $RT 2>/dev/null
echo "$LABEL size=$(stat -c%s $OUT.bin 2>/dev/null)"

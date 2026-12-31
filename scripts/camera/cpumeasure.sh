#!/bin/bash
LABEL="$1"; ENG="$2"; ROLE="$3"; DUR="$4"; shift 4; [[ "$1" == "--" ]] && shift
export XDG_RUNTIME_DIR=/run/nuxel-wayland PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland MESA_KBASE_NODE=/dev/mali0
OUT=/root/m21-isp-build/cpu-${LABEL}.log; : > "$OUT"
/usr/lib/nuxel/nuxel-camera-runtime --switch "$ROLE" --command "$ENG" "$@" >> "$OUT" 2>&1 &
RT=$!
for i in $(seq 1 60); do pw-cli ls Node 2>/dev/null | grep -q "org.nuxel.Camera.main" && break; sleep 0.25; done
gst-launch-1.0 -q pipewiresrc target-object=org.nuxel.Camera.main ! fakesink sync=false > /dev/null 2>&1 &
GST=$!
sleep 2
EPID=$(pgrep -f "^$ENG " | head -1)
T1=$(awk "{print \$14+\$15}" /proc/$EPID/stat)
sleep $((DUR-2))
T2=$(awk "{print \$14+\$15}" /proc/$EPID/stat)
kill -TERM $EPID 2>/dev/null
for i in $(seq 1 40); do kill -0 $EPID 2>/dev/null || break; sleep 0.25; done
kill -TERM $RT 2>/dev/null; wait $RT 2>/dev/null
kill $GST 2>/dev/null; wait $GST 2>/dev/null
echo "ENGINE_CPU ticks=$((T2-T1)) over $((DUR-2))s => $(awk "BEGIN{printf \"%.1f%%\", ($T2-$T1)/100/$((DUR-2))*100}") of one core"
grep -E "^isp:|camera-gpu: mean" "$OUT" | tail -2

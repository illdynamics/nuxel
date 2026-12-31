#!/bin/bash
# Direct engine 60fps start/stop and consumer-kill cycles.
export XDG_RUNTIME_DIR=/run/nuxel-wayland PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland MESA_KBASE_NODE=/dev/mali0
ENG=/usr/libexec/nuxel/nuxel-isp
ARGS="1080 1920 65 1023 1.0 1.0 1.0 org.nuxel.Camera.main 0 /run/nuxel-camera/provider-verified.json 2304 1728 /dev/video1 --ae --subdev /dev/v4l-subdev3 --sensor s5k3p9 --rot cw --out-fps 60 --dmabuf"
ok=0; fail=0
for i in $(seq 1 20); do
  /usr/lib/nuxel/nuxel-camera-runtime --switch rear_wide --command $ENG $ARGS > /tmp/lc_$i.log 2>&1 &
  RT=$!
  for t in $(seq 1 40); do pw-cli ls Node 2>/dev/null | grep -q org.nuxel.Camera.main && break; sleep 0.2; done
  gst-launch-1.0 -q pipewiresrc target-object=org.nuxel.Camera.main ! fakesink sync=false >/dev/null 2>&1 &
  G=$!
  sleep 0.7
  EP=$(pgrep -f "^$ENG 1080" | head -1)
  [ -n "$EP" ] && kill -TERM $EP 2>/dev/null
  for t in $(seq 1 40); do [ -n "$EP" ] && kill -0 $EP 2>/dev/null || break; sleep 0.2; done
  kill $G 2>/dev/null; kill -TERM $RT 2>/dev/null; wait $RT 2>/dev/null
  if grep -q "isp: frames" /tmp/lc_$i.log && ! grep -q "corrupt\|exited -" /tmp/lc_$i.log; then ok=$((ok+1)); else fail=$((fail+1)); echo "cycle $i FAIL"; fi
done
echo "start/stop: ok=$ok fail=$fail"

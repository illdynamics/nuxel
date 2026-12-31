#!/bin/bash
export XDG_RUNTIME_DIR=/run/nuxel-wayland PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland
for role in rear_main rear_wide rear_tele front_main front_aux; do
  /usr/lib/nuxel/nuxel-camera-set-role $role >/dev/null 2>&1
  sleep 5
  gst-launch-1.0 -q pipewiresrc target-object=org.nuxel.Camera.main ! fakesink sync=false >/dev/null 2>&1 &
  G=$!
  sleep 1
  S1=$(python3 -c "import json;print(json.load(open(\"/run/nuxel-camera/provider-verified.json\"))[\"seq\"])" 2>/dev/null || echo 0)
  sleep 4
  S2=$(python3 -c "import json;print(json.load(open(\"/run/nuxel-camera/provider-verified.json\"))[\"seq\"])" 2>/dev/null || echo 0)
  kill $G 2>/dev/null; wait $G 2>/dev/null
  ACT=$(systemctl is-active nuxel-camera-provider)
  ARGV=$(pgrep -f "^/usr/libexec/nuxel/nuxel-isp " | head -1 | grep -oE "sensor [a-z0-9]+|--(dmabuf|gpu|mirror)|out-fps [0-9]+|src-fps [0-9]+" | tr "\n" " ")
  echo "$role: $ACT seq $S1->$S2 [$ARGV]"
  sleep 1
done

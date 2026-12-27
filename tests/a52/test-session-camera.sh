#!/usr/bin/env bash
# Run in a private bus. A missing provider must return an explicit failure.
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
cd "$root"
exec dbus-run-session -- bash -euc '
  /usr/bin/python3 shell/nuxel-camera-portal/nuxel_camera_portal.py &
  service=$!
  trap "kill $service 2>/dev/null || true" EXIT
  gdbus wait --session --timeout 5 org.nuxel.Camera
  camera_call() {
    gdbus call --session --timeout 5 --dest org.nuxel.Camera --object-path /org/nuxel/Camera \
      --method "org.nuxel.Camera.$1" "$2"
  }
  camera_call IsCameraPresent org.nuxel.Camera | grep -F "(false,)"
  camera_call AvailableCameras "{}" | grep -F "capture_verified"
  if result=$(camera_call RunCamera "{}" 2>&1); then exit 1; fi
  grep -F "NO_CAMERA" <<<"$result"
'

#!/bin/sh
# Install the canonical Mission 14 Gallery and GTK handoff artifacts.
set -eu
[ "$(id -u)" -eq 0 ] || { echo "run as root" >&2; exit 1; }
repo=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
backup=/root/nuxel-camera-rollback/mission14-gallery-install-$(date -u +%Y%m%dT%H%M%SZ)
mkdir -p "$backup"
install_one() {
    src=$1 dest=$2 mode=$3
    mkdir -p "$(dirname "$dest")" "$backup$(dirname "$dest")"
    [ ! -e "$dest" ] || cp -a "$dest" "$backup$dest"
    install -m "$mode" "$repo/$src" "$dest"
}
install_one services/nuxel-bridge/src/api.py /usr/lib/nuxel/nuxel-bridge/api.py 0644
install_one services/nuxel-bridge/src/bridge.py /usr/lib/nuxel/nuxel-bridge/bridge.py 0644
install_one services/nuxel-bridge/src/media_store.py /usr/lib/nuxel/nuxel-bridge/media_store.py 0644
install_one services/nuxel-bridge/src/camera_preview_stream.py /usr/libexec/nuxel/nuxel-camera-preview-stream.py 0755
install_one shell/nuxel-camera-portal/nuxel-camera-switch-role /usr/lib/nuxel/nuxel-camera-switch-role 0755
install_one shell/nuxel-camera-portal/systemd/nuxel-camera-switch@.service /etc/systemd/system/nuxel-camera-switch@.service 0644
install_one shell/nuxel-camera-portal/polkit/50-nuxel-camera-switch.rules /etc/polkit-1/rules.d/50-nuxel-camera-switch.rules 0644
install_one shell/nuxel-camera-native/nuxel_camera_native.py /usr/lib/nuxel/nuxel-camera-native/nuxel_camera_native.py 0755
install_one shell/nuxel-camera-native/nuxel-gallery-launch /usr/libexec/nuxel/nuxel-gallery-launch 0755
install_one services/nuxel-file-handlers/bin/nuxel-open-file /usr/libexec/nuxel/nuxel-open-file 0755
install_one shell/nuxel-camera-native/org.nuxel.gallery-launch.policy /usr/share/polkit-1/actions/org.nuxel.gallery-launch.policy 0644
install_one shell/nuxel-camera-native/50-nuxel-gallery-launch.rules /etc/polkit-1/rules.d/50-nuxel-gallery-launch.rules 0644
for asset in index.html manifest.json sw.js js/photos.js; do
    install_one "pwa/nuxel-apps/photos/$asset" "/usr/share/nuxel/pwa/nuxel-apps/photos/$asset" 0644
done
for asset in index.html manifest.json sw.js js/camera.js css/camera.css; do
    install_one "pwa/nuxel-apps/camera-gallery/$asset" "/usr/share/nuxel/pwa/nuxel-apps/camera-gallery/$asset" 0644
done
install_one pwa/nuxel-common/app-registry.json /etc/nuxel/app-registry/app_registry.json 0644
install_one pwa/nuxel-common/app-registry.json /usr/share/nuxel/pwa/nuxel-common/app-registry.json 0644
install_one pwa/nuxel-common/app-registry.json /usr/share/nuxel/nuxel-common/app-registry.json 0644
install_one shell/nuxel-home-native/nuxel_home/app_registry.json /usr/lib/nuxel/nuxel-home-native/nuxel_home/app_registry.json 0644
install_one shell/nuxel-home-native/nuxel_home/app_registry.json /usr/share/nuxel/shell/nuxel-home-native/nuxel_home/app_registry.json 0644
for asset in index.html manifest.json sw.js js/apps.js; do
    install_one "pwa/nuxel-home/$asset" "/usr/share/nuxel/pwa/nuxel-home/$asset" 0644
done
python3 -m py_compile /usr/lib/nuxel/nuxel-bridge/api.py /usr/lib/nuxel/nuxel-bridge/bridge.py /usr/lib/nuxel/nuxel-camera-native/nuxel_camera_native.py /usr/lib/nuxel/nuxel-camera-switch-role
systemctl daemon-reload
systemctl try-restart nuxel-bridge.service
systemctl try-restart nuxel-http-bridge.service
echo "rollback copies: $backup"

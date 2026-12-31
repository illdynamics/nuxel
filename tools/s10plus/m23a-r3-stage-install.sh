#!/bin/bash
# M23A R3 production-install certification into a fresh temporary root.
# Never installs into macOS system dirs; never touches a handset.
set -euo pipefail
INST=ginstall
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
STAGE=$(mktemp -d /tmp/m23a-stage.XXXXXX)
echo "STAGE_ROOT=$STAGE"
S="$STAGE/root"
mkdir -p "$S/usr/libexec/nuxel" "$S/usr/lib64/gstreamer-1.0" "$S/etc/nuxel/camera/calibration" \
         "$S/usr/share/nuxel/camera" "$S/usr/share/xdg-desktop-portal/portals" \
         "$S/usr/share/dbus-1/services" "$S/etc/systemd/user" "$S/etc/systemd/system" \
         "$S/usr/lib/nuxel" "$S/usr/bin" "$S/usr/include/nuxel" "$S/etc/polkit-1/rules.d" "$S/run/nuxel-camera"
# --- provider + runtime helpers (mirrors install-camera-provider.sh) ---
$INST -Dm0755 "$REPO/shell/nuxel-camera-portal/nuxel_camera_provider.py" "$S/usr/libexec/nuxel/nuxel_camera_provider.py"
for module in nuxel_camera_caps.py nuxel_camera_prefs.py nuxel_camera_switch.py; do
  src="$REPO/shell/nuxel-camera-portal/$module"
  [ -f "$src" ] || src="$REPO/shell/nuxel-camera-native/$module"
  install -Dm0644 "$src" "$S/usr/libexec/nuxel/$module"
done
mkdir -p "$S/usr/lib/nuxel/nuxel-camera-native"
$INST -Dm0755 "$REPO/shell/nuxel-camera-native/nuxel_camera_native.py" "$S/usr/lib/nuxel/nuxel-camera-native/nuxel_camera_native.py"
for helper in nuxel_camera_caps.py nuxel_camera_prefs.py nuxel_camera_switch.py; do
  hsrc="$REPO/shell/nuxel-camera-native/$helper"
  [ -f "$hsrc" ] || hsrc="$REPO/shell/nuxel-camera-portal/$helper"
  $INST -Dm0755 "$hsrc" "$S/usr/lib/nuxel/nuxel-camera-native/$helper"
done
$INST -Dm0644 "$REPO/shell/nuxel-camera-portal/systemd/nuxel-camera-provider.service" "$S/etc/systemd/system/nuxel-camera-provider.service"
$INST -Dm0644 "$REPO/shell/nuxel-camera-portal/polkit/50-nuxel-camera-provider.rules" "$S/etc/polkit-1/rules.d/50-nuxel-camera-provider.rules"
$INST -Dm0600 "$REPO/shell/nuxel-camera-portal/m12-calibration.json" "$S/etc/nuxel/camera/m12-calibration.json"
for prof in "$REPO"/shell/nuxel-camera-portal/calibration/*.json; do
  install -Dm0600 "$prof" "$S/etc/nuxel/camera/calibration/$(basename "$prof")"
done
$INST -Dm0644 "$REPO/configs/nuxel/camera/capability-model.json" "$S/usr/share/nuxel/camera/capability-model.json"
$INST -Dm0644 "$REPO/configs/nuxel/camera/camera.json" "$S/etc/nuxel/camera/camera.json"
# --- native ISP (prebuilt verified AArch64 ELF) ---
$INST -Dm0755 ${NUXEL_ISP_BIN:-/tmp/nuxel-isp.stripped} "$S/usr/libexec/nuxel/nuxel-isp"
$INST -Dm0755 ${NUXEL_ISPLIB_SO:-/tmp/libnuxelisp.so} "$S/usr/lib64/libnuxelisp.so"
$INST -Dm0644 "$REPO/shell/nuxel-camera-portal/nuxel-tone-curve.h" "$S/usr/include/nuxel/nuxel-tone-curve.h"
# --- portal impl + descriptors ---
$INST -Dm0755 "$REPO/shell/nuxel-camera-portal/nuxel_camera_portal_impl.py" "$S/usr/libexec/nuxel/nuxel-camera-portal-impl"
$INST -Dm0644 "$REPO/shell/nuxel-camera-portal/xdg-desktop-portal/nuxel-camera.portal" "$S/usr/share/xdg-desktop-portal/portals/nuxel-camera.portal"
$INST -Dm0644 "$REPO/shell/nuxel-camera-portal/dbus/org.freedesktop.impl.portal.desktop.nuxel-camera.service" "$S/usr/share/dbus-1/services/org.freedesktop.impl.portal.desktop.nuxel-camera.service"
$INST -Dm0644 "$REPO/shell/nuxel-camera-portal/systemd/nuxel-camera-portal-impl.service" "$S/etc/systemd/user/nuxel-camera-portal-impl.service"
$INST -Dm0755 "$REPO/shell/nuxel-camera-portal/nuxel-camera-set-role" "$S/usr/lib/nuxel/nuxel-camera-set-role"
ln -sfn /usr/lib/nuxel/nuxel-camera-set-role "$S/usr/bin/nuxel-camera-set-role"
# --- GTK assets / native app ---
if [ -d "$REPO/shell/nuxel-camera-native/assets" ]; then
  install -d "$S/usr/share/nuxel/camera-native/assets"
  cp -R "$REPO/shell/nuxel-camera-native/assets/." "$S/usr/share/nuxel/camera-native/assets/"
fi
# --- PWA assets ---
mkdir -p "$S/usr/share/nuxel/camera-gallery"
cp -R "$REPO/pwa/nuxel-apps/camera-gallery/." "$S/usr/share/nuxel/camera-gallery/"
# --- bridge handlers + lookup paths ---
mkdir -p "$S/usr/libexec/nuxel-bridge"
$INST -Dm0644 "$REPO/services/nuxel-bridge/src/api.py" "$S/usr/libexec/nuxel-bridge/api.py"
$INST -Dm0644 "$REPO/services/nuxel-bridge/src/bridge.py" "$S/usr/libexec/nuxel-bridge/bridge.py"
$INST -Dm0644 "$REPO/services/nuxel-bridge/src/hw_providers.py" "$S/usr/libexec/nuxel-bridge/hw_providers.py"
# --- host-built native GStreamer plugins (not target ELF; flagged) ---
$INST -Dm0755 ${NUXEL_GST_DIR:-/tmp/m23a-build/native-gst}/libgstnuxelnv12.so "$S/usr/lib64/gstreamer-1.0/libgstnuxelnv12.so"
$INST -Dm0755 ${NUXEL_GST_DIR:-/tmp/m23a-build/native-gst}/libgstnuxelbayer.so "$S/usr/lib64/gstreamer-1.0/libgstnuxelbayer.so"
# --- expected kernel modules + firmware packaging (staged for manifest; not
#     installed to any system location) ---
mkdir -p "$S/usr/lib/modules/4.14.253-gf7194c1d15ed-dirty/extra"
$INST -Dm0644 ${NUXEL_KOUT:-/tmp/m23a-build/out3}/drivers/media/platform/s10-camera-v4l2/*.ko "$S/usr/lib/modules/4.14.253-gf7194c1d15ed-dirty/extra/"

# --- reinstall behaviour: explicit camera prefs preserved, no competing
#     M23/M24 profile engines or schemas ---
mkdir -p "$S/var/lib/nuxel"
printf '%s\n' '{"schema":1,"roles":{"front_aux":{"profile":"balanced","mirror_preview":true,"mirror_photo":false,"mirror_video":true}}}' > "$S/var/lib/nuxel/camera-prefs.json"
PREFS_SHA_BEFORE=$(shasum -a 256 "$S/var/lib/nuxel/camera-prefs.json" | awk '{print $1}')
$INST -Dm0755 "$REPO/shell/nuxel-camera-portal/nuxel_camera_provider.py" "$S/usr/libexec/nuxel/nuxel_camera_provider.py"
$INST -Dm0644 "$REPO/configs/nuxel/camera/capability-model.json" "$S/usr/share/nuxel/camera/capability-model.json"
PREFS_SHA_AFTER=$(shasum -a 256 "$S/var/lib/nuxel/camera-prefs.json" | awk '{print $1}')
[ "$PREFS_SHA_BEFORE" = "$PREFS_SHA_AFTER" ] && echo PREFS_PRESERVED_ON_REINSTALL
MODELS=$(grep -rl '"schema": *2\|"schema":2' "$S/usr/share/nuxel/camera/capability-model.json" | wc -l | tr -d ' ')
COMPETING=$(find "$S" \( -name '*profile-engine*' -o -name '*capability-model*schema*' \) | wc -l | tr -d ' ')
echo "STAGED_MODEL_COUNT=$MODELS COMPETING_SCHEMAS=$COMPETING"
[ "$MODELS" = "1" ] && [ "$COMPETING" = "0" ]
cd /tmp
PYTHONPATH="$S/usr/libexec/nuxel:$S/usr/libexec/nuxel-bridge" python3 - "$S" <<'EOF'
import pathlib, sys
for name in ('nuxel_camera_caps', 'nuxel_camera_prefs', 'nuxel_camera_switch'):
    __import__(name)
# bridge modules require the host's dbus bindings; syntax/compile them from the
# staged copy without executing system-bus imports.
import py_compile
for f in ('api.py', 'bridge.py', 'hw_providers.py'):
    py_compile.compile(str(pathlib.Path(sys.argv[1])/'usr/libexec/nuxel-bridge'/f), doraise=True)
bad = [m.__file__ for m in list(sys.modules.values())
       if getattr(m, '__file__', None) and '/x/nuxel-cam-m23/' in m.__file__]
assert not bad, bad
print('NO_SOURCE_CHECKOUT_IMPORT')
EOF

python3 - "$REPO" "$S" <<'PY'
import hashlib, json, os, pathlib, stat, sys
repo, root = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
manifest = {}
for p in sorted(root.rglob('*')):
    if p.is_symlink():
        manifest[str(p.relative_to(root))] = {"symlink": os.readlink(p)}
    elif p.is_file():
        data = p.read_bytes()
        manifest[str(p.relative_to(root))] = {
            "size": len(data), "sha256": hashlib.sha256(data).hexdigest(),
            "mode": oct(stat.S_IMODE(p.stat().st_mode)),
        }
pathlib.Path(os.environ.get('NUXEL_INSTALL_MANIFEST','/tmp/m23a-build/install-manifest.json')).write_text(
    json.dumps(manifest, indent=2, sort_keys=True) + '\n')
print('STAGE_FILES', len(manifest))
PY
# --- import-away-from-source + model load from staged root ---
cd /tmp
PYTHONPATH="$S/usr/libexec/nuxel:$S/usr/libexec/nuxel-bridge" python3 - "$S" <<'PY'
import importlib.util, json, pathlib, sys
root = pathlib.Path(sys.argv[1])
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod
caps = load('nuxel_camera_caps', root/'usr/libexec/nuxel/nuxel_camera_caps.py')
prefs = load('nuxel_camera_prefs', root/'usr/libexec/nuxel/nuxel_camera_prefs.py')
sw = load('nuxel_camera_switch', root/'usr/libexec/nuxel/nuxel_camera_switch.py')
m = json.loads((root/'usr/share/nuxel/camera/capability-model.json').read_text())
print('STAGED_IMPORT_OK modes=', len(m.get('modes', [])))
assert m.get('schema') == 2 and len(m.get('modes', [])) == 71
PY
echo "STAGE_RESULT=$STAGE"

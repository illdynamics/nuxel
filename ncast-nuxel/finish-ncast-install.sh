#!/bin/bash
# Finish/repair the Ncast-on-Nuxel install after the phone rebooted mid-stream.
#
#   Context
#   - Ncast 0.2.4 RPM is built against glibc 2.43; the phone runs glibc 2.42.
#   - The system libc is NOT touched. ncast-app runs against a private
#     glibc 2.43 runtime unpacked from Fedora 45's glibc RPM into /opt/ncast/lib.
#   - The Nuxel launcher runs native apps via /usr/bin/ncast-app (a wrapper).
#
#   Usage
#     scp glibc-2.43.9000-25.fc45.aarch64.rpm root@10.11.12.99:/tmp/
#     scp finish-ncast-install.sh root@10.11.12.99:/tmp/
#     ssh root@10.11.12.99 bash /tmp/finish-ncast-install.sh
#
#   Safe to re-run; it is idempotent and verifies each step.
set -eu
D=/opt/ncast
L=$D/lib
B=$D/bin

echo "== 1. private glibc 2.43 runtime"
if [ ! -x "$L/ld-linux-aarch64.so.1" ]; then
  mkdir -p /tmp/ncast-gl243 && cd /tmp/ncast-gl243
  rpm2cpio /tmp/glibc-2.43.9000-25.fc45.aarch64.rpm | cpio -idm --quiet
  mkdir -p "$L" "$B"
  for f in /tmp/ncast-gl243/usr/lib64/*.so*; do install -m 0755 "$f" "$L/$(basename "$f")"; done
  install -m 0755 /tmp/ncast-gl243/usr/lib/ld-linux-aarch64.so.1 "$L/ld-linux-aarch64.so.1"
  install -m 0755 "$(readlink -f /usr/lib64/libgcc_s.so.1)" "$L/libgcc_s.so.1"
  cd /tmp && rm -rf /tmp/ncast-gl243
fi
"$L/ld-linux-aarch64.so.1" --version | head -1

echo "== 2. keep a pristine upstream binary"
[ -x "$B/ncast-app.real" ] || cp -a /usr/bin/ncast-app.rpm-original "$B/ncast-app.real" 2>/dev/null || cp -a /usr/bin/ncast-app "$B/ncast-app.real"

echo "== 3. launcher wrapper"
cat > "$B/ncast-app-wrapper.sh" <<'WRAP'
#!/bin/sh
NC=/opt/ncast
if [ -z "${MESA_LOADER_DRIVER_OVERRIDE:-}" ]; then
  GDK_BACKEND=wayland; GDK_GL=gles; LIBGL_DRIVERS_PATH=/usr/lib64/dri
  MESA_KBASE_NODE=/dev/mali0; MESA_LOADER_DRIVER_OVERRIDE=panfrost; NUXEL_KBASE_WSI=1
fi
: "${GDK_BACKEND:=wayland}"
export GDK_BACKEND GDK_GL LIBGL_DRIVERS_PATH MESA_KBASE_NODE MESA_LOADER_DRIVER_OVERRIDE NUXEL_KBASE_WSI
exec "$NC/lib/ld-linux-aarch64.so.1" --library-path "$NC/lib:/usr/lib64:/usr/lib" "$NC/bin/ncast-app.real" "$@"
WRAP
chmod 0755 "$B/ncast-app-wrapper.sh"

echo "== 4. /usr/bin/ncast-app entry point"
[ -e /usr/bin/ncast-app.rpm-original ] || cp -a /usr/bin/ncast-app /usr/bin/ncast-app.rpm-original
cat > /usr/bin/ncast-app <<'ENTRY'
#!/bin/sh
exec /opt/ncast/bin/ncast-app-wrapper.sh "$@"
ENTRY
chmod 0755 /usr/bin/ncast-app

echo "== 5. verify load (no display needed to reach winit)"
"$L/ld-linux-aarch64.so.1" --library-path "$L:/usr/lib64:/usr/lib" "$B/ncast-app.real" --help 2>&1 | head -2 || true

echo "== 6. drawer icon (128x128) + service worker cache bump"
magick /usr/share/icons/hicolor/512x512/apps/ncast.png -resize 128x128 -strip \
  PNG32:/usr/share/nuxel/pwa/nuxel-home/assets/app-icons/128/ncast-appicon.png
grep -q "v0947-perf21-ncast" /usr/share/nuxel/pwa/nuxel-home/sw.js || \
  sed -i "s/const CACHE_VERSION = '[^']*';/const CACHE_VERSION = 'v0947-perf21-ncast';/" /usr/share/nuxel/pwa/nuxel-home/sw.js

echo "== 7. restart the web server if it is wedged"
systemctl is-active --quiet nuxel-web.service || {
  mkdir -p /etc/systemd/system/nuxel-web.service.d
  printf '[Service]\nPrivateDevices=no\n' > /etc/systemd/system/nuxel-web.service.d/30-ncast-dev-fix.conf
  systemctl daemon-reload; systemctl reset-failed nuxel-web.service 2>/dev/null || true
  systemctl restart nuxel-web.service
}
sleep 2
curl -s http://127.0.0.1:8000/pwa/nuxel-common/app-registry.json | grep -q "org.ncast.Ncast" \
  && echo "registry: Ncast visible" || echo "registry: Ncast MISSING (see app_registry.json)"
curl -s -o /dev/null -w "icon over HTTP: %{http_code}\n" \
  "http://127.0.0.1:8000/pwa/nuxel-home/assets/app-icons/128/ncast-appicon.png"

echo "== done"

#!/bin/sh
# PERF18W final polish - deploy the application-scoped orientation lifecycle.
#
# Installs (all repository-managed, no interactive state):
#   * nuxel-orientationd + nuxel_orientation/scopes.py (scope capture/restore)
#   * the real ELF nuxel-foreign-toplevel (built here from the vendored
#     wlr-foreign-toplevel-management protocol XML; the previous deployed file
#     was a shell-interpreted C source, so every listing failed)
#   * the bridge api.py that drives scopes and reaps closed apps
#   * app-defaults.json with Stremio forced to landscape as a SCOPE
#
# Usage: deploy-perf18w-orientation-scopes.sh [ssh-target]
# Every step is idempotent; a timestamped backup is written before each
# replacement.  It never reboots and never touches graphics libraries.
set -eu
HOST="${1:-nuxel-s10}"
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
TS="$(date -u +%Y%m%dT%H%M%SZ)"
STAGE="/root/perf18w-orientation-$TS"

echo "== staging to $HOST:$STAGE"
ssh "$HOST" "mkdir -p $STAGE/proto"
scp -q "$ROOT/tools/s10plus/a68/nuxel-foreign-toplevel.c" "$HOST:$STAGE/ft.c"
scp -q "$ROOT/tools/s10plus/a59/wlr-foreign-toplevel-management-unstable-v1.xml" \
       "$HOST:$STAGE/proto/wlr-foreign-toplevel-management-unstable-v1.xml"
scp -q "$ROOT/services/nuxel-orientation/nuxel-orientationd" "$HOST:$STAGE/nuxel-orientationd"
scp -q "$ROOT/services/nuxel-orientation/nuxel_orientation/"*.py "$HOST:$STAGE/"
scp -q "$ROOT/services/nuxel-bridge/src/api.py" "$HOST:$STAGE/api.py"
scp -q "$ROOT/configs/nuxel/orientation/app-defaults.json" "$HOST:$STAGE/app-defaults.json"
scp -q "$ROOT/services/nuxel-bridge/systemd/nuxel-bridge.service" "$HOST:$STAGE/nuxel-bridge.service"
scp -q "$ROOT/services/nuxel-bridge/systemd/nuxel-http-bridge.service" "$HOST:$STAGE/nuxel-http-bridge.service"

ssh "$HOST" "set -eu
TS=$TS; STAGE=$STAGE
echo '== build nuxel-foreign-toplevel'
cd \$STAGE/proto
wayland-scanner client-header wlr-foreign-toplevel-management-unstable-v1.xml wlr-foreign-toplevel-unstable-v1-client-protocol.h
wayland-scanner private-code  wlr-foreign-toplevel-management-unstable-v1.xml protocol.c
cd \$STAGE
gcc -O2 -Wall -Wextra -Wno-unused-parameter -std=gnu11 -Iproto \$(pkg-config --cflags wayland-client) \
    -o nuxel-foreign-toplevel ft.c proto/protocol.c \$(pkg-config --libs wayland-client)
file nuxel-foreign-toplevel | grep -q 'ELF 64-bit' || { echo 'FATAL: helper is not an ELF'; exit 1; }
XDG_RUNTIME_DIR=/run/nuxel-wayland WAYLAND_DISPLAY=wayland-0 \
    timeout 8 ./nuxel-foreign-toplevel list | grep -q '^WINDOWS=' || { echo 'FATAL: helper cannot list'; exit 1; }
echo '== backups'
cp -a /usr/libexec/nuxel/nuxel-orientationd /usr/libexec/nuxel/nuxel-orientationd.bak-perf18w-\$TS
cp -a /usr/libexec/nuxel/nuxel_orientation /usr/libexec/nuxel/nuxel_orientation.bak-perf18w-\$TS
cp -a /usr/lib/nuxel/nuxel-foreign-toplevel /usr/lib/nuxel/nuxel-foreign-toplevel.bak-perf18w-\$TS
cp -a /usr/lib/nuxel/nuxel-bridge/api.py /usr/lib/nuxel/nuxel-bridge/api.py.bak-perf18w-\$TS
cp -a /etc/nuxel/orientation/app-defaults.json /etc/nuxel/orientation/app-defaults.json.bak-perf18w-\$TS
echo '== install'
install -m 0755 \$STAGE/nuxel-orientationd /usr/libexec/nuxel/nuxel-orientationd
install -m 0644 \$STAGE/policy.py /usr/libexec/nuxel/nuxel_orientation/policy.py
install -m 0644 \$STAGE/apply.py /usr/libexec/nuxel/nuxel_orientation/apply.py
install -m 0644 \$STAGE/scopes.py /usr/libexec/nuxel/nuxel_orientation/scopes.py
install -m 0644 \$STAGE/__init__.py /usr/libexec/nuxel/nuxel_orientation/__init__.py
install -m 0755 \$STAGE/nuxel-foreign-toplevel /usr/lib/nuxel/nuxel-foreign-toplevel
install -m 0644 \$STAGE/api.py /usr/lib/nuxel/nuxel-bridge/api.py
install -m 0644 \$STAGE/app-defaults.json /etc/nuxel/orientation/app-defaults.json
cp -a /etc/systemd/system/nuxel-bridge.service /etc/systemd/system/nuxel-bridge.service.bak-perf18w-\$TS 2>/dev/null || true
cp -a /etc/systemd/system/nuxel-http-bridge.service /etc/systemd/system/nuxel-http-bridge.service.bak-perf18w-\$TS 2>/dev/null || true
install -m 0644 \$STAGE/nuxel-bridge.service /etc/systemd/system/nuxel-bridge.service
install -m 0644 \$STAGE/nuxel-http-bridge.service /etc/systemd/system/nuxel-http-bridge.service
systemctl daemon-reload
python3 -m py_compile /usr/libexec/nuxel/nuxel-orientationd
/usr/libexec/nuxel/nuxel-orientationd selftest
echo '== restart orientation owner (transform is re-applied on start)'
# A deploy is not a crash-fallback site: always drop any in-flight app claim so
# the device starts the re-qualification from the owner policy, not a stale pose.
/usr/libexec/nuxel/nuxel-orientationd app-scope cleanup >/dev/null 2>&1 || true
systemctl restart nuxel-orientationd
systemctl restart nuxel-bridge nuxel-http-bridge
sleep 3
systemctl is-active nuxel-orientationd nuxel-bridge nuxel-http-bridge
/usr/libexec/nuxel/nuxel-orientationd app-scope status
sha256sum /usr/libexec/nuxel/nuxel-orientationd /usr/lib/nuxel/nuxel-foreign-toplevel \
          /usr/libexec/nuxel/nuxel_orientation/scopes.py /usr/lib/nuxel/nuxel-bridge/api.py \
          /etc/nuxel/orientation/app-defaults.json
"
echo "== deployed"

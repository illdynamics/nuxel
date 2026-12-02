#!/bin/sh
# deploy-uifix-20261130b — top-bar icons, nav dock, sound recovery, hotspot.
#
#   tools/s10plus/a45/deploy-uifix-20261130b.sh [root@HOST] [--apply]
#
# Userspace only: builds the native clients on the handset from this repo,
# backs up every replaced file, then installs and restarts only the affected
# user-space services.  Never touches boot/DTB/DTBO/RADIO/CP/EFS, never flashes.
set -u
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
HOST="root@10.11.12.99"
APPLY=0
for a in "$@"; do
  case "$a" in
    --apply) APPLY=1 ;;
    *@*) HOST="$a" ;;
  esac
done
KEY="${SSH_KEY:-$HOME/.ssh/wicked_wqn_id_rsa}"
SSH="ssh -i $KEY -o StrictHostKeyChecking=no -o BatchMode=yes -o ConnectTimeout=10 $HOST"
TS="$(date -u +%Y%m%dT%H%M%SZ)"
R="/tmp/nuxel-uifix-$TS"
B="/var/backups/nuxel/uifix-$TS"
say() { printf '%s\n' "$*"; }
run() { $SSH "$@"; }

say "== preflight ($HOST) =="
run 'set -e; test "$(uname -m)" = aarch64; pkg-config --exists cairo pangocairo pango wayland-client; command -v gcc wayland-scanner >/dev/null; echo preflight-ok' || exit 1

say "== stage sources =="
run "mkdir -p '$R/tools' '$R/pwa/nuxel-home/css' '$R/pwa/nuxel-home/js' '$R/services' '$R/bin'"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT INT HUP TERM
mkdir -p "$TMP/tools" "$TMP/pwa/nuxel-home/css" "$TMP/pwa/nuxel-home/js" "$TMP/services" "$TMP/bin"
cp "$ROOT"/tools/s10plus/a45/nuxel-statusbar.c "$ROOT"/tools/s10plus/a45/nuxel-navdock.c \
   "$ROOT"/tools/s10plus/a45/navdock-art.h "$ROOT"/tools/s10plus/a45/wlr-layer-shell-unstable-v1.xml \
   "$ROOT"/tools/s10plus/a45/xdg-shell.xml "$TMP/tools/"
cp "$ROOT"/pwa/nuxel-home/css/status-bar.css "$TMP/pwa/nuxel-home/css/"
cp "$ROOT"/pwa/nuxel-home/js/qs.js "$ROOT"/pwa/nuxel-home/js/status-bar.js "$TMP/pwa/nuxel-home/js/"
cp "$ROOT"/services/nuxel-bridge/src/network_manager.py "$TMP/services/"
cp "$ROOT"/services/nuxel-network/nuxel-hotspot.py "$ROOT"/services/nuxel-sound/nuxel-soundd.py "$TMP/bin/"
cp "$ROOT"/tools/s10plus/a45/nuxel-shell-chrome.sh "$TMP/bin/"
tar czf "$TMP/payload.tgz" -C "$TMP" .
$SSH "tar xzf - -C '$R'" < "$TMP/payload.tgz" || exit 1

say "== build on target (aarch64) =="
run "set -eu; cd '$R'
  wayland-scanner client-header tools/wlr-layer-shell-unstable-v1.xml tools/wlr-layer-shell-unstable-v1-client-protocol.h
  wayland-scanner private-code tools/wlr-layer-shell-unstable-v1.xml tools/wlr-layer-shell-unstable-v1-protocol.c
  wayland-scanner private-code tools/xdg-shell.xml tools/xdg-shell-protocol.c
  CF='-O2 -std=gnu11 -Wall -Wextra -Wno-unused-parameter'
  gcc \$CF -Itools \$(pkg-config --cflags wayland-client cairo pangocairo pango) -o tools/nuxel-statusbar tools/nuxel-statusbar.c tools/wlr-layer-shell-unstable-v1-protocol.c tools/xdg-shell-protocol.c \$(pkg-config --libs wayland-client cairo pangocairo pango) -lm
  gcc \$CF -Itools \$(pkg-config --cflags wayland-client) -o tools/nuxel-navdock tools/nuxel-navdock.c tools/wlr-layer-shell-unstable-v1-protocol.c tools/xdg-shell-protocol.c \$(pkg-config --libs wayland-client) -lm
  python3 -m py_compile services/network_manager.py bin/nuxel-hotspot.py bin/nuxel-soundd.py
  sh -n bin/nuxel-shell-chrome.sh
  echo built-ok"

if [ "$APPLY" -ne 1 ]; then
  say "dry run complete ($R). Re-run with --apply to install."
  exit 0
fi

say "== backup =="
run "set -e; mkdir -p '$B'
  for f in /usr/lib/nuxel/nuxel-statusbar /usr/lib/nuxel/nuxel-navdock /usr/lib/nuxel/nuxel-shell-chrome.sh \
           /usr/lib/nuxel/nuxel-bridge/network_manager.py /usr/libexec/nuxel/nuxel-hotspot \
           /usr/libexec/nuxel/nuxel-soundd /usr/share/nuxel/pwa/nuxel-home/css/status-bar.css \
           /usr/share/nuxel/pwa/nuxel-home/js/qs.js /usr/share/nuxel/pwa/nuxel-home/js/status-bar.js; do
    [ -e \"\$f\" ] && cp -a \"\$f\" '$B'/ || true
  done
  echo '$B' > /run/nuxel-uifix-backup-dir
  ls -la '$B'"

say "== install =="
run "set -e; cd '$R'
  install -m 0755 tools/nuxel-statusbar /usr/lib/nuxel/nuxel-statusbar
  install -m 0755 tools/nuxel-navdock /usr/lib/nuxel/nuxel-navdock
  install -m 0755 bin/nuxel-shell-chrome.sh /usr/lib/nuxel/nuxel-shell-chrome.sh
  install -m 0644 services/network_manager.py /usr/lib/nuxel/nuxel-bridge/network_manager.py
  install -m 0755 bin/nuxel-hotspot.py /usr/libexec/nuxel/nuxel-hotspot
  install -m 0755 bin/nuxel-soundd.py /usr/libexec/nuxel/nuxel-soundd
  install -m 0644 pwa/nuxel-home/css/status-bar.css /usr/share/nuxel/pwa/nuxel-home/css/status-bar.css
  install -m 0644 pwa/nuxel-home/js/qs.js /usr/share/nuxel/pwa/nuxel-home/js/qs.js
  install -m 0644 pwa/nuxel-home/js/status-bar.js /usr/share/nuxel/pwa/nuxel-home/js/status-bar.js
  echo installed"

say "== restart user-space chrome + sound =="
run "set -u
  # Replace the supervisors so the new dock/top-bar code is running.  Killing
  # the owner makes the session respawn the single supervisor.
  pkill -f /usr/lib/nuxel/nuxel-statusbar 2>/dev/null || true
  pkill -f /usr/lib/nuxel/nuxel-navdock 2>/dev/null || true
  pkill -f /usr/lib/nuxel/nuxel-shell-chrome.sh 2>/dev/null || true
  sleep 1
  rm -f /run/nuxel/shell-chrome.owner
  setsid /usr/lib/nuxel/nuxel-shell-chrome.sh >/run/nuxel-shell-chrome.out 2>&1 < /dev/null &
  sleep 3
  systemctl restart nuxel-soundd
  systemctl restart nuxel-http-bridge 2>/dev/null || true
  sleep 2
  systemctl is-active nuxel-soundd nuxel-http-bridge 2>/dev/null | tr '\n' ' '; echo
  pgrep -a nuxel-statusbar; pgrep -a nuxel-navdock; true"

say "== health =="
run "set -u
  echo -n 'dock: '; cat /run/nuxel-navdock.state 2>/dev/null || echo missing
  echo -n 'top:  '; cat /run/nuxel-statusbar.state 2>/dev/null || echo missing
  echo -n 'sound: '; python3 - <<'PY'
import socket
s=socket.socket(socket.AF_UNIX, socket.SOCK_STREAM); s.settimeout(4)
s.connect('/run/nuxel/soundd.sock'); s.sendall(b'{\"cmd\":\"health\"}\n')
import json
d=json.loads(s.recv(65536).decode())
p=d.get('player',{})
print('route_ready=%s stream_alive=%s backend_ready=%s pending=%s' % (d.get('audio_route_ready'), p.get('stream_alive'), p.get('backend_ready'), p.get('pending_action')))
PY
  true"
say "rollback: sudo cp -a $B/* back to their paths; systemctl restart nuxel-soundd; re-run this supervisor after reverting."

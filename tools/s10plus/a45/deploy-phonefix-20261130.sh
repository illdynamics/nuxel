#!/bin/sh
# deploy-phonefix-20261130 — guarded, userspace-only deployment of the 2026-11-30
# phone fixes over the USB/Wi-Fi SSH root shell.
#
#   tools/s10plus/a45/deploy-phonefix-20261130.sh [root@HOST] [--apply]
#
# Without --apply it only builds on the target and prints a report (dry run).
# It NEVER touches BOOT/DTB/DTBO/RADIO/CP/EFS/TWRP, never flashes, never writes
# /dev/fb0, and only restarts user-space services plus the three GUI apps.
# A timestamped backup of every replaced file is kept for rollback.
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
SCP="scp -q -i $KEY -o StrictHostKeyChecking=no"
TS="$(date -u +%Y%m%dT%H%M%SZ)"
R="/tmp/nuxel-phonefix-$TS"
B="/var/backups/nuxel/phonefix-$TS"

say() { printf '%s\n' "$*"; }
run() { $SSH "$@"; }

say "== preflight ($HOST) =="
run 'set -e; test "$(uname -m)" = aarch64; pkg-config --exists gtk4 libadwaita-1 json-glib-1.0 wayland-client cairo pangocairo pango; command -v gcc wayland-scanner systemctl >/dev/null; echo preflight-ok' || exit 1

say "== stage sources =="
run "mkdir -p '$R/shell/nuxel-phone-data' '$R/tools' '$R/tests' '$R/pwa/nuxel-home'"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT INT HUP TERM
mkdir -p "$TMP/shell/nuxel-phone-data" "$TMP/tools" "$TMP/tests/native-apps" "$TMP/pwa/nuxel-home/css" "$TMP/pwa/nuxel-home/js"
cp "$ROOT"/shell/nuxel-shell/nuxel-dialer/main.c "$TMP/shell/nuxel-dialer.c"
cp "$ROOT"/shell/nuxel-shell/nuxel-messages/main.c "$TMP/shell/nuxel-messages.c"
cp "$ROOT"/shell/nuxel-shell/nuxel-contacts/main.c "$TMP/shell/nuxel-contacts.c"
cp "$ROOT"/shell/nuxel-shell/nuxel-phone-data/nuxel-phone-data.c "$ROOT"/shell/nuxel-shell/nuxel-phone-data/nuxel-phone-data.h \
   "$ROOT"/shell/nuxel-shell/nuxel-phone-data/nuxel-radio-client.c "$ROOT"/shell/nuxel-shell/nuxel-phone-data/nuxel-radio-client.h "$TMP/shell/nuxel-phone-data/"
cp "$ROOT"/tools/s10plus/a45/nuxel-statusbar.c "$ROOT"/tools/s10plus/a45/nuxel-navdock.c "$ROOT"/tools/s10plus/a45/navdock-art.h "$ROOT"/tools/s10plus/a45/wlr-layer-shell-unstable-v1.xml "$TMP/tools/"
cp "$ROOT"/services/nuxel-bridge/src/api.py "$ROOT"/services/nuxel-bridge/src/network_manager.py "$ROOT"/services/nuxel-bridge/src/remote_desktop.py "$TMP/tools/"
cp "$ROOT"/services/nuxel-radio-bridge/nuxel-radio-bridge.c "$TMP/tools/"
cp "$ROOT"/services/nuxel-radio-bridge/ear-gui.h "$TMP/tools/"
cp "$ROOT"/services/nuxel-network/nuxel-hotspot.py "$TMP/tools/"
cp "$ROOT"/pwa/nuxel-home/css/status-bar.css "$TMP/pwa/nuxel-home/css/"
cp "$ROOT"/pwa/nuxel-home/js/qs.js "$ROOT"/pwa/nuxel-home/js/status-bar.js "$TMP/pwa/nuxel-home/js/"
cp "$ROOT"/tests/native-apps/*.c "$ROOT"/tests/native-apps/run-on-device.sh "$TMP/tests/native-apps/" 2>/dev/null || true
tar czf "$TMP/payload.tgz" -C "$TMP" .
$SSH "tar xzf - -C '$R'" < "$TMP/payload.tgz" || exit 1

say "== build on target (aarch64) =="
run "set -eu; cd '$R'; wayland-scanner client-header tools/wlr-layer-shell-unstable-v1.xml tools/wlr-layer-shell-unstable-v1-client-protocol.h; wayland-scanner private-code tools/wlr-layer-shell-unstable-v1.xml tools/wlr-layer-shell-unstable-v1-protocol.c; wayland-scanner private-code /usr/share/wayland-protocols/stable/xdg-shell/xdg-shell.xml tools/xdg-shell-protocol.c
  CF='-O2 -std=gnu11 -Wall -Wextra -Wno-unused-parameter'
  for app in nuxel-dialer nuxel-messages nuxel-contacts; do
    gcc \$CF \$(pkg-config --cflags gtk4 libadwaita-1 json-glib-1.0) -I shell/nuxel-phone-data -o shell/\$app shell/\$app.c shell/nuxel-phone-data/nuxel-phone-data.c shell/nuxel-phone-data/nuxel-radio-client.c \$(pkg-config --libs gtk4 libadwaita-1 json-glib-1.0)
  done
  gcc \$CF -Itools \$(pkg-config --cflags wayland-client cairo pangocairo pango) -o tools/nuxel-statusbar tools/nuxel-statusbar.c tools/wlr-layer-shell-unstable-v1-protocol.c tools/xdg-shell-protocol.c \$(pkg-config --libs wayland-client cairo pangocairo pango) -lm
  gcc \$CF -Itools \$(pkg-config --cflags wayland-client) -o tools/nuxel-navdock tools/nuxel-navdock.c tools/wlr-layer-shell-unstable-v1-protocol.c tools/xdg-shell-protocol.c \$(pkg-config --libs wayland-client) -lm
  gcc \$CF \$(pkg-config --cflags gio-2.0 glib-2.0) -o tools/nuxel-radio-bridge tools/nuxel-radio-bridge.c \$(pkg-config --libs gio-2.0 glib-2.0)
  python3 -m py_compile tools/api.py tools/network_manager.py tools/remote_desktop.py tools/nuxel-hotspot.py
  echo built-ok"

say "== native regression tests on target =="
run "set -eu; cd '$R/tests/native-apps'
  gcc -O1 -std=gnu11 -D_GNU_SOURCE -I ../../shell/nuxel-phone-data test_contacts_save.c ../../shell/nuxel-phone-data/nuxel-phone-data.c -o contacts_save
  gcc -O1 -std=gnu11 -I ../../shell/nuxel-phone-data test_messages_send_gate.c ../../shell/nuxel-phone-data/nuxel-phone-data.c -o send_gate
  gcc -O1 -std=gnu11 \$(pkg-config --cflags gtk4) test_dialer_keypad.c -o dialer_keypad \$(pkg-config --libs gtk4)
  ./contacts_save && ./send_gate && XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-0 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus timeout 20 ./dialer_keypad"

if [ "$APPLY" -ne 1 ]; then
  say "dry run complete ($R). Re-run with --apply to install."
  exit 0
fi

say "== backup =="
run "set -e; mkdir -p '$B'
  for f in /usr/bin/nuxel-dialer /usr/bin/nuxel-messages /usr/bin/nuxel-contacts /usr/lib/nuxel/nuxel-navdock /usr/lib/nuxel/nuxel-statusbar /usr/lib/nuxel/nuxel-bridge/api.py /usr/lib/nuxel/nuxel-bridge/network_manager.py /usr/share/nuxel/pwa/nuxel-home/css/status-bar.css /usr/share/nuxel/pwa/nuxel-home/js/qs.js /usr/share/nuxel/pwa/nuxel-home/js/status-bar.js /usr/lib/nuxel/nuxel-bridge/remote_desktop.py /usr/libexec/nuxel/nuxel-radio-bridge /usr/libexec/nuxel/nuxel-hotspot; do
    [ -e \"\$f\" ] && cp -a \"\$f\" '$B'/ || true
  done
  echo '$B' > /run/nuxel-phonefix-backup-dir"

say "== install =="
run "set -eu; cd '$R'
  install -m 0755 shell/nuxel-dialer /usr/bin/nuxel-dialer
  install -m 0755 shell/nuxel-messages /usr/bin/nuxel-messages
  install -m 0755 shell/nuxel-contacts /usr/bin/nuxel-contacts
  install -m 0755 tools/nuxel-navdock /usr/lib/nuxel/nuxel-navdock
  install -m 0755 tools/nuxel-statusbar /usr/lib/nuxel/nuxel-statusbar
  install -m 0644 tools/api.py /usr/lib/nuxel/nuxel-bridge/api.py
  install -m 0644 tools/network_manager.py /usr/lib/nuxel/nuxel-bridge/network_manager.py
  install -m 0644 tools/remote_desktop.py /usr/lib/nuxel/nuxel-bridge/remote_desktop.py
  install -m 0755 tools/nuxel-radio-bridge /usr/libexec/nuxel/nuxel-radio-bridge
  install -m 0755 tools/nuxel-hotspot.py /usr/libexec/nuxel/nuxel-hotspot
  install -m 0644 pwa/nuxel-home/css/status-bar.css /usr/share/nuxel/pwa/nuxel-home/css/status-bar.css
  install -m 0644 pwa/nuxel-home/js/qs.js /usr/share/nuxel/pwa/nuxel-home/js/qs.js
  install -m 0644 pwa/nuxel-home/js/status-bar.js /usr/share/nuxel/pwa/nuxel-home/js/status-bar.js
  echo installed"

say "== restart user-space services only =="
run "systemctl restart nuxel-http-bridge nuxel-bridge nuxel-radio-bridge; sleep 2; systemctl is-active nuxel-http-bridge nuxel-bridge nuxel-radio-bridge nuxel-radiod | tr '\n' ' '; echo"

say "== relaunch the three GUI apps (no emergency calls, no sends) =="
run "for u in \$(systemctl list-units --no-legend 'nuxel-app-nuxel-dialer-*' 'nuxel-app-nuxel-messages-*' 'nuxel-app-nuxel-contacts-*' | awk '{print \$1}'); do systemctl stop \"\$u\" 2>/dev/null; done
  pkill -f '/usr/bin/nuxel-dialer' 2>/dev/null; pkill -f '/usr/bin/nuxel-messages' 2>/dev/null; pkill -f '/usr/bin/nuxel-contacts' 2>/dev/null; true"

say "== done: apps are relaunched by the launcher; the top bar starts with the next session =="
say "rollback: sudo cp -a <files in $B> back and restart nuxel-http-bridge; re-run systemctl start of the app units"

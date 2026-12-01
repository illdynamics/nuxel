#!/bin/sh
# deploy-lockfix-20261130 — lock screen (pattern + PIN 3838) and single top bar.
#
#   tools/s10plus/a45/deploy-lockfix-20261130.sh [root@HOST] [--apply]
#
# Userspace only.  Never touches BOOT/DTB/DTBO/RADIO/CP/EFS, never flashes,
# never writes /dev/fb0.  Backs up every replaced file for rollback.
#
# What it installs:
#   * lockscreen-auth.js / lockscreen.js  — keypad PIN verified AS A PIN on the
#     first attempt (3838), show() resolves its status, the reconciler re-arms
#     a revealed credential surface, a tap always opens the keypad/pattern.
#   * security_provider.py — keypad entry on a pattern device uses the SAME
#     ownership check as an unlock; a fresh pattern drops stale verifiers.
#   * Phone/Messages/Contacts — the per-app second clock/Wi-Fi/cellular strip
#     is removed everywhere (one top bar only: the desktop/Home shell bar).
#   * Home index.html — fresh cache-busters for the three lock scripts, so the
#     running page actually loads these files after a reload.
#
# Persistence: these are installed files (/usr/share + /usr/lib), so they
# survive a reboot; the lock credential itself is already in
# /var/lib/nuxel/security/lock.json (persistent) and is never rewritten here.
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
R="/tmp/nuxel-lockfix-$TS"
B="/var/backups/nuxel/lockfix-$TS"
say() { printf '%s\n' "$*"; }
run() { $SSH "$@"; }

PWA="/usr/share/nuxel/pwa/nuxel-home"
LIB="/usr/lib/nuxel/nuxel-bridge"

say "== preflight ($HOST) =="
run 'set -e; test "$(uname -m)" = aarch64; pkg-config --exists gtk4 libadwaita-1 json-glib-1.0; command -v gcc systemctl >/dev/null; echo preflight-ok' || exit 1

say "== stage sources =="
run "mkdir -p '$R/shell/nuxel-phone-data' '$R/pwa/js' '$R/pwa/css' '$R/bridge'"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT INT HUP TERM
mkdir -p "$TMP/shell/nuxel-phone-data" "$TMP/pwa/js" "$TMP/pwa/css" "$TMP/bridge"
cp "$ROOT"/shell/nuxel-shell/nuxel-dialer/main.c "$TMP/shell/nuxel-dialer.c"
cp "$ROOT"/shell/nuxel-shell/nuxel-messages/main.c "$TMP/shell/nuxel-messages.c"
cp "$ROOT"/shell/nuxel-shell/nuxel-contacts/main.c "$TMP/shell/nuxel-contacts.c"
cp "$ROOT"/shell/nuxel-shell/nuxel-phone-data/nuxel-phone-data.c \
   "$ROOT"/shell/nuxel-shell/nuxel-phone-data/nuxel-phone-data.h \
   "$ROOT"/shell/nuxel-shell/nuxel-phone-data/nuxel-radio-client.c \
   "$ROOT"/shell/nuxel-shell/nuxel-phone-data/nuxel-radio-client.h "$TMP/shell/nuxel-phone-data/"
cp "$ROOT"/pwa/nuxel-home/js/lockscreen-auth.js "$ROOT"/pwa/nuxel-home/js/lockscreen.js \
   "$ROOT"/pwa/nuxel-home/js/security-lock.js "$ROOT"/pwa/nuxel-home/js/app.js \
   "$ROOT"/pwa/nuxel-home/js/qs.js "$ROOT"/pwa/nuxel-home/js/status-bar.js "$TMP/pwa/js/"
cp "$ROOT"/pwa/nuxel-home/css/status-bar.css "$TMP/pwa/css/"
cp "$ROOT"/pwa/nuxel-home/index.html "$TMP/pwa/"
cp "$ROOT"/services/nuxel-bridge/src/security_provider.py "$TMP/bridge/"
tar czf "$TMP/payload.tgz" -C "$TMP" .
$SSH "tar xzf - -C '$R'" < "$TMP/payload.tgz" || exit 1

say "== build apps on target (aarch64) =="
run "set -eu; cd '$R'; export PKG_CONFIG_PATH=/usr/lib64/pkgconfig:\${PKG_CONFIG_PATH:-}
  CF='-O2 -std=gnu11 -Wall -Wextra -Wno-unused-parameter'
  for app in nuxel-dialer nuxel-messages nuxel-contacts; do
    gcc \$CF \$(pkg-config --cflags gtk4 libadwaita-1 json-glib-1.0) -I shell/nuxel-phone-data \
      -o shell/\$app shell/\$app.c shell/nuxel-phone-data/nuxel-phone-data.c \
      shell/nuxel-phone-data/nuxel-radio-client.c \$(pkg-config --libs gtk4 libadwaita-1 json-glib-1.0)
  done
  python3 -m py_compile bridge/security_provider.py
  node --check pwa/js/lockscreen-auth.js 2>/dev/null || true
  echo built-ok"

if [ "$APPLY" -ne 1 ]; then
  say "dry run complete ($R). Re-run with --apply to install."
  exit 0
fi

say "== backup =="
run "set -e; mkdir -p '$B'
  for f in /usr/bin/nuxel-dialer /usr/bin/nuxel-messages /usr/bin/nuxel-contacts \
           '$LIB'/security_provider.py \
           '$PWA'/index.html '$PWA'/js/lockscreen-auth.js '$PWA'/js/lockscreen.js \
           '$PWA'/js/security-lock.js '$PWA'/js/app.js '$PWA'/js/qs.js \
           '$PWA'/js/status-bar.js '$PWA'/css/status-bar.css; do
    [ -e \"\$f\" ] && cp -a \"\$f\" '$B'/ || true
  done
  echo '$B' > /run/nuxel-lockfix-backup-dir; ls -1 '$B'"

say "== install =="
run "set -eu; cd '$R'
  install -m 0755 shell/nuxel-dialer /usr/bin/nuxel-dialer
  install -m 0755 shell/nuxel-messages /usr/bin/nuxel-messages
  install -m 0755 shell/nuxel-contacts /usr/bin/nuxel-contacts
  install -m 0644 bridge/security_provider.py '$LIB/security_provider.py'
  install -m 0644 pwa/js/lockscreen-auth.js '$PWA/js/lockscreen-auth.js'
  install -m 0644 pwa/js/lockscreen.js '$PWA/js/lockscreen.js'
  install -m 0644 pwa/js/security-lock.js '$PWA/js/security-lock.js'
  install -m 0644 pwa/js/app.js '$PWA/js/app.js'
  install -m 0644 pwa/js/qs.js '$PWA/js/qs.js'
  install -m 0644 pwa/js/status-bar.js '$PWA/js/status-bar.js'
  install -m 0644 pwa/css/status-bar.css '$PWA/css/status-bar.css'
  install -m 0644 pwa/index.html '$PWA/index.html'
  echo installed"

say "== restart bridge + close the three apps (relaunched by the launcher) =="
run "systemctl restart nuxel-http-bridge; sleep 2; systemctl is-active nuxel-http-bridge | tr '\n' ' '; echo
  for u in \$(systemctl list-units --no-legend 'nuxel-app-nuxel-dialer-*' 'nuxel-app-nuxel-messages-*' 'nuxel-app-nuxel-contacts-*' 2>/dev/null | awk '{print \$1}'); do systemctl stop \"\$u\" 2>/dev/null; done
  pkill -f '/usr/bin/nuxel-dialer' 2>/dev/null; pkill -f '/usr/bin/nuxel-messages' 2>/dev/null; pkill -f '/usr/bin/nuxel-contacts' 2>/dev/null; true"

say "== health =="
run "python3 - <<'PY'
import sys; sys.path.insert(0, '$LIB')
import security_provider as sp
st = sp.get_provider().status()
print('mode=%s pin_fallback_set=%s pattern_set=%s locked=%s' % (
    st.get('mode'), st.get('pin_fallback_set'), st.get('pattern_set'), st.get('locked')))
PY
  grep -c 'nuxel_shell_bar_new\|shell_clock' /usr/bin/nuxel-dialer >/dev/null 2>&1 && echo 'dialer: bar-symbols-present(unexpected)' || echo 'dialer: no second-bar symbols'
  grep -o 'lockfix1200' /usr/share/nuxel/pwa/nuxel-home/index.html | head -1"
say "rollback: files are in $B; copy back, restart nuxel-http-bridge."

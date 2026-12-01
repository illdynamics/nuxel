#!/bin/sh
# Run the native phone-app regressions ON the handset (Wayland + GTK4 present).
# The dialer test opens a short window; it never calls, never sends, never
# touches radio state.  Usage: tests/native-apps/run-on-device.sh [root@HOST]
set -u
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
HOST="${1:-root@10.11.12.99}"
KEY="${SSH_KEY:-$HOME/.ssh/wicked_wqn_id_rsa}"
SSH="ssh -i $KEY -o StrictHostKeyChecking=no -o BatchMode=yes $HOST"
R=/tmp/nuxel-native-tests-$$
$SSH "mkdir -p $R" || exit 1
scp -q -i "$KEY" -o StrictHostKeyChecking=no \
  "$ROOT/shell/nuxel-shell/nuxel-phone-data/nuxel-phone-data.c" \
  "$ROOT/shell/nuxel-shell/nuxel-phone-data/nuxel-phone-data.h" \
  "$ROOT/tests/native-apps/test_contacts_save.c" \
  "$ROOT/tests/native-apps/test_messages_send_gate.c" \
  "$ROOT/tests/native-apps/test_dialer_keypad.c" "$HOST:$R/" || exit 1
$SSH "set -e; cd $R
  CFLAGS='-O1 -std=gnu11 -Wall -Wextra -Wno-unused-parameter'
  gcc \$CFLAGS -I. -D_GNU_SOURCE test_contacts_save.c nuxel-phone-data.c -o contacts_save
  gcc \$CFLAGS -I. test_messages_send_gate.c nuxel-phone-data.c -o send_gate
  gcc \$CFLAGS \$(pkg-config --cflags gtk4) test_dialer_keypad.c -o dialer_keypad \$(pkg-config --libs gtk4)
  ./contacts_save; c=\$?
  ./send_gate; s=\$?
  XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-0 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus \
    timeout 20 ./dialer_keypad; d=\$?
  echo \"result: contacts_save=\$c send_gate=\$s dialer_keypad=\$d\"
  [ \$c -eq 0 ] && [ \$s -eq 0 ] && [ \$d -eq 0 ]"

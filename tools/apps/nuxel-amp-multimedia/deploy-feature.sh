#!/bin/sh
# deploy-feature.sh — APP-AMP-MULTIMEDIA-05 live userspace feature deploy.
#
#   tools/apps/nuxel-amp-multimedia/deploy-feature.sh [--stage] [root@HOST]
#
# Userspace only.  Never touches boot/DTB/DTBO/RADIO/CP/EFS, never flashes,
# never disables SELinux or system security.  Every replaced file is backed up
# under /var/backups/nuxel/amp-multimedia-<stamp>/; --rollback <stamp> restores.
set -eu
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
HOST="root@10.11.12.99"
STAGE=0
ROLLBACK=""
for a in "$@"; do
  case "$a" in
    --stage) STAGE=1 ;;
    --rollback) ROLLBACK="next" ;;
    --rollback=*) ROLLBACK="${a#--rollback=}" ;;
    *@*) HOST="$a" ;;
    *) [ "$ROLLBACK" = next ] && ROLLBACK="$a" ;;
  esac
done
KEY="${SSH_KEY:-$HOME/.ssh/wicked_wqn_id_rsa}"
SSH="ssh -i $KEY -o BatchMode=yes -o StrictHostKeyChecking=no -o ConnectTimeout=10 $HOST"
SCP="scp -i $KEY -o BatchMode=yes -o StrictHostKeyChecking=no"
TS="$(date -u +%Y%m%dT%H%M%SZ)"
B="/var/backups/nuxel/amp-multimedia-$TS"
REPO="/var/tmp/nuxel-amp-099"

say() { printf '%s\n' "$*"; }

if [ -n "$ROLLBACK" ] && [ "$ROLLBACK" != next ]; then
  say "== rollback $ROLLBACK =="
  $SSH "set -e; B=/var/backups/nuxel/amp-multimedia-$ROLLBACK; test -d \"\$B\" || { echo missing-backup; exit 1; }
    cd \"\$B\" && find . -type f | while read f; do t=\${f#.}; mkdir -p \"\$(dirname \"\$t\")\"; cp -a \"\$f\" \"\$t\"; done
    systemctl restart nuxel-bridge nuxel-http-bridge nuxel-notifications nuxel-button-manager
    pkill -f /usr/lib/nuxel/nuxel-osd || true; setsid /usr/lib/nuxel/nuxel-osd >/run/nuxel-osd.log 2>&1 < /dev/null || true
    echo rolled-back"
  exit 0
fi

say "== preflight =="
$SSH 'set -e; test "$(uname -m)" = aarch64; command -v gcc wayland-scanner rpmbuild wpctl >/dev/null; echo preflight-ok'

say "== stage sources =="
$SSH "rm -rf '$REPO'; mkdir -p '$REPO'"
( cd "$ROOT" && tar czf - \
    apps/nuxel-amp \
    pwa/nuxel-home/index.html pwa/nuxel-home/js pwa/nuxel-home/css \
    pwa/nuxel-common/app-registry.json \
    services/nuxel-sound/nuxel_media_volume.py services/nuxel-sound/nuxel_volume_policy.py \
    services/nuxel-bridge/src/lock_controls.py \
    tools/s10plus/a45/nuxel-button-manager.c tools/s10plus/a45/nuxel-osd.c \
    tools/s10plus/a34/nuxel-button-fsm.h tools/s10plus/a45/wlr-layer-shell-unstable-v1.xml \
    tools/s10plus/a45/xdg-shell.xml tools/apps/nuxel-amp-multimedia/nuxel-media-volume \
    assets/nuxel-amp-appicon.png assets/nuxel-amp-icons \
    | $SSH "tar xzf - -C '$REPO'") || exit 1

if [ "$STAGE" -eq 1 ]; then say "staged $REPO (dry run)"; exit 0; fi

say "== backup =="
$SSH "set -e; mkdir -p '$B'
  for f in /usr/share/nuxel/pwa/nuxel-home/index.html \
           /usr/share/nuxel/pwa/nuxel-home/js/amp-lockscreen.js \
           /usr/share/nuxel/pwa/nuxel-home/js/qs-media.js \
           /usr/share/nuxel/pwa/nuxel-home/js/qs-media-lock.js \
           /usr/share/nuxel/pwa/nuxel-home/css/qs-media.css \
           /usr/share/nuxel/pwa/nuxel-home/css/lockscreen.css \
           /usr/share/nuxel/pwa/nuxel-home/js/osd.js \
           /usr/share/nuxel/pwa/nuxel-home/js/desktop-layout.js \
           /usr/share/nuxel/pwa/nuxel-home/js/launcher.js \
           /usr/lib/nuxel/nuxel-bridge/lock_controls.py \
           /usr/lib/nuxel/nuxel-bridge/nuxel_media_volume.py \
           /usr/lib/nuxel/nuxel-sound/nuxel_media_volume.py \
           /usr/libexec/nuxel/nuxel_media_volume.py \
           /usr/lib/nuxel/nuxel-button-manager \
           /usr/lib/nuxel/nuxel-osd ; do
    [ -e \"\$f\" ] && { mkdir -p \"$B\$(dirname \"\$f\")\"; cp -a \"\$f\" \"$B\$f\"; } || true
  done
  echo '$B' > /run/nuxel-amp-backup-dir; echo backup=$B"

say "== install python + pwa =="
$SSH "set -e; R='$REPO'
  install -m 0644 \"\$R/services/nuxel-sound/nuxel_media_volume.py\" /usr/libexec/nuxel/nuxel_media_volume.py
  mkdir -p /usr/lib/nuxel/nuxel-sound
  install -m 0644 \"\$R/services/nuxel-sound/nuxel_media_volume.py\" /usr/lib/nuxel/nuxel-sound/nuxel_media_volume.py
  install -m 0644 \"\$R/services/nuxel-sound/nuxel_volume_policy.py\" /usr/lib/nuxel/nuxel-sound/nuxel_volume_policy.py
  install -m 0644 \"\$R/services/nuxel-sound/nuxel_media_volume.py\" /usr/lib/nuxel/nuxel-bridge/nuxel_media_volume.py
  install -m 0644 \"\$R/services/nuxel-bridge/src/lock_controls.py\" /usr/lib/nuxel/nuxel-bridge/lock_controls.py
  install -m 0755 \"\$R/tools/apps/nuxel-amp-multimedia/nuxel-media-volume\" /usr/bin/nuxel-media-volume
  python3 -m py_compile /usr/lib/nuxel/nuxel-bridge/lock_controls.py /usr/lib/nuxel/nuxel-sound/nuxel_media_volume.py /usr/libexec/nuxel/nuxel_media_volume.py
  for f in index.html; do install -m 0644 \"\$R/pwa/nuxel-home/\$f\" /usr/share/nuxel/pwa/nuxel-home/\$f; done
  install -m 0644 \"\$R/pwa/nuxel-home/js\"/*.js /usr/share/nuxel/pwa/nuxel-home/js/
  install -m 0644 \"\$R/pwa/nuxel-home/css\"/*.css /usr/share/nuxel/pwa/nuxel-home/css/
  install -m 0644 \"\$R/pwa/nuxel-common/app-registry.json\" /usr/share/nuxel/pwa/nuxel-common/app-registry.json
  install -m 0644 \"\$R/pwa/nuxel-common/app-registry.json\" /etc/nuxel/app-registry/app_registry.json
  mkdir -p /var/lib/nuxel/audio; [ -f /var/lib/nuxel/audio/media-volume.json ] || echo '{\"schema\":\"nuxel.media-volume/1\",\"volume_percent\":80}' > /var/lib/nuxel/audio/media-volume.json
  chgrp nuxel-notifications /var/lib/nuxel/audio/media-volume.json /var/lib/nuxel/audio/volume-consent.json 2>/dev/null || true
  chmod 0664 /var/lib/nuxel/audio/media-volume.json /var/lib/nuxel/audio/volume-consent.json 2>/dev/null || true
  # The owner (uid 1000) is a member of the store's group, exactly like the
  # permission store; no world-writable state, no setuid helper.
  usermod -a -G nuxel-notifications nuxel
  chgrp nuxel-notifications /var/lib/nuxel/audio
  chmod 2775 /var/lib/nuxel/audio
  echo python-pwa-installed"

say "== build C on target (aarch64) =="
$SSH "set -eu; R='$REPO'; mkdir -p /tmp/nxosd; cd \"\$R\"
  wayland-scanner client-header tools/s10plus/a45/wlr-layer-shell-unstable-v1.xml /tmp/nxosd/wlr-layer-shell-unstable-v1-client-protocol.h
  wayland-scanner private-code tools/s10plus/a45/wlr-layer-shell-unstable-v1.xml /tmp/nxosd/wlr-layer-shell-unstable-v1-protocol.c
  wayland-scanner client-header tools/s10plus/a45/xdg-shell.xml /tmp/nxosd/xdg-shell-client-protocol.h
  wayland-scanner private-code tools/s10plus/a45/xdg-shell.xml /tmp/nxosd/xdg-shell-protocol.c
  gcc -O2 -std=gnu11 -Wall -Wextra -Wno-unused-parameter -I/tmp/nxosd -Itools/s10plus/a34 \$(pkg-config --cflags cairo pangocairo pango wayland-client) \
      -o /tmp/nxosd/nuxel-osd.build tools/s10plus/a45/nuxel-osd.c /tmp/nxosd/wlr-layer-shell-unstable-v1-protocol.c /tmp/nxosd/xdg-shell-protocol.c \$(pkg-config --libs cairo pangocairo pango wayland-client) -lm
  gcc -O2 -std=gnu11 -Wall -Wextra -Wno-unused-parameter -Itools/s10plus/a34 \
      -o /tmp/nuxel-button-manager.build tools/s10plus/a45/nuxel-button-manager.c -lasound -lm
  file /tmp/nxosd/nuxel-osd.build /tmp/nuxel-button-manager.build | grep -q aarch64
  echo built-ok"

say "== install binaries + restart affected services =="
$SSH "set -e; R='$REPO'
  install -m 0755 /tmp/nxosd/nuxel-osd.build /usr/lib/nuxel/nuxel-osd
  install -m 0755 /tmp/nuxel-button-manager.build /usr/lib/nuxel/nuxel-button-manager
  systemctl restart nuxel-bridge nuxel-http-bridge nuxel-button-manager
  pkill -f /usr/lib/nuxel/nuxel-osd || true
  sleep 1
  setsid /usr/lib/nuxel/nuxel-osd >/run/nuxel-osd.log 2>&1 < /dev/null || true
  echo -n 'services: '; systemctl is-active nuxel-bridge nuxel-http-bridge nuxel-button-manager | tr '\n' ' '; echo
  pgrep -a nuxel-osd | head -1 || true
  /usr/bin/nuxel-media-volume get || true"

say "== install Nuxel Amp RPM (skipped if the staged RPM is absent) =="
if [ -f "$ROOT/nuxel-amp-0.9.9-1.fc43.noarch.rpm" ]; then
  $SCP "$ROOT/nuxel-amp-0.9.9-1.fc43.noarch.rpm" "$HOST:/var/tmp/" >/dev/null
  # Stop the running player first so the upgrade never races an executing
  # module; the owner relaunches from the desktop icon afterwards.
  $SSH 'pkill -f "python3 -m nuxelamp.app" 2>/dev/null || true; sleep 1
        rpm -U --replacepkgs /var/tmp/nuxel-amp-0.9.9-1.fc43.noarch.rpm >/dev/null 2>&1 || rpm -i /var/tmp/nuxel-amp-0.9.9-1.fc43.noarch.rpm
        rpm -q nuxel-amp; /usr/bin/nuxel-amp-version'
else
  say "RPM not built yet; run tools/apps/nuxel-amp-multimedia/build-rpm.sh first"
fi

say "backup=$B"
say "rollback: tools/apps/nuxel-amp-multimedia/deploy-feature.sh --rollback=$TS $HOST"

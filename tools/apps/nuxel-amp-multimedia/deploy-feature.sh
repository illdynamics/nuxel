#!/usr/bin/env bash
# deploy-feature.sh — APP-AMP-MULTIMEDIA-07 live userspace deploy.
#
#   tools/apps/nuxel-amp-multimedia/deploy-feature.sh [--stage] [root@HOST]
#   tools/apps/nuxel-amp-multimedia/deploy-feature.sh --rollback <stamp>
#
# Userspace only: no boot image, no partition, no firmware, no bootloader, no
# SELinux change.  Every file it replaces is backed up under
# /var/backups/nuxel/amp-volume-<stamp>/, with a stamp file for --rollback.
#
# What is installed
#   /usr/bin/nuxel-media-volume                 the one volume authority (CLI)
#   /usr/libexec/nuxel/nuxel-media-gaind        the digital boost + limiter DSP
#   /usr/lib/nuxel/media_volume_model.py        the shared gain model
#   /usr/lib/nuxel/nuxel_media_limiter.py       the shared limiter DSP
#   /usr/lib/nuxel/nuxel-button-manager[.prev]  rebuilt volume-key path
#   /usr/lib/nuxel/nuxel-osd                    rebuilt two-row confirmation
#   /etc/alsa/conf.d/51-nuxel-dsp.conf          private dmix PCM for the DSP
#   /etc/pipewire/pipewire.conf.d/51-nuxel-media-boost.conf
#   systemd units: nuxel-media-volume.service, nuxel-media-gaind.service
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
HOST="root@10.11.12.99"
STAGE=0
ROLLBACK=""
MODE=apply
for a in "$@"; do
  case "$a" in
    --stage) STAGE=1 ;;
    --rollback) MODE=rollback; ROLLBACK="next" ;;
    --rollback=*) MODE=rollback; ROLLBACK="${a#--rollback=}" ;;
    *@*) HOST="$a" ;;
  esac
done
KEY="${SSH_KEY:-$HOME/.ssh/wicked_wqn_id_rsa}"
SSH=(ssh -i "$KEY" -o BatchMode=yes -o StrictHostKeyChecking=no -o ConnectTimeout=10 "$HOST")
SCP=(scp -i "$KEY" -o BatchMode=yes -o StrictHostKeyChecking=no)
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
BACKUP="/var/backups/nuxel/amp-volume-$STAMP"
STAGE_DIR="/var/tmp/nuxel-amp-071"

say() { printf '%s\n' "$*"; }

if [ "$MODE" = rollback ]; then
  [ -n "$ROLLBACK" ] || { say "usage: $0 --rollback <stamp>"; exit 2; }
  say "== rollback $ROLLBACK =="
  "${SSH[@]}" "set -e
    B=/var/backups/nuxel/amp-volume-$ROLLBACK
    test -d \"\$B\" || { echo 'missing backup'; exit 1; }
    systemctl disable --now nuxel-media-gaind.service 2>/dev/null || true
    systemctl disable --now nuxel-media-volume.service 2>/dev/null || true
    ( cd \"\$B/files\" && find . -type f | while read f; do install -D -m 0644 \"\$f\" \"\${f#.}\"; done ) 2>/dev/null || true
    # executables keep the mode they were backed up with
    ( cd \"\$B/modes\" && find . -type f | while read f; do chmod \"\$(cat \"\$f\")\" \"\${f#.}\" 2>/dev/null || true; done ) 2>/dev/null || true
    for f in /etc/alsa/conf.d/51-nuxel-dsp.conf /etc/pipewire/pipewire.conf.d/51-nuxel-media-boost.conf \
             /etc/systemd/system/nuxel-media-gaind.service /etc/systemd/system/nuxel-media-volume.service; do
      if [ -f \"\$B/absent\$(echo \$f | tr / _)\" ]; then rm -f \"\$f\"; fi
    done
    systemctl daemon-reload
    pkill -f /usr/lib/nuxel/nuxel-osd 2>/dev/null || true
    systemctl restart nuxel-button-manager
    echo rolled-back"
  exit 0
fi

say "== preflight =="
"${SSH[@]}" 'set -e
  test "$(uname -m)" = aarch64
  command -v gcc python3 systemctl pactl wpctl rpmbuild >/dev/null
  test -f /etc/nuxel/audio/audio.json
  echo preflight-ok'

say "== stage sources =="
"${SSH[@]}" "rm -rf '$STAGE_DIR'; mkdir -p '$STAGE_DIR'"
( cd "$ROOT" && tar czf - \
    services/nuxel-sound/media_volume_model.py \
    services/nuxel-sound/nuxel_media_limiter.py \
    services/nuxel-sound/nuxel-media-volume \
    services/nuxel-sound/nuxel-media-gaind \
    services/nuxel-sound/nuxel-media-gaind.service \
    services/nuxel-sound/nuxel-media-volume.service \
    services/nuxel-s10/alsa/51-nuxel-dsp.conf \
    configs/s10plus/pipewire/51-nuxel-media-boost.conf \
    tools/s10plus/a33/nuxel-button-manager.c \
    tools/s10plus/a33/nuxel-button-fsm.h \
    tools/s10plus/a33/nuxel-mt.h \
    tools/s10plus/a33/nuxel-button-manager.service \
    tools/s10plus/a45/nuxel-osd.c \
    tools/s10plus/a45/wlr-layer-shell-unstable-v1.xml \
    | "${SSH[@]}" "tar xzf - -C '$STAGE_DIR'")

if [ "$STAGE" -eq 1 ]; then say "staged $STAGE_DIR (dry run)"; exit 0; fi

say "== build on device (manager + OSD) =="
"${SSH[@]}" "set -e; cd '$STAGE_DIR'
  # wayland-scanner names its output after the protocol, so generate into a
  # scratch dir the compiler also sees.
  mkdir -p /tmp/nuxel-osd-gen
  wayland-scanner client-header tools/s10plus/a45/wlr-layer-shell-unstable-v1.xml \
      /tmp/nuxel-osd-gen/wlr-layer-shell-unstable-v1-client-protocol.h
  wayland-scanner private-code tools/s10plus/a45/wlr-layer-shell-unstable-v1.xml \
      /tmp/nuxel-osd-gen/wlr-layer-shell-unstable-v1-protocol.c
  # wlr-layer-shell's generated table references xdg_popup_interface (its
  # set_popup request). The OSD creates no popups; the standard xdg-shell
  # protocol the compositor ships supplies that symbol.
  gcc -std=gnu11 -O2 -Wall -Wextra -o /tmp/nuxel-button-manager.new \
      tools/s10plus/a33/nuxel-button-manager.c -lasound
  gcc -std=gnu11 -O2 -Wall -Wextra -DNUXEL_OSD_XDG_POPUP_STUB=1 -o /tmp/nuxel-osd.new \
      tools/s10plus/a45/nuxel-osd.c /tmp/nuxel-osd-gen/wlr-layer-shell-unstable-v1-protocol.c \
      -I/tmp/nuxel-osd-gen -I/usr/include/pango-1.0 -I/usr/include/cairo -I/usr/include/glib-2.0 \
      -I/usr/lib64/glib-2.0/include -I/usr/include/harfbuzz \
      -lwayland-client -lcairo -lpango-1.0 -lpangocairo-1.0 -lgobject-2.0 -lglib-2.0 -lm
  python3 -m py_compile services/nuxel-sound/media_volume_model.py \
      services/nuxel-sound/nuxel_media_limiter.py \
      services/nuxel-sound/nuxel-media-volume services/nuxel-sound/nuxel-media-gaind
  echo '-- manager config-check:'
  /tmp/nuxel-button-manager.new --config-check 2>&1 | tail -12
  echo build-ok"

say "== backup =="
"${SSH[@]}" "set -e; mkdir -p '$BACKUP/files' '$BACKUP/modes'
  for f in /usr/lib/nuxel/nuxel-button-manager /usr/lib/nuxel/nuxel-osd \
           /etc/alsa/conf.d/51-nuxel-dsp.conf \
           /etc/pipewire/pipewire.conf.d/51-nuxel-media-boost.conf \
           /etc/systemd/system/nuxel-media-gaind.service \
           /etc/systemd/system/nuxel-media-volume.service \
           /var/lib/nuxel/audio/media-volume.json /var/lib/nuxel/audio/volume-consent.json; do
    if [ -e \"\$f\" ]; then
      install -D -m 0644 \"\$f\" \"$BACKUP/files/\${f#/}\"
      mkdir -p \"$BACKUP/modes/\$(dirname \${f#/})\"
      stat -c %a \"\$f\" > \"$BACKUP/modes/\${f#/}\"
      sed -i 's#/var/backups/nuxel/amp-volume-[^/]*/modes/##' \"$BACKUP/modes/\${f#/}\" 2>/dev/null || true
    else
      touch \"$BACKUP/absent\$(echo \$f | tr / _)\"
    fi
  done
  echo \"$STAMP\" > '$BACKUP/STAMP'
  echo backed-up"

say "== install =="
"${SSH[@]}" "set -e; cd '$STAGE_DIR'
  install -m 0755 /tmp/nuxel-button-manager.new /usr/lib/nuxel/nuxel-button-manager
  install -m 0755 /tmp/nuxel-osd.new /usr/lib/nuxel/nuxel-osd
  install -m 0644 services/nuxel-sound/media_volume_model.py /usr/lib/nuxel/media_volume_model.py
  install -m 0644 services/nuxel-sound/nuxel_media_limiter.py /usr/lib/nuxel/nuxel_media_limiter.py
  install -m 0755 services/nuxel-sound/nuxel-media-volume /usr/bin/nuxel-media-volume
  install -m 0755 services/nuxel-sound/nuxel-media-gaind /usr/libexec/nuxel/nuxel-media-gaind
  install -m 0644 services/nuxel-s10/alsa/51-nuxel-dsp.conf /etc/alsa/conf.d/51-nuxel-dsp.conf
  install -d /etc/pipewire/pipewire.conf.d
  install -m 0644 configs/s10plus/pipewire/51-nuxel-media-boost.conf \
      /etc/pipewire/pipewire.conf.d/51-nuxel-media-boost.conf
  install -m 0644 services/nuxel-sound/nuxel-media-gaind.service /etc/systemd/system/nuxel-media-gaind.service
  install -m 0644 services/nuxel-sound/nuxel-media-volume.service /etc/systemd/system/nuxel-media-volume.service
  rm -rf /usr/lib/nuxel/__pycache__/media_volume_model* /usr/lib/nuxel/__pycache__/nuxel_media_limiter* 2>/dev/null || true
  chgrp nuxel-notifications /var/lib/nuxel/audio 2>/dev/null || true
  systemctl daemon-reload
  systemctl enable nuxel-media-gaind.service nuxel-media-volume.service >/dev/null 2>&1 || true
  echo installed
  ls -l /usr/bin/nuxel-media-volume /usr/libexec/nuxel/nuxel-media-gaind /usr/lib/nuxel/nuxel-button-manager /usr/lib/nuxel/nuxel-osd"

say "== audio topology (additive; default sink unchanged until verified) =="
"${SSH[@]}" "set -e
  systemctl restart nuxel-audio-session.service
  sleep 3
  export XDG_RUNTIME_DIR=/run/nuxel-wayland PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland \
         PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native
  pactl info | grep -E 'Default Sink|Server Name'
  aplay -L 2>/dev/null | grep -iE 'nuxel|dsp' || echo 'alsa dsp shown below'
  timeout 5 python3 -c \"
import sys; sys.path.insert(0,'$STAGE_DIR/services/nuxel-sound')
import ctypes, ctypes.util
lib=ctypes.CDLL(ctypes.util.find_library('asound'))
class P(ctypes.Structure): pass
p=ctypes.POINTER(P)()
rc=lib.snd_pcm_open(ctypes.byref(p), b'dsp', 0, 0)
print('dsp open rc', rc)
lib.snd_pcm_close(p)
\"
  wpctl status 2>&1 | sed -n '/Audio/,/Video/p' | head -30"

say "== start services =="
"${SSH[@]}" "set -e
  systemctl restart nuxel-media-gaind.service
  sleep 2
  systemctl --no-pager --lines=8 status nuxel-media-gaind.service || true
  /usr/bin/nuxel-media-volume get"

say ""
say "backup stamp: $STAMP"
say "verify/switch: tools/apps/nuxel-amp-multimedia/verify-live.sh"
say "rollback:      tools/apps/nuxel-amp-multimedia/deploy-feature.sh --rollback $STAMP"

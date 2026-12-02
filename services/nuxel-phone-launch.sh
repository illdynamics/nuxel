#!/bin/sh
# Wake the Phone app as the Nuxel session user (the incoming-call watcher
# calls this via systemd; it is the same launch path the Home launcher uses).
exec systemd-run --uid=1000 --gid=1000 --collect \
  --unit=nuxel-app-nuxel-dialer \
  --property=TimeoutStopSec=2s --property=SupplementaryGroups=audio \
  --setenv=XDG_RUNTIME_DIR=/run/nuxel-wayland \
  --setenv=WAYLAND_DISPLAY=wayland-0 \
  --setenv=XDG_SESSION_TYPE=wayland \
  --setenv=XDG_CURRENT_DESKTOP=Nuxel \
  --setenv=GDK_BACKEND=wayland \
  --setenv=GTK_THEME=Adwaita:dark \
  --setenv=GSETTINGS_BACKEND=dconf \
  --setenv=DBUS_SESSION_BUS_ADDRESS=unix:path=/run/nuxel-wayland/bus \
  --setenv=PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native \
  --setenv=PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland \
  --setenv=HOME=/home/nuxel \
  --setenv=XDG_DATA_HOME=/home/nuxel/.local/share \
  --setenv=PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
  /usr/bin/nuxel-dialer

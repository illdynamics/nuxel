#!/bin/bash
# launch Snapshot directly via systemd-run replicating pwa-host's transient unit (rec4 cmdline verbatim)
TS=$(date +%s%3N)
U="nuxel-app-snapshot-$TS.service"
systemd-run --unit="$U" --collect \
  --property=Environment=XDG_RUNTIME_DIR=/run/nuxel-wayland \
  --property=Environment=WAYLAND_DISPLAY=wayland-0 \
  --property=Environment=XDG_SESSION_TYPE=wayland \
  /usr/bin/flatpak run \
  --env=LIBGL_ALWAYS_SOFTWARE=1 \
  --env=GALLIUM_DRIVER=llvmpipe \
  --env=MESA_LOADER_DRIVER_OVERRIDE=llvmpipe \
  --env=GSK_RENDERER=cairo \
  --env=TMPDIR=/run/user/1000/app/org.gnome.Snapshot \
  --filesystem=/run/nuxel-wayland/pulse \
  --filesystem=/run/flatpak/pulse \
  --filesystem=/run/flatpak/pulse/native \
  --env=PULSE_SERVER=unix:/run/flatpak/pulse/native \
  --env=PULSE_CLIENTCONFIG=/run/flatpak/pulse/client.conf \
  --env=GDK_BACKEND=wayland \
  --env=QT_QPA_PLATFORM=wayland \
  --env=GTK_APPLICATION_PREFER_DARK_THEME=1 \
  --env=GTK_THEME=Adwaita:dark \
  org.gnome.Snapshot
echo "UNIT=$U"
sleep 6
systemctl is-active "$U"
systemctl list-units --type=service --all | grep snapshot | head -3
journalctl -u "$U" --no-pager 2>/dev/null | tail -12

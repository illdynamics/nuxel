#!/bin/sh
# Use the handset owner's Wayland session and the normal Chrome profile.
set -eu
[ "$(id -u)" = 1000 ] || { echo "Run in the UID 1000 session" >&2; exit 1; }
export XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-0
export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus
export XDG_SESSION_TYPE=wayland GDK_BACKEND=wayland LANG=C.UTF-8
exec /usr/bin/google-chrome-stable --ozone-platform=wayland --disable-gpu \
    --enable-features=WebRtcPipeWireCamera http://127.0.0.1:18743/

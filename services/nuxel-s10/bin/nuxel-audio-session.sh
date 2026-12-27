#!/bin/sh
# NUXEL-FIXTURE-MARKER
# Nuxel standalone audio session.  PipeWire/WirePlumber/PipeWire-Pulse run in
# their own systemd cgroup so the ABOX core-firmware reload can drop the ALSA
# runtime-PM reference without stopping the compositor or the launcher.
set -eu
RUNTIME=${XDG_RUNTIME_DIR:-/run/nuxel-wayland}
export XDG_RUNTIME_DIR="$RUNTIME"
export PIPEWIRE_RUNTIME_DIR="$RUNTIME"
export PULSE_SERVER="${PULSE_SERVER:-unix:$RUNTIME/pulse/native}"
export DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/1000/bus"
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

log() { printf '%s nuxel-audio-session: %s\n' "$(date -u +%FT%TZ)" "$*"; }

# The user session bus (/run/user/1000/bus) is created by nuxel-session.sh,
# which can run well after this unit starts (measured: bus created 16 s after
# WirePlumber started at cold boot on the S10+).  WirePlumber's support.dbus
# module loads once at startup; if the bus is not there yet the module -- and
# with it the portal-permissionstore the camera portal depends on -- fails to
# load for the whole session.  Wait long enough for the bus before starting
# PipeWire/WirePlumber; if it never appears keep the "not ready" log honest.
n=0
while [ ! -S /run/user/1000/bus ] && [ "$n" -lt 1200 ]; do n=$((n+1)); sleep 0.1; done
if [ -S /run/user/1000/bus ]; then
  log "user session bus present after $((n / 10))s"
else
  log "session bus not ready after 120s; continuing without it (camera portal access-control unavailable)"
fi

chgrp -R audio /dev/snd 2>/dev/null || true
chmod -R g+rw /dev/snd 2>/dev/null || true

# A84: the PipeWire core socket is created root-owned with mode 0750, and the
# runtime directory is root:nuxel 0750.  Only the root bridge could talk to
# native PipeWire; apps/Flatpaks/recorders running as the session user had to
# fall back to Pulse (or, with no native socket, failed to capture at all).
# Grant the session group (nuxel) the same access the Wayland socket already
# has: the directory is group-traversable, the socket group-rw.  The PA socket
# was already root:nuxel 0660; this only removes the asymmetry.
grant_session_socket() {
  [ -S "$RUNTIME/pipewire-0" ] || return 0
  # A POSIX ACL for exactly the session user, not a world/group bit: every
  # local app already runs as nuxel, and unprivileged processes must not get
  # the core socket.  The socket is then re-created on every PipeWire restart,
  # so callers re-assert this (see the watcher below).
  setfacl -m u:nuxel:rw "$RUNTIME/pipewire-0" 2>/dev/null || true
  [ -S "$RUNTIME/pipewire-0-manager" ] && setfacl -m u:nuxel:rw "$RUNTIME/pipewire-0-manager" 2>/dev/null || true
  setfacl -m u:nuxel:x "$RUNTIME" 2>/dev/null || true
  # Publish the standard runtime location already declared by native clients
  # and Flatpak manifests; keep the server's existing per-user socket ACL.
  if [ -d /run/user/1000 ] && [ ! -e /run/user/1000/pipewire-0 ] && [ ! -L /run/user/1000/pipewire-0 ]; then
    ln -s "$RUNTIME/pipewire-0" /run/user/1000/pipewire-0
  fi
  log "pipewire socket granted to the session user (ACL)"
}

# PipeWire recreates pipewire-0 when it restarts (the ABOX firmware reload does
# this at boot); watch for a new inode and re-apply the session ACL.
watch_session_socket() {
  last=""
  while :; do
    cur=$(stat -c '%i %U %a' "$RUNTIME/pipewire-0" 2>/dev/null || true)
    if [ -n "$cur" ] && [ "$cur" != "$last" ]; then
      grant_session_socket
      last=$cur
    fi
    sleep 5
  done
}

# Camera portal: PipeWire module-portal watches org.freedesktop.portal.Desktop on
# the session bus and tags the portal-owned PipeWire client with
# pipewire.access=portal so WirePlumber access-portal can re-grant the camera
# nodes after the portal hides them.  The portal lives on the USER session bus
# (/run/user/1000/bus), so connect PipeWire there (fall back to the compositor
# bus when the user bus has not come up yet).
if [ -S /run/user/1000/bus ]; then
  DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/1000/bus" pipewire >/run/nuxel-pipewire.out 2>&1 &
else
  pipewire >/run/nuxel-pipewire.out 2>&1 &
fi
PIPE_PID=$!

# A socket inode is created before the core accepts clients.  WirePlumber exits
# immediately with "Failed to connect to PipeWire" when it races that window.
# On 2026-11-07 this left the whole image without a default sink/source:
#   * nuxel-audio-route.sh could not set the default sink, so the route stayed
#     deferred and nuxel-soundd refused every cue;
#   * the button manager's wpctl readback failed and fell back to the 0..1 ALSA
#     fader, making volume keys jump only between 0% and 100%;
#   * Capture defaulted to the speaker monitor instead of the WDMA1 mic.
# Wait for the real core object before starting clients.
deadline=$(( $(date +%s) + 10 ))
core_ready=0
while [ "$(date +%s)" -lt "$deadline" ]; do
  if [ -S "$RUNTIME/pipewire-0" ] && \
     timeout -k 1 1 pw-cli info 0 2>/dev/null | grep -q 'PipeWire:Interface:Core'; then
    core_ready=1
    break
  fi
  sleep 0.1
done
if [ ! -S "$RUNTIME/pipewire-0" ]; then
  log "pipewire socket missing after 10s"
  kill "$PIPE_PID" 2>/dev/null || true
  exit 1
fi
grant_session_socket
watch_session_socket &
WATCH_PID=$!
if [ "$core_ready" -eq 1 ]; then
  log "pipewire core ready pid=$PIPE_PID"
else
  log "pipewire socket present but core not yet accepting clients; WirePlumber will retry"
fi

# WirePlumber owns the default-node metadata and session policy.  Keep it
# supervised: if PipeWire is restarted (the ABOX firmware reload does this at
# boot) WirePlumber exits and must reconnect, otherwise the default sink and
# source remain unpublished for the rest of the boot.
start_wireplumber() {
  # This supervisor must survive a WirePlumber crash: the script runs under
  # `set -e`, and a non-zero `wireplumber` exit inside the loop body would
  # otherwise kill the whole subshell after the first crash (the BlueZ SPA
  # teardown can abort libc on some exits), leaving the session with no
  # WirePlumber and therefore no default sink / no BlueZ A2DP endpoints.
  while :; do
    # Nuxel runs PipeWire/WirePlumber as a root systemwide session without a
    # graphical logind seat.  WirePlumber 0.5's default "main" profile enables
    # logind seat monitoring for the BlueZ monitor, which leaves the BlueZ SPA
    # monitor offline (seat0 is offline) and suppresses A2DP endpoint
    # registration.  The upstream main-systemwide profile disables only that
    # user-session dependency and keeps hardware.audio/hardware.bluetooth.
    rc=0
    # Camera portal: the portal permission store (devices/camera) lives on the
    # user session bus (/run/user/1000/bus) with xdg-desktop-portal.  Give
    # WirePlumber that bus so its portal-permissionstore module can look up
    # camera grants for portal-connected apps; fall back to the compositor bus.
    if [ -S /run/user/1000/bus ]; then
      DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/1000/bus" wireplumber -p main-systemwide >>/run/nuxel-wireplumber.out 2>&1 || rc=$?
    else
      wireplumber -p main-systemwide >>/run/nuxel-wireplumber.out 2>&1 || rc=$?
    fi
    log "wireplumber exited rc=$rc; restarting in 1s"
    sleep 1
  done
}
start_wireplumber &
WIRE_PID=$!

# Pulse compatibility is a separate PipeWire client.  Start it after the core
# is reachable; it will publish the same default sink/source that WirePlumber
# selects.
pipewire-pulse >/run/nuxel-pipewire-pulse.out 2>&1 &

# NUXEL (owner: "apps do not see the microphone"): the audio server runs as
# root in the compositor runtime.  Its pulse/ directory and socket are created
# 0700 root:root, which makes them unreachable for every app that runs as the
# unprivileged session user (all Flatpaks incl. Ferdium/ZapZap/Teams, Signal,
# Firefox, ...) - the mic worked as root and every app got "Connection
# refused".  Publish the socket read/write for the nuxel group and expose it
# at the standard per-user path.  Re-assert continuously: PulseAudio/PipeWire
# may recreate the directory after a restart.
(
  while [ -d /run/nuxel-wayland ]; do
    if [ -d /run/nuxel-wayland/pulse ]; then
      chgrp nuxel /run/nuxel-wayland/pulse 2>/dev/null || true
      chmod 0750 /run/nuxel-wayland/pulse 2>/dev/null || true
      # A self-referencing "native" link (created by an earlier helper that
      # followed its own link) makes PulseAudio/PipeWire fail permanently with
      # ELOOP, so clear it on every pass.
      if [ -L /run/nuxel-wayland/pulse/native ]; then
        rm -f /run/nuxel-wayland/pulse/native 2>/dev/null
      fi
      if [ -S /run/nuxel-wayland/pulse/native ]; then
        chgrp nuxel /run/nuxel-wayland/pulse/native 2>/dev/null || true
        chmod 0770 /run/nuxel-wayland/pulse/native 2>/dev/null || true
        # The Flatpak relay publishes the sandbox-visible Pulse protocol slot
        # at /run/user/0/pulse (host view is the sandbox's private runtime
        # dir).  The relay recreates that directory 0750 root:root, which the
        # sandboxed uid 1000 cannot traverse -> every app got "Connection
        # refused" and no microphone.  Keep the directory traversable and the
        # socket itself read/write for the session user.
        if [ -d /run/user/0/pulse ]; then
          chmod 0755 /run/user/0/pulse 2>/dev/null || true
        fi
        if [ -S /run/user/0/pulse/native ]; then
          chmod 0777 /run/user/0/pulse/native 2>/dev/null || true
        fi
        if [ -L /run/user/1000/pulse ]; then rm -f /run/user/1000/pulse 2>/dev/null; fi
        mkdir -p /run/user/1000/pulse 2>/dev/null || true
        chown nuxel:nuxel /run/user/1000/pulse 2>/dev/null || true
        chmod 0750 /run/user/1000/pulse 2>/dev/null || true
        rm -f /run/user/1000/pulse/native 2>/dev/null
        ln -s /run/nuxel-wayland/pulse/native /run/user/1000/pulse/native 2>/dev/null || true
        chown -h nuxel:nuxel /run/user/1000/pulse/native 2>/dev/null || true
      fi
    fi
    sleep 2
  done
) &
PULSE_PID=$!

# systemd stops this unit before the ABOX core-firmware reload and on every
# reboot.  PipeWire may ignore the first SIGTERM for several seconds; forward it
# explicitly and bound the wait so a stop is deterministic (not an 8 s timeout).
term() {
  trap - TERM INT
  kill -TERM "$WATCH_PID" "$PULSE_PID" "$WIRE_PID" "$PIPE_PID" 2>/dev/null || true
  pkill -TERM -x wireplumber 2>/dev/null || true
  n=0
  while [ "$n" -lt 30 ]; do
    kill -0 "$PIPE_PID" 2>/dev/null || break
    n=$((n+1)); sleep 0.1
  done
  kill -KILL "$PULSE_PID" "$WIRE_PID" "$PIPE_PID" 2>/dev/null || true
  pkill -KILL -x wireplumber 2>/dev/null || true
  wait 2>/dev/null || true
  exit 0
}
trap term TERM INT

wait "$PIPE_PID"

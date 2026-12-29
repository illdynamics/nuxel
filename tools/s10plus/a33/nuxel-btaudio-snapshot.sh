#!/bin/sh
# Read-only diagnostic snapshot. Run on the phone; output contains private device
# identifiers, so keep local and redact before publishing. Does not power/scan/pair.
set -eu
umask 077
if [ "$#" -ne 1 ]; then echo "Usage: $0 NEW_PRIVATE_OUTPUT_DIRECTORY" >&2; exit 2; fi
out=$1
mkdir -- "$out"
export XDG_RUNTIME_DIR=/run/nuxel-wayland
export PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland
export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/nuxel-wayland/bus
export PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native
capture() {
    name=$1; shift
    rc=0
    timeout -k 2 12 "$@" >"$out/$name.txt" 2>&1 || rc=$?
    printf '%s %s\n' "$name" "$rc" >>"$out/exit-codes.txt"
}
capture date date -u
capture kernel uname -a
capture services systemctl status nuxel-bluetooth.service bluetooth.service nuxel-audio-session.service --no-pager
capture units systemctl cat nuxel-bluetooth.service bluetooth.service nuxel-audio-session.service
capture rfkill rfkill list bluetooth
capture hci ls -l /sys/class/bluetooth
capture uart ls -l /dev/ttySAC1 /usr/lib/nuxel/nuxel-bluetooth-up /lib/firmware/BCM4375B1.hcd
capture btjournal journalctl -b -u bluetooth.service -u nuxel-bluetooth.service -n 150 --no-pager
capture adapter bluetoothctl show
capture devices bluetoothctl devices
capture paired bluetoothctl devices Paired
capture bluez-tree busctl --system --no-pager tree org.bluez
capture wpctl wpctl status
capture pw-dump pw-dump
capture cards pactl list cards
capture sinks pactl list sinks
capture streams pactl list sink-inputs
capture audiojournal journalctl -b -u nuxel-audio-session.service -n 100 --no-pager
capture wp-log tail -n 150 /run/nuxel-wireplumber.out
capture rpms rpm -q bluez bluez-deprecated pipewire pipewire-pulseaudio wireplumber pipewire-utils
printf 'Private read-only snapshot: %s\n' "$out"

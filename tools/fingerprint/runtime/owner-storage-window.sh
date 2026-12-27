#!/bin/sh
# Root-owned, bounded storage access for the owner's legitimate TA operation.
# No credentials, counter contents or authentication calls belong here.
set -eu
marker=/run/nuxel-fingerprint-owner-window.json
state=/run/nuxel-fingerprint-owner-window.pid
bind=/root/fp-ree-shim/rootfs/mnt/vendor/efs
close_window() {
  rm -f "$marker"
  if test -f "$state"; then
    ns_pid=$(cat "$state")
    if test -d "/proc/$ns_pid"; then
      nsenter -t "$ns_pid" -m --root --wd -- /usr/bin/mount -o remount,ro,bind,nosuid,nodev,noexec "$bind"
    fi
  fi
  sync -f /mnt/vendor/efs
  mount -o remount,ro,nosuid,nodev,noexec /mnt/vendor/efs
  rm -f "$state"
}
case "${1:-}" in
 close) close_window; exit ;;
 open) ;;
 *) exit 2 ;;
esac
[ "$(id -u)" = 0 ]
[ "$(findmnt -rn -M /mnt/vendor/efs -o SOURCE)" = /dev/sda3 ]
[ "$(pgrep -x tzdaemon | wc -l)" -eq 1 ]
tz_pid=$(pgrep -x tzdaemon)
[ "$(stat -c %d /mnt/vendor/efs)" = "$(stat -c %d /proc/$tz_pid/root/mnt/vendor/efs)" ]
ns_pid=$(ps -o ppid= -p "$tz_pid" | tr -d ' ')
umask 077
printf '%s\n' "$ns_pid" > "$state"
trap close_window EXIT
trap 'exit 1' HUP INT TERM
mount -o remount,rw,nosuid,nodev,noexec /mnt/vendor/efs
nsenter -t "$ns_pid" -m --root --wd -- /usr/bin/mount -o remount,rw,bind,nosuid,nodev,noexec "$bind"
# Marker is an operation gate, not a credential or authorization token.
python3 - <<'PY'
import json, os, time
p='/run/nuxel-fingerprint-owner-window.json'
fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'w') as f: json.dump({'expires_at':time.time()+540},f)
print('Owner storage window ready; automatic close in 600 seconds.',flush=True)
PY
sleep 600

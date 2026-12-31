#!/bin/sh
# Boot-persistent, fail-closed TEEGris runtime for the supported Nuxel
# fingerprint enrollment path. The daemon starts in a private mount namespace
# so EFS is bound READ-ONLY at the compatibility root; it is never remounted.
set -eu
# Refuse an underlying empty directory if the protected partition is not mounted.
[ "$(findmnt -rn -M /mnt/vendor/efs -o SOURCE)" = /dev/sda3 ]
R=/root/fp-ree-shim/rootfs
LOG="$R/data/log"
mkdir -p "$LOG"
: > "$LOG/propcore-runtime.log"
: > "$LOG/tzdaemon-runtime-stdout.log"
: > "$LOG/tzts-runtime.log"

# Only run this when there is a real /dev/tzdev and a supported firmware
# trustlet image. A missing prerequisite must leave the provider blocked.
[ -c /dev/tzdev ]
[ -r "$R/vendor/tee/00000000-0000-0000-0000-46494e474502" ]
[ -x "$R/vendor/bin/tzdaemon" ]
[ -x "$R/vendor/bin/tzts_daemon" ]
[ -x "$R/usr/bin/propcore" ]

# Private mount namespace: /dev /proc /sys /tmp are attached for the chroot;
# /mnt/vendor/efs is bound READ-ONLY and never written by this service.
unshare -m sh -c '
set -eu
R=/root/fp-ree-shim/rootfs
mount --make-rprivate /
mkdir -p "$R/dev/socket" "$R/proc" "$R/sys" "$R/tmp" "$R/mnt/vendor/efs"
mount --bind /dev "$R/dev"
mkdir -p "$R/dev/socket"
mount --bind /tmp "$R/dev/socket"
mount --bind /proc "$R/proc"
mount --bind /sys "$R/sys"
mount --bind /tmp "$R/tmp"
mount --bind /mnt/vendor/efs "$R/mnt/vendor/efs"
mount -o remount,ro,bind,nosuid,nodev,noexec "$R/mnt/vendor/efs"

# 1) property core (inside the isolated chroot)
chroot "$R" /lib/ld-linux-aarch64.so.1 --library-path /lib64:/lib:/usr/lib64:/usr/lib \
  /usr/bin/propcore </dev/null >>"$R/data/log/propcore-runtime.log" 2>&1 &
pp=$!
echo "$pp" > "$R/data/log/private-runtime.pid"

i=0
while [ "$i" -lt 100 ]; do
  grep -q "listening on" "$R/data/log/propcore-runtime.log" && break
  sleep 0.1
  i=$((i + 1))
done
grep -q "listening on" "$R/data/log/propcore-runtime.log"

# 2) trusted-storage relay: must report Ready before the driver loader starts
chroot "$R" /vendor/bin/tzdaemon --log=file --verbose=dbg </dev/null \
  >>"$R/data/log/tzdaemon-runtime-stdout.log" 2>&1 &
tp=$!

i=0
while [ "$i" -lt 120 ]; do
  grep -q "vendor.tzdaemon.*Ready" "$R/data/log/propcore-runtime.log" && break
  sleep 0.1
  i=$((i + 1))
done
grep -q "vendor.tzdaemon.*Ready" "$R/data/log/propcore-runtime.log"

# 3) secure-driver loader: loads the firmware drivers after trusted storage
chroot "$R" /vendor/bin/tzts_daemon </dev/null >>"$R/data/log/tzts-runtime.log" 2>&1 &
sp=$!

# Keep the namespace alive while its three daemons live. If any dies, exit so
# systemd restarts the complete ordered stack; never leave a partial stack.
while kill -0 "$pp" 2>/dev/null && kill -0 "$tp" 2>/dev/null && kill -0 "$sp" 2>/dev/null; do
  sleep 1
done
exit 1
'

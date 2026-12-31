#!/bin/sh
set -eu
R=/root/fp-ree-shim/rootfs
mkdir -p "$R/dev/socket" "$R/proc" "$R/sys" "$R/tmp" "$R/mnt/vendor/efs"
mount --bind /dev "$R/dev"
mkdir -p "$R/dev/socket"
mount --bind /tmp "$R/dev/socket"
mount --bind /proc "$R/proc"
mount --bind /sys "$R/sys"
mount --bind /tmp "$R/tmp"
mount --bind /mnt/vendor/efs "$R/mnt/vendor/efs"
mount -o remount,ro,bind,nosuid,nodev,noexec "$R/mnt/vendor/efs"
: > "$R/data/log/propcore-runtime.log"
: > "$R/data/log/tzdaemon-runtime-stdout.log"
: > "$R/data/log/tzts-runtime.log"
chroot "$R" /lib/ld-linux-aarch64.so.1 --library-path /lib64:/lib:/usr/lib64:/usr/lib /usr/bin/propcore </dev/null >>"$R/data/log/propcore-runtime.log" 2>&1 &
pp=$!
echo "$pp" > "$R/data/log/private-runtime.pid"
for i in $(seq 1 100); do grep -q 'listening on' "$R/data/log/propcore-runtime.log" && break; sleep 0.1; done
grep -q 'listening on' "$R/data/log/propcore-runtime.log"
chroot "$R" /vendor/bin/tzdaemon --log=file --verbose=dbg </dev/null >>"$R/data/log/tzdaemon-runtime-stdout.log" 2>&1 &
tp=$!
for i in $(seq 1 120); do grep -q 'vendor.tzdaemon.*Ready' "$R/data/log/propcore-runtime.log" && break; sleep 0.1; done
grep -q 'vendor.tzdaemon.*Ready' "$R/data/log/propcore-runtime.log"
chroot "$R" /vendor/bin/tzts_daemon </dev/null >>"$R/data/log/tzts-runtime.log" 2>&1 &
sp=$!
sleep 2
echo "ns_pid=$$ propcore=$pp tzdaemon=$tp tzts=$sp"
echo "efs=$(findmnt -no SOURCE,OPTIONS "$R/mnt/vendor/efs")"
wait

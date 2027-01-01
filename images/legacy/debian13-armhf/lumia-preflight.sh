#!/bin/sh
# Print only allowlisted capabilities, never device or interface names.
uname -m
uname -r | cut -d- -f1 | cut -c1-16 | tr -cd '0-9.\n'
awk '/^Features/ {for(i=2;i<=NF;i++) if($i~/^(vfp|vfpv3|vfpv3d16|vfpv4|neon|thumb)$/) print $i; exit}' /proc/cpuinfo
awk '/^MemTotal:/{print $2,"KiB RAM"}' /proc/meminfo
awk '$NF~/^(devtmpfs|tmpfs|proc|sysfs|cgroup2|ext4)$/ {print $NF}' /proc/filesystems
for pattern in '/dev/dri/card*' '/dev/dri/render*' '/dev/fb*' '/dev/input/event*' '/sys/class/net/*' '/sys/class/ieee80211/*'; do
  count=0
  for path in $pattern; do [ ! -e "$path" ] || count=$((count+1)); done
  echo "$pattern count=$count"
done
if [ -r /proc/config.gz ]; then
  zcat /proc/config.gz | grep -E '^CONFIG_(AEABI|VFP|VFPv3|DEVTMPFS|CGROUPS|TMPFS|DRM|INPUT_EVDEV|NET|INET|CFG80211|SECCOMP)=[ym]$' || :
fi

#!/bin/bash
B=/sys/devices/platform/18c50000.abox
for d in 18c51500.abox-rdma 18d2e000.abox-effect; do
  printf 'off' > $B/$d/power/control 2>/dev/null; echo "$d ctl now=$(cat $B/$d/power/control) st=$(cat $B/$d/power/runtime_status)"
done
sleep 1
echo "abox status=$(cat $B/power/runtime_status) control=$(cat $B/power/control)"
# now try the reload (which sets abox control auto and waits for suspended)
timeout 40 /usr/lib/nuxel/nuxel-abox-firmware-reload.sh 2>&1
echo "rc=$?"
echo "abox status=$(cat $B/power/runtime_status) control=$(cat $B/power/control)"
echo -n "version: "; cat $B/calliope_version | xxd | head -1

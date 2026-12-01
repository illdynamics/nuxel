#!/bin/bash
A=/sys/devices/platform/18c50000.abox
echo "== simulate cold DSP: disable wakeup + auto + suspend, then verify version is not MUB0 =="
echo disabled > $A/power/wakeup
for d in 18c51500.abox-rdma 18d2e000.abox-effect; do echo auto > /sys/bus/platform/devices/$d/power/control; done
echo auto > $A/power/control
for i in $(seq 1 40); do [ "$(cat $A/power/runtime_status)" = suspended ] && break; sleep 0.25; done
echo "suspended=${PWD:+} status=$(cat $A/power/runtime_status)"
# While suspended the version should be empty/zero
echo -n "ver-while-suspended: "; cat $A/calliope_version | tr -d '\0'; echo
# Wake the device as a *user-space incidental reference* (simulate resuming to WFI w/o firmware)
echo on > $A/power/control >/dev/null 2>&1 &
sleep 0.5
echo "after incidental resume status=$(cat $A/power/runtime_status) ver=$(cat $A/calliope_version | tr -d '\0')"
echo "== now run the PRODUCTION wrapper (the one the boot uses) =="
timeout 300 /usr/lib/nuxel/nuxel-abox-firmware-reload-boot.sh 2>&1 | tail -25
echo "wrapper rc=$?"
echo "FINAL: abox status=$(cat $A/power/runtime_status) control=$(cat $A/power/control) wakeup=$(cat $A/power/wakeup) ver=$(cat $A/calliope_version | tr -d '\0')"
for d in 18c51500.abox-rdma 18d2e000.abox-effect; do echo "  $d ctl=$(cat /sys/bus/platform/devices/$d/power/control)"; done

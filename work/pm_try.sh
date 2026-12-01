#!/bin/bash
A=/sys/devices/platform/18c50000.abox
echo "== before =="; echo "ctl=$(cat $A/power/control) st=$(cat $A/power/runtime_status) wakeup=$(cat $A/power/wakeup)"
# Disable wakeup, then try auto
echo disabled > $A/power/wakeup 2>&1; echo "wakeup now=$(cat $A/power/wakeup)"
echo auto > $A/power/control 2>&1; echo "after auto: ctl=$(cat $A/power/control) st=$(cat $A/power/runtime_status)"
# Also try the child devices
for d in 18c51500.abox-rdma 18d2e000.abox-effect; do echo "auto" > $A/$d/power/control 2>&1; echo "$d ctl=$(cat $A/$d/power/control 2>&1) st=$(cat $A/$d/power/runtime_status 2>&1)"; done
sleep 1
echo "== after 1s =="; echo "ctl=$(cat $A/power/control) st=$(cat $A/power/runtime_status)"
echo enabled > $A/power/wakeup

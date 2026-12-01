#!/bin/bash
A=/sys/devices/platform/18c50000.abox
echo enabled > $A/power/wakeup
echo on > $A/power/control
systemctl restart nuxel-abox-keepawake.service
systemctl restart nuxel-audio-route.service; sleep 1
systemctl restart nuxel-audio-route-health.service
echo "abox wakeup=$(cat $A/power/wakeup) ctl=$(cat $A/power/control) status=$(cat $A/power/runtime_status) ver=$(cat $A/calliope_version | tr -d '\0')"
for d in 18c51500.abox-rdma 18d2e000.abox-effect; do echo "  $d ctl=$(cat /sys/bus/platform/devices/$d/power/control)"; done
cat /run/nuxel-audio-route.state

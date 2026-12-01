#!/bin/bash
A=/sys/devices/platform/18c50000.abox
echo "before: ctl=$(cat $A/power/control) st=$(cat $A/power/runtime_status) ver=$(xxd $A/calliope_version 2>/dev/null | head -1)"
echo disabled > $A/power/wakeup 2>/dev/null
echo on > $A/power/control 2>&1 &
for i in $(seq 1 60); do
  st=$(cat $A/power/runtime_status 2>/dev/null)
  printf "resume t%02d st=%s ver=%s\n" "$i" "$st" "$(cat $A/calliope_version 2>/dev/null | tr -d '\0' | head -c 8)"
  [ "$st" = "active" ] && break
  sleep 0.5
done
sleep 2
echo "after: ctl=$(cat $A/power/control) st=$(cat $A/power/runtime_status)"
echo -n "calliope_version raw: "; xxd $A/calliope_version | head -2
echo -n "grep MUB0: "; grep -a MUB0 $A/calliope_version && echo FOUND || echo NOTFOUND
echo enabled > $A/power/wakeup
echo "--- recent kernel ---"; journalctl -k --since "5 seconds ago" 2>/dev/null | grep -iE "calliope|abox|firmware|MUB0" | tail -10

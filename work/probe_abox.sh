#!/bin/bash
P=/sys/devices/platform/18c50000.abox/power
for f in wakeup wakeup_abort_count wakeup_count wakeup_active_count autosuspend_delay_ms runtime_status; do
  printf "%-24s= " "$f"; cat "$P/$f" 2>&1
done
echo "--- child devices control/status ---"
for d in /sys/devices/platform/18c50000.abox/18c5* /sys/devices/platform/18c50000.abox/18d2e000.abox-effect; do
  [ -d "$d/power" ] || continue
  printf "%-26s ctl=%-3s st=%s\n" "$(basename "$d")" "$(cat "$d/power/control" 2>/dev/null)" "$(cat "$d/power/runtime_status" 2>/dev/null)"
done
echo "--- pm_genpd abox ---"
ls /sys/kernel/debug/pm_genpd/ 2>&1 | grep -i aud
for g in /sys/kernel/debug/pm_genpd/pd-aud; do echo "$g:"; ls "$g" 2>&1; for s in status; do printf "  %s=" "$s"; cat "$g/$s" 2>&1; done; done
echo "--- calliope_debug ---"
cat /sys/devices/platform/18c50000.abox/calliope_debug 2>&1 | head -30

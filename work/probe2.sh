#!/bin/bash
G=/sys/kernel/debug/pm_genpd/pd-aud
for f in current_state active_time total_idle_time; do printf "%-16s= " "$f"; cat "$G/$f" 2>&1; done
echo "--- devices ---"; cat "$G/devices" 2>&1
echo "--- sub_domains ---"; cat "$G/sub_domains" 2>&1
echo "--- idle_states ---"; cat "$G/idle_states" 2>&1 | head -20
echo "--- runtime_status of abox children (full) ---"
for d in 18c51500.abox-rdma 18d2e000.abox-effect 18c51100.abox-rdma 18c51000.abox-rdma 18c51600.abox-rdma; do
  printf "%-24s " "$d"; cat /sys/devices/platform/$d/power/runtime_status 2>/dev/null; done
echo "--- links of abox-rdma 18c51500 ---"; ls /sys/devices/platform/18c51500.abox-rdma/ | head
echo "--- who has pcm 0,1 open for capture/play ---"; cat /proc/asound/card0/pcm1p/status 2>&1 | head

#!/usr/bin/env python3
"""Request one normal reboot over pinned ZeroTier SSH only after gates pass,
then poll serial log + SSH for new boot id and wayland. Records host epochs."""
import subprocess, sys, time, json, re
def ssh(cmd, timeout=12):
    p = subprocess.run(["ssh","-o","ConnectTimeout=6","-o","BatchMode=yes","nuxel-s10",cmd],
                       capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout.strip()
def main():
    gates = sys.argv[1]
    rc, o = ssh("cat /proc/sys/kernel/random/boot_id; cat /sys/class/power_supply/battery/capacity; cat /sys/class/power_supply/battery/temp; cat /sys/class/power_supply/battery/status; cat /run/nuxel-bootmode.state | head -3; ls /sys/class/udc; cat /sys/class/udc/*/state 2>/dev/null; systemctl --failed --no-legend --no-pager | wc -l")
    lines = o.splitlines()
    rec = dict(zip(["bootid","cap","temp","status"], lines[:4]))
    print("GATES", rec, lines[4:10])
    rest = lines[4:10]
    failed = rest[-1].strip()
    ok = (int(rec["cap"]) >= 40 and int(rec["cap"]) <= 100
          and int(rec["temp"]) <= 450 and failed == "0")
    if not ok:
        print("ABORT gates"); sys.exit(2)
    old = rec["bootid"]
    wall = time.time()
    rc, o = ssh("systemctl reboot", timeout=8)
    print("REBOOT_REQUEST rc=%d epoch=%.3f" % (rc, wall))
    t_req = wall
    # wait for new boot via SSH
    deadline = t_req + 150
    boot = None
    while time.time() < deadline:
        time.sleep(1.0)
        try:
            rc, o = ssh("cat /proc/sys/kernel/random/boot_id; cut -d' ' -f1 /proc/uptime; cat /run/nuxel-bootmode.state 2>/dev/null | head -2; systemctl is-active nuxel-wayland", timeout=5)
        except Exception as e:
            continue
        ls = o.splitlines()
        if rc == 0 and ls and ls[0] != old:
            boot = ls
            print("NEW_BOOT epoch=%.3f delta=%.3f %s" % (time.time(), time.time()-t_req, ls))
            break
    json.dump({"old_bootid": old, "reboot_request_epoch": t_req, "new_boot": boot,
               "gates": rec, "ssh_new_boot_epoch": time.time() if boot else None},
              open(gates, "w"), indent=1)
main()

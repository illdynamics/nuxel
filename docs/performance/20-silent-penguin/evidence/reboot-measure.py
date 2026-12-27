#!/usr/bin/env python3
"""PERF20 reboot measurement harness.

One invocation = one canonical Nuxel reboot (``systemctl reboot`` over the
pinned SSH transport) plus a device-side timeline.

Primary endpoint (kernel boot -> first genuinely visible, responsive, secure
lockscreen) is read from /run/nuxel-home.state, which nuxel-pwa-host writes:
``NUXEL_HOME_COMMITTED`` (page committed), ``lockscreen:boot-locked`` (secure
locked launcher surface shown) and ``EVT diag-ready`` (touch pipeline).  Those
lines carry epoch seconds; they are converted with one measured
epoch-minus-CLOCK_MONOTONIC anchor taken on the device after the boot settles.
systemd timings are reported separately and never substituted for it.

Usage: reboot-measure.py LABEL OUTDIR
"""
from __future__ import annotations

import json
import os
import re
import socket
import subprocess
import sys
import time
from pathlib import Path

HOST = os.environ.get("NUXEL_HOST", "10.11.12.99")
USER = os.environ.get("NUXEL_USER", "nuxel")
KEY = os.environ.get("NUXEL_KEY", "~/.ssh/nuxel-tri-link_ed25519")
REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "tools/beta/live"))
import nuxel_tri_link as tl  # noqa: E402

LABEL = sys.argv[1]
OUT = sys.argv[2]


def _target():
    return tl.SshTarget("wlan", HOST, user=USER, port=22,
                        key=Path(KEY).expanduser(),
                        known_hosts=str(REPO / "configs/nuxel/security/ssh/known_hosts"),
                        host_key_alias="nuxel-s10plus")


def ssh(cmd, timeout=25):
    adapter = tl.SshAdapter(_target())
    p = subprocess.run(adapter.ssh_argv("sudo -n bash -s"), input=cmd,
                       capture_output=True, text=True, errors="replace", timeout=timeout)
    if p.returncode != 0:
        raise RuntimeError("ssh rc=%s %s %s" % (p.returncode, p.stdout[-300:], p.stderr[-300:]))
    return p.stdout


def tcp_open(timeout=1.0):
    try:
        with socket.create_connection((HOST, 22), timeout=timeout):
            return True
    except OSError:
        return False


def pre_capture():
    return ssh(r"""
echo "# date=$(date -u +%FT%TZ)"
echo "# uname=$(uname -a)"
echo "# version=$(cat /usr/share/nuxel/VERSION 2>/dev/null)"
echo "# boot_id=$(cat /proc/sys/kernel/random/boot_id)"
echo "# uptime=$(cat /proc/uptime)"
echo "# wall=$(date +%s.%N) utc=$(date -u +%FT%TZ)"
echo "# model=$(tr -d '\0' < /proc/device-tree/model)"
echo "# battery_status=$(cat /sys/class/power_supply/battery/status) capacity=$(cat /sys/class/power_supply/battery/capacity)"
echo "# temps=$(for t in /sys/class/thermal/thermal_zone*/temp; do printf '%s ' "$(cat $(dirname $t)/type)=$(cat $t)"; done)"
echo "# renderer=$(grep -m1 renderer /run/nuxel-gpu-session-probe.json 2>/dev/null)"
echo "# units: $(for u in nuxel-wayland nuxel-wl-fb nuxel-button-manager nuxel-touch-arm seatd nuxel-ui nuxel-boot-sound.path nuxel-boot-sound.service nuxel-preload-cinema.service; do printf '%s=%s ' $u $(systemctl is-active $u 2>&1); done)"
echo "## systemctl-is-enabled"
systemctl is-enabled nuxel-boot-sound.path nuxel-boot-sound.service nuxel-preload-cinema.service 2>&1 || true
echo "## retired-files"
ls -la /etc/systemd/system/nuxel-boot-sound.service /etc/systemd/system/nuxel-boot-sound.path \
       /etc/systemd/system/nuxel-preload-cinema.service /usr/lib/nuxel/nuxel-preload-cinema \
       /etc/nuxel/boot/preload-cinema.json 2>&1 || true
echo "## failed"
systemctl --failed --pager=no 2>&1 || true
echo "## sockets"
ss -ltn
echo "## wayland-active-mono"
systemctl show nuxel-wayland.service -p ActiveEnterTimestampMonotonic --value
""")


def reboot():
    try:
        ssh("systemctl reboot", timeout=15)
    except Exception as exc:  # the SSH connection normally dies with the reboot
        print("reboot request returned:", exc)


def poll_until_reachable(t_start, deadline=180):
    while time.monotonic() - t_start < deadline:
        if not tcp_open():
            time.sleep(0.1)
            continue
        t_port = time.monotonic()
        try:
            out = ssh("cat /proc/sys/kernel/random/boot_id; cut -d' ' -f1 /proc/uptime", timeout=8)
            body = [l.strip() for l in out.splitlines() if l.strip()]
            if len(body) >= 2 and body[1].replace(".", "", 1).isdigit():
                return t_port, body[0], float(body[1])
        except Exception as exc:
            print("probe-error:", repr(exc), flush=True)
        time.sleep(0.2)
    return None, None, None


POST_CMD = r"""
boot=$(cat /proc/sys/kernel/random/boot_id)
way=$(systemctl show nuxel-wayland.service -p ActiveEnterTimestampMonotonic --value)
printf 'boot_id=%s\nwayland_active_mono_us=%s\n' "$boot" "$way"
echo "## time"; systemd-analyze time
echo "## blame"; systemd-analyze blame | head -40
echo "## critical-chain"; systemd-analyze critical-chain --no-pager
echo "## failed"; systemctl --failed --pager=no
echo "## units"; for u in nuxel-wayland nuxel-wl-fb nuxel-button-manager nuxel-touch-arm seatd nuxel-ui nuxel-boot-sound.path nuxel-boot-sound.service nuxel-preload-cinema.service nuxel-audio-route.service pipewire wireplumber sshd; do printf '%s=%s\n' $u $(systemctl is-active $u 2>&1); done
echo "## enabled"; systemctl is-enabled nuxel-boot-sound.path nuxel-boot-sound.service nuxel-preload-cinema.service 2>&1 || true
echo "## state-home"; cat /run/nuxel-home.state
echo "## state-wlfb"; cat /run/nuxel-wl-fb.state
echo "## state-touch"; cat /run/nuxel-touch-arm.state
echo "## state-audio"; tail -4 /run/nuxel-audio-route.state 2>/dev/null; ls -la /run/nuxel-audio-route.ready 2>&1
echo "## state-launcher"; cat /run/nuxel-launcher-ready
echo "## session"; cat /run/nuxel-session.log
echo "## cinema"; cat /run/nuxel-preload-cinema.out 2>/dev/null || echo absent
echo "## procs"; ps -eo pid,etime,comm,args | grep -i -E 'mpv|preload|nuxel-sound-cue' | grep -v grep || echo none
echo "## gpu"; head -c 1200 /run/nuxel-gpu-session-probe.json 2>/dev/null; echo; cat /run/nuxel-gpu-fallback 2>/dev/null || echo no-fallback-file
echo "## wayland-restarts"; systemctl show nuxel-wayland.service -p NRestarts --value
echo "## lock-lines"; grep -c 'lockscreen:boot-locked' /run/nuxel-home.state
"""


def clock_model():
    """Read all three device clocks in one shell.

    Ground truth measured on this handset (2026-12-09):
      * the integer stamps in /run/nuxel-home.state are epoch seconds
        (``date +%s``) captured by the launcher at that instant;
      * /proc/stat btime == that epoch minus /proc/uptime (the boot instant in
        epoch seconds), so ``stamp - btime`` is the kernel-boot-relative time;
      * systemd's ActiveEnterTimestampMonotonic and journal short-monotonic are
        a different monotonic base (they lag uptime by a fixed offset).
    """
    out = ssh(r"""echo U=$(cut -d' ' -f1 /proc/uptime); echo E=$(date +%s); echo B=$(awk '/^btime/ {print $2}' /proc/stat)""", 20)
    vals = dict(re.findall(r"^([UEB])=(\S+)$", out, re.M))
    res = {"read_uptime_s": float(vals["U"]) if "U" in vals else None,
           "read_epoch_s": int(vals["E"]) if "E" in vals else None,
           "btime_s": int(vals["B"]) if "B" in vals else None}
    if res["read_epoch_s"] is not None and res["read_uptime_s"] is not None:
        res["kernel_boot_epoch_s"] = round(
            res["read_epoch_s"] - res["read_uptime_s"], 3)
        res["btime_minus_corner_s"] = round(
            res["btime_s"] - res["kernel_boot_epoch_s"], 3) if res["btime_s"] else None
    return res


def analyse(outdir, kernel_boot_epoch):
    post = open(os.path.join(outdir, "post.txt"), errors="replace").read()
    for extra in ("post-settled.txt", "journal-boot.txt"):
        p = os.path.join(outdir, extra)
        if os.path.exists(p):
            post += open(p, errors="replace").read()
    res = {}
    res["launcher_epoch_minus_corner_s"] = None
    m = re.search(r"Startup finished in ([0-9.]+)s \(kernel\) \+ ([0-9.]+)s \(userspace\) = ([0-9.]+)s", post)
    if m:
        res["kernel_s"], res["userspace_s"], res["systemd_boot_total_s"] = (float(x) for x in m.groups())
    comp = re.search(r"^wayland_active_mono_us=(\d+)", post, re.M)
    comp_s = int(comp.group(1)) / 1e6 if comp else None
    # Kernel boot on the systemd/journal monotonic base: the compositor's own
    # "Started" journal line and its ActiveEnterTimestampMonotonic agree, and
    # the journal is readable end to end, so the offset between that base and
    # the kernel-boot instant is fixed by the kernel log line.
    started = re.search(r"^\[ *([0-9.]+)\] [^\n]*Started nuxel-wayland\.service", post, re.M)
    res["compositor_started_journal_s"] = float(started.group(1)) if started else None
    res["compositor_ready_s"] = comp_s
    if comp_s is not None and res.get("kernel_s") is not None:
        res["kernel_plus_compositor_s"] = round(res["kernel_s"] + comp_s, 3)

    def dt(pat):
        m = re.search(pat, post, re.M)
        return round(int(m.group(1)) - kernel_boot_epoch, 3) if (m and kernel_boot_epoch) else None

    res["launcher_commit_s"] = dt(r"^(\d{10}) NUXEL_HOME_COMMITTED")
    res["lockscreen_locked_s"] = dt(r"^(\d{10}) [^\n]*lockscreen:boot-locked")
    res["launcher_diag_ready_s"] = dt(r"^(\d{10}) [^\n]*EVT diag-ready")
    res["lockscreen_count"] = len(re.findall(r"lockscreen:boot-locked", post))
    res["legacy_controller_started"] = "pre-lockscreen cinema overlay" in post or "PRELOAD_CINEMA" in post
    res["cinema_seen"] = "PRELOAD_CINEMA" in post
    res["legacy_sound_path_enabled"] = bool(re.search(r"nuxel-boot-sound\.path\s+enabled", post))
    res["retired_units_absent"] = not re.search(r"nuxel-(boot-sound|preload-cinema)[a-z.]*\s+(loaded|masked)", post)
    if res.get("launcher_commit_s") is not None:
        res["interactive_lockscreen_s"] = round(
            max(res["launcher_commit_s"], res.get("lockscreen_locked_s") or 0), 3)
    return res


def main():
    os.makedirs(OUT, exist_ok=True)
    pre = pre_capture()
    open(os.path.join(OUT, "pre.txt"), "w").write(pre)
    pre_boot_id = re.search(r"# boot_id=(\S+)", pre).group(1)
    wall_req = time.time()
    t_req = time.monotonic()
    print("pre boot:", pre_boot_id, "requested", time.strftime("%FT%TZ", time.gmtime(wall_req)), flush=True)
    reboot()
    t_port, boot_id, up = poll_until_reachable(t_req)
    t_fast = time.monotonic()
    result = {"label": LABEL, "pre_boot_id": pre_boot_id,
              "request_epoch": wall_req, "request_utc": time.strftime("%FT%TZ", time.gmtime(wall_req)),
              "reachable": t_port is not None, "new_boot_id": boot_id}
    if t_port is None:
        json.dump(result, open(os.path.join(OUT, "measure.json"), "w"), indent=1)
        print("UNREACHABLE")
        return 2
    result["req_to_ssh_port_open_s"] = round(t_port - t_req, 3)
    result["port_open_epoch"] = wall_req + (t_port - t_req)
    result["kernel_boot_epoch_from_sshd"] = round(result["port_open_epoch"] - up, 3)
    print("first SSH port open at +%.3fs (device uptime %.3fs, boot %s)"
          % (t_port - t_req, up, boot_id), flush=True)
    post = ssh(POST_CMD, 120)
    open(os.path.join(OUT, "post.txt"), "w").write(post)
    print("first full state capture %.3fs after the port opened"
          % (time.monotonic() - t_fast), flush=True)
    settle_start = time.monotonic()
    while time.monotonic() - settle_start < 15:
        try:
            probe = ssh("grep -c 'lockscreen:boot-locked' /run/nuxel-home.state", 15).strip()
            if probe and probe.splitlines()[-1].strip().isdigit() and int(probe.splitlines()[-1]) >= 1:
                print("locked launcher observed", flush=True)
                break
        except Exception as exc:
            print("settle-probe:", repr(exc), flush=True)
        time.sleep(1)
    settled = ssh(POST_CMD, 120)
    open(os.path.join(OUT, "post-settled.txt"), "w").write(settled)
    journal = ssh("journalctl -b -o short-monotonic --no-pager", 180)
    open(os.path.join(OUT, "journal-boot.txt"), "w").write(journal)
    clocks = clock_model()
    result["device_clocks"] = clocks
    result.update(analyse(OUT, clocks.get("kernel_boot_epoch_s")))
    result["primary_endpoint"] = ("kernel boot -> visible locked launcher "
                                  "(NUXEL_HOME_COMMITTED + lockscreen:boot-locked, "
                                  "integer CLOCK_BOOTTIME seconds)")
    result["secondary_context"] = {
        "kernel_s": result.get("kernel_s"),
        "userspace_s": result.get("userspace_s"),
        "systemd_boot_total_s": result.get("systemd_boot_total_s"),
        "compositor_ready_s": result.get("compositor_ready_s"),
        "ssh_port_open_request_relative_s": result.get("req_to_ssh_port_open_s"),
    }
    json.dump(result, open(os.path.join(OUT, "measure.json"), "w"), indent=1)
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

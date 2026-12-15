#!/usr/bin/env python3
"""Validate the requalified S1/S2 trial watchdog's mandatory termination properties.

Uses a temp FILE standing in for the GPS_PWR_EN rail sysfs node, and precisely
controls PIDs via subprocess (no pgrep ambiguity, no orphan accumulation).
The child runs `sleep 90`; each case waits for the wrapper to exit and asserts:
  - the rail file is restored to "0" (the ONE hard safety invariant), and
  - the wrapper exit code matches the documented mapping.
"""
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve()
WD = HERE.parent.parent / "nuxel_bbd_trial_watchdog.sh"

def run_case(deadline, send=None, child="sleep 90"):
    """Run the watchdog once; return (rc, rail_value)."""
    with tempfile.TemporaryDirectory() as td:
        rail = Path(td) / "rail"
        rail.write_text("0")
        env = dict(os.environ, RAIL=str(rail), DEADLINE_SECS=str(deadline))
        p = subprocess.Popen([str(WD), "bash", "-c", child],
                             env=env, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
        if send:
            time.sleep(1.0)
            p.send_signal(send)
        rc = p.wait(timeout=30)
        return rc, rail.read_text().strip()

def check(label, want_rc, body):
    try:
        rc, rail = body()
    except subprocess.TimeoutExpired:
        print(f"FAIL {label}: wrapper did not exit within 30s")
        return False
    if rail != "0":
        print(f"FAIL {label}: rail={rail!r} (want 0)")
        return False
    if rc != want_rc:
        print(f"FAIL {label}: rail=0 but rc={rc} (want {want_rc})")
        return False
    print(f"PASS {label} (rail=0 rc={rc})")
    return True

results = []
# W1: normal child exit (7)
results.append(check("W1-nonzero-child-exit", 7,
                     lambda: run_case(5, child="exit 7")))
# W1b: child success (0)
results.append(check("W1b-child-success", 0,
                     lambda: run_case(5, child="exit 0")))
# W2: SIGTERM to child. Send SIGTERM to the child's process group via the wrapper
#     receiving SIGTERM (forwarded to child). The wrapper forwards TERM to child.
#     Deadlines kept large so only the forwarded TERM terminates the child.
results.append(check("W2-sigterm-child", 143,
                     lambda: run_case(30, send=signal.SIGTERM)))
# W3: SIGINT to wrapper (terminal Ctrl-C) -> forwarded to child -> child dies 130
results.append(check("W3-sigint-ctrl-c", 130,
                     lambda: run_case(30, send=signal.SIGINT)))
# W4: hard deadline -> 124
results.append(check("W4-deadline-kill", 124,
                     lambda: run_case(1)))
# W5: child SIGKILL crash. To simulate a crash of the trial process itself (not via
#     wrapper signal), we need to kill the child from outside. We approximate this
#     with a child that kills ITSELF with SIGKILL, then the wrapper reaps rc=137.
results.append(check("W5-sigkill-child", 137,
                     lambda: run_case(30, child='bash -c "kill -9 $$"')))
# W6b: precondition guard refuses non-zero initial rail
with tempfile.TemporaryDirectory() as td:
    rail = Path(td) / "rail"
    rail.write_text("1")
    env = dict(os.environ, RAIL=str(rail), DEADLINE_SECS="5")
    p = subprocess.run([str(WD), "bash", "-c", "exit 0"], env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if p.returncode == 2:
        print("PASS W6b-refuse-nonzero-initial-rail (rc=2)")
        results.append(True)
    else:
        print(f"FAIL W6b: rc={p.returncode} (want 2)")
        results.append(False)

print()
print(f"RESULT: {sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)


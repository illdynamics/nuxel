#!/usr/bin/env python3
"""PERF14: explicitly selected offline fixtures, never a deployment command."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
RADIO = "tools/s10plus/s5000ap-05"

def jobs(tmp):
    py = sys.executable
    return [
        ("lock-provider", [py, "tests/perf02/test_lock_state.py"]),
        ("lock-rpc-auth", [py, "tests/perf02/test_lock_rpc_auth.py"]),
        ("lock-home", ["node", "tests/perf02/test_lock_state.js"]),
        ("lock-startup", ["node", "tests/perf03/test_mode_startup.js"]),
        ("lock-lifecycle", [py, "tests/v086/test_lock_security.py"]),
        ("lock-pin-fallback", [py, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/pwnage110000/test_security_provider_pin_fallback.py"]),
        ("lock-keypad-rpc", ["node", "--test", "tests/pwnage110000/test_lockscreen_pin_verify_as.js"]),
        ("systemd-order", ["node", "tests/perf04/test_dependency_graph.js"]),
        ("boot-ownership", ["node", "tests/perf06/test_boot_ownership.js"]),
        ("radio-audio-order", ["node", "tests/perf06/test_abox_keepawake_order.js"]),
        ("retired-services", ["node", "tests/perf07/test_redundant_services.js"]),
        ("radio-cadence-build", ["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic", "-I" + RADIO + "/src", RADIO + "/tests/test_status_boot_poll.c", "-o", str(tmp / "radio-cadence")]),
        ("radio-cadence-run", [str(tmp / "radio-cadence")]),
        ("network-provider", [py, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/pwnage97000/test_network_manager.py"]),
        ("wifi-policy", [py, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/pwnage37000/test_wifi_owner_controlled.py"]),
        ("hotspot-policy", [py, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/pwnage110002/test_hotspot_dhcp_and_boot.py"]),
        ("wifi-ui", ["node", "pwa/nuxel-home/tests/test-qs-wifi-state.js"]),
        ("touch-hotpath", ["node", "tests/perf08/test_touch_hotpath.js"]),
        ("drawer-gesture", ["node", "tests/pwnage62000/test_drawer_gesture.js"]),
        ("drawer-guard", [py, "tests/pwnage50000/test_drawer_gesture_guard.py"]),
        ("edge-panel", [py, "tests/pwnage103000/test_edge_panel_gesture.py"]),
    ]

def execute(name, argv, root, env, timeout):
    start = time.monotonic()
    code = None
    try:
        # Never use a shell, sudo, SSH, installation, service or modem commands.
        # Output is deliberately not copied to the report (fixtures can log secrets).
        result = subprocess.run(argv, cwd=root, env=env, timeout=timeout,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        code = result.returncode
        status = "PASS" if code == 0 else "FAIL"
    except subprocess.TimeoutExpired:
        status = "TIMEOUT"
    except OSError:
        status = "BLOCKED"
    return {"id": name, "status": status, "exit_code": code,
            "seconds": round(time.monotonic() - start, 3)}

def run_suite(root, tmp, timeout):
    env = dict(os.environ, PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
               PYTHONDONTWRITEBYTECODE="1", PYTHONPYCACHEPREFIX=str(tmp / "pycache"))
    env.pop("PYTHONOPTIMIZE", None)
    env.pop("NODE_OPTIONS", None)
    results = []
    for name, argv in jobs(tmp):
        if name == "radio-cadence-run" and results[-1]["status"] != "PASS":
            row = {"id": name, "status": "BLOCKED", "exit_code": None, "seconds": 0}
        else:
            row = execute(name, argv, root, env, timeout)
        results.append(row)
        print(name + ": " + row["status"], file=sys.stderr, flush=True)
    return results

def exit_status(results):
    return 0 if results and all(r["status"] == "PASS" for r in results) else 1

def git_identity(root):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root, text=True, timeout=15).strip()
    return {"commit": git("rev-parse", "HEAD"),
            "dirty": bool(git("status", "--porcelain", "--untracked-files=normal"))}

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=ROOT)
    p.add_argument("--timeout", type=int, default=180, help="seconds per fixture")
    p.add_argument("--report", type=Path, required=True, help="new report outside checkout")
    args = p.parse_args(argv)
    root = args.root.resolve()
    report = args.report.resolve()
    if args.timeout <= 0 or root == report or root in report.parents:
        p.error("positive timeout and report outside checkout required")
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        p.error("use an unprivileged disposable offline checkout, never the live phone")
    try:
        identity = git_identity(root)
    except (OSError, subprocess.SubprocessError) as exc:
        p.error("cannot establish Git identity: " + type(exc).__name__)
    if identity["dirty"]:
        p.error("clean checkout required")
    # Exclusive creation prevents accidentally replacing previous evidence.
    with report.open("x", encoding="utf-8") as out, tempfile.TemporaryDirectory(prefix="nuxel-perf14-") as directory:
        rows = run_suite(root, Path(directory), args.timeout)
        final = git_identity(root)
        unchanged = final == identity
        json.dump({"schema": 1, "scope": "offline-fixtures-only", "source": identity,
                   "source_unchanged": unchanged, "device_acceptance": "NOT_TESTED",
                   "results": rows}, out, indent=2)
        out.write("\n")
    return exit_status(rows) if unchanged else 1

if __name__ == "__main__":
    sys.exit(main())

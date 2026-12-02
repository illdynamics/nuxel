#!/usr/bin/env python3
"""Read-only handset capability evidence; never apply rules or read secrets.

Run on the actual handset as root. nft -c validates but does not commit its
transaction. A capability PASS is not a functional/physical acceptance PASS.
"""
import json
import platform
import subprocess


def run(argv, stdin=None):
    try:
        p = subprocess.run(argv, input=stdin, capture_output=True, text=True, timeout=15)
        return {"returncode": p.returncode, "stdout": p.stdout.strip(),
                "stderr": p.stderr.strip()}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"returncode": None, "error": str(exc)}


def probes():
    result = {"kernel": platform.release(), "architecture": platform.machine(),
              "scope": "read-only capability probes; no physical acceptance"}
    for family in ("ip", "ip6", "inet"):
        rules = ("table %s nuxel_stabilization_probe {\n"
                 " chain pre {\n type nat hook prerouting priority -100; policy accept;\n }\n"
                 " chain post {\n type nat hook postrouting priority 100; policy accept;\n"
                 " masquerade\n }\n}\n") % family
        result[family + "_nat"] = run(["nft", "-c", "-f", "-"], rules)
    for name, expr in (("classid_expression", "meta cgroup 16973825"),
                       ("uid_expression", "meta skuid 65534")):
        rules = ("table inet nuxel_stabilization_probe {\n chain out {\n"
                 " type filter hook output priority -100; policy accept;\n"
                 + expr + " counter\n }\n}\n")
        result[name] = run(["nft", "-c", "-f", "-"], rules)
    result["amp_package"] = run(["rpm", "-q", "nuxel-amp"])
    result["amp_integrity"] = run(["rpm", "-V", "nuxel-amp"])
    result["cgroups"] = run(["findmnt", "-n", "-t", "cgroup,cgroup2"])
    result["failed_units"] = run(["systemctl", "--failed", "--no-pager", "--no-legend"])
    for key, value in list(result.items()):
        if isinstance(value, dict):
            value["status"] = ("BLOCKED" if value["returncode"] is None else
                               "PASS" if value["returncode"] == 0 else "FAIL")
    if result["failed_units"].get("stdout"):
        result["failed_units"]["status"] = "FAIL"
    result["per_app_isolation"] = {"status": "NOT_RUN",
        "reason": "expression support does not demonstrate distinct application identities"}
    return result


if __name__ == "__main__":
    print(json.dumps(probes(), indent=2, sort_keys=True))

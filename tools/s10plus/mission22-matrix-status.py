#!/usr/bin/env python3
"""Check unique M22 mode dispositions and emit a compact remaining-work manifest.

Historical RAW gates are hints until the physical runner verifies live artifacts.
"""
import argparse
import importlib.machinery
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
matrix = importlib.machinery.SourceFileLoader(
    "mission22_raw_matrix", str(Path(__file__).with_name("mission22-raw-matrix.py"))
).load_module()


def build():
    modes = json.loads((ROOT / "docs/camera/mission22-capability-matrix.json").read_text())["modes"]
    ids = [m["id"] for m in modes]
    if len(ids) != 61 or len(set(ids)) != 61:
        raise ValueError("matrix must contain 61 unique mode IDs")
    source = (ROOT / "docs/camera/mission22b-r5-delta-ledger.md").read_text()
    statuses = {}
    for mode_id, status in re.findall(r"^\| ([234][A-Z0-9]+-A\d\d) \|[^\n]*?\| (PASS_R5|PARTIAL|FAIL|SOURCE_GATED) \|", source, re.M):
        if mode_id in statuses:
            raise ValueError("duplicate R5 disposition: " + mode_id)
        statuses[mode_id] = status
    if set(statuses) != set(ids):
        raise ValueError("R5 and capability matrix IDs differ: " + repr(sorted(set(statuses) ^ set(ids))))
    baselines = {mode_id for mode_id, status in statuses.items() if status == "PASS_R5"}
    if len(baselines) != 5:
        raise ValueError("expected exactly five baseline modes")
    if statuses["3M3-A06"] != "FAIL":
        raise ValueError("R5 A06 history changed; review R7 evidence before override")
    statuses["3M3-A06"] = "PARTIAL"  # R7 bounded physical first light, not full qualification
    candidates = set(ids) - baselines
    counts = {s: sum(statuses[i] == s for i in candidates)
              for s in ("PASS_R5", "PARTIAL", "FAIL", "SOURCE_GATED")}
    if len(candidates) != 56 or sum(counts.values()) != 56:
        raise ValueError("candidate dispositions must total 56")
    rows = [{"id": m["id"], "role": m["role"],
             "primary_disposition": "BASELINE_PASS_R5" if m["id"] in baselines else statuses[m["id"]],
             "historical_failed_subtest": m["id"] == "3M3-A06",
             "gates_pending_live_identity_check": matrix.gates(m)} for m in modes]
    return {"total_unique_modes": 61, "baselines": 5, "candidates": 56,
            "candidate_counts": counts, "identity_verified": False, "modes": rows}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path)
    args = ap.parse_args()
    result = build()
    data = json.dumps(result, separators=(",", ":"), sort_keys=True) + "\n" if args.output else json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(data)
    else:
        print(data, end="")

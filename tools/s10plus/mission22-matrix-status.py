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


def build(live=None, evidence=None):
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
    history = matrix.history()
    if live is not None and not matrix.loaded_modules_match_files(live):
        raise ValueError("loaded CIS/CSIS build IDs differ from installed module files")
    physical = matrix.records(evidence) if evidence is not None else []
    rows = []
    verified_count = 0
    missing_count = 0
    reused_count = 0
    for mode in modes:
        mode_id = mode["id"]
        required = matrix.gates(mode)
        historical = history[mode_id]["raw_gates_claimed"]
        if mode_id == "3M3-A06":
            historical = [f"capture_{n}" for n in matrix.SHORT]
        pending = [] if statuses[mode_id] == "SOURCE_GATED" else [g for g in required if g not in historical]
        row = {"id": mode_id, "role": mode["role"],
                     "primary_disposition": "BASELINE_PASS_R5" if mode_id in baselines else statuses[mode_id],
                     "historical_failed_subtest": mode_id == "3M3-A06",
                     "historical_raw_gates_conditional_on_live_identity": sorted(historical),
                     "raw_gates_remaining_after_identity_match": pending}
        if live is not None:
            reused = set()
            if matrix.r5_raw_matches(live):
                reused.update(history[mode_id]["raw_gates_claimed"])
            if mode_id == "3M3-A06" and matrix.module_hashes_match(live, matrix.R7_A06_HASHES):
                reused.update(f"capture_{n}" for n in matrix.SHORT)
            observed = {r["gate"] for r in physical
                        if r.get("mode") == mode_id and r.get("pass") is True and
                        r.get("gate") in required and matrix.same_artifacts(r.get("identity") or {}, live)}
            complete = reused | observed
            missing = [] if statuses[mode_id] == "SOURCE_GATED" else [g for g in required if g not in complete]
            available = (statuses[mode_id] != "SOURCE_GATED" and matrix.gate_armed(mode) and
                         (mode_id != "3M3-A06" or matrix.module_hashes_match(live, matrix.R7_A06_HASHES)))
            row.update({"raw_gates_reused": sorted(reused), "raw_gates_physical_pass": sorted(observed),
                        "raw_gates_missing_live": missing, "live_executable": available})
            verified_count += len(complete & set(required))
            reused_count += len(reused & set(required))
            missing_count += len(missing)
        rows.append(row)
    result = {"total_unique_modes": 61, "baselines": 5, "candidates": 56,
            "candidate_counts": counts, "identity_verified": False,
            "historical_raw_subtests_conditional": sum(len(r["historical_raw_gates_conditional_on_live_identity"])
                                                       for r in rows),
            "raw_subtests_remaining_after_identity_match": sum(len(r["raw_gates_remaining_after_identity_match"])
                                                            for r in rows),
            "modes": rows}
    if live is not None:
        raw_complete = [row for row in rows if row["primary_disposition"] != "SOURCE_GATED" and
                        not row["raw_gates_missing_live"]]
        result.update({"identity_verified": True, "live_identity": {
            "boot_id": live["boot_id"], "kernel": live["kernel"], "artifacts": live["artifacts"]},
            "raw_subtests_verified_live": verified_count,
            "raw_subtests_reused_live": reused_count,
            "raw_subtests_missing_live": missing_count,
            "raw_complete_modes_live": len(raw_complete),
            "raw_complete_baselines_live": sum(row["primary_disposition"] == "BASELINE_PASS_R5"
                                               for row in raw_complete),
            "raw_complete_candidates_live": sum(row["primary_disposition"] != "BASELINE_PASS_R5"
                                                for row in raw_complete)})
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path)
    ap.add_argument("--live", action="store_true", help="verify the running device and installed artifacts")
    ap.add_argument("--evidence", type=Path, help="append-only physical JSONL records")
    args = ap.parse_args()
    result = build(matrix.snapshot() if args.live else None, args.evidence)
    data = json.dumps(result, separators=(",", ":"), sort_keys=True) + "\n" if args.output else json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(data)
    else:
        print(data, end="")

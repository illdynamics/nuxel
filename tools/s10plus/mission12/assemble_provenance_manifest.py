#!/usr/bin/env python3
"""Select 25 logged captures while retaining earlier private photos untouched."""
import json
import os
import sys


def main(original_path, replacement_path, output_path):
    original = json.load(open(original_path))
    replacement = json.load(open(replacement_path))
    selected = dict(original)
    for role, count in (("rear_main", 5), ("rear_wide", 4)):
        assert len(replacement[role]["photos"]) == count
        entry = dict(original[role])
        entry["photos"] = list(replacement[role]["photos"]) + list(original[role]["photos"][count:])
        selected[role] = entry
    assert all(len(entry["photos"]) == 5 for entry in selected.values())
    assert all(p.get("capture_log") for entry in selected.values() for p in entry["photos"])
    with open(output_path + ".tmp", "w") as f:
        json.dump(selected, f, indent=2, sort_keys=True)
        f.flush()
        os.fsync(f.fileno())
    os.replace(output_path + ".tmp", output_path)


if __name__ == "__main__":
    main(*sys.argv[1:4])

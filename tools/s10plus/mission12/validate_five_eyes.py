#!/usr/bin/env python3
"""Validate private Mission 12 RAW/JPEG evidence without copying media to Git."""
import hashlib
import json
import os
import re
import subprocess
import sys

import collect_five_eyes as c


def sha(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def main(path):
    manifest = json.load(open(path))
    report = {"manifest": path, "roles": {}, "photos": 0, "errors": []}
    all_raw, all_jpeg = set(), set()
    for role, spec in c.SENSORS.items():
        entry = manifest.get(role, {})
        photos = entry.get("photos", [])
        info = {"sensor": spec["sensor"], "count": len(photos), "capture_logs": 0,
                "unique_raw": 0, "unique_jpeg": 0}
        report["roles"][role] = info
        if entry.get("sensor") != spec["sensor"] or entry.get("device") != spec["dev"]:
            report["errors"].append(role + ": identity metadata mismatch")
        calibration = entry.get("calibration", "")
        if not os.path.isfile(calibration) or sha(calibration) != entry.get("calibration_sha256"):
            report["errors"].append(role + ": profile missing or changed")
        else:
            profile = json.load(open(calibration))
            if (profile.get("role") != role or profile.get("sensor") != spec["sensor"] or
                    profile.get("capture") != spec["dev"] or profile.get("bayer") != "grbg10le" or
                    (profile.get("width"), profile.get("height")) != (spec["w"], spec["h"])):
                report["errors"].append(role + ": Bayer/profile identity mismatch")
        if len(photos) != 5:
            report["errors"].append(role + ": expected five photographs")
        role_raw, role_jpeg = set(), set()
        for i, p in enumerate(photos, 1):
            prefix = "%s-%02d" % (spec["label"], i)
            raw, jpg = p.get("raw", ""), p.get("path", "")
            if os.path.basename(raw) != prefix + ".raw" or os.path.basename(jpg) != prefix + ".jpg":
                report["errors"].append(role + ": wrong path at photo %d" % i)
                continue
            if not os.path.isfile(raw) or not os.path.isfile(jpg):
                report["errors"].append(role + ": missing pair " + prefix)
                continue
            if os.path.getsize(raw) != spec["w"] * spec["h"] * 2:
                report["errors"].append(role + ": wrong RAW size " + prefix)
            rh, jh = sha(raw), sha(jpg)
            if (rh, jh) != (p.get("raw_sha256"), p.get("sha256")):
                report["errors"].append(role + ": hash mismatch " + prefix)
            if rh in all_raw:
                report["errors"].append(role + ": reused RAW " + prefix)
            all_raw.add(rh); all_jpeg.add(jh); role_raw.add(rh); role_jpeg.add(jh)
            decoded = subprocess.run(["identify", "-format", "%m %w %h %[orientation]", jpg],
                                     capture_output=True, text=True)
            if decoded.returncode or decoded.stdout.strip() != "JPEG 1080 1920 TopLeft":
                report["errors"].append(role + ": JPEG decode/dimensions " + prefix + " " + decoded.stderr[-100:])
            log = p.get("capture_log", "")
            if log:
                info["capture_logs"] += 1
                if ('"sensor": "%s", "selected": true' % role) not in log:
                    report["errors"].append(role + ": capture log identity " + prefix)
                fmt = re.search(r"FMT (\d+)x(\d+) fourcc=(\w+).*stride=(\d+) sizeimage=(\d+)", log)
                if not fmt or tuple(map(int, (fmt.group(1), fmt.group(2), fmt.group(4), fmt.group(5)))) != (
                        spec["w"], spec["h"], spec["w"] * 2, spec["w"] * spec["h"] * 2) or fmt.group(3) != "BA10":
                    report["errors"].append(role + ": RAW format/packing " + prefix)
                frame = re.search(r"FRAME 0 seq=(\d+) bytes=(\d+).*oor=(\d+)", log)
                if not frame or int(frame.group(2)) != spec["w"] * spec["h"] * 2 or int(frame.group(3)) != 0:
                    report["errors"].append(role + ": RAW frame/10-bit range " + prefix)
            report["photos"] += 1
        info["unique_raw"], info["unique_jpeg"] = len(role_raw), len(role_jpeg)
    report["unique_raw"] = len(all_raw)
    report["unique_jpeg"] = len(all_jpeg)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))

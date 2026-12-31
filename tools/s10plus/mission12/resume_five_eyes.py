#!/usr/bin/env python3
"""Resume the private Mission 12 still set without overwriting valid pairs."""
import hashlib
import json
import os
import subprocess
import sys
import time

import collect_five_eyes as c

OUT = os.environ.get("NUXEL_M12_OUT", "/root/cam-m12-final/optical/after")
MANIFEST = os.path.join(OUT, "FIVE_EYES_MANIFEST.json")


def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def atomic_save(value):
    tmp = MANIFEST + ".tmp"
    with open(tmp, "w") as f:
        json.dump(value, f, indent=2, sort_keys=True)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, MANIFEST)


def run():
    os.makedirs(OUT, exist_ok=True)
    data = json.load(open(MANIFEST)) if os.path.exists(MANIFEST) else {}
    roles = os.environ.get("NUXEL_M12_ROLES", ",".join(c.SENSORS)).split(",")
    counts = json.loads(os.environ.get("NUXEL_M12_COUNTS", "{}"))
    for role in roles:
        s = c.SENSORS[role]
        label = s["label"]
        cal = os.path.join(c.CALIBRATION_DIR, s["sub"] + "-" + {
            "rear_main": "rear-main", "rear_wide": "rear-ultrawide",
            "rear_tele": "rear-telephoto", "front_main": "front-main",
            "front_aux": "front-aux"}[role] + ".json")
        entry = data.setdefault(role, {"role": role, "sensor": s["sensor"],
                                       "device": s["dev"], "raw_width": s["w"],
                                       "raw_height": s["h"], "calibration": cal,
                                       "calibration_sha256": digest(cal), "photos": []})
        photos = {os.path.basename(p["path"]): p for p in entry["photos"]}
        for i in range(1, int(counts.get(role, 5)) + 1):
            stem = "%s-%02d" % (label, i)
            raw, jpg = (os.path.join(OUT, stem + ext) for ext in (".raw", ".jpg"))
            if os.path.exists(raw) and os.path.getsize(raw) == s["w"] * s["h"] * 2 and os.path.exists(jpg) and os.path.getsize(jpg) > 1000:
                photo = photos.get(os.path.basename(jpg), {})
                photo.update({"path": jpg, "sha256": digest(jpg), "bytes": os.path.getsize(jpg),
                              "raw": raw, "raw_sha256": digest(raw), "raw_bytes": os.path.getsize(raw)})
                photos[os.path.basename(jpg)] = photo
                print("preserved", stem, flush=True)
            else:
                if os.path.exists(raw) or os.path.exists(jpg):
                    raise RuntimeError("incomplete existing pair: " + stem)
                capture = subprocess.run([c.RUNTIME, "--switch", role, "--command", c.CAPTURE_AE,
                                          s["sub"], s["dev"], raw, "1", str(s["w"]), str(s["h"])],
                                         capture_output=True, text=True, timeout=120, check=True)
                generated = raw + "_0.raw"
                if os.path.getsize(generated) != s["w"] * s["h"] * 2:
                    raise RuntimeError("unexpected RAW size: " + generated)
                os.replace(generated, raw)
                env = dict(os.environ, NUXEL_M12_CALIBRATION=cal, NUXEL_M12_ROLE=role)
                encoded = subprocess.run([sys.executable, c.RAW2JPEG, raw, str(s["w"]), str(s["h"]), jpg,
                                          s["orientation"], str(s["mirror"]).lower()],
                                         env=env, capture_output=True, text=True, timeout=90, check=True)
                photos[os.path.basename(jpg)] = {"path": jpg, "sha256": digest(jpg), "bytes": os.path.getsize(jpg),
                    "raw": raw, "raw_sha256": digest(raw), "raw_bytes": os.path.getsize(raw),
                    "capture_log": capture.stdout, "capture_stderr": capture.stderr,
                    "encoder_log": encoded.stdout, "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
                print("captured", stem, flush=True)
            entry["photos"] = [photos["%s-%02d.jpg" % (label, n)] for n in range(1, i + 1)
                               if "%s-%02d.jpg" % (label, n) in photos]
            atomic_save(data)


if __name__ == "__main__":
    run()

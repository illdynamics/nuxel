#!/usr/bin/env python3
"""Encode the selected 25 genuine RAWs with the final installed still library."""
import hashlib
import json
import os
import subprocess
import sys

import collect_five_eyes as c


def sha(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def main(source, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    manifest = json.load(open(source))
    for role, entry in manifest.items():
        spec = c.SENSORS[role]
        for photo in entry["photos"]:
            target = os.path.join(output_dir, os.path.basename(photo["path"]))
            if os.path.exists(target):
                raise FileExistsError(target)
            env = dict(os.environ, NUXEL_M12_CALIBRATION=entry["calibration"], NUXEL_M12_ROLE=role)
            result = subprocess.run([sys.executable, c.RAW2JPEG, photo["raw"],
                str(spec["w"]), str(spec["h"]), target, spec["orientation"],
                str(spec["mirror"]).lower()], env=env, capture_output=True,
                text=True, timeout=90, check=True)
            photo["previous_jpeg"] = photo["path"]
            photo["previous_jpeg_sha256"] = photo["sha256"]
            photo["path"] = target
            photo["sha256"] = sha(target)
            photo["bytes"] = os.path.getsize(target)
            photo["final_encoder_log"] = result.stdout
            photo["final_isp_sha256"] = sha("/usr/lib64/libnuxelisp.so")
            print(role, os.path.basename(target), flush=True)
    output = os.path.join(output_dir, "FIVE_EYES_MANIFEST.json")
    with open(output + ".tmp", "w") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
        f.flush()
        os.fsync(f.fileno())
    os.replace(output + ".tmp", output)
    print(output)


if __name__ == "__main__":
    main(*sys.argv[1:3])

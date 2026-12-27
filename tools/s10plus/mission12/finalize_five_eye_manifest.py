#!/usr/bin/env python3
"""Copy qualified JPEGs losslessly and mark their already-rotated pixels TopLeft."""
import hashlib
import json
import os
import shutil
import sys

from raw2jpeg import mark_pixel_orientation_top_left


def sha(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def main(source, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    manifest = json.load(open(source))
    for entry in manifest.values():
        for photo in entry["photos"]:
            target = os.path.join(output_dir, os.path.basename(photo["path"]))
            if os.path.exists(target):
                raise FileExistsError(target)
            shutil.copyfile(photo["path"], target)
            mark_pixel_orientation_top_left(target)
            photo["original_jpeg"] = photo["path"]
            photo["original_jpeg_sha256"] = photo["sha256"]
            photo["path"] = target
            photo["sha256"] = sha(target)
            photo["bytes"] = os.path.getsize(target)
            photo["orientation_metadata"] = "Exif Orientation=1 (TopLeft); pixels already rotated"
    output = os.path.join(output_dir, "FIVE_EYES_MANIFEST.json")
    with open(output + ".tmp", "w") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
        f.flush()
        os.fsync(f.fileno())
    os.replace(output + ".tmp", output)
    print(output)


if __name__ == "__main__":
    main(*sys.argv[1:3])

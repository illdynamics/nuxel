#!/usr/bin/env python3
"""Lock exactly the resolved local wheels, including transitive dependencies."""
import hashlib
from email.parser import BytesParser
from pathlib import Path
import re
import sys
import zipfile


def lock(directory):
    wheels = sorted(Path(directory).glob("*.whl"))
    if not wheels:
        raise ValueError("empty wheelhouse")
    entries = {}
    for wheel in wheels:
        with zipfile.ZipFile(wheel) as archive:
            members = [n for n in archive.namelist()
                       if n.endswith(".dist-info/METADATA") and n.count("/") == 1]
            if len(members) != 1:
                raise ValueError(f"{wheel.name}: invalid wheel metadata")
            meta = BytesParser().parsebytes(archive.read(members[0]))
        name, version = meta.get("Name", ""), meta.get("Version", "")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.+!_-]*", version):
            raise ValueError(f"{wheel.name}: invalid name/version")
        key = re.sub(r"[-_.]+", "-", name).lower()
        if key in entries:
            raise ValueError(f"multiple resolved wheels for {key}")
        with wheel.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        entries[key] = (version, f"{key}=={version} --hash=sha256:{digest}")
    for name, version in {"onnxruntime": "1.32.0", "tokenizers": "0.22.2", "numpy": "2.5.5"}.items():
        if entries.get(name, (None,))[0] != version:
            raise ValueError(f"missing or incorrect pinned wheel: {name}=={version}")
    return "\n".join(entries[key][1] for key in sorted(entries)) + "\n"


if __name__ == "__main__":
    print(lock(sys.argv[1]), end="")

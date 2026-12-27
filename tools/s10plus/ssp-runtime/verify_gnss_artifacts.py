#!/usr/bin/env python3
"""Offline, read-only identity check for the owner-local DTK9 GNSS artifacts.

Never executes the vendor ELF files, accesses the phone or changes firmware.
Identity is not proof of protocol semantics, compatibility with another build,
hardware initialization or a receiver fix.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

EXPECTED = {
    "gpsd": (8246344, "502447386fbf55b7174827d61bb8f5b32d53dcbddba860ab9c79b489e98133fd"),
    "lhd": (318024, "6362e80d1f2ae37c76dd5f468bf08abacb89e1c2d2b80976d5b1c3abbf761dfe"),
    "libwrappergps.so": (81592, "4e36293323f50adab2605ac3d0fe9ccf2fc1392c25a0e7dc6601e149d79abc5f"),
    "gps.default.so": (264872, "ad6f904d89a514aa3ddb226d8fcb777382d3543f8efc9af04c3c69b89961641a"),
    "android.hardware.gnss@2.0-impl.so": (325496, "24a87c0792ac6d686bd1b5b379af1fb0399802ae2dbccc0044e3486bef488960"),
}


def verify(directory, expected=EXPECTED):
    artifacts = {}
    for name, (size, sha) in expected.items():
        path = Path(directory) / name
        item = {"expected_size": size, "expected_sha256": sha, "verified": False}
        artifacts[name] = item
        try:
            if path.is_symlink() or not path.is_file():
                raise ValueError("missing or non-regular artifact")
            with path.open("rb") as stream:
                header = stream.read(20)
                if (header[:6] != b"\x7fELF\x02\x01" or len(header) < 20
                        or int.from_bytes(header[18:20], "little") != 183):
                    raise ValueError("not a little-endian AArch64 ELF64")
                stream.seek(0)
                digest = hashlib.sha256()
                count = 0
                while True:
                    chunk = stream.read(65536)
                    if not chunk:
                        break
                    count += len(chunk)
                    if count > size:
                        raise ValueError("artifact exceeds pinned size")
                    digest.update(chunk)
                item.update(size=count, sha256=digest.hexdigest())
                if count != size or digest.hexdigest() != sha:
                    raise ValueError("size/hash differs from pinned DTK9 artifact")
            item["verified"] = True
        except (OSError, ValueError) as exc:
            item["error"] = str(exc)
    return {
        "firmware_build": "G975FXXS9DTK9",
        "identity_verified": bool(artifacts) and all(a["verified"] for a in artifacts.values()),
        "hardware_verified": False,
        "protocol_verified": False,
        "artifacts": artifacts,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="directory containing extracted DTK9 ELFs")
    args = parser.parse_args()
    result = verify(args.directory)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["identity_verified"] else 1


if __name__ == "__main__":
    sys.exit(main())

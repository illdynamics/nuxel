#!/usr/bin/env python3
"""Compare allowlisted, already-extracted OEM vendor inputs offline.

No device access, mounting, binary execution, storage objects, keys or raw
payload output. An equal digest is identity evidence, never authorization.
"""
import argparse
import hashlib
import json
import os
import stat

ARTIFACTS = (
    "build.prop",
    "etc/init/teegris_v3.rc",
    "bin/tzdaemon",
    "bin/tzts_daemon",
    "bin/tz_message_receiver",
    "lib64/libteecl.so",
    "lib64/libiwt.so",
    "lib64/libbauthtzcommon.so",
    "lib64/libbauthserver.so",
    "lib64/hw/fingerprint.default.so",
    "tee/00000000-0000-0000-0000-46494e474502",
)
DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC
LIMIT = 64 * 1024 * 1024


def inspect(root_fd, relative):
    if relative not in ARTIFACTS:
        raise ValueError("not an allowlisted artifact")
    parts = relative.split("/")
    parent = os.dup(root_fd)
    try:
        for component in parts[:-1]:
            child = os.open(component, DIR_FLAGS, dir_fd=parent)
            os.close(parent)
            parent = child
        fd = os.open(parts[-1], FILE_FLAGS, dir_fd=parent)
        try:
            before = os.fstat(fd)
            if not stat.S_ISREG(before.st_mode):
                return {"state": "not_regular"}
            if before.st_size > LIMIT:
                return {"state": "too_large"}
            digest = hashlib.sha256()
            total = 0
            while True:
                block = os.read(fd, min(65536, LIMIT + 1 - total))
                if not block:
                    break
                total += len(block)
                if total > LIMIT:
                    return {"state": "too_large"}
                digest.update(block)
            after = os.fstat(fd)
            if (total != before.st_size or before.st_size != after.st_size
                    or before.st_mtime_ns != after.st_mtime_ns
                    or before.st_ctime_ns != after.st_ctime_ns):
                return {"state": "changed_during_read"}
            return {"state": "present", "bytes": total, "sha256": digest.hexdigest()}
        finally:
            os.close(fd)
    except FileNotFoundError:
        return {"state": "missing"}
    except OSError:
        return {"state": "unavailable"}
    finally:
        os.close(parent)


def inventory(root):
    fd = os.open(root, DIR_FLAGS)
    try:
        return {name: inspect(fd, name) for name in ARTIFACTS}
    finally:
        os.close(fd)


def compare(reference, candidate):
    rows = {}
    for name in ARTIFACTS:
        a, b = reference[name], candidate[name]
        same = None
        if a["state"] == b["state"] == "present":
            same = a["bytes"] == b["bytes"] and a["sha256"] == b["sha256"]
        rows[name] = {"reference": a, "candidate": b, "byte_equal": same}
    return {
        "schema": "nuxel.fingerprint-vendor-inputs/1",
        "scope": "offline artifact identity only",
        "compatibility": "not_established",
        "authorization": "not_established",
        "fingerprint_ready": False,
        "artifacts": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", required=True, help="already extracted offline vendor directory")
    parser.add_argument("--candidate", required=True, help="another already extracted offline vendor directory")
    args = parser.parse_args()
    try:
        report = compare(inventory(args.reference), inventory(args.candidate))
    except OSError:
        parser.exit(2, "cannot open one of the offline vendor roots\n")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

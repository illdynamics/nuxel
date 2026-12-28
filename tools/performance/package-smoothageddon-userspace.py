#!/usr/bin/env python3
"""Package and checksum the SMOOTHAGEDDON ARM64 userspace artifact set.

Input is a canonical install tree (stage/usr/...) assembled from the exact
checkout plus the freshly built aarch64 nuxel-statusbar ELF.  Output is a
deterministic tar.gz containing files/<absolute-install-path stripped/>, a
manifest with per-file modes/hashes, and SHA256SUMS.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import stat
import struct
import sys
import tarfile

REQUIRED = {
    "usr/lib/nuxel/nuxel-statusbar": 0o755,
    "usr/lib/nuxel/nuxel-bridge/pwa_store.py": 0o644,
    "usr/lib/nuxel/nuxel-bridge/api.py": 0o644,
    "usr/lib/nuxel/nuxel-bridge/bridge.py": 0o644,
    "usr/lib/nuxel/nuxel-bridge/media_store.py": 0o644,
    "usr/share/nuxel/pwa/nuxel-apps/photos/js/photos.js": 0o644,
    "usr/lib/nuxel/nuxel-smooth-sample.py": 0o755,
}
SOURCES = {
    "usr/lib/nuxel/nuxel-statusbar": "tools/s10plus/a45/nuxel-statusbar.c",
    "usr/lib/nuxel/nuxel-bridge/pwa_store.py": "services/nuxel-bridge/src/pwa_store.py",
    "usr/lib/nuxel/nuxel-bridge/api.py": "services/nuxel-bridge/src/api.py",
    "usr/lib/nuxel/nuxel-bridge/bridge.py": "services/nuxel-bridge/src/bridge.py",
    "usr/lib/nuxel/nuxel-bridge/media_store.py": "services/nuxel-bridge/src/media_store.py",
    "usr/share/nuxel/pwa/nuxel-apps/photos/js/photos.js": "pwa/nuxel-apps/photos/js/photos.js",
    "usr/lib/nuxel/nuxel-smooth-sample.py": "tools/performance/nuxel-smooth-sample.py",
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def is_aarch64_elf(data: bytes) -> bool:
    return (len(data) >= 64 and data[:4] == b"\x7fELF" and data[4] == 2
            and data[5] == 1 and struct.unpack_from("<H", data, 18)[0] == 183)


def add_bytes(tf: tarfile.TarFile, arcname: str, data: bytes, mode: int, mtime: int) -> None:
    info = tarfile.TarInfo(arcname)
    info.size = len(data)
    info.mode = mode
    info.mtime = mtime
    info.uid = info.gid = 0
    info.uname = info.gname = ""
    tf.addfile(info, __import__("io").BytesIO(data))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--version", required=True)
    ap.add_argument("--source-commit", required=True)
    ap.add_argument("--source-date-epoch", type=int, default=0)
    ap.add_argument("--name", default="nuxel-smoothageddon-r3-userspace-arm64.tar.gz")
    args = ap.parse_args(argv)

    stage = Path(args.stage).resolve()
    outdir = Path(args.out_dir).resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    files = []
    blobs: dict[str, bytes] = {}
    for rel, expected_mode in REQUIRED.items():
        path = stage / rel
        if not path.is_file() or path.is_symlink():
            raise SystemExit(f"required staged artifact missing/not regular: {rel}")
        mode = stat.S_IMODE(path.stat().st_mode)
        if mode != expected_mode:
            raise SystemExit(f"wrong mode for {rel}: {oct(mode)} != {oct(expected_mode)}")
        data = path.read_bytes()
        if rel == "usr/lib/nuxel/nuxel-statusbar" and not is_aarch64_elf(data):
            raise SystemExit("nuxel-statusbar is not an aarch64 ELF")
        blobs[rel] = data
        files.append({
            "target": "/" + rel,
            "source": SOURCES[rel],
            "mode": f"{expected_mode:04o}",
            "sha256": sha256_bytes(data),
            "bytes": len(data),
        })

    manifest = {
        "schema": "nuxel.smoothageddon.userspace-artifact/1",
        "version": args.version,
        "source_commit": args.source_commit,
        "target": "SM-G975F/beyond2lte/aarch64-fedora43",
        "architecture": "aarch64",
        "runtime_abi": "aarch64-glibc-2.42",
        "compiled_artifacts": ["/usr/lib/nuxel/nuxel-statusbar"],
        "generated_from": "canonical repository sources + aarch64 nuxel-statusbar build",
        "files": files,
    }
    manifest_bytes = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    sums_lines = [f"{entry['sha256']}  files/{entry['target'].lstrip('/')}" for entry in files]
    sums_lines.append(f"{sha256_bytes(manifest_bytes)}  manifest.json")
    sums_bytes = ("\n".join(sums_lines) + "\n").encode()

    tar_path = outdir / args.name
    with tar_path.open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0, compresslevel=9) as gz:
            with tarfile.open(fileobj=gz, mode="w|") as tf:
                add_bytes(tf, "manifest.json", manifest_bytes, 0o644, args.source_date_epoch)
                add_bytes(tf, "SHA256SUMS", sums_bytes, 0o644, args.source_date_epoch)
                for rel in sorted(REQUIRED):
                    add_bytes(tf, "files/" + rel, blobs[rel], REQUIRED[rel], args.source_date_epoch)
    tar_sha = hashlib.sha256(tar_path.read_bytes()).hexdigest()
    (outdir / (args.name + ".sha256")).write_text(f"{tar_sha}  {args.name}\n")
    (outdir / "manifest.json").write_text(manifest_bytes.decode())
    (outdir / "SHA256SUMS").write_text(sums_bytes.decode())
    print(f"{tar_path} sha256 {tar_sha} files {len(files)} version {args.version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

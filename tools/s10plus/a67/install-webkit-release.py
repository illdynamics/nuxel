#!/usr/bin/env python3
"""Install the manifest-pinned WebKit/JSC generation into a rootfs stage.

No live-device use. Validate every required byte and exact destination before
installing anything. Do not copy LFS pointers, stock libraries or symlinks
from a developer tree.
"""
import argparse
import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path

FILES = {
    "webkit/libwebkit2gtk-4.1.so.0.24.4": ("/usr/lib64/libwebkit2gtk-4.1.so.0.24.4", 0o644),
    "webkit/libjavascriptcoregtk-4.1.so.0.11.8": ("/usr/lib64/libjavascriptcoregtk-4.1.so.0.11.8", 0o644),
    "webkit/libwebkit2gtkinjectedbundle.so": ("/usr/lib64/webkit2gtk-4.1/injected-bundle/libwebkit2gtkinjectedbundle.so", 0o755),
    **{"webkit/" + name: ("/usr/libexec/webkit2gtk-4.1/" + name, 0o755)
       for name in ("WebKitWebProcess", "WebKitNetworkProcess", "WebKitGPUProcess")},
}
LINKS = {
    "/usr/lib64/libwebkit2gtk-4.1.so": "libwebkit2gtk-4.1.so.0",
    "/usr/lib64/libwebkit2gtk-4.1.so.0": "libwebkit2gtk-4.1.so.0.24.4",
    "/usr/lib64/libjavascriptcoregtk-4.1.so": "libjavascriptcoregtk-4.1.so.0",
    "/usr/lib64/libjavascriptcoregtk-4.1.so.0": "libjavascriptcoregtk-4.1.so.0.11.8",
}


def install(manifest_path, stage):
    manifest_path, stage = Path(manifest_path), Path(stage).resolve()
    if stage == Path("/") or not stage.is_dir():
        raise ValueError("refusing non-staging root")
    doc = json.loads(manifest_path.read_text())
    if doc.get("schema") != "nuxel.gpu-manifest/1":
        raise ValueError("unexpected GPU manifest schema")
    entries = doc["files"]
    by_source = {item["source"]: item for item in entries}
    if len(by_source) != len(entries):
        raise ValueError("duplicate GPU source")
    links = {item["path"]: item["target"] for item in doc["symlinks"]}
    if any(links.get(path) != target for path, target in LINKS.items()):
        raise ValueError("WebKit/JSC SONAME links missing or incompatible")
    for name, (target, mode) in FILES.items():
        entry = by_source.get(name, {})
        if (entry.get("install") != target or entry.get("mode") != format(mode, "04o")
                or entry.get("arch") != "aarch64" or entry.get("required") is not True):
            raise ValueError("missing or incompatible manifest entry: " + name)
        source = manifest_path.parent / name
        if not source.is_file() or source.is_symlink():
            raise ValueError("missing regular release asset: " + name)
        with source.open("rb") as stream:
            header = stream.read(20)
            if (header[:6] != b"\x7fELF\x02\x01" or len(header) != 20
                    or int.from_bytes(header[18:20], "little") != 183):
                raise ValueError("not an AArch64 ELF (hydrate LFS): " + name)
            stream.seek(0)
            if hashlib.file_digest(stream, "sha256").hexdigest() != entry["sha256"]:
                raise ValueError("release hash mismatch: " + name)
    # Verify all target parents remain inside the staged root, including
    # symlinked usr/lib paths. Never follow an existing destination symlink.
    for target in [dest for dest, _ in FILES.values()] + list(LINKS):
        dest = stage / target.lstrip("/")
        if not dest.parent.resolve().is_relative_to(stage):
            raise ValueError("destination escapes stage: " + target)
        if dest.is_dir() and not dest.is_symlink():
            raise ValueError("destination is directory: " + target)
    for name, (target, mode) in FILES.items():
        dest = stage / target.lstrip("/")
        dest.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".webkit-stage-", dir=dest.parent) as tmpdir:
            tmp = Path(tmpdir) / "asset"
            shutil.copyfile(manifest_path.parent / name, tmp)
            os.chmod(tmp, mode)
            os.replace(tmp, dest)
    for path, target in LINKS.items():
        dest = stage / path.lstrip("/")
        with tempfile.TemporaryDirectory(prefix=".webkit-link-", dir=dest.parent) as tmpdir:
            tmp = Path(tmpdir) / "link"
            tmp.symlink_to(target)
            os.replace(tmp, dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("stage", type=Path)
    args = parser.parse_args()
    install(args.manifest, args.stage)
    print("WEBKIT_RELEASE_STAGE_OK")

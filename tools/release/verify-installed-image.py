#!/usr/bin/env python3
"""Fail-closed verifier for the capture of the image installed on the S10+.

The GitHub release must publish the exact bytes that are on the phone's BOOT
partition, not merely an image produced from the same sources.  This tool reads
``release/s10plus/INSTALLED-IMAGES.json`` and proves, from the shipped gzip
stream alone, that:

  * the gzip stream is intact and its decompressed SHA-256/byte count match the
    recorded values;
  * the payload is a legacy Android v1 ``ANDROID!`` container for beyond2lte;
  * the kernel payload is a raw arm64 Image (not Image.gz), and its SHA-256 and
    the ramdisk SHA-256 match the manifest;
  * the full-partition readback hash recorded in the manifest is consistent with
    the released image (the image is the partitions's header-declared bytes).

Usage:
  python3 tools/release/verify-installed-image.py [--asset-dir release/s10plus] [--json]

Exit: 0 = every check passed; 1 = mismatch; 2 = missing input/usage error.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import importlib.util
import json
import os
import re
import struct
import sys
import tarfile

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
DEFAULT_DIR = os.path.join(ROOT, "release", "s10plus")
ARM64_MAGIC = b"ARM\x64"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fail(msg: str) -> int:
    print("::error::installed-image: " + msg, file=sys.stderr)
    return 1


def verify_inventory(asset_dir, rec):
    """Validate both compressed bytes and every inventory record, fail closed."""
    name = rec.get("file", "")
    if not name or os.path.basename(name) != name:
        raise ValueError("invalid inventory filename")
    with open(os.path.join(asset_dir, name), "rb") as stream:
        compressed = stream.read()
    data = gzip.decompress(compressed)
    for label, actual in (("gz_sha256", sha256(compressed)),
                          ("gz_bytes", len(compressed)),
                          ("sha256", sha256(data)), ("bytes", len(data))):
        if actual != rec.get(label):
            raise ValueError("inventory " + label + " mismatch")
    lines = data.decode("utf-8").splitlines()
    paths, counts = {}, {"files": 0, "symlinks": 0}
    for line in lines:
        match = re.fullmatch(r"F ([0-9a-f]{64}) ([0-9]+) (/[^\r\n]+)|L ([0-9a-f]{64}) (/[^\r\n]+)", line)
        if not match:
            raise ValueError("malformed inventory record")
        path = match[3] or match[5]
        if path in paths or os.path.normpath(path) != path:
            raise ValueError("duplicate or noncanonical inventory path")
        paths[path] = (match[1], int(match[2])) if match[3] else (match[4], None)
        counts["files" if match[3] else "symlinks"] += 1
    if not lines or len(lines) != rec.get("lines") or counts != rec.get("entries"):
        raise ValueError("inventory entry counts mismatch")
    return paths


def verify_runtime_payload(payload, inventory, version):
    """Compare checkout bytes -> CI payload -> installed inventory by target.

    Content equality survives a merge commit and gzip/tar metadata differences.
    This covers the canonical live payload, not the whole rebuilt rootfs.
    """
    spec = importlib.util.spec_from_file_location("nuxel_deploy_mapping",
            os.path.join(ROOT, "scripts", "nuxel-deploy-live.py"))
    deploy = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(deploy)
    with tarfile.open(payload, "r:gz") as archive:
        manifest = json.load(archive.extractfile("manifest.json"))
        if manifest.get("version") != version or not manifest.get("files"):
            raise ValueError("invalid runtime payload version/files")
        seen = set()
        for entry in manifest["files"]:
            source = entry["source"]
            if source.startswith("/") or ".." in source.split("/") or source in seen:
                raise ValueError("unsafe/duplicate runtime source")
            seen.add(source)
            member = archive.getmember("files/" + source)
            if not member.isfile():
                raise ValueError("runtime member is not a regular file")
            data = archive.extractfile(member).read()
            actual = (sha256(data), len(data))
            if actual != (entry["sha256"], entry["bytes"]):
                raise ValueError("runtime payload checksum mismatch: " + source)
            with open(os.path.join(ROOT, source), "rb") as stream:
                if stream.read() != data:
                    raise ValueError("runtime payload differs from checkout: " + source)
            targets = deploy.targets_for(source)
            if not targets:
                raise ValueError("runtime source has no installation mapping: " + source)
            for target, _mode in targets:
                if inventory is not None and inventory.get(target) != actual:
                    raise ValueError("installed runtime differs or is absent: " + target)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="verify-installed-image.py")
    ap.add_argument("--asset-dir", default=DEFAULT_DIR)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--expected-version", default=None,
                    help="defaults to this checkout's VERSION; historical audits must specify their version")
    ap.add_argument("--runtime-payload", help="verify CI payload against checkout and captured installed inventory")
    ap.add_argument("--source-only", action="store_true", help="verify runtime payload against checkout and installation mapping, without claiming physical capture")
    args = ap.parse_args(argv)
    if args.source_only:
        if not args.runtime_payload or args.expected_version or args.json:
            ap.error("--source-only requires --runtime-payload and does not accept --expected-version or --json")
        try:
            with open(os.path.join(ROOT, "VERSION"), encoding="utf-8") as stream:
                version = stream.read().strip()
            verify_runtime_payload(args.runtime_payload, None, "v" + version.lstrip("v"))
        except (OSError, EOFError, ValueError, KeyError, tarfile.TarError) as exc:
            return fail("source runtime payload: " + str(exc))
        print("Source runtime payload verified; physical capture not asserted")
        return 0

    manifest_path = os.path.join(args.asset_dir, "INSTALLED-IMAGES.json")
    if not os.path.isfile(manifest_path):
        print("missing manifest: " + manifest_path, file=sys.stderr)
        return 2
    try:
        manifest = json.load(open(manifest_path))
    except (OSError, ValueError) as exc:
        print("cannot read manifest: %s" % exc, file=sys.stderr)
        return 2

    expected = args.expected_version
    if expected is None:
        with open(os.path.join(ROOT, "VERSION"), encoding="utf-8") as stream:
            expected = stream.read().strip()
    expected = expected if expected.startswith("v") else "v" + expected
    if (manifest.get("source", {}).get("repository_version") != expected or
            manifest.get("ci_built_image", {}).get("release") != expected or
            manifest.get("ci_built_image", {}).get("asset") not in
            ("nuxel-%s-beyond2lte.tar.gz" % expected, "nuxel-%s-s10plus.tar.gz" % expected)):
        return fail("capture/rebuilt-image version differs from " + expected)
    source = manifest.get("source", {})
    if (args.expected_version is None or "installed_version" in source) and source.get("installed_version") != expected:
        return fail("measured installed version is missing or differs from " + expected)
    try:
        inventory = verify_inventory(args.asset_dir, manifest.get("installed_userspace_manifest") or {})
        if args.runtime_payload:
            verify_runtime_payload(args.runtime_payload, inventory, expected)
    except (OSError, EOFError, ValueError, KeyError, tarfile.TarError) as exc:
        return fail("userspace inventory: " + str(exc))

    rec = manifest.get("installed_boot_image") or {}
    name = rec.get("file")
    if not name or os.path.basename(name) != name:
        return fail("manifest has no installed_boot_image.file")
    path = os.path.join(args.asset_dir, name)
    if not os.path.isfile(path):
        return fail("shipped installed image is missing: " + path)

    gz = open(path, "rb").read()
    try:
        image = gzip.decompress(gz)
    except (OSError, EOFError) as exc:
        return fail("gzip stream is invalid: %s" % exc)

    checks = []
    def check(label, ok, detail=""):
        checks.append((label, bool(ok), detail))
        if not ok:
            print("  [FAIL] %s %s" % (label, detail), file=sys.stderr)
        elif not args.quiet:
            print("  [ok]   %s %s" % (label, detail))
        return bool(ok)

    ok = True
    ok &= check("userspace inventory integrity and release version", True, expected)
    ok &= check("decompressed SHA-256 matches the manifest",
                sha256(image) == rec.get("sha256"),
                "%s" % sha256(image))
    ok &= check("decompressed byte count matches the manifest",
                len(image) == rec.get("bytes"), "%d bytes" % len(image))
    ok &= check("gzip file SHA-256 matches the manifest",
                sha256(gz) == rec.get("gz_sha256"), sha256(gz))
    ok &= check("gzip byte count matches the manifest", len(gz) == rec.get("gz_bytes"))

    if len(image) < 2048:
        return fail("image is shorter than one page")
    ok &= check("ANDROID! header", image[:8] == b"ANDROID!", repr(image[:8]))
    kernel_bytes, kernel_addr, ramdisk_bytes, ramdisk_addr = struct.unpack_from("<4I", image, 8)
    page_size, header_version = struct.unpack_from("<II", image, 36)
    header_size = struct.unpack_from("<I", image, 1644)[0] if len(image) >= 1648 else 0
    hdr = manifest.get("boot_header") or {}
    ok &= check("page size is 2048", page_size == 2048, str(page_size))
    ok &= check("header version is 1 (S-Boot v1 container)", header_version == 1, str(header_version))
    ok &= check("header size is 1648", header_size == 1648, str(header_size))
    if page_size != 2048 or header_version != 1 or header_size != 1648:
        return fail("unsupported boot header layout")
    ok &= check("kernel size matches the manifest", kernel_bytes == hdr.get("kernel_bytes"),
                "%d vs %s" % (kernel_bytes, hdr.get("kernel_bytes")))
    ok &= check("ramdisk size matches the manifest", ramdisk_bytes == hdr.get("ramdisk_bytes"),
                "%d vs %s" % (ramdisk_bytes, hdr.get("ramdisk_bytes")))
    ok &= check("load addresses match the manifest",
                (hex(kernel_addr), hex(ramdisk_addr), hex(struct.unpack_from("<I", image, 32)[0])) ==
                (hdr.get("kernel_addr"), hdr.get("ramdisk_addr"), hdr.get("tags_addr")),
                "kernel=%s ramdisk=%s tags=%s" % (hex(kernel_addr), hex(ramdisk_addr), hex(struct.unpack_from("<I", image, 32)[0])))
    cmdline = image[64:576].split(b"\0", 1)[0].split()
    device_args = [arg for arg in cmdline if arg.startswith(b"nuxel.device=")]
    ok &= check("cmdline selects only beyond2lte", device_args in ([b"nuxel.device=beyond2lte"], [b"nuxel.device=s10plus"]))
    ok &= check("ramdisk is nonempty", ramdisk_bytes > 0)

    kernel_off = page_size
    ramdisk_off = kernel_off + ((kernel_bytes + page_size - 1) // page_size) * page_size
    kernel = image[kernel_off:kernel_off + kernel_bytes]
    ramdisk = image[ramdisk_off:ramdisk_off + ramdisk_bytes]
    payloads = manifest.get("payloads") or {}
    ok &= check("kernel is a RAW arm64 Image (never gzip)", kernel[:2] != b"\x1f\x8b")
    ok &= check("kernel arm64 magic at offset 56", kernel[56:60] == ARM64_MAGIC, repr(kernel[56:60]))
    ok &= check("kernel SHA-256 matches the manifest",
                sha256(kernel) == payloads.get("kernel_sha256"), sha256(kernel))
    ok &= check("ramdisk SHA-256 matches the manifest",
                sha256(ramdisk) == payloads.get("ramdisk_sha256"), sha256(ramdisk))
    ok &= check("declared image end fits the released bytes",
                payloads.get("declared_image_end") == ramdisk_off + ramdisk_bytes
                and ramdisk_off + ramdisk_bytes <= len(image), str(len(image)))

    # A full-partition claim requires equality, including any trailing bytes.
    part = manifest.get("installed_boot_partition") or {}
    ok &= check("full BOOT partition equals the shipped image",
                part.get("bytes") == len(image) and part.get("sha256") == sha256(image)
                and part.get("captured") is True and part.get("shipped") is True)

    if args.json or not args.quiet:
        print(json.dumps({
            "verdict": "PASS" if ok else "FAIL",
            "asset": path,
            "gz_bytes": len(gz),
            "gz_sha256": sha256(gz),
            "image_bytes": len(image),
            "image_sha256": sha256(image),
            "kernel_sha256": sha256(kernel),
            "ramdisk_sha256": sha256(ramdisk),
            "checks": [{"label": label, "ok": passed, "detail": detail}
                       for label, passed, detail in checks],
        }, indent=2))
    if not ok:
        print("installed-image: FAIL", file=sys.stderr)
        return 1
    print("installed-image: PASS — BOOT and userspace inventory match recorded capture; live provenance requires device verification")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Static, non-destructive validation for SCOOPAGEDDON R3 artifacts."""
from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TREES = [ROOT / "scripts/fedora", ROOT / "vm", ROOT / "docs/engineering"]
JSON_FILES = [
    ROOT / "vm/inventory/fedora-toolchains.json",
    ROOT / "vm/inventory/fedora-vms.json",
    ROOT / "vm/provisioning/fedora-host/host-fingerprint.json",
    ROOT / "vm/provisioning/fedora-host/gpu-worker-profile.json",
    ROOT / "scripts/fedora/nuxel-variants/x-nuxel-r10-work/tools/s10plus/r10/asset-manifest.json",
    ROOT / "scripts/manifests/tooling-inventory.json",
    ROOT / "scripts/manifests/tooling-provenance.json",
    ROOT / "scripts/manifests/boot-chain-inventory.json",
    ROOT / "scripts/manifests/device-cleanup-candidates.json",
    ROOT / "scripts/manifests/qualification-results.json",
    ROOT / "vm/inventory/mac-vms.json",
    ROOT / "vm/inventory/toolchains.json",
]
FORBIDDEN_SUFFIXES = {
    ".qcow2", ".qcow", ".vdi", ".vmdk", ".vhd", ".vhdx", ".ova", ".ovf",
    ".iso", ".img", ".raw", ".gguf", ".safetensors", ".pt", ".pth", ".ckpt",
    ".pem", ".key", ".p12", ".pfx", ".ovpn", ".kdbx",
}
FORBIDDEN_NAMES = {
    "id_rsa", "id_ed25519", "id_ecdsa", "id_dsa", "authorized_keys",
    "known_hosts", "shadow", "gshadow", "smbpasswd",
}
SECRET_PATTERNS = [
    re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC |DSA )?PRIVATE KEY-----"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    re.compile(r"(?i)(?:api[_-]?key|token|secret|password|passwd)\s*[=:]\s*[\"'][^\"']{12,}[\"']"),
]
PRIVATE_NETWORK_PATTERN = re.compile(r"\b10\.11\.12\.\d{1,3}\b")


def check(results: list[tuple[bool, str]], condition: bool, label: str) -> None:
    results.append((bool(condition), label))


def main() -> int:
    results: list[tuple[bool, str]] = []
    for path in JSON_FILES:
        try:
            json.loads(path.read_text(encoding="utf-8"))
            check(results, True, f"JSON parse: {path.relative_to(ROOT)}")
        except Exception as exc:
            check(results, False, f"JSON parse: {path.relative_to(ROOT)}: {exc}")

    manifest = ROOT / "scripts/tooling-manifest.tsv"
    if manifest.is_file():
        with manifest.open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle, delimiter="\t"))
        required = {
            "repo_path", "source_host", "origin_path", "origin_sha256",
            "delivered_sha256", "kind", "safety", "transform",
        }
        check(results, bool(rows) and required.issubset(rows[0].keys()), "manifest columns")
        bad_rows = []
        for row in rows:
            path = ROOT / row["repo_path"]
            if not path.is_file():
                bad_rows.append(f"missing {row['repo_path']}")
                continue
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest != row["delivered_sha256"]:
                bad_rows.append(f"hash {row['repo_path']}")
        check(results, not bad_rows, "Unified manifest delivered hashes" + (f": {bad_rows[:4]}" if bad_rows else ""))

    checked_files = 0
    violations: list[str] = []
    for tree in TREES:
        if not tree.exists():
            continue
        for path in tree.rglob("*"):
            if path.is_symlink():
                target = (path.parent / os.readlink(path)).resolve()
                if ROOT.resolve() not in target.parents and target != ROOT.resolve():
                    violations.append(f"external symlink: {path.relative_to(ROOT)} -> {target}")
                if "nuxel-scavenge-vault" in str(target):
                    violations.append(f"vault symlink: {path.relative_to(ROOT)}")
                continue
            if not path.is_file():
                continue
            checked_files += 1
            rel = path.relative_to(ROOT)
            if path.suffix.lower() in FORBIDDEN_SUFFIXES:
                violations.append(f"forbidden suffix: {rel}")
            if path.name.lower() in FORBIDDEN_NAMES:
                violations.append(f"forbidden name: {rel}")
            if path.stat().st_size > 2 * 1024 * 1024:
                violations.append(f"large file >2 MiB: {rel}")
            if path.stat().st_size > 1024 * 1024 and rel.parts[:2] != ("scripts", "s10plus-debug-pack"):
                violations.append(f"large R3 file >1 MiB: {rel}")
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            for pattern in SECRET_PATTERNS:
                if pattern.search(text):
                    violations.append(f"secret-pattern match ({pattern.pattern[:24]}): {rel}")
                    break
            if PRIVATE_NETWORK_PATTERN.search(text):
                violations.append(f"private lab address remains: {rel}")
    check(results, not violations, f"R3 tree safety scan ({checked_files} files)" + (f": {violations[:8]}" if violations else ""))

    passed = sum(1 for ok, _ in results if ok)
    for ok, label in results:
        print(("PASS " if ok else "FAIL ") + label)
    print(f"SUMMARY: {passed}/{len(results)} checks passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())

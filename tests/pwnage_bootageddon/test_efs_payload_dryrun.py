"""BOOTAGEDDON R4 — EFS standalone payload offline round-trip.

Builds the three EFS artifacts from branch source, then installs / rolls back
inside a temporary root through the real scripts/nuxel-live-install.py
(--root --files-only --no-restart).  No mount, umount, systemctl or block
device is ever touched.
"""
import hashlib
import json
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BUILDER = ROOT / "tools/bootageddon/r4/build-efs-payload.py"
INSTALLER = ROOT / "scripts/nuxel-live-install.py"
TARGETS = [
    "/usr/libexec/nuxel/nuxel-efs-readonly",
    "/etc/systemd/system/nuxel-efs-readonly.service",
    "/etc/systemd/system/nuxel-fp-ree-runtime.service.d/20-efs-ordering.conf",
]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _install(root: Path, payload: Path, stamp: str):
    subprocess.run(
        [sys.executable, str(INSTALLER), "--payload", str(payload),
         "--root", str(root), "--files-only", "--no-restart", "--stamp", stamp],
        check=True, capture_output=True, text=True,
    )


def test_efs_payload_source_hashes(tmp_path):
    out = tmp_path / "out"
    subprocess.run([sys.executable, str(BUILDER), "--out", str(out)], check=True)
    man = json.loads((out / "MANIFEST.json").read_text())
    # every proposed target hash equals the branch source file
    src = {
        "/usr/libexec/nuxel/nuxel-efs-readonly": "tools/fingerprint/runtime/nuxel-efs-readonly",
        "/etc/systemd/system/nuxel-efs-readonly.service": "tools/fingerprint/runtime/nuxel-efs-readonly.service",
        "/etc/systemd/system/nuxel-fp-ree-runtime.service.d/20-efs-ordering.conf": "tools/fingerprint/runtime/20-efs-ordering.conf",
    }
    for e in man["proposed"]:
        assert e["sha256"] == sha(ROOT / src[e["target"]])
    with tarfile.open(out / "efs-standalone.tgz") as t:
        plan = json.load(t.extractfile("plan.json"))
    assert {p["target"] for p in plan} == set(TARGETS)


def test_efs_payload_install_and_rollback_in_temp_root(tmp_path):
    out = tmp_path / "out"
    subprocess.run([sys.executable, str(BUILDER), "--out", str(out)], check=True)
    root = tmp_path / "root"
    root.mkdir()
    # Seed a "live" pre-state: legacy drop-in that requires the mount unit.
    dropin = root / "etc/systemd/system/nuxel-fp-ree-runtime.service.d/20-efs-ordering.conf"
    dropin.parent.mkdir(parents=True)
    legacy = b"[Unit]\nRequires=mnt-vendor-efs.mount\nAfter=mnt-vendor-efs.mount\nRequiresMountsFor=/mnt/vendor/efs\n"
    dropin.write_bytes(legacy)
    _install(root, out / "efs-standalone.tgz", "proposed")
    with tarfile.open(out / "efs-standalone.tgz") as t:
        plan = json.load(t.extractfile("plan.json"))
    for e in plan:
        p = root / e["target"].lstrip("/")
        assert p.exists() and sha(p) == e["sha256"]
        assert (p.stat().st_mode & 0o777) == e["mode"]
    directives = [ln for ln in dropin.read_text().splitlines() if ln and not ln.startswith("#")]
    assert "Requires=nuxel-efs-readonly.service" in directives
    assert "After=nuxel-efs-readonly.service" in directives
    assert not any(ln.startswith("RequiresMountsFor=") for ln in directives)
    # rollback with a template copy of the legacy drop-in
    tmpl = tmp_path / "tmpl"
    tmpl.mkdir()
    (tmpl / "20-efs-ordering.conf").write_bytes(legacy)
    subprocess.run([sys.executable, str(BUILDER), "--out", str(out),
                    "--rollback-templates", str(tmpl)], check=True)
    _install(root, out / "efs-rollback.tgz", "rollback")
    assert dropin.read_bytes() == legacy

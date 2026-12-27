"""Exercise the actual staging script without a device or root privileges."""
import hashlib
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools/s10plus/a67/stage-gpu-egl-flatpak.sh"
NAMES = ("libgallium_dri.so", "libEGL_mesa.so.0.0.0")


def setup(tmp_path):
    source = tmp_path / "host"
    source.mkdir()
    entries = []
    for name in NAMES:
        data = ("qualified:" + name).encode()
        (source / name).write_bytes(data)
        entries.append({"source": name, "sha256": hashlib.sha256(data).hexdigest()})
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"files": entries}))
    dest = tmp_path / "image-stage" / "var/lib/nuxel/gpu-egl"
    env = dict(os.environ, LICENSE_BIN=str(source), NUXEL_GPU_MANIFEST=str(manifest),
               NUXEL_GPU_EGL_RUNTIME_DEST="/var/lib/nuxel/gpu-egl")
    env.pop("MESA_OUT", None)
    return source, dest, env


def run(dest, env):
    return subprocess.run(["bash", str(SCRIPT), str(dest)], env=env,
                          capture_output=True, text=True)


def test_stage_exact_qualified_pair_and_runtime_icd(tmp_path):
    source, dest, env = setup(tmp_path)
    result = run(dest, env)
    assert result.returncode == 0, result.stderr
    for name in NAMES:
        assert (dest / "lib" / name).read_bytes() == (source / name).read_bytes()
    assert (dest / "lib/dri/panfrost_dri.so").resolve() == (dest / "lib/libgallium_dri.so")
    icd = json.loads((dest / "egl-kbase.json").read_text())
    assert icd["ICD"]["library_path"] == "/var/lib/nuxel/gpu-egl/lib/libEGL_mesa.so.0.0.0"


def test_reject_stale_build_without_altering_existing_stage(tmp_path):
    source, dest, env = setup(tmp_path)
    assert run(dest, env).returncode == 0
    stale = tmp_path / "old-build"
    stale.mkdir()
    for name in NAMES:
        (stale / name).write_bytes(b"old")
    result = run(dest, dict(env, MESA_OUT=str(stale)))
    assert result.returncode != 0
    assert "unqualified" in result.stderr
    for name in NAMES:
        assert (dest / "lib" / name).read_bytes() == (source / name).read_bytes()


def test_vendor_replacement_keeps_old_open_inode(tmp_path):
    source, dest, env = setup(tmp_path)
    assert run(dest, env).returncode == 0
    target = dest / "lib" / NAMES[0]
    with target.open("rb") as opened:
        old = opened.read()
        opened.seek(0)
        inode = os.fstat(opened.fileno()).st_ino
        newer = b"new-qualified-generation"
        (source / NAMES[0]).write_bytes(newer)
        manifest = Path(env["NUXEL_GPU_MANIFEST"])
        doc = json.loads(manifest.read_text())
        doc["files"][0]["sha256"] = hashlib.sha256(newer).hexdigest()
        manifest.write_text(json.dumps(doc))
        result = run(dest, env)
        assert result.returncode == 0, result.stderr
        assert target.read_bytes() == newer
        assert opened.read() == old
        assert target.stat().st_ino != inode

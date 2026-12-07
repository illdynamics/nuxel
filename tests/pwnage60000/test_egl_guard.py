"""PERF18: fail-closed runtime EGL symlink guardian tests."""
import hashlib
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "services/nuxel-s10/bin/nuxel-egl-guard.sh"
MANIFEST = ROOT / "release/s10plus/gpu/gpu-manifest.json"

PINNED_SHA = next(f["sha256"]
                  for f in json.loads(MANIFEST.read_text())["files"]
                  if f["install"] == "/usr/lib64/libEGL_mesa.so.0.0.0")


def make_stage(tmp_path, kbase_bytes, link=None, pinned=True):
    stage = tmp_path / "root"
    (stage / "usr/lib64").mkdir(parents=True)
    kbase = stage / "usr/lib64/libEGL_mesa.so.0.0.0"
    kbase.write_bytes(kbase_bytes)
    if link == "regular":
        (stage / "usr/lib64/libEGL_mesa.so.0").write_bytes(b"not a symlink")
    elif link is not None:
        (stage / "usr/lib64/libEGL_mesa.so.0").symlink_to(link)
    m = stage / "usr/share/nuxel/gpu-manifest.json"
    m.parent.mkdir(parents=True)
    want = PINNED_SHA if pinned else hashlib.sha256(kbase_bytes).hexdigest()
    m.write_text(json.dumps({"files": [
        {"install": "/usr/lib64/libEGL_mesa.so.0.0.0", "sha256": want}]}))
    state = stage / "run/nuxel-egl-guard.state"
    log = stage / "var/lib/nuxel/egl-guard.log"
    state.parent.mkdir(parents=True)
    log.parent.mkdir(parents=True)
    return stage, state, log


def run_guard(stage):
    env = dict(os.environ,
               NUXEL_EGL_GUARD_LINK=f"{stage}/usr/lib64/libEGL_mesa.so.0",
               NUXEL_EGL_GUARD_KBASE=f"{stage}/usr/lib64/libEGL_mesa.so.0.0.0",
               NUXEL_EGL_GUARD_MANIFEST=f"{stage}/usr/share/nuxel/gpu-manifest.json",
               NUXEL_EGL_GUARD_STATE=f"{stage}/run/nuxel-egl-guard.state",
               NUXEL_EGL_GUARD_LOG=f"{stage}/var/lib/nuxel/egl-guard.log",
               NUXEL_EGL_GUARD_PROFILE=f"{stage}/etc/nuxel/graphics/graphics-profile.json")
    return subprocess.run([str(SCRIPT)], capture_output=True, text=True, env=env)


def test_guard_repairs_drifted_link(tmp_path):
    stage, state, _ = make_stage(tmp_path, b"kbase", link="libEGL_mesa.so.0.0.0.nuxel-bak", pinned=False)
    p = run_guard(stage)
    assert p.returncode == 0, p.stdout + p.stderr
    target = stage / "usr/lib64/libEGL_mesa.so.0"
    assert target.is_symlink()
    assert target.readlink().name == "libEGL_mesa.so.0.0.0"
    assert "repaired" in state.read_text()


def test_guard_noop_when_link_correct(tmp_path):
    stage, state, _ = make_stage(tmp_path, b"kbase", link="libEGL_mesa.so.0.0.0", pinned=False)
    p = run_guard(stage)
    assert p.returncode == 0, p.stdout + p.stderr
    assert "ok" in state.read_text()


def test_guard_creates_missing_link(tmp_path):
    stage, state, _ = make_stage(tmp_path, b"kbase", link=None, pinned=False)
    p = run_guard(stage)
    assert p.returncode == 0, p.stdout + p.stderr
    assert (stage / "usr/lib64/libEGL_mesa.so.0").is_symlink()


def test_guard_rejects_regular_file(tmp_path):
    stage, state, _ = make_stage(tmp_path, b"kbase", link="regular", pinned=False)
    p = run_guard(stage)
    assert p.returncode == 1
    assert "fail" in state.read_text()


def test_guard_fails_closed_when_kbase_missing(tmp_path):
    stage, state, _ = make_stage(tmp_path, b"kbase", link="libEGL_mesa.so.0.0.0.nuxel-bak", pinned=False)
    (stage / "usr/lib64/libEGL_mesa.so.0.0.0").unlink()
    p = run_guard(stage)
    assert p.returncode == 1
    assert "fail" in state.read_text()
    assert (stage / "usr/lib64/libEGL_mesa.so.0").readlink().name == "libEGL_mesa.so.0.0.0.nuxel-bak"


def test_guard_fails_closed_on_hash_mismatch(tmp_path):
    # pinned=True uses the real manifest hash, so a tampered kbase must fail.
    stage, state, _ = make_stage(tmp_path, b"tampered-kbase", link="libEGL_mesa.so.0.0.0.nuxel-bak", pinned=True)
    p = run_guard(stage)
    assert p.returncode == 1
    assert "fail" in state.read_text()
    assert (stage / "usr/lib64/libEGL_mesa.so.0").readlink().name == "libEGL_mesa.so.0.0.0.nuxel-bak"


def test_guard_never_deletes_stock_backup(tmp_path):
    stage, _, _ = make_stage(tmp_path, b"kbase", link="libEGL_mesa.so.0.0.0.nuxel-bak", pinned=False)
    backup = stage / "usr/lib64/libEGL_mesa.so.0.0.0.nuxel-bak"
    backup.write_bytes(b"stock backup")
    p = run_guard(stage)
    assert p.returncode == 0
    assert backup.read_bytes() == b"stock backup"


def test_guard_reports_target_fps_drift(tmp_path):
    stage, state, _ = make_stage(tmp_path, b"kbase", link=None, pinned=False)
    prof = stage / "etc/nuxel/graphics/graphics-profile.json"
    prof.parent.mkdir(parents=True)
    prof.write_text(json.dumps({"presentation": {"target_fps": 30}}))
    p = run_guard(stage)
    assert p.returncode == 0
    assert "target_fps_prof=30" in state.read_text()


def test_service_unit_is_wired_before_session():
    unit = ROOT / "services/nuxel-s10/systemd/nuxel-egl-guard.service"
    text = unit.read_text()
    assert "Before=nuxel-wayland.service" in text
    assert "ExecStart=/usr/lib/nuxel/nuxel-egl-guard.sh" in text
    assert "WantedBy=multi-user.target" in text


def test_guard_rejects_missing_or_invalid_manifest(tmp_path):
    stage, state, _ = make_stage(tmp_path, b"kbase", link="libEGL_mesa.so.0.0.0.nuxel-bak", pinned=False)
    manifest = stage / "usr/share/nuxel/gpu-manifest.json"
    manifest.unlink()
    for payload in (None, "{", '{"files":[]}', '{"files":[{"install":"/usr/lib64/libEGL_mesa.so.0.0.0","sha256":"bad"}]}'):
        if payload is not None:
            manifest.write_text(payload)
        result = run_guard(stage)
        assert result.returncode == 1, result.stdout + result.stderr
        assert "missing or invalid pinned EGL hash" in state.read_text()
        assert (stage / "usr/lib64/libEGL_mesa.so.0").readlink().name == "libEGL_mesa.so.0.0.0.nuxel-bak"

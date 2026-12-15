"""Offline tests for nuxel-orientationd against a fake root (NUXEL_ROOT)."""

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DAEMON = os.path.join(HERE, "..", "nuxel-orientationd")


def run(root, *args, env=None):
    e = {"NUXEL_ROOT": root, "PATH": os.environ.get("PATH", "")}
    if env:
        e.update(env)
    return subprocess.run(
        [sys.executable, DAEMON, *args], capture_output=True, text=True, env=e)


def test_status_json(tmp_path):
    r = run(str(tmp_path), "status", "--json")
    assert r.returncode == 0, r.stderr
    doc = json.loads(r.stdout)
    # v0.9.80-beta: the fresh-install default is full Auto.
    assert doc["mode"] == "auto"
    assert doc["auto"] is True
    assert doc["allowed"] == [0, 90, 180, 270]
    # No live sensor in a fake root -> Auto is truthfully blocked, not faked.
    assert doc["auto_state"] == "blocked_sensor_unavailable"
    assert doc["effective_orientation"] == 0
    # calibration must be honestly unverified
    assert doc["calibration"]["mount_matrix"] == "unverified"
    assert doc["compositor"]["transform_available"] is False


def test_modes_lists_seven(tmp_path):
    r = run(str(tmp_path), "modes", "--json")
    doc = json.loads(r.stdout)
    assert len(doc) == 7
    names = {m["mode"] for m in doc}
    assert names == {"portrait", "reverse-portrait", "landscape",
                     "reverse-landscape", "auto", "auto-portrait", "auto-landscape"}
    assert all(isinstance(m["allowed"], list) for m in doc)
    assert all(isinstance(m["auto"], bool) for m in doc)


def test_set_persists_and_get_returns(tmp_path):
    # This tests persistence, not a successful transform on a nonexistent
    # compositor. Actual apply/rollback is exercised in test_runtime_trial.py.
    r = run(str(tmp_path), "set", "landscape", "--no-apply", "--json")
    assert r.returncode == 0, r.stderr
    doc = json.loads(r.stdout)
    assert doc["success"] is True
    assert doc["mode"] == "landscape"
    assert doc["effective_orientation"] == 90
    # persisted state file exists under the fake root
    state = os.path.join(str(tmp_path), "var", "lib", "nuxel", "orientation", "state.json")
    assert os.path.exists(state)
    with open(state) as f:
        assert json.load(f)["mode"] == "landscape"
    r2 = run(str(tmp_path), "get", "--json")
    assert json.loads(r2.stdout) == "landscape"


def test_set_rejects_garbage(tmp_path):
    r = run(str(tmp_path), "set", "six", "--json")
    doc = json.loads(r.stdout)
    assert doc["success"] is False
    assert "unknown orientation mode" in doc["error"]


def test_set_auto_portrait_from_landscape_picks_legal(tmp_path):
    # Start in landscape, then switch to auto_portrait: 90 is disallowed -> 0 or 180
    run(str(tmp_path), "set", "landscape", "--no-apply", "--json")
    r = run(str(tmp_path), "set", "auto-portrait", "--no-apply", "--json")
    doc = json.loads(r.stdout)
    assert doc["success"] is True
    assert doc["effective_orientation"] in (0, 180)
    assert doc["auto"] is True
    assert doc["auto_state"] == "blocked_sensor_unavailable"


def test_selftest_passes(tmp_path):
    r = run(str(tmp_path), "selftest")
    assert "PASS" in r.stdout


def test_status_reports_sensor_unavailable_without_hardware(tmp_path):
    r = run(str(tmp_path), "status", "--json")
    doc = json.loads(r.stdout)
    # no real IIO/DBus sensor on this host -> iio-accel and proxy unavailable
    assert doc["sensor"]["available"] is False


def test_failed_apply_restores_last_verified_orientation(tmp_path, monkeypatch):
    """A failed transform must never advance effective_orientation."""
    import importlib.util
    import importlib.machinery
    loader = importlib.machinery.SourceFileLoader("nuxel_orientationd_test", DAEMON)
    spec = importlib.util.spec_from_loader(loader.name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    cfg = mod.DEFAULT_CONFIG
    cfg = dict(cfg)
    cfg["compositor"] = dict(cfg["compositor"])
    rt = mod.Runtime(cfg)
    rt.mode = "landscape"
    rt.effective = rt.requested = 90
    rt.orientator.current = 90
    rt.display = {"output": "HEADLESS-1", "transform": "270", "scale": 1.0,
                  "logical_width": 1520, "logical_height": 720, "applied": True}
    calls = []
    def fake_apply(orientation, config=None, **kwargs):
        calls.append(orientation)
        if orientation == 180:
            return {"applied": False, "error": "simulated compositor rejection"}
        return {"applied": True, "output": "HEADLESS-1", "transform": "270",
                "scale": 1.0, "logical_width": 1520, "logical_height": 720}
    monkeypatch.setattr(mod.apply_mod, "apply_transform", fake_apply)
    monkeypatch.setattr(rt, "_persist", lambda: None)
    monkeypatch.setattr(rt, "_publish", lambda: None)
    monkeypatch.setattr(rt, "_snapshot_good", lambda: None)
    assert rt._apply(180) is False
    assert calls == [180, 90]
    assert rt.effective == 90
    assert rt.requested == 90
    assert rt.transition_state == "rolled_back"


def test_quick_toggle_direct_path_auto_locked_auto(tmp_path):
    """The binary Quick Settings toggle through the CLI/direct owner path."""
    import importlib.machinery
    import importlib.util
    import types
    import nuxel_orientation.apply as apply_mod

    os.environ["NUXEL_ROOT"] = str(tmp_path)
    loader = importlib.machinery.SourceFileLoader("r9_daemon_toggle", DAEMON)
    spec = importlib.util.spec_from_loader(loader.name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    mod.ROOT = str(tmp_path)
    # No compositor in a fake root: fake the transform + readback.
    def fake_apply(deg, config=None, **kw):
        return {"applied": True, "display_verified": True, "backend": "fake",
                "output": "OUT", "transform": apply_mod.transform_for(deg, config),
                "logical_width": 360, "logical_height": 760, "scale": 2.0, "error": ""}
    mod.apply_mod.apply_transform = fake_apply
    mod.apply_mod.output_status = lambda *a, **k: {
        "output": "OUT", "transform": "normal", "scale": 2.0, "applied": True}
    mod.sensor_probe = lambda config, start=False: {
        "sources": [], "available": False, "preferred": None, "hub": {}}
    # Fresh default is Auto: toggle -> Locked (portrait), toggle -> Auto.
    st = mod.request_toggle_auto(mod.load_config())
    assert st["success"] is True
    assert st["mode"] == "portrait"
    assert st["global_mode"] == "portrait"
    st2 = mod.request_toggle_auto(mod.load_config())
    assert st2["success"] is True
    assert st2["mode"] == "auto"
    assert st2["global_mode"] == "auto"


def test_global_toggle_under_scope_targets_owner_snapshot_not_app_pose(tmp_path):
    """QS under a forced app changes global policy without repainting the app."""
    from nuxel_orientation.scopes import OrientationScopes
    scopes = OrientationScopes()
    scopes.begin("org.example.Game", "landscape",
                 {"mode": "auto", "effective_orientation": 180, "auto": True})
    assert scopes.begin("org.nuxel.Notes", "portrait",
                        {"mode": "auto", "effective_orientation": 0, "auto": True}) is not None
    snap = scopes.snapshot()
    assert snap["mode"] == "auto" and snap["effective_orientation"] == 180
    scopes.retarget_snapshot("reverse-portrait", snap["effective_orientation"])
    assert scopes.snapshot()["mode"] == "reverse-portrait"
    assert scopes.current() == ("org.nuxel.Notes", "portrait")
    action = scopes.release("org.nuxel.Notes")
    assert action["kind"] == "apply"
    assert action["pose"] == "landscape"

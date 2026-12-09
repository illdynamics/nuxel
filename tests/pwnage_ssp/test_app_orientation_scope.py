#!/usr/bin/env python3
"""Application-scoped orientation lifecycle (bridge side + daemon model).

Guards the PERF18W final-polish contract:

  * an application orientation is a SCOPE, not a global mode write;
  * begin captures the previous policy through the orientation daemon;
  * release/cleanup/failed-apply all restore it;
  * no per-app pose means the device orientation is NEVER touched;
  * Home never releases a still-mapped backgrounded app's scope.
"""
import importlib.util
import json
import re
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
fails = []


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  %s" % (detail,)))
    if not cond:
        fails.append(name)


api_path = ROOT / "services/nuxel-bridge/src/api.py"
src = api_path.read_text()

check("bridge has scope begin helper", "def begin_app_orientation(app_id, surface_id=None):" in src)
check("bridge has scope release helper", "def release_app_orientation(app_id, surface_id=None):" in src)
check("bridge has scope cleanup helper", "def cleanup_app_scopes():" in src)
check("begin talks to nuxel-orientationd app-scope",
      '"app-scope", "set", app_id, pose' in src)
check("release talks to nuxel-orientationd app-scope",
      '"app-scope", "release", app_id' in src)
check("cleanup talks to nuxel-orientationd app-scope",
      '"app-scope", "cleanup"' in src)
check("launch path uses scope begin",
      "doc = begin_app_orientation(app_id, self._resolve_surface_id(app_id))" in src)
check("no-pose launch does not rotate the device",
      'doc.get("error") == "no_scope_pose"' in src)
check("apply-orientation RPC is scope-backed",
      'doc = begin_app_orientation(app_id)' in src)
check("closing an app releases its scope",
      "release_app_orientation(app_id)" in src)
check("Home does not release a live app scope",
      'scope = current_app_scope()\n        if scope.get("stack"):' in src)
check("focus watcher reaper is the scope watcher",
      "target=_orientation_scope_watch_worker" in src)
check("bridge releases scopes from its own toplevel listing",
      "_resolve_scope_identity(app, present)" in src)
check("old unconditional focus-watch FORCE gone",
      "orientation focus-watch FORCE" not in src)

daemon = (ROOT / "services/nuxel-orientation/nuxel-orientationd").read_text()
check("daemon has app-scope CLI", 'if cmd == "app-scope":' in daemon)
check("daemon persists scope stack", 'SCOPES_STATE_PATH = "/var/lib/nuxel/orientation/scopes.json"' in daemon)
check("daemon captures owner policy before applying", "def _policy_capture(config):" in daemon)
check("daemon restores the captured mode (not portrait)",
      "restore -> set the captured OWNER policy again" in daemon
      and '_daemon_scope_ipc("scope_cleanup", mode,' in daemon)
check("scope cleanup applies the captured orientation (not a chosen guess)",
      'want = doc.get("target_orientation")' in daemon
      and 'self._apply(want, "scope-cleanup")' in daemon)
check("daemon scope transitions run as itself (fork-aware)",
      "int(fields[1]) == daemon" in daemon)
check("daemon reconcile is bridge-driven (no private listing guess)",
      "def _app_scope_reconcile(config, active_apps):" in daemon)
check("steady-state tick does not re-emit presenter sidecars",
      "self._publish(republish=False)" in daemon)

model = (ROOT / "services/nuxel-orientation/nuxel_orientation/scopes.py").read_text()
check("model is pure (no subprocess import)",
      not re.search(r"^import subprocess", model, re.M))
check("model validates fixed poses", "a scope pose must be fixed" in model)

# Exists-on-disk unit tests too.
check("pure model tests exist",
      (ROOT / "services/nuxel-orientation/tests/test_scopes.py").exists())


class FakeProc:
    def __init__(self, rc=0, out="{}"):
        self.returncode = rc
        self.stdout = out
        self.stderr = ""


def load_api():
    if "dbus" not in sys.modules:
        dbus_stub = types.ModuleType("dbus")
        dbus_stub.__path__ = []
        dbus_stub.SystemBus = lambda *a, **k: None
        dbus_stub.Interface = lambda *a, **k: None
        dbus_stub.exceptions = types.SimpleNamespace(DBusException=Exception)
        mainloop_stub = types.ModuleType("dbus.mainloop")
        glib_stub = types.ModuleType("dbus.mainloop.glib")
        glib_stub.DBusGMainLoop = lambda *a, **k: None
        mainloop_stub.glib = glib_stub
        sys.modules["dbus"] = dbus_stub
        sys.modules["dbus.mainloop"] = mainloop_stub
        sys.modules["dbus.mainloop.glib"] = glib_stub
    spec = importlib.util.spec_from_file_location("br_api_scope", api_path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["br_api_scope"] = mod
    spec.loader.exec_module(mod)
    return mod


try:
    mod = load_api()
    check("bridge api imports", True)
except Exception as exc:  # noqa: BLE001
    check("bridge api imports", False, exc)
    print("\n%d failing check(s)" % len(fails))
    sys.exit(1)

calls = []


def fake_run(argv, **kw):
    calls.append(list(argv))
    joined = " ".join(argv)
    if joined.endswith("app-scope status") or "app-scope" in joined and argv[2] == "status":
        return FakeProc(0, json.dumps({"success": True, "snapshot": None, "stack": []}))
    return FakeProc(0, json.dumps({"success": True, "action": "apply", "pose": "landscape"}))


mod.subprocess.run = fake_run
mod.forced_orientation_for_app = lambda app: ("landscape"
                                               if app == "com.stremio.Stremio" else None)
mod.explicit_orientation_for_app = lambda app: ("landscape"
                                                 if app == "org.nuxel.Doom" else
                                                 ("portrait" if app == "org.x.Portrait" else None))

calls.clear()
r = mod.begin_app_orientation("com.stremio.Stremio", "Stremio")
check("forced app begins as a scope", r.get("success") is True, r)
check("scope begin exec carries app id, pose and surface",
      any(c[:4] == [mod.ORIENTATIOND_BIN, "app-scope", "set", "com.stremio.Stremio"]
          and "landscape" in c and "Stremio" in c for c in calls), calls)

calls.clear()
r = mod.release_app_orientation("com.stremio.Stremio")
check("release is a scope release", r.get("success") is True, r)
check("release exec uses app-scope release",
      any(c[1:4] == ["app-scope", "release", "com.stremio.Stremio"] for c in calls), calls)

calls.clear()
r = mod.cleanup_app_scopes()
check("cleanup exec uses app-scope cleanup",
      r.get("success") is True and any(c[1:3] == ["app-scope", "cleanup"] for c in calls))

calls.clear()
r = mod.begin_app_orientation("org.unrelated.Thing", "Thing")
check("app without a pose is never rotated",
      r.get("success") is False and r.get("error") == "no_scope_pose" and calls == [], (r, calls))

# A launch with no explicit pose must NOT call set-orientation either.
source_exec = re.search(r"def _apply_app_default_orientation\(self, app_id\):(.*?)\n    def ",
                        src, re.S).group(1)
check("no-pose path does not call _set_orientation",
      "_set_orientation" not in source_exec)
check("no-pose path does not silently apply the global default",
      "global_default_orientation_mode" not in source_exec)

print("\n%d failing check(s)" % len(fails))
sys.exit(1 if fails else 0)

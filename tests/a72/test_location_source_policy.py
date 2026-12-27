#!/usr/bin/env python3
"""Offline independent-source policy tests (no Geoclue/hardware)."""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import tempfile
import time
import types

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(REPO, "services", "nuxel-bridge", "src")
sys.path.insert(0, SRC)


def _load_bridge():
    class _Obj:
        pass

    class _Service:
        Object = _Obj

        def method(self, *a, **k):
            return lambda f: f

        def signal(self, *a, **k):
            return lambda f: f

    fake = types.ModuleType("dbus")
    fake.service = _Service()
    fake.SystemBus = lambda *a, **k: None
    fake.SessionBus = lambda *a, **k: None
    fake.Interface = lambda *a, **k: None
    fake.Boolean = bool
    fake.exceptions = types.SimpleNamespace(DBusException=Exception)
    fake.PROPERTIES_IFACE = "org.freedesktop.DBus.Properties"
    fake.types = types.SimpleNamespace(String=lambda v, **k: v)
    sys.modules.update({
        "dbus": fake,
        "dbus.service": fake.service,
        "dbus.exceptions": fake.exceptions,
        "dbus.mainloop.glib": types.ModuleType("dbus.mainloop.glib"),
        "gi": types.ModuleType("gi"),
        "gi.repository": types.ModuleType("gi.repository"),
    })
    sys.modules["gi.repository"].GLib = types.SimpleNamespace(MainLoop=lambda *a, **k: None)
    spec = importlib.util.spec_from_file_location("bridge_policy_under_test", os.path.join(SRC, "bridge.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


bridge_mod = _load_bridge()


class FakeGeo:
    DBUS_TIMEOUT = 1.0

    def __init__(self, fix_doc=None):
        self.connected = True
        self.fix_doc = fix_doc
        self.stop_calls = 0
        self.disconnect_calls = 0
        self.acquire_calls = 0

    def service_installed(self):
        return True

    def connect(self, force=False):
        self.connected = True
        return True

    def start_acquisition(self):
        self.acquire_calls += 1
        return True, None

    def stop_acquisition(self):
        self.stop_calls += 1

    def disconnect(self):
        self.disconnect_calls += 1
        self.connected = False

    def get_location(self):
        if self.fix_doc is None:
            return {"success": False, "error": "No location available", "error_code": "NO_FIX"}
        return dict(self.fix_doc)


def _fix(source, kind, gnss=False, network=False):
    return {
        "success": True, "latitude": 52.37, "longitude": 4.89,
        "accuracy": 8.0, "timestamp": time.time(), "observed_at": time.time(),
        "source": source, "kind": kind, "gnss": gnss, "network": network,
    }


def _connector(tmp_path, fake):
    lc = bridge_mod.LocationConnector()
    lc.POLICY_PATH = os.path.join(str(tmp_path), "location-policy.json")
    lc.geoclue = fake
    return lc


def test_master_off_overrides_all_sources(tmp_path):
    geo = FakeGeo(_fix("gnss", "satellite", gnss=True))
    lc = _connector(tmp_path, geo)
    lc.set_source_policy(gnss_enabled=True, network_enabled=True, assistance_enabled=True)
    st = lc.set_enabled(False)
    assert st["enabled"] is False and st["state"] == "disabled"
    assert st["gnss_enabled"] is True and st["network_enabled"] is True
    assert st["latitude"] is None and st["longitude"] is None


def test_gnss_only_rejects_network_fix(tmp_path):
    geo = FakeGeo(_fix("network_wifi", "network", network=True))
    lc = _connector(tmp_path, geo)
    lc.set_enabled(True)
    lc.set_source_policy(gnss_enabled=True, network_enabled=False)
    assert lc.begin_acquisition("org.nuxel.Maps")[0] is True
    st = lc.get_status()
    assert st["state"] in ("no_fix", "searching")
    assert st["latitude"] is None and st["longitude"] is None


def test_gnss_only_accepts_gnss_fix(tmp_path):
    geo = FakeGeo(_fix("gnss", "satellite", gnss=True))
    lc = _connector(tmp_path, geo)
    lc.set_enabled(True)
    lc.set_source_policy(gnss_enabled=True, network_enabled=False)
    lc.begin_acquisition("org.nuxel.Maps")
    st = lc.get_status()
    assert st["state"] == "fixed"
    assert st["gnss_fix"] is True
    assert st["fix_source"] == "gnss"


def test_network_only_rejects_gnss_fix(tmp_path):
    geo = FakeGeo(_fix("gnss", "satellite", gnss=True))
    lc = _connector(tmp_path, geo)
    lc.set_enabled(True)
    lc.set_source_policy(gnss_enabled=False, network_enabled=True)
    lc.begin_acquisition("org.nuxel.Maps")
    st = lc.get_status()
    assert st["latitude"] is None and st["longitude"] is None


def test_both_sources_off_yields_no_source(tmp_path):
    geo = FakeGeo(_fix("gnss", "satellite", gnss=True))
    lc = _connector(tmp_path, geo)
    lc.set_enabled(True)
    lc.set_source_policy(gnss_enabled=False, network_enabled=False)
    assert lc.get_status()["source_mode"] == "no_source"


def test_source_change_invalidates_cache_and_leases(tmp_path):
    geo = FakeGeo(_fix("gnss", "satellite", gnss=True))
    lc = _connector(tmp_path, geo)
    lc.set_enabled(True)
    lc.set_source_policy(gnss_enabled=True, network_enabled=False)
    lc.begin_acquisition("org.nuxel.Maps")
    assert lc.get_status()["state"] == "fixed"
    before = (geo.stop_calls, geo.disconnect_calls)
    lc.set_source_policy(gnss_enabled=False, network_enabled=True)
    assert lc._last_fix is None
    assert not lc._leases
    assert geo.stop_calls > before[0] and geo.disconnect_calls > before[1]


def test_policy_migration_preserves_network_but_gnss_stays_off(tmp_path):
    p = os.path.join(str(tmp_path), "location-policy.json")
    with open(p, "w") as f:
        json.dump({"enabled": True, "updated": 1}, f)
    lc = _connector(tmp_path, FakeGeo())
    doc = lc._read_policy_doc()
    assert doc["enabled"] is True
    assert doc["network_enabled"] is True
    assert doc["gnss_enabled"] is False
    assert doc["assistance_enabled"] is False


def test_geoclue_helper_only_changes_provider_network_flags(tmp_path):
    spec = importlib.util.spec_from_file_location(
        "location_source_policy", os.path.join(SRC, "location_source_policy.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    conf = os.path.join(str(tmp_path), "geoclue.conf")
    pol = os.path.join(str(tmp_path), "location-policy.json")
    with open(conf, "w") as fh:
        fh.write("[ip]\nenable=true\n[ wifi ]\nenable=true\n[network-nmea]\nenable=false\n")
    with open(pol, "w") as fh:
        json.dump({"enabled": True, "network_enabled": False, "gnss_enabled": True}, fh)
    r = mod.apply_policy(conf=conf, policy=pol)
    assert r["success"] and r["changed"] and r["network_enable"] is False
    text = open(conf).read()
    assert "[ip]\nenable=false" in text
    assert "[ wifi ]\nenable=false" in text
    assert "[network-nmea]\nenable=false" in text


def test_settings_exposes_four_controls_and_api_mapping():
    html = open(os.path.join(REPO, "pwa/nuxel-apps/settings/index.html"), encoding="utf-8").read()
    js = open(os.path.join(REPO, "pwa/nuxel-apps/settings/location-maps.js"), encoding="utf-8").read()
    api = open(os.path.join(SRC, "api.py"), encoding="utf-8").read()
    for ident in ("location-master", "location-gnss", "location-network",
                  "location-assistance", "location-policy-save"):
        assert ('id="%s"' % ident) in html, ident
    assert "set-source-policy" in js
    assert '("location", "set-source-policy"): "LocationSetSourcePolicy"' in api
    assert '"LocationSetSourcePolicy"' in api


def test_interface_restore_fails_closed_when_gnss_policy_off():
    src = open(os.path.join(REPO, "services/nuxel-s10/bin/nuxel-interface-state"),
               encoding="utf-8").read()
    assert "_location_policy_allows_gnss" in src
    assert 'name == "gps" and enabled and not _location_policy_allows_gnss()' in src


def test_atomic_master_and_gnss_toggle_preserves_network_intent(tmp_path):
    lc = _connector(tmp_path, FakeGeo())
    lc.set_source_policy(enabled=True, gnss_enabled=True, network_enabled=True)
    st = lc.set_source_policy(gnss_enabled=False)
    assert st["enabled"] is True and st["gnss_enabled"] is False
    assert st["network_enabled"] is True
    assert st["source_mode"] == "network_only"
    st = lc.set_source_policy(enabled=False, gnss_enabled=True)
    assert st["enabled"] is False and st["gnss_enabled"] is True
    assert st["source_mode"] == "disabled"


def test_unknown_source_cannot_pass_strict_gnss_or_no_source(tmp_path):
    lc = _connector(tmp_path, FakeGeo())
    for source in ("", "geoclue2", "unknown"):
        assert not lc._source_allowed(source, "unknown", {
            "enabled": True, "gnss_enabled": True, "network_enabled": False})
        assert not lc._source_allowed(source, "unknown", {
            "enabled": True, "gnss_enabled": False, "network_enabled": False})


def test_malformed_policy_strings_are_not_permission(tmp_path):
    lc = _connector(tmp_path, FakeGeo())
    with open(lc.POLICY_PATH, "w") as f:
        json.dump({"enabled": "false", "gnss_enabled": "false",
                   "network_enabled": "false", "assistance_enabled": "false"}, f)
    policy = lc._read_policy_doc()
    for key in ("enabled", "gnss_enabled", "network_enabled", "assistance_enabled"):
        assert policy[key] is False



def test_geoclue_helper_missing_duplicate_and_missing_policy(tmp_path):
    import location_source_policy as helper
    conf = tmp_path / "geoclue.conf"
    pol = tmp_path / "missing-policy.json"
    for malformed in ("[ip]\nenable=true\n[wifi]\n",
                      "[ip]\nenable=true\nenable=false\n[wifi]\nenable=true\n"):
        conf.write_text(malformed)
        result = helper.apply_policy(str(conf), str(pol))
        assert not result["success"]
        assert conf.read_text() == malformed
    conf.write_text("[ip]\nenable=true\n[wifi]\nenable=true\n")
    result = helper.apply_policy(str(conf), str(pol))
    assert result["success"] and result["changed"]
    assert conf.read_text() == "[ip]\nenable=false\n[wifi]\nenable=false\n"
    assert not helper.apply_policy(str(conf), str(pol))["changed"]

def test_legacy_master_only_toggle_keeps_network_location_working(tmp_path):
    """A master-only document predates sources: master ON means internet."""
    lc = _connector(tmp_path, FakeGeo(_fix("geoclue2", "unknown")))
    lc.set_enabled(True)
    doc = lc._read_policy_doc()
    assert doc["enabled"] is True and doc["network_enabled"] is True
    assert doc["gnss_enabled"] is False
    assert lc._source_allowed("geoclue2", "unknown", doc) is True


def test_master_toggle_never_rewrites_explicit_source_preferences(tmp_path):
    lc = _connector(tmp_path, FakeGeo())
    lc.set_source_policy(enabled=True, gnss_enabled=True, network_enabled=False)
    lc.set_enabled(False)
    lc.set_enabled(True)
    doc = lc._read_policy_doc()
    assert doc["gnss_enabled"] is True and doc["network_enabled"] is False
    assert lc.get_status()["source_mode"] == "gnss_only"


def test_helper_reports_only_effective_config_as_success(tmp_path, monkeypatch):
    """apply_policy is success only when the conf readback matches the policy."""
    spec = importlib.util.spec_from_file_location(
        "location_source_policy2", os.path.join(SRC, "location_source_policy.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    conf = os.path.join(str(tmp_path), "geoclue.conf")
    pol = os.path.join(str(tmp_path), "location-policy.json")
    with open(conf, "w") as fh:
        fh.write("[ip]\nenable=true\n[wifi]\nenable=true\n")
    with open(pol, "w") as fh:
        json.dump({"enabled": True, "network_enabled": False}, fh)
    calls = []
    monkeypatch.setattr(mod, "_restart_geoclue", lambda *a, **k: calls.append(1) or {"restarted": True})
    r = mod.apply_policy(conf=conf, policy=pol)
    assert r["success"] is True and r["effective_network_enable"] is False and r["changed"]
    assert calls == [1]
    # A second application is a no-op: no config change, no restart.
    calls.clear()
    r2 = mod.apply_policy(conf=conf, policy=pol)
    assert r2["success"] is True and r2["changed"] is False and calls == []


def test_helper_check_mode_and_unreadable_conf(tmp_path):
    spec = importlib.util.spec_from_file_location(
        "location_source_policy3", os.path.join(SRC, "location_source_policy.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    conf = os.path.join(str(tmp_path), "geoclue.conf")
    pol = os.path.join(str(tmp_path), "location-policy.json")
    # Missing config cannot be claimed as enforced.
    assert mod._effective_network_enable(conf) is None
    with open(pol, "w") as fh:
        json.dump({"enabled": True, "network_enabled": False}, fh)
    with open(conf, "w") as fh:
        fh.write("[ip]\nenable=false\n[wifi]\nenable=false\n")
    assert mod._effective_network_enable(conf) is False
    assert mod.network_source_enabled(mod.read_policy(pol)) is False


def test_bridge_enforced_is_readback_not_write(tmp_path):
    """The effective-config readback is the contract for 'enforced': it never
    claims success from a write attempt, only from the on-disk provider state."""
    geo = FakeGeo()
    # Attach the real GeoClueConnector._apply_source_config implementation.
    geo._apply_source_config = lambda: bridge_mod.GeoClueConnector._apply_source_config(geo)
    geo._geoclue_network_effective = bridge_mod.GeoClueConnector._geoclue_network_effective
    def _policy_doc():
        try:
            return json.load(open(lc.POLICY_PATH))
        except Exception:
            return {}
    geo._policy_doc = _policy_doc
    lc = _connector(tmp_path, geo)
    conf = os.path.join(str(tmp_path), "geoclue.conf")
    with open(conf, "w") as fh:
        fh.write("[ip]\nenable=false\n[wifi]\nenable=false\n")
    os.environ["NUXEL_GEOCLUE_CONF"] = conf
    helper = os.path.join(str(tmp_path), "helper")
    with open(helper, "w") as fh:
        fh.write("#!/bin/sh\nexit 0\n")
    os.chmod(helper, 0o755)
    os.environ["NUXEL_GEOCLUE_SOURCE_HELPER"] = helper
    os.environ["NUXEL_LOCATION_POLICY"] = lc.POLICY_PATH
    try:
        st = lc.set_source_policy(enabled=True, gnss_enabled=True, network_enabled=False)
        assert st["source_policy_enforced"] is True
        assert st["provider_source_config"]["applied"] is True
        # Flip the policy to network: the conf is still false -> NOT enforced
        # until the root reconciliation actually changes it.
        st2 = lc.set_source_policy(network_enabled=True, gnss_enabled=False)
        assert st2["source_policy_enforced"] is False
    finally:
        os.environ.pop("NUXEL_GEOCLUE_CONF", None)
        os.environ.pop("NUXEL_GEOCLUE_SOURCE_HELPER", None)
        os.environ.pop("NUXEL_LOCATION_POLICY", None)



def test_readback_rejects_partial_duplicate_and_invalid_geo_configs(tmp_path):
    import location_source_policy as helper
    conf = tmp_path / "geoclue.conf"
    for malformed in (
        "[ip]\nenable=true\n[wifi]\nenable=false\n",
        "[ip]\nenable=false\n[wifi]\nenable=true\n",
        "[ip]\nenable=false\n",
        "[ip]\nenable=false\nenable=false\n[wifi]\nenable=false\n",
        "[ip]\nenable=invalid\n[wifi]\nenable=false\n",
    ):
        conf.write_text(malformed)
        assert helper._effective_network_enable(str(conf)) is None
        assert bridge_mod.GeoClueConnector._geoclue_network_effective(str(conf)) is None
    for value in (True, False):
        flag = str(value).lower()
        conf.write_text(f"[ip]\nenable={flag}\n[wifi]\nenable={flag}\n")
        assert helper._effective_network_enable(str(conf)) is value
        assert bridge_mod.GeoClueConnector._geoclue_network_effective(str(conf)) is value


def test_geoclue_restart_submission_nonblocking(monkeypatch):
    import location_source_policy as helper
    calls = []
    def run(argv, **kwargs):
        calls.append(argv)
        return types.SimpleNamespace(returncode=0, stdout="", stderr="")
    monkeypatch.setattr(helper.subprocess, "run", run)
    monkeypatch.setenv("NUXEL_GEOCLUE_SYSTEMCTL", "/test/systemctl")
    result = helper._restart_geoclue()
    assert result["restart_queued"] is True
    assert calls == [["/test/systemctl", "--no-block", "try-restart", "geoclue.service"]]


def test_matching_config_does_not_override_failed_helper(tmp_path, monkeypatch):
    conf = tmp_path / "geoclue.conf"
    conf.write_text("[ip]\nenable=false\n[wifi]\nenable=false\n")
    monkeypatch.setenv("NUXEL_GEOCLUE_CONF", str(conf))
    monkeypatch.setenv("NUXEL_GEOCLUE_SOURCE_HELPER", "/test/failed-helper")
    geo = types.SimpleNamespace(
        _policy_doc=lambda: {"enabled": True, "network_enabled": False},
        _geoclue_network_effective=bridge_mod.GeoClueConnector._geoclue_network_effective,
    )
    monkeypatch.setattr(bridge_mod.subprocess, "run",
                        lambda *a, **k: types.SimpleNamespace(
                            returncode=1, stdout="", stderr="check failed"))
    ok, detail = bridge_mod.GeoClueConnector._apply_source_config(geo)
    assert not ok and "helper_ok=False" in detail


def test_invalid_utf8_config_is_unconfirmed(tmp_path):
    import location_source_policy as helper
    conf = tmp_path / "geoclue.conf"
    conf.write_bytes(b"[ip]\nenable=false\n[wifi]\nenable=false\n#\xff\n")
    assert helper._effective_network_enable(str(conf)) is None
    assert bridge_mod.GeoClueConnector._geoclue_network_effective(str(conf)) is None
    result = helper.apply_policy(str(conf), str(tmp_path / "missing-policy"))
    assert result["success"] is False

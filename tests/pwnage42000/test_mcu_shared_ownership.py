#!/usr/bin/env python3
"""PWNAGE-42000: shared BCM47752 MCU ownership — GPS power-off must not cut sensors."""
from __future__ import annotations

import importlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for p in (os.path.join(ROOT, "services", "nuxel-bridge", "src"),
          os.path.join(ROOT, "services", "nuxel-orientation")):
    if p not in sys.path:
        sys.path.insert(0, p)


def _setup(monkeypatch, tmp_path):
    rail = tmp_path / "GPS_PWR_EN"
    rail.write_text("1")
    runtime = tmp_path / "run-nuxel-mcu"
    iface = tmp_path / "interfaces.json"
    iface.write_text(json.dumps({"interfaces": {"gps": {"enabled": False}}}))
    monkeypatch.setenv("NUXEL_MCU_RAIL", str(rail))
    monkeypatch.setenv("NUXEL_MCU_RUNTIME_DIR", str(runtime))
    monkeypatch.setenv("NUXEL_INTERFACE_STATE", str(iface))
    import nuxel_mcu_owner as owner
    importlib.reload(owner)
    import hw_providers
    importlib.reload(hw_providers)
    prov = hw_providers.GnssProvider()
    monkeypatch.setattr(prov, "POWER_RAIL", str(rail))
    return owner, prov, rail


def test_gps_power_off_is_deferred_while_sensor_owner_active(monkeypatch, tmp_path):
    owner, prov, rail = _setup(monkeypatch, tmp_path)
    owner.acquire("sensors")
    out = prov.power_rail(False, timeout=0.2)
    assert out["deferred"] is True
    assert out["requested"] is False
    assert out["enabled"] is True            # actual rail state reported
    assert "sensors" in out.get("mcu_owners", [])
    assert rail.read_text().strip() == "1"   # the MCU stayed powered


def test_gps_power_off_allowed_when_no_other_owner(monkeypatch, tmp_path):
    owner, prov, rail = _setup(monkeypatch, tmp_path)
    out = prov.power_rail(False, timeout=0.2)
    assert not out.get("deferred")
    assert out["success"] is True
    assert out["actual"] is False
    assert rail.read_text().strip() == "0"


def test_gps_power_on_still_works_with_sensor_owner(monkeypatch, tmp_path):
    owner, prov, rail = _setup(monkeypatch, tmp_path)
    owner.acquire("sensors")
    rail.write_text("0")
    out = prov.power_rail(True, timeout=0.2)
    assert out["success"] is True
    assert rail.read_text().strip() == "1"

"""Offline tests for the shared BCM47752 MCU ownership protocol (nuxel_mcu_owner).

The rail file, runtime dir and interface-state file are all injectable via
environment variables so these tests never touch the handset.
"""
import importlib
import json
import os
import sys
import time


def _fresh(monkeypatch, tmp_path):
    rail = tmp_path / "GPS_PWR_EN"
    rail.write_text("0")
    runtime = tmp_path / "run-nuxel-mcu"
    iface = tmp_path / "interfaces.json"
    iface.write_text(json.dumps({"interfaces": {"gps": {"enabled": False}}}))
    monkeypatch.setenv("NUXEL_MCU_RAIL", str(rail))
    monkeypatch.setenv("NUXEL_MCU_RUNTIME_DIR", str(runtime))
    monkeypatch.setenv("NUXEL_INTERFACE_STATE", str(iface))
    import nuxel_mcu_owner as m
    importlib.reload(m)
    return m, rail, runtime, iface


def test_first_acquire_powers_rail_and_release_powers_off(monkeypatch, tmp_path):
    m, rail, runtime, iface = _fresh(monkeypatch, tmp_path)
    got = m.acquire("sensors")
    assert got["acquired"] is True
    assert rail.read_text().strip() == "1"
    assert got["rail"] == "1"
    rel = m.release("sensors")
    assert rel["released"] is True
    assert rel["powered_off"] is True
    assert rail.read_text().strip() == "0"


def test_second_consumer_keeps_rail_on_until_last_release(monkeypatch, tmp_path):
    m, rail, runtime, iface = _fresh(monkeypatch, tmp_path)
    m.acquire("sensors")
    got2 = m.acquire("gnss")
    assert got2["rail"] == "1"
    rel = m.release("sensors")
    assert rel["powered_off"] is False
    assert rail.read_text().strip() == "1"
    assert rel["owners"] == ["gnss"]
    rel2 = m.release("gnss")
    assert rel2["powered_off"] is True
    assert rail.read_text().strip() == "0"


def test_gps_power_off_deferred_while_sensors_owner(monkeypatch, tmp_path):
    m, rail, runtime, iface = _fresh(monkeypatch, tmp_path)
    m.acquire("sensors")
    d = m.request_power_off(requester="gnss")
    assert d["allowed"] is False
    assert "sensors" in d["owners"]
    # a GNSS-owned release alone does not allow a power-off either
    m.acquire("gnss")
    d2 = m.request_power_off(requester="gnss")
    assert d2["allowed"] is False
    m.release("sensors")
    d3 = m.request_power_off(requester="gnss")
    assert d3["allowed"] is True
    # gnss itself never blocks its own power-off
    assert "gnss" not in d3["owners"]


def test_release_keeps_rail_when_gps_desired_on(monkeypatch, tmp_path):
    m, rail, runtime, iface = _fresh(monkeypatch, tmp_path)
    iface.write_text(json.dumps({"interfaces": {"gps": {"enabled": True}}}))
    m.acquire("sensors")
    rel = m.release("sensors")
    assert rel["powered_off"] is False
    assert rel.get("kept_for_gps_desire") is True
    assert rail.read_text().strip() == "1"


def test_stale_owner_with_dead_pid_is_pruned(monkeypatch, tmp_path):
    m, rail, runtime, iface = _fresh(monkeypatch, tmp_path)
    m.acquire("sensors", pid=999999999)  # no such pid -> pruned on next read
    assert "sensors" not in m.owners()
    assert m.request_power_off(requester="gnss")["allowed"] is True


def test_firmware_state_is_per_boot_and_requires_rail(monkeypatch, tmp_path):
    m, rail, runtime, iface = _fresh(monkeypatch, tmp_path)
    assert m.firmware_loaded() is False
    m.acquire("sensors")
    m.mark_firmware_loaded(True, "test")
    assert m.firmware_loaded() is True
    rail.write_text("0")
    assert m.firmware_loaded() is False  # RAM firmware lost with the rail
    rail.write_text("1")
    assert m.firmware_loaded() is True
    m.mark_firmware_loaded(False)
    assert m.firmware_loaded() is False


def test_release_running_rail_clears_firmware_record(monkeypatch, tmp_path):
    m, rail, runtime, iface = _fresh(monkeypatch, tmp_path)
    m.acquire("sensors")
    m.mark_firmware_loaded(True, "loaded")
    assert m.firmware_loaded() is True
    m.release("sensors")          # last owner -> rail off
    # the RAM firmware does not survive a rail power-off
    assert m.firmware_loaded() is False
    assert rail.read_text().strip() == "0"

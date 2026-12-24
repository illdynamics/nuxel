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


def test_tl_session_generation_matches_bridge_format(monkeypatch, tmp_path):
    """The shared owner validates every GNSS request against its own token:
    ``boot_id:serial:updated_at`` read live from state.json.  Clients must
    pass exactly that format -- the four-field firmware_generation() token is
    a different string and gets refused live with "firmware generation
    changed" even inside one stable firmware session (XLV E5 root cause)."""
    m, rail, runtime, iface = _fresh(monkeypatch, tmp_path)
    m.acquire("sensors")
    m.mark_firmware_loaded(True, "test")
    st = json.load(open(runtime / "state.json"))
    tok = m.tl_session_generation()
    assert tok == "%s:%s:%s" % (st["boot_id"], st["serial"], st["updated_at"])
    parts = tok.split(":")
    assert len(parts) == 3 and parts[0] == st["boot_id"]
    # The lease/invalidation token is deliberately a different format.
    assert m.firmware_generation() != tok


def test_release_running_rail_clears_firmware_record(monkeypatch, tmp_path):
    m, rail, runtime, iface = _fresh(monkeypatch, tmp_path)
    m.acquire("sensors")
    m.mark_firmware_loaded(True, "loaded")
    assert m.firmware_loaded() is True
    m.release("sensors")          # last owner -> rail off
    # the RAM firmware does not survive a rail power-off
    assert m.firmware_loaded() is False
    assert rail.read_text().strip() == "0"


def test_gnss_lease_tracks_generation_and_does_not_own_rail(monkeypatch, tmp_path):
    m, rail, runtime, iface = _fresh(monkeypatch, tmp_path)
    m.acquire("sensors")
    m.mark_firmware_loaded(True, "test")
    g1 = m.set_gnss_lease("active", permission=True, sequence=0x1234)
    snap = m.gnss_lease()
    assert snap["gnss_state"] == "active"
    assert snap["permission"] is True
    assert snap["sequence"] == 0x1234
    assert snap["firmware_generation"] == g1["firmware_generation"]
    assert "gnss" in snap["owners"]
    assert "sensors" in snap["owners"]
    assert rail.read_text().strip() == "1"
    # A power cycle / firmware unload changes the generation without dropping sensors.
    m.mark_firmware_loaded(False, "recovery")
    assert m.gnss_lease()["firmware_generation"] != g1["firmware_generation"]
    assert "sensors" in m.gnss_lease()["owners"]
    m.mark_firmware_loaded(True, "fresh")
    assert rail.read_text().strip() == "1"
    assert m.gnss_lease()["firmware_generation"] != g1["firmware_generation"]
    m.set_gnss_lease("revoked", permission=False)
    assert m.gnss_lease()["gnss_state"] == "revoked"
    assert m.gnss_lease()["permission"] is False


def test_gnss_lease_rejects_unknown_state(monkeypatch, tmp_path):
    m, rail, runtime, iface = _fresh(monkeypatch, tmp_path)
    try:
        m.set_gnss_lease("invented")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown GNSS lease state accepted")


def test_gnss_queue_is_bounded_and_cancellable(monkeypatch, tmp_path):
    m, rail, runtime, iface = _fresh(monkeypatch, tmp_path)
    m.acquire("sensors")
    m.mark_firmware_loaded(True, "test")
    first = m.gnss_claim_slot()
    assert first["success"] is True
    assert first["depth"] == 1
    for _ in range(m.GNSS_QUEUE_MAX - 1):
        assert m.gnss_claim_slot()["success"] is True
    full = m.gnss_claim_slot()
    assert full["success"] is False
    assert full["depth"] == m.GNSS_QUEUE_MAX
    c = m.gnss_cancel(first["token"])
    assert c["success"] is True and c["cancelled"] == 1
    assert c["depth"] == m.GNSS_QUEUE_MAX - 1
    assert m.gnss_claim_slot()["success"] is True
    assert m.gnss_cancel()["depth"] == 0


def test_meif_frame_parser_roundtrip_and_bounds():
    import nuxel_meif_framing as mf
    p = mf.MeifFrameParser()
    # Minimal valid frame: start + one escaped 0xa5 + an arbitrary payload + tail.
    wire = b"\xa5\x93\xa5\xa5\x02\x00\xa5\x68"
    got = p.push(wire[:3]) + p.push(wire[3:])
    assert got == [b"\xa5\x02\x00"]
    assert p.push(b"\xa5\x93\xa5\xa5\x68") == []
    assert p.dropped >= 1


def test_decode_normal_measurement_bounds_without_absolute_claim():
    import nuxel_meif_framing as mf
    import struct
    block = struct.pack("<HHHH", 0x2003, 8 + 40, 0, 1) + b"\0" * 40
    header = bytearray(20)
    struct.pack_into("<HH", header, 0, 0x000B, 20 + len(block))
    struct.pack_into("<H", header, 16, 1)
    payload = bytes(header) + block
    got = mf.decode_normal_measurement(payload)
    assert got["satellites"] == 1 and got["blocks"] == 1
    try:
        mf.decode_normal_measurement(payload[:-1])
    except ValueError:
        pass
    else:
        raise AssertionError("truncated normal measurement accepted")

"""Offline regression tests for the Bluetooth manager truth contract."""
import sys
from pathlib import Path
from unittest.mock import patch, Mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "services/nuxel-bridge/src"))
from hw_providers import BluetoothManagerProvider

MAC = "AA:BB:CC:DD:EE:FF"

def result(stdout="", success=True, stderr=""):
    return dict(success=success, rc=0 if success else 1, stdout=stdout, stderr=stderr)

def test_failed_info_never_fabricates_device():
    p = BluetoothManagerProvider()
    with patch.object(p, "_run", return_value=result("Device not available", False)):
        assert p._info(MAC)["success"] is False

def test_new_discovery_event_is_parsed():
    p = BluetoothManagerProvider()
    assert p._devices_from_stdout("[NEW] Device " + MAC + " JBL Charge 4")[0]["alias"] == "JBL Charge 4"

def test_failed_scan_does_not_pass_from_cache():
    p = BluetoothManagerProvider()
    proc = Mock(returncode=1, stdout="No default controller available", stderr="")
    with patch("hw_providers.subprocess.run", return_value=proc):
        with patch.object(p, "list_devices") as cached:
            assert p.scan(2)["success"] is False
            cached.assert_not_called()

def test_connect_requires_readback_not_cli_banner():
    p = BluetoothManagerProvider()
    with patch.object(p, "_run", return_value=result("Connection successful")):
        with patch.object(p, "_info", return_value={"success": False}):
            assert p.connect(MAC)["success"] is False

def test_list_enriches_live_device_state():
    p = BluetoothManagerProvider()
    with patch.object(p, "_run", return_value=result("Device " + MAC + " JBL")):
        with patch.object(p, "_info", return_value={"success": True, "connected": True}):
            assert p.list_devices()["devices"][0]["connected"] is True

def test_rfkill_policy_does_not_auto_unblock():
    rule = (ROOT / "configs/s10plus/udev/90-nuxel-bluetooth.rules").read_text()
    assert not any("rfkill unblock" in line for line in rule.splitlines() if not line.startswith("#"))


def test_wireplumber_runs_systemwide_profile_for_bluetooth_audio():
    src = (ROOT / "services/nuxel-s10/bin/nuxel-audio-session.sh").read_text()
    assert "wireplumber -p main-systemwide" in src
    assert "hardware.audio/hardware.bluetooth" in src


def test_recovered_bluetooth_transport_helpers_are_tracked_and_installed():
    up = (ROOT / "services/nuxel-s10/bin/nuxel-bluetooth-up").read_text()
    patch = (ROOT / "services/nuxel-s10/bin/nuxel-bcm4375-patchram.py").read_text()
    builder = (ROOT / "images/s10plus/build-phone-rootfs-inside-fedora.sh").read_text()
    assert "nuxel-bcm4375-patchram.py" in up
    assert "btattach -B /dev/ttySAC1 -P h4 -S 115200" in up
    assert "0xFC2E" in patch and "BCM4375B1.hcd" in patch
    assert "services/nuxel-s10/bin/nuxel-bluetooth-up" in builder
    assert "services/nuxel-s10/bin/nuxel-bcm4375-patchram.py" in builder


# ── authoritative power lifecycle (readback-verified) ───────────────────────
import time as _time
import tempfile as _tempfile
import os as _os

import hw_providers as _hw


def _fake_rfkill(tmp_path):
    d = tmp_path / "rfkill0"
    d.mkdir()
    (d / "type").write_text("bluetooth\n")
    (d / "soft").write_text("1\n")
    (d / "hard").write_text("0\n")
    return str(d)


def test_power_on_requires_adapter_powered_readback(tmp_path, monkeypatch):
    rf = _fake_rfkill(tmp_path)
    monkeypatch.setattr(_hw, "_find_bluetooth_rfkill", lambda root: rf)
    monkeypatch.setattr(_hw, "_hci_nodes", lambda: ["/sys/class/bluetooth/hci0"])
    monkeypatch.setattr(_hw, "_bluetooth_adapter_state",
                        lambda: {"present": True, "powered": False})
    calls = []
    monkeypatch.setattr(_hw, "_bluetooth_ctl",
                        lambda *a: (calls.append(a) or (0, "", "")))

    class R:
        returncode = 0
        stdout = ""
        stderr = ""
    monkeypatch.setattr(_hw.subprocess, "run", lambda argv, **k: (calls.append(tuple(argv)) or R()))

    r = _hw.bluetooth_set_power(True, root="/", timeout=2.0, persist=False)
    # Adapter never reported Powered: yes -> the request must NOT be a success.
    assert r["success"] is False
    assert "Powered" in (r["error"] or "")
    # The adapter power write was actually attempted.
    assert any("power" in c and "on" in c for c in calls if isinstance(c, tuple))


def test_power_on_succeeds_only_on_powered_yes_readback(tmp_path, monkeypatch):
    rf = _fake_rfkill(tmp_path)
    monkeypatch.setattr(_hw, "_find_bluetooth_rfkill", lambda root: rf)
    monkeypatch.setattr(_hw, "_hci_nodes", lambda: ["/sys/class/bluetooth/hci0"])
    monkeypatch.setattr(_hw, "_bluetooth_adapter_state",
                        lambda: {"present": True, "powered": True})
    calls = []
    monkeypatch.setattr(_hw, "_bluetooth_ctl",
                        lambda *a: (calls.append(a) or (0, "", "")))

    class R:
        returncode = 0
        stdout = ""
        stderr = ""
    monkeypatch.setattr(_hw.subprocess, "run", lambda argv, **k: (calls.append(tuple(argv)) or R()))

    r = _hw.bluetooth_set_power(True, root="/", timeout=2.0, persist=False)
    assert r["success"] is True
    # rfkill was unblocked and the adapter was explicitly powered.
    assert (tmp_path / "rfkill0" / "soft").read_text().strip() == "0"
    assert any("power" in c and "on" in c for c in calls if isinstance(c, tuple))
    assert any("start" in c and any("nuxel-bluetooth" in x for x in c) for c in calls)


def test_power_off_detaches_then_blocks_rfkill(tmp_path, monkeypatch):
    rf = _fake_rfkill(tmp_path)
    monkeypatch.setattr(_hw, "_find_bluetooth_rfkill", lambda root: rf)
    monkeypatch.setattr(_hw, "_hci_nodes", lambda: [])
    monkeypatch.setattr(_hw, "_bluetooth_adapter_state",
                        lambda: {"present": False, "powered": None})
    order = []
    monkeypatch.setattr(_hw, "_bluetooth_ctl",
                        lambda *a: (order.append(("btctl", a)) or (0, "", "")))

    def fake_run(argv, **k):
        order.append(("run", tuple(argv)))
        class R:
            returncode = 0
            stdout = ""
            stderr = ""
        return R()
    monkeypatch.setattr(_hw.subprocess, "run", fake_run)

    r = _hw.bluetooth_set_power(False, root="/", timeout=2.0, persist=False)
    assert r["success"] is True
    assert (tmp_path / "rfkill0" / "soft").read_text().strip() == "1"
    stops = [i for i, o in enumerate(order) if o[0] == "run" and "stop" in o[1]]
    assert stops, "systemctl stop was not called"
    # The rfkill block is written by the function itself after the stops:
    # the last recorded operation must be a stop, not a pre-block.
    assert order[-1][0] == "run" and "stop" in order[-1][1]


def test_bluez_mainconf_tool_accepts_check_first_and_is_idempotent(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "nuxel_bluez_mainconf", ROOT / "tools/s10plus/nuxel-bluez-mainconf.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    snippet = ROOT / "configs/nuxel/bluetooth/main.conf.d/60-nuxel.conf"
    main = tmp_path / "main.conf"
    main.write_text("[General]\n# #AutoEnable=true\nName = Host\n")
    # The builder calls the tool with --check FIRST (before the two paths).
    assert mod.main(["tool", "--check", str(main), str(snippet)]) == 1
    assert mod.main(["tool", str(main), str(snippet)]) == 0
    merged = main.read_text()
    assert "AutoEnable = false" in merged
    assert "ControllerMode = dual" in merged
    # Running again changes nothing, and --check (first or last) now passes.
    assert mod.main(["tool", str(main), str(snippet)]) == 0
    assert main.read_text() == merged
    assert mod.main(["tool", "--check", str(main), str(snippet)]) == 0
    assert mod.main(["tool", str(main), str(snippet), "--check"]) == 0


def test_wireplumber_supervisor_survives_crash_under_set_e():
    src = (ROOT / "services/nuxel-s10/bin/nuxel-audio-session.sh").read_text()
    # Under `set -e`, a failing command as the first statement in the loop body
    # would kill the supervisor subshell after one WirePlumber crash.
    body = src.split("start_wireplumber() {", 1)[1].split("}", 1)[0]
    assert "wireplumber -p main-systemwide" in body
    assert "|| rc=$?" in body


def test_info_parses_rssi_and_class_from_live_output():
    p = BluetoothManagerProvider()
    out = (
        "Device AA:BB:CC:DD:EE:FF (public)\n"
        "\tName: JBL Charge 4\n"
        "\tAlias: JBL Charge 4\n"
        "\tClass: 0x000c020c (786956)\n"
        "\tIcon: audio-card\n"
        "\tPaired: yes\n"
        "\tTrusted: yes\n"
        "\tConnected: yes\n"
        "\tRSSI: 0xffffffc9 (-55)\n"
    )
    d = p._devices_from_stdout(out)[0]
    assert d["rssi"] == -55
    assert d["class"] == 0x000c020c
    assert d["icon"] == "audio-card"
    assert d["paired"] is True and d["connected"] is True


def test_chg_event_rssi_without_decimal_is_parsed_signed():
    p = BluetoothManagerProvider()
    d = p._devices_from_stdout("[CHG] Device AA:BB:CC:DD:EE:FF RSSI: 0xffffffb7")[0]
    assert d["rssi"] == -73


def test_bluetooth_helper_execs_btattach_as_the_unit_main_process():
    up = (ROOT / "services/nuxel-s10/bin/nuxel-bluetooth-up").read_text()
    # systemd SIGTERM only reaches the unit's main PID.  A background pipeline
    # would orphan btattach -> stop times out -> Restart=on-failure re-attaches
    # right after the owner turned Bluetooth OFF.
    assert "\nexec btattach -B /dev/ttySAC1 -P h4 -S 115200\n" in up
    assert "| while IFS= read" not in up
    unit = (ROOT / "services/nuxel-s10/systemd/nuxel-bluetooth.service").read_text()
    assert "Restart=on-failure" in unit

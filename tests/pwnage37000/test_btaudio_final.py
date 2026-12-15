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

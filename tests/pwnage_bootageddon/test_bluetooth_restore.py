"""OFF restore on a phone without an attached Bluetooth controller."""
import sys
from pathlib import Path
from unittest.mock import Mock, call

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "services/nuxel-bridge/src"))
import hw_providers as hw


@pytest.fixture
def restore(tmp_path, monkeypatch):
    (tmp_path / "soft").write_text("0")
    monkeypatch.setattr(hw, "_find_bluetooth_rfkill", lambda root: str(tmp_path))
    monkeypatch.setattr(hw, "_hci_nodes", lambda: [])
    monkeypatch.setattr(hw.subprocess, "run", Mock(return_value=Mock(returncode=0)))
    monkeypatch.setattr(hw, "_bluetooth_ctl", Mock(return_value=(0, "", "")))
    return tmp_path


def test_detached_off_still_stops_services_and_blocks_rfkill(restore, monkeypatch):
    monkeypatch.setattr(hw.os, "listdir", Mock(return_value=[]))
    result = hw.bluetooth_set_power(False, persist=False)
    assert result["success"] and result["readback"]["adapter"]["powered"] is None
    hw._bluetooth_ctl.assert_not_called()
    assert hw.os.listdir.call_args_list == [call("/sys/class/bluetooth")] * 2
    assert [c.args[0][1:] for c in hw.subprocess.run.call_args_list] == [
        ["stop", "bluetooth.service"], ["stop", "nuxel-bluetooth.service"]]
    assert (restore / "soft").read_text() == "1"


@pytest.mark.parametrize("names", [["hci0"], PermissionError(), FileNotFoundError()])
def test_attached_or_unknown_keeps_bluez_sequence(restore, monkeypatch, names):
    monkeypatch.setattr(hw.os, "listdir", Mock(side_effect=[names]))
    hw.bluetooth_set_power(False, persist=False)
    assert hw._bluetooth_ctl.call_args_list == [
        call(5.0, "scan", "off"), call(8.0, "show"), call(8.0, "show")]


def test_transport_appeared_during_stop(restore, monkeypatch):
    monkeypatch.setattr(hw.os, "listdir", Mock(side_effect=[[], ["hci0"]]))
    monkeypatch.setattr(hw, "_hci_nodes", lambda: ["hci0"])
    result = hw.bluetooth_set_power(False, persist=False)
    hw._bluetooth_ctl.assert_called_once_with(8.0, "show")
    assert not result["success"]

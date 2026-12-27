"""Kernel diagnostics and client behavior for the BCM47752 sensor hub.

These are offline fixtures, not physical hardware acceptance.  They lock the
distinction between a live sample, a probed-but-reset hub and a read-only probe.
"""

import os
import time

from nuxel_orientation.sensors import SensorHubControl, _hub_diag_state


def hub(root, **kwargs):
    kwargs.setdefault("startup_timeout_ms", 5000)
    kwargs.setdefault("retry_interval_ms", 30000)
    return SensorHubControl(root=str(root), **kwargs)


def test_hub_diag_parser_accepts_only_kernel_fields():
    assert _hub_diag_state(
        "mcu_probe=1 shutdown=1 resetting=1 sensor_state=0x3feff "
        "enable=0x0 shub_irq=441 extra=ignored") == {
            "mcu_probe": "1", "shutdown": "1", "resetting": "1",
            "sensor_state": "0x3feff", "enable": "0x0", "shub_irq": "441"}
    assert _hub_diag_state(None) == {}
    assert _hub_diag_state("not a kernel diagnostic") == {}


def test_status_reports_diag_reset_flags_without_claiming_a_sample(tmp_path):
    raw = tmp_path / "sys/class/sensors/accelerometer_sensor/raw_data"
    raw.parent.mkdir(parents=True)
    raw.write_text("0,0,0\n")
    diag = tmp_path / "sys/class/sensors/ssp_sensor/nuxel_hub_diag"
    diag.parent.mkdir(parents=True)
    diag.write_text("mcu_probe=1 shutdown=1 resetting=1 sensor_state=0x3feff "
                    "enable=0x0 shub_irq=441\n")
    status = hub(tmp_path).status()
    assert status["raw_live"] is False
    assert status["mcu_shutdown"] is True
    assert status["mcu_resetting"] is True
    assert status["hub_diag"].startswith("mcu_probe=1")


def test_read_only_probe_never_waits_for_hub_start(tmp_path):
    raw = tmp_path / "sys/class/sensors/accelerometer_sensor/raw_data"
    raw.parent.mkdir(parents=True)
    raw.write_text("0,0,0\n")
    start = time.monotonic()
    status = hub(tmp_path, auto_start=False, startup_timeout_ms=60000).ensure_streaming()
    assert status["streaming"] is False
    assert time.monotonic() - start < 0.5


def test_nonfinite_diag_values_do_not_make_a_reading(tmp_path):
    raw = tmp_path / "sys/class/sensors/accelerometer_sensor/raw_data"
    raw.parent.mkdir(parents=True)
    raw.write_text("nan,inf,-inf\n")
    status = hub(tmp_path).status()
    assert status["raw_live"] is False
    assert status["streaming"] is False


def test_cached_nonzero_gravity_rejected_by_explicit_kernel_state(tmp_path, monkeypatch):
    from nuxel_orientation.sensors import (
        SourceUnavailable, SysfsAccelSource, resolve_source, probe_sources,
    )
    import pytest
    raw = tmp_path / "sys/class/sensors/accelerometer_sensor/raw_data"
    raw.parent.mkdir(parents=True)
    raw.write_text("0,-1000,0\n")
    diag = tmp_path / "sys/class/sensors/ssp_sensor/nuxel_hub_diag"
    diag.parent.mkdir(parents=True)
    monkeypatch.setattr(SysfsAccelSource, "PATH", str(raw))
    config = {"sensor": {"sources": ["iio-sysfs-accel", "iio-sysfs-accel-gyro"],
                         "sensor_hub": {"root": str(tmp_path)}}}
    for state, reason in [
        ("mcu_probe=0 shutdown=0 resetting=0 enable=0x1", "not probed"),
        ("mcu_probe=1 shutdown=0 resetting=1 enable=0x1", "resetting"),
        ("mcu_probe=1 shutdown=1 resetting=0 enable=0x1", "shut down"),
        ("mcu_probe=1 shutdown=0 resetting=0 enable=0x0", "enable bit"),
    ]:
        diag.write_text(state + "\n")
        status = hub(tmp_path).status()
        assert status["raw_data"] == "0,-1000,0"
        assert not status["streaming"]
        assert reason in status["snapshot_blocked_reason"]
        for name in config["sensor"]["sources"]:
            with pytest.raises(SourceUnavailable, match=reason):
                resolve_source(name, config).read()
        assert not any(entry["auto_capable"] for entry in probe_sources(config))


def test_unblocked_snapshot_is_not_new_freshness_evidence():
    from nuxel_orientation.sensors import _hub_diag_block_reason
    assert _hub_diag_block_reason({}, 1) == ""
    assert _hub_diag_block_reason(
        _hub_diag_state("mcu_probe=1 shutdown=0 resetting=0 enable=0x1"), 1) == ""

"""Reject malformed non-finite raw readings; no hardware or fake readiness."""
import pytest
from nuxel_orientation.sensors import (
    SysfsAccelSource, SysfsGyroSource, SourceUnavailable, parse_raw_gravity,
)

@pytest.mark.parametrize("raw", ["nan,0,1", "inf,1,2", "1,-inf,3"])
def test_nonfinite_raw_rejected(tmp_path, raw):
    p = tmp_path / "raw_data"
    p.write_text(raw)
    assert parse_raw_gravity(raw) is None
    with pytest.raises(SourceUnavailable):
        SysfsAccelSource(path=str(p)).read()
    with pytest.raises(SourceUnavailable):
        SysfsGyroSource(path=str(p)).read()


def test_previous_success_does_not_hide_zero_sample(tmp_path):
    from nuxel_orientation.sensors import SensorHubControl

    raw = tmp_path / "accel"
    raw.write_text("0,-4000,0")
    hub = SensorHubControl(root=str(tmp_path), raw_path="/accel",
                           startup_timeout_ms=0, retry_interval_ms=30000)
    assert hub.ensure_streaming()["streaming"] is True
    raw.write_text("0,0,0")
    assert hub.ensure_streaming()["streaming"] is False
    raw.unlink()
    assert hub.ensure_streaming()["streaming"] is False

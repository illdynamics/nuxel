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

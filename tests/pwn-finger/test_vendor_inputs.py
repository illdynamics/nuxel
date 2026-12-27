"""Pure offline synthetic fixtures; no OEM files, devices or storage."""
import importlib.util
import os
from pathlib import Path

import pytest

MODULE = Path(__file__).resolve().parents[2] / "tools/fingerprint/compare-vendor-inputs.py"
spec = importlib.util.spec_from_file_location("vendor_inputs", MODULE)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def test_comparison_distinguishes_equal_changed_and_missing(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    for root in (a, b):
        (root / "bin").mkdir(parents=True)
        (root / "build.prop").write_bytes(b"synthetic build")
    (a / "bin/tzdaemon").write_bytes(b"first fixture")
    (b / "bin/tzdaemon").write_bytes(b"second fixture")
    (a / "bin/tzts_daemon").write_bytes(b"only reference")
    report = mod.compare(mod.inventory(a), mod.inventory(b))
    assert report["artifacts"]["build.prop"]["byte_equal"] is True
    assert report["artifacts"]["bin/tzdaemon"]["byte_equal"] is False
    assert report["artifacts"]["bin/tzts_daemon"]["byte_equal"] is None
    assert report["compatibility"] == "not_established"
    assert report["authorization"] == "not_established"
    assert report["fingerprint_ready"] is False


def test_rejects_symlink_parent_leaf_and_fifo(tmp_path):
    a, other = tmp_path / "a", tmp_path / "other"
    a.mkdir()
    other.mkdir()
    (other / "tzdaemon").write_bytes(b"must not read")
    (a / "bin").symlink_to(other, target_is_directory=True)
    (a / "build.prop").symlink_to(other / "tzdaemon")
    (a / "etc/init").mkdir(parents=True)
    os.mkfifo(a / "etc/init/teegris_v3.rc")
    results = mod.inventory(a)
    assert results["bin/tzdaemon"]["state"] == "unavailable"
    assert results["build.prop"]["state"] == "unavailable"
    assert results["etc/init/teegris_v3.rc"]["state"] == "not_regular"
    assert all("sha256" not in result for result in results.values())


def test_rejects_non_allowlisted_path_and_oversize(tmp_path, monkeypatch):
    (tmp_path / "build.prop").write_bytes(b"12345")
    monkeypatch.setattr(mod, "LIMIT", 4)
    fd = os.open(tmp_path, mod.DIR_FLAGS)
    try:
        with pytest.raises(ValueError):
            mod.inspect(fd, "../not-allowed")
        assert mod.inspect(fd, "build.prop") == {"state": "too_large"}
    finally:
        os.close(fd)


def test_allowlist_is_bounded_and_names_only_ordinary_artifacts():
    # Guards against accidental broadening of the non-sensitive vendor allowlist.
    for name in mod.ARTIFACTS:
        assert ".." not in name and not name.startswith("/"), f"unsafe path {name!r}"
        assert name.split("/")[0] in ("build.prop", "etc", "bin", "lib64", "tee")
    # Only named, ordinary (non-storage-object) artifacts are compared.
    assert "bin/tz_message_receiver" in mod.ARTIFACTS
    assert "lib64/hw/fingerprint.default.so" in mod.ARTIFACTS
    # No storage driver TAs or credential-object paths are compared.
    assert not any("/tee/driver/" in a or "/data/" in a or "/efs/" in a for a in mod.ARTIFACTS)

"""Exercise the phone's read-only EFS gate without touching storage."""
import runpy
from pathlib import Path
from unittest.mock import Mock

import pytest

RUNTIME = Path(__file__).resolve().parents[2] / "tools/fingerprint/runtime"


def test_single_efs_owner():
    deps = (RUNTIME / "20-efs-ordering.conf").read_text().splitlines()
    assert "Requires=nuxel-efs-readonly.service" in deps
    assert "After=nuxel-efs-readonly.service" in deps
    assert not any(line.startswith("RequiresMountsFor=") for line in deps)
    assert not (RUNTIME / "mnt-vendor-efs.mount").exists()
    unit = (RUNTIME / "nuxel-efs-readonly.service").read_text()
    assert "Before=nuxel-cpbootd-production.service" in unit
    assert "Type=oneshot" in unit
    assert "ExecStart=/usr/libexec/nuxel/nuxel-efs-readonly" in unit


@pytest.mark.parametrize("source,options", [
    ("/dev/sda4", "ro,nosuid,nodev,noexec,noload"),
    ("/dev/sda3", "rw,nosuid,nodev,noexec,noload"),
    ("/dev/sda3", "ro,nosuid,nodev,noexec"),
    ("/dev/sda3", "ro,nodev,noexec,noload"),
])
def test_wrong_or_unsafe_existing_mount_fails_closed(source, options):
    main = runpy.run_path(str(RUNTIME / "nuxel-efs-readonly"))["main"]
    main.__globals__["inspect"] = lambda: {"source": source, "options": options}
    main.__globals__["subprocess"] = mock = Mock()
    with pytest.raises(RuntimeError):
        main()
    mock.run.assert_not_called()


def test_mount_once_verify_and_reuse():
    main = runpy.run_path(str(RUNTIME / "nuxel-efs-readonly"))["main"]
    good = {"source": "/dev/sda3", "options": "ro,nosuid,nodev,noexec,norecovery"}
    main.__globals__["inspect"] = Mock(side_effect=[None, good, good])
    main.__globals__["Path"] = Mock()
    main.__globals__["subprocess"] = mock = Mock()
    main()
    main()
    mock.run.assert_called_once_with(
        ["mount", "-t", "ext4", "-o", "ro,noload,nosuid,nodev,noexec",
         "/dev/sda3", "/mnt/vendor/efs"], check=True, timeout=15)

"""Regression gates for the network-free target installation and wheel lock."""
import hashlib
import importlib.util
from pathlib import Path
import subprocess
import zipfile

import pytest

ROOT = Path(__file__).resolve().parents[2]
BUILDER = ROOT / "images/s10plus/build-phone-rootfs-inside-fedora.sh"
LOCK = ROOT / "tools/s10plus/lock-penguru-wheelhouse.py"


def test_download_precedes_chroot_install():
    source = BUILDER.read_text()
    assert 'builder_abi' in source and 'target_abi' in source
    assert source.index('python3 -m pip download') < source.index('--no-index --find-links=')
    assert '--only-binary=:all:' in source
    assert '--require-hashes' in source and '--ignore-installed' in source
    assert 'env -i PATH=' in source and 'PIP_CONFIG_FILE=/dev/null' in source
    assert 'PIP_DEFAULT_TIMEOUT=120' in source and 'PIP_RETRIES=10' in source
    assert 'import onnxruntime, tokenizers, numpy' in source
    # Transient host DNS flaps must not abort the whole release build.
    assert 'name resolution' in source and 'until pip_wheel_download' in source
    assert 'pip_attempt' in source and 'transient' in source
    subprocess.run(["bash", "-n", str(BUILDER)], check=True)


def module():
    spec = importlib.util.spec_from_file_location("wheel_lock", LOCK)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def wheel(directory, name, version, tag="py3-none-any"):
    path = directory / f"{name}-{version}-{tag}.whl"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(f"{name}-{version}.dist-info/METADATA",
                         f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n")
    return path


def test_lock_hashes_every_resolved_wheel_and_rejects_missing_or_duplicate(tmp_path):
    mod = module()
    with pytest.raises(ValueError, match="empty"):
        mod.lock(tmp_path)
    a = wheel(tmp_path, "onnxruntime", "1.32.0")
    wheel(tmp_path, "tokenizers", "0.22.2")
    with pytest.raises(ValueError, match="numpy"):
        mod.lock(tmp_path)
    wheel(tmp_path, "numpy", "2.5.5")
    b = wheel(tmp_path, "extra_dep", "1.0")
    lock = mod.lock(tmp_path)
    for name, version, path in (("onnxruntime", "1.32.0", a), ("extra-dep", "1.0", b)):
        assert f"{name}=={version} --hash=sha256:{hashlib.sha256(path.read_bytes()).hexdigest()}" in lock
    assert len(lock.splitlines()) == 4
    wheel(tmp_path, "numpy", "2.5.5", "cp314-cp314-manylinux_2_28_aarch64")
    with pytest.raises(ValueError, match="multiple"):
        mod.lock(tmp_path)

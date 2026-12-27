import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "stage_webkit", ROOT / "tools/s10plus/a67/install-webkit-release.py")
stage_webkit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stage_webkit)


def fixture(tmp_path):
    release = tmp_path / "gpu"
    stage = tmp_path / "stage"
    stage.mkdir()
    files = []
    for name, (dest, mode) in stage_webkit.FILES.items():
        # Synthetic ELF identity bytes; no claim that these are runnable ELFs.
        data = b"\x7fELF\x02\x01" + bytes(12) + (183).to_bytes(2, "little") + name.encode()
        path = release / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        files.append(dict(source=name, install=dest, mode=format(mode, "04o"),
                          arch="aarch64", required=True,
                          sha256=hashlib.sha256(data).hexdigest()))
    manifest = release / "gpu-manifest.json"
    manifest.write_text(json.dumps(dict(schema="nuxel.gpu-manifest/1", files=files,
        symlinks=[dict(path=k, target=v) for k, v in stage_webkit.LINKS.items()])))
    return manifest, stage


def test_installs_exact_generation_and_replaces_stock_links(tmp_path):
    manifest, stage = fixture(tmp_path)
    for name in stage_webkit.LINKS:
        path = stage / name.lstrip("/")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.symlink_to("stock.so")
    stage_webkit.install(manifest, stage)
    for name, (dest, mode) in stage_webkit.FILES.items():
        assert (stage / dest.lstrip("/")).read_bytes() == (manifest.parent / name).read_bytes()
        assert (stage / dest.lstrip("/")).stat().st_mode & 0o777 == mode
    for name, target in stage_webkit.LINKS.items():
        path = stage / name.lstrip("/")
        assert path.readlink() == Path(target)
        assert path.resolve().is_file()


def test_pointer_or_corrupt_asset_fails_before_any_install(tmp_path):
    manifest, stage = fixture(tmp_path)
    last = next(reversed(stage_webkit.FILES))
    (manifest.parent / last).write_text("version https://git-lfs.github.com/spec/v1")
    with pytest.raises(ValueError):
        stage_webkit.install(manifest, stage)
    assert not list(stage.iterdir())


def test_stage_will_not_follow_parent_outside_root(tmp_path):
    manifest, stage = fixture(tmp_path)
    outside = tmp_path / "outside"
    outside.mkdir()
    (stage / "usr").symlink_to(outside, target_is_directory=True)
    with pytest.raises(ValueError):
        stage_webkit.install(manifest, stage)
    assert not list(outside.iterdir())

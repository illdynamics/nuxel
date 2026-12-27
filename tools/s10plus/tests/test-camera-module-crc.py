import importlib.util
from pathlib import Path
import pytest

spec = importlib.util.spec_from_file_location('crc', Path(__file__).parents[1] / 'camera-module-crc-check.py')
crc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(crc)


def test_imports_fail_closed():
    assert crc.check({'ok': 1}, '0x1 ok') == []
    assert crc.check({'ok': 1}, '0x2 ok\n0x1 absent') == ['ok', 'absent']
    with pytest.raises(ValueError):
        crc.check({}, '')


def test_conflicting_providers(tmp_path):
    table = tmp_path / 'Module.symvers'
    table.write_text('0x1 symbol provider\n0x2 symbol other\n')
    with pytest.raises(ValueError, match='conflicting'):
        crc.exports([table])

import importlib.util
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('installer', ROOT / 'scripts/nuxel-live-install.py')
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


def test_rollback_replaces_inode_not_mapped_bytes(tmp_path):
    target = '/usr/lib64/libwlroots-0.19.so'
    dest = tmp_path / target.lstrip('/')
    backup_root = tmp_path / 'backup'
    backup = backup_root / target.lstrip('/')
    for path in (dest, backup):
        path.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(b'new-generation')
    backup.write_bytes(b'old-generation')
    with dest.open('rb') as opened:
        inode = os.fstat(opened.fileno()).st_ino
        installer.rollback(tmp_path, backup_root, [], [target])
        assert opened.read() == b'new-generation'
        assert dest.read_bytes() == b'old-generation'
        assert dest.stat().st_ino != inode


def test_rollback_restores_dangling_symlink(tmp_path):
    target = '/usr/lib64/libwlroots-0.19.so'
    dest = tmp_path / target.lstrip('/')
    backup_root = tmp_path / 'backup'
    backup = backup_root / target.lstrip('/')
    for path in (dest, backup):
        path.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(b'new')
    backup.symlink_to('old-missing.so')
    installer.rollback(tmp_path, backup_root, [], [target])
    assert dest.is_symlink()
    assert os.readlink(dest) == 'old-missing.so'

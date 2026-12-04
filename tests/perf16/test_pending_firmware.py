"""Firmware API fixtures never use real /sys or device firmware."""
import importlib.util
import io
from pathlib import Path
import tempfile
from contextlib import redirect_stdout
from unittest import TestCase, main, mock

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('pending', ROOT / 'services/nuxel-s10/bin/nuxel-abox-firmware-pending.py')
pending = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pending)


class PendingTests(TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.abox = self.root / 'abox'
        self.fw = self.root / 'firmware'
        self.fw.mkdir()
        for name in pending.NAMES:
            (self.fw / name).write_bytes(b'firmware ' + name.encode())

    def request(self, name):
        path = self.abox / 'firmware' / name
        path.mkdir(parents=True)
        (path / 'loading').write_bytes(b'')
        (path / 'data').write_bytes(b'')
        return path

    def test_multiple_pending_exact_bytes_and_no_global_or_pm_writes(self):
        paths = [self.request(name) for name in pending.NAMES[:2]]
        unrelated = self.request('vts.bin')
        with redirect_stdout(io.StringIO()):
            self.assertEqual(pending.complete_pending(self.abox, self.fw), 2)
        for path in paths:
            self.assertEqual((path / 'data').read_bytes(), (self.fw / path.name).read_bytes())
            self.assertEqual((path / 'loading').read_bytes(), b'1\n0\n')
        self.assertEqual((unrelated / 'loading').read_bytes(), b'')

    def test_no_requests_and_already_completed_are_noops(self):
        self.assertEqual(pending.complete_pending(self.abox, self.fw), 0)
        p = self.request(pending.NAMES[0])
        with redirect_stdout(io.StringIO()):
            pending.complete_pending(self.abox, self.fw)
        import shutil
        shutil.rmtree(p)  # kernel removes completed firmware fallback nodes
        self.assertEqual(pending.complete_pending(self.abox, self.fw), 0)

    def test_missing_later_blob_prevents_all_writes(self):
        first = self.request(pending.NAMES[0])
        self.request(pending.NAMES[1])
        (self.fw / pending.NAMES[1]).unlink()
        with self.assertRaises(FileNotFoundError):
            pending.complete_pending(self.abox, self.fw)
        self.assertEqual((first / 'loading').read_bytes(), b'')

    def test_empty_blob_and_redirected_request_fail(self):
        path = self.request(pending.NAMES[0])
        (self.fw / pending.NAMES[0]).write_bytes(b'')
        with self.assertRaises(RuntimeError):
            pending.complete_pending(self.abox, self.fw)
        self.assertEqual((path / 'loading').read_bytes(), b'')
        other = self.root / 'other'
        path.rename(other)
        path.symlink_to(other, target_is_directory=True)
        with self.assertRaises(RuntimeError):
            pending.complete_pending(self.abox, self.fw)

    def test_data_write_failure_aborts_request_and_propagates(self):
        path = self.request(pending.NAMES[0])
        original = Path.open
        def fail_data(p, *args, **kwargs):
            if p == path / 'data' and args and args[0] == 'wb':
                raise PermissionError('fixture upload refused')
            return original(p, *args, **kwargs)
        with mock.patch.object(Path, 'open', fail_data), self.assertRaises(PermissionError):
            pending.complete_pending(self.abox, self.fw)
        self.assertEqual((path / 'loading').read_bytes(), b'1\n-1\n')


if __name__ == '__main__':
    main()

"""Exercise scoped installation without touching host services or files."""
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tarfile
import tempfile
from contextlib import redirect_stdout
from unittest import TestCase, main, mock

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('installer', ROOT / 'scripts/nuxel-live-install.py')
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


class ScopedInstallTests(TestCase):
    def test_only_plan_changes_and_only_daemon_reload(self):
        with tempfile.TemporaryDirectory() as d:
            root = (Path(d) / 'device').resolve()
            root.mkdir()
            dest = root / 'usr/lib/nuxel/example.sh'
            dest.parent.mkdir(parents=True)
            dest.write_text('old\n')
            legacy = root / 'etc/profile.d/99-nuxel-banner.sh'
            legacy.parent.mkdir(parents=True)
            legacy.write_text('preserve\n')
            data = b'#!/bin/sh\nexit 0\n'
            plan = [{'source': 'example.sh', 'target': '/usr/lib/nuxel/example.sh',
                     'mode': 0o755, 'sha256': hashlib.sha256(data).hexdigest()}]
            payload = Path(d) / 'payload.tar.gz'
            with tarfile.open(payload, 'w:gz') as tf:
                for name, body in [('plan.json', json.dumps(plan).encode()), ('files/example.sh', data)]:
                    member = tarfile.TarInfo(name)
                    member.size = len(body)
                    tf.addfile(member, io.BytesIO(body))
            # Make the installer consider this disposable root its live root;
            # every service operation is mocked and audited below.
            def fixture_path(value):
                return root if value == '/' else Path(value)
            with mock.patch.object(installer, 'Path', side_effect=fixture_path), \
                 mock.patch.object(installer, 'systemctl', return_value=0) as ctl, \
                 redirect_stdout(io.StringIO()):
                self.assertEqual(installer.main(['--payload', str(payload), '--stamp', 'fixture',
                                                 '--files-only']), 0)
            ctl.assert_called_once_with('daemon-reload', check=True)
            self.assertEqual(dest.read_bytes(), data)
            self.assertEqual(dest.stat().st_mode & 0o777, 0o755)
            self.assertEqual(legacy.read_text(), 'preserve\n')
            backup = root / 'var/lib/nuxel/live-deploy/rollback-fixture'
            self.assertEqual(backup.stat().st_mode & 0o777, 0o700)
            self.assertEqual((backup / 'usr/lib/nuxel/example.sh').read_text(), 'old\n')
            self.assertTrue((backup / 'COMMITTED').is_file())


if __name__ == '__main__':
    main()

"""A deployment preview must never mutate handset permissions."""
import importlib.util
import io
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest import TestCase, main, mock

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("deploy", ROOT / "scripts/nuxel-deploy-live.py")
deploy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(deploy)


class PreviewTests(TestCase):
    def test_preview_has_no_remote_writes(self):
        # Every I/O boundary is mocked, including the read-only gid query.
        with mock.patch.object(deploy.subprocess, "run"), \
             mock.patch.object(deploy, "load_payload", return_value=({"version": "v-test", "files": []}, [])), \
             mock.patch.object(deploy, "permission_store_gid", return_value=123), \
             mock.patch.object(deploy, "stage", return_value=Path(__file__)), \
             mock.patch.object(deploy, "ensure_permd_state_acl") as acl, \
             mock.patch.object(deploy, "remote") as remote, redirect_stdout(io.StringIO()):
            self.assertEqual(deploy.main(["--host", "invalid", "--payload", "fixture", "--dry-run"]), 0)
            acl.assert_not_called()
            remote.assert_not_called()

    def test_conflicting_flags_rejected_before_io(self):
        with mock.patch.object(deploy, "build_payload") as build, \
             mock.patch.object(deploy, "ensure_permd_state_acl") as acl, \
             redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as result:
            deploy.main(["--host", "invalid", "--apply", "--dry-run"])
        self.assertEqual(result.exception.code, 2)
        build.assert_not_called()
        acl.assert_not_called()


if __name__ == "__main__":
    main()

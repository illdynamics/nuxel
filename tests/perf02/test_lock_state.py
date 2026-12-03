"""PERF-02: the provider owns state; initialization is not an explicit lock."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "perf02_security", ROOT / "services/nuxel-bridge/src/security_provider.py")
sec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sec)


class LockStateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p = sec.SecurityProvider()
        for attr in ("cred_path", "state_path", "biometric_path", "policy_path"):
            setattr(self.p, attr, str(Path(tmp.name) / (attr + ".json")))
        # No hardware probe in fixture tests.
        self.p._fp_probe_inflight = True

    def test_cold_boot_all_modes_locked(self):
        for mode in ("swipe", "pin", "pattern", "fingerprint"):
            with self.subTest(mode=mode):
                Path(self.p.state_path).unlink(missing_ok=True)
                sec._atomic_json(self.p.cred_path, {"mode": mode})
                self.assertIs(self.p.status()["locked"], True)
                self.assertIs(self.p.ensure_state()["locked"], True)
                self.assertIs(json.loads(Path(self.p.state_path).read_text())["locked"], True)

    def test_restart_preserves_unlocked_state_bytes(self):
        self.p.ensure_state()
        self.assertTrue(self.p.unlock("")["success"])
        before = Path(self.p.state_path).read_bytes()
        for _ in range(5):
            self.assertIs(self.p.ensure_state()["locked"], False)
        self.assertEqual(Path(self.p.state_path).read_bytes(), before)
        self.assertIs(self.p.status()["locked"], False)
        self.assertIs(self.p.lock("manual")["locked"], True)
        before = Path(self.p.state_path).read_bytes()
        self.assertIs(self.p.ensure_state()["locked"], True)
        self.assertEqual(Path(self.p.state_path).read_bytes(), before)

    def test_invalid_state_never_unlocks(self):
        for state in ("{", "{}", '{"locked":false}', '{"schema_version":1,"owner":"security_provider","locked":0}', '{"schema_version":1,"owner":"other","locked":false}'):
            with self.subTest(state=state):
                Path(self.p.state_path).write_text(state)
                self.assertIs(self.p.status()["locked"], True)
                self.assertIs(self.p.ensure_state()["locked"], True)

    def test_pattern_and_pin_fallback_survive_restart(self):
        self.p.ensure_state()
        self.p.unlock("")
        self.assertTrue(self.p.set_pin("6284", "6284")["success"])
        self.assertTrue(self.p.set_pattern("0-4-8-5", "0-4-8-5")["success"])
        self.assertTrue(self.p.set_mode("pattern")["success"])
        credentials = Path(self.p.cred_path).read_bytes()
        self.p.lock()
        self.assertIs(self.p.unlock("9999", verify_as="pin")["success"], False)
        self.assertIs(self.p.unlock("6284", verify_as="pin")["success"], True)
        self.assertIs(self.p.ensure_state()["locked"], False)
        self.p.lock()
        self.assertIs(self.p.unlock("0-4-8-5")["success"], True)
        self.assertIs(self.p.ensure_state()["locked"], False)
        before = json.loads(credentials)
        after = json.loads(Path(self.p.cred_path).read_text())
        for key in before:
            if "verifier" in key or "salt" in key or key == "mode":
                self.assertEqual(before[key], after[key])


if __name__ == "__main__":
    unittest.main()

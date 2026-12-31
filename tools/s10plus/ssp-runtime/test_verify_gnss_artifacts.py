"""Pure fixture tests; no proprietary binary or handset access."""
import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location(
    "verify_gnss_artifacts", Path(__file__).with_name("verify_gnss_artifacts.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class IdentityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.blob = b"\x7fELF\x02\x01" + bytes(12) + (183).to_bytes(2, "little") + b"fixture"
        self.path = self.directory / "fixture"
        self.expected = {"fixture": (len(self.blob), hashlib.sha256(self.blob).hexdigest())}

    def result(self):
        return module.verify(self.directory, self.expected)

    def test_exact_identity_never_claims_hardware_or_protocol(self):
        self.path.write_bytes(self.blob)
        result = self.result()
        self.assertTrue(result["identity_verified"])
        self.assertFalse(result["hardware_verified"])
        self.assertFalse(result["protocol_verified"])

    def test_missing(self):
        self.assertFalse(self.result()["identity_verified"])

    def test_wrong_hash_same_size(self):
        self.path.write_bytes(self.blob[:-1] + b"X")
        self.assertFalse(self.result()["identity_verified"])

    def test_wrong_size(self):
        self.path.write_bytes(self.blob + b"X")
        self.assertFalse(self.result()["identity_verified"])

    def test_wrong_architecture_even_if_pinned_hash(self):
        bad = self.blob[:18] + (62).to_bytes(2, "little") + self.blob[20:]
        self.path.write_bytes(bad)
        self.expected["fixture"] = (len(bad), hashlib.sha256(bad).hexdigest())
        self.assertFalse(self.result()["identity_verified"])

    def test_symlink_rejected(self):
        actual = self.directory / "actual"
        actual.write_bytes(self.blob)
        self.path.symlink_to(actual)
        self.assertFalse(self.result()["identity_verified"])


if __name__ == "__main__":
    unittest.main()

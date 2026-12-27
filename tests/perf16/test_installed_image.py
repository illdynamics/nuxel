"""Synthetic release artifacts: no handset, firmware or credentials required."""
import copy
import gzip
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
VERIFY = ROOT / "tools/release/verify-installed-image.py"
spec = importlib.util.spec_from_file_location("image_verify", VERIFY)
verifier = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verifier)


def sha(data):
    return hashlib.sha256(data).hexdigest()


class InstalledImageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)
        self.version = (ROOT / "VERSION").read_text().strip()
        image = bytearray(6144)
        image[:8] = b"ANDROID!"
        struct.pack_into("<4I", image, 8, 64, 0x10008000, 4, 0x11000000)
        struct.pack_into("<3I", image, 32, 0x10000100, 2048, 1)
        struct.pack_into("<I", image, 1644, 1648)
        cmdline = b"nuxel.device=s10plus"
        image[64:64 + len(cmdline)] = cmdline
        image[2104:2108] = b"ARMd"
        image[4096:4100] = b"test"
        self.image = bytes(image)
        inv = ("F " + sha(b"test") + " 4 /usr/lib/nuxel/test\n" +
               "L " + sha(b"test") + " /etc/systemd/system/test.service\n").encode()
        self.manifest = {
            "source": {"repository_version": self.version, "installed_version": self.version},
            "ci_built_image": {"release": self.version,
                "asset": "nuxel-%s-s10plus.tar.gz" % self.version},
            "installed_boot_image": self.asset("boot.gz", self.image),
            "boot_header": {"kernel_bytes": 64, "ramdisk_bytes": 4,
                "kernel_addr": "0x10008000", "ramdisk_addr": "0x11000000",
                "tags_addr": "0x10000100"},
            "payloads": {"kernel_sha256": sha(image[2048:2112]),
                "ramdisk_sha256": sha(image[4096:4100]), "declared_image_end": 4100},
            "installed_boot_partition": {"captured": True, "shipped": True,
                "bytes": len(image), "sha256": sha(image)},
            "installed_userspace_manifest": dict(self.asset("inventory.gz", inv),
                lines=2, entries={"files": 1, "symlinks": 1}),
        }

    def asset(self, name, data):
        compressed = gzip.compress(data, mtime=0)
        (self.path / name).write_bytes(compressed)
        return {"file": name, "sha256": sha(data), "bytes": len(data),
                "gz_sha256": sha(compressed), "gz_bytes": len(compressed)}

    def verify(self, manifest=None):
        (self.path / "INSTALLED-IMAGES.json").write_text(json.dumps(manifest or self.manifest))
        return subprocess.run([sys.executable, str(VERIFY), "--asset-dir", str(self.path),
                               "--quiet"], capture_output=True, text=True)

    def test_valid(self):
        result = self.verify()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_stale_release(self):
        for field in ["source", "ci_built_image"]:
            m = copy.deepcopy(self.manifest)
            m[field]["repository_version" if field == "source" else "release"] = "v0.7.4-beta"
            self.assertNotEqual(self.verify(m).returncode, 0)
        m = copy.deepcopy(self.manifest)
        m['source']['installed_version'] = 'v0.8.7-beta'
        self.assertNotEqual(self.verify(m).returncode, 0)

    def test_inventory_corruption(self):
        (self.path / "inventory.gz").write_bytes(b"not gzip")
        self.assertNotEqual(self.verify().returncode, 0)

    def test_inventory_metadata(self):
        for field in ["bytes", "gz_bytes", "sha256", "gz_sha256", "lines", "entries"]:
            m = copy.deepcopy(self.manifest)
            m["installed_userspace_manifest"][field] = None
            self.assertNotEqual(self.verify(m).returncode, 0, field)

    def test_malformed_and_duplicate_inventory(self):
        for data in [b"F missing-hash 4 /test\n", ("F " + sha(b"x") + " 1 /test\n").encode() * 2]:
            self.manifest["installed_userspace_manifest"].update(self.asset("inventory.gz", data))
            self.assertNotEqual(self.verify().returncode, 0)

    def test_full_partition_mismatch(self):
        for field, value in [("bytes", 8192), ("sha256", "0" * 64), ("shipped", False)]:
            m = copy.deepcopy(self.manifest)
            m["installed_boot_partition"][field] = value
            self.assertNotEqual(self.verify(m).returncode, 0)

    def test_bad_header_no_division_by_zero(self):
        image = bytearray(self.image)
        struct.pack_into("<I", image, 36, 0)
        self.manifest["installed_boot_image"] = self.asset("boot.gz", image)
        result = self.verify()
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("Traceback", result.stderr)

    def test_device_cmdline_requires_exact_unique_argument(self):
        for cmdline in (b"other=nuxel.device=s10plus",
                        b"nuxel.device=s10plus-fake",
                        b"nuxel.device=s10plus nuxel.device=g7power"):
            with self.subTest(cmdline=cmdline):
                image = bytearray(self.image)
                image[64:576] = cmdline.ljust(512, b"\0")
                m = copy.deepcopy(self.manifest)
                m["installed_boot_image"] = self.asset("boot.gz", image)
                m["installed_boot_partition"].update(sha256=sha(image))
                self.assertNotEqual(self.verify(m).returncode, 0)

    def test_empty_ramdisk_rejected_even_with_matching_hashes(self):
        image = bytearray(self.image)
        struct.pack_into("<I", image, 16, 0)
        m = copy.deepcopy(self.manifest)
        m["installed_boot_image"] = self.asset("boot.gz", image)
        m["installed_boot_partition"].update(sha256=sha(image))
        m["boot_header"]["ramdisk_bytes"] = 0
        m["payloads"].update(ramdisk_sha256=sha(b""), declared_image_end=4096)
        self.assertNotEqual(self.verify(m).returncode, 0)

    def capture(self, fail_boot=False):
        """Exercise the complete capture pipeline with a fake SSH executable."""
        bindir = self.path / "bin"
        bindir.mkdir()
        fake = bindir / "ssh"
        fake.write_text('''#!/usr/bin/env python3
import os, pathlib, sys
root = pathlib.Path(os.environ['CAPTURE_FIXTURE'])
command = sys.argv[-1]
if command == 'bash -se':
    script = sys.stdin.read()
    if 'model=' in script:
        print('model=Samsung BEYOND2LTE board EXYNOS9820')
        print('kernel=4.14.253-fixture')
        print('installed_version=' + os.environ['CAPTURE_VERSION'])
    elif 'PARTNAME=boot' not in script:
        raise SystemExit('unexpected remote script')
elif 'dd if=' in command:
    sys.stdout.buffer.write((root / 'boot.gz').read_bytes())
    if os.environ.get('CAPTURE_FAIL_BOOT') == '1':
        raise SystemExit(1)
elif command == 'bash -s':
    import gzip
    sys.stdin.read()
    sys.stdout.buffer.write(gzip.decompress((root / 'inventory.gz').read_bytes()))
else:
    raise SystemExit('unexpected ssh command')
''')
        fake.chmod(0o755)
        key = self.path / "identity-placeholder"
        key.touch()
        out = self.path / "capture"
        out.mkdir()
        (out / "INSTALLED-IMAGES.json").write_text("previous capture")
        env = dict(os.environ, PATH=str(bindir) + os.pathsep + os.environ['PATH'],
                   SSH_KEY=str(key), OUT_DIR=str(out), EXPECT_BYTES=str(len(self.image)),
                   CAPTURE_FIXTURE=str(self.path), CAPTURE_VERSION=self.version,
                   CAPTURE_FAIL_BOOT="1" if fail_boot else "0")
        result = subprocess.run(["bash", str(ROOT / "tools/release/capture-installed-image.sh"),
                                 "fixture@invalid"], env=env, capture_output=True, text=True)
        return result, out

    def test_capture_custom_output_and_measured_provenance(self):
        result, out = self.capture()
        self.assertEqual(result.returncode, 0, result.stderr)
        manifest = json.loads((out / "INSTALLED-IMAGES.json").read_text())
        self.assertNotIn("serial", manifest["device"])
        self.assertEqual(manifest["source"]["installed_version"], self.version)
        self.assertRegex(manifest["source"]["repository_head"], r"^[0-9a-f]{40}$")
        self.assertEqual(list(out.glob('.capture.*')), [])

    def test_failed_boot_read_preserves_previous_capture(self):
        result, out = self.capture(fail_boot=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((out / "INSTALLED-IMAGES.json").read_text(), "previous capture")
        self.assertEqual(list(out.glob('*.gz')), [])
        self.assertEqual(list(out.glob('.capture.*')), [])

    def test_runtime_payload_requires_source_and_installed_byte_parity(self):
        source = 'services/nuxel-s10/bin/nuxel-abox-keepawake.sh'
        target = '/usr/lib/nuxel/nuxel-abox-keepawake.sh'
        data = (ROOT / source).read_bytes()
        payload = self.path / 'runtime.tar.gz'
        def pack(contents):
            manifest = {'version': self.version, 'files': [
                {'source': source, 'sha256': sha(contents), 'bytes': len(contents)}]}
            with tarfile.open(payload, 'w:gz') as archive:
                for name, value in [('manifest.json', json.dumps(manifest).encode()),
                                    ('files/' + source, contents)]:
                    member = tarfile.TarInfo(name)
                    member.size = len(value)
                    archive.addfile(member, io.BytesIO(value))
        pack(data)
        inventory = {target: (sha(data), len(data))}
        verifier.verify_runtime_payload(payload, inventory, self.version)
        for bad in [{}, {target: ('0' * 64, len(data))}]:
            with self.assertRaisesRegex(ValueError, 'installed runtime'):
                verifier.verify_runtime_payload(payload, bad, self.version)
        pack(data + b'\n# stale source\n')
        with self.assertRaisesRegex(ValueError, 'differs from checkout'):
            verifier.verify_runtime_payload(payload, inventory, self.version)


if __name__ == "__main__":
    unittest.main()

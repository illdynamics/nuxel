"""Regression coverage for source archive validation in both Debian builders."""
import io
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "packaging/deb"))
from source_archive import archive_version, unpack_source


class SourceArchiveTests(unittest.TestCase):
    root = "nuxel-bookplayer-1.0.3"

    def check_archive(self, entries, valid=False):
        with tempfile.TemporaryDirectory() as work:
            base = Path(work)
            archive = base / (self.root + ".tar.gz")
            dest = base / "dest"
            dest.mkdir()
            with tarfile.open(archive, "w:gz") as tar:
                for name, kind in entries:
                    member = tarfile.TarInfo(name)
                    member.type = kind
                    if kind == tarfile.REGTYPE:
                        member.size = 1
                        tar.addfile(member, io.BytesIO(b"x"))
                    else:
                        member.linkname = "../outside"
                        tar.addfile(member)
            if valid:
                unpack_source(archive, dest)
                self.assertEqual((dest / "Makefile").read_bytes(), b"x")
            else:
                with self.assertRaises(ValueError):
                    unpack_source(archive, dest)
            self.assertFalse((base / "outside").exists())

    def test_valid(self):
        self.check_archive([(self.root + "/Makefile", tarfile.REGTYPE)], True)

    def test_unsafe_members(self):
        for name, kind in [
            (self.root + "/../outside", tarfile.REGTYPE),
            ("/outside", tarfile.REGTYPE),
            ("other/Makefile", tarfile.REGTYPE),
            (self.root + "/link", tarfile.SYMTYPE),
            (self.root + "/link", tarfile.LNKTYPE),
            (self.root + "/fifo", tarfile.FIFOTYPE),
        ]:
            with self.subTest(name=name, kind=kind):
                self.check_archive([(name, kind)])

    def test_duplicate(self):
        self.check_archive([(self.root + "/Makefile", tarfile.REGTYPE)] * 2)

    def test_version(self):
        self.assertEqual(archive_version("/tmp/" + self.root + ".tar.gz"), "1.0.3")
        for bad in ["bad.tar.gz", "nuxel-bookplayer-1..3.tar.gz"]:
            with self.assertRaises(ValueError):
                archive_version(bad)


if __name__ == "__main__":
    unittest.main()

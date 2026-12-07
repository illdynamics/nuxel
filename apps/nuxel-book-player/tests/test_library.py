"""Regression tests for the library service scan/index edge cases."""
import os
import tempfile
import unittest
from pathlib import Path

from nuxel_bookplayer.db import Database
from nuxel_bookplayer.library import LibraryService
from nuxel_bookplayer.metadata import FileMetadata
from nuxel_bookplayer.repository import Repository
from util_helpers import make_tree


class FakeArtwork:
    """Caches artwork into a real temporary file (so cover_file exists)."""

    def __init__(self, directory):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

    PNG = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01"
           b"\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89")

    def _store(self):
        path = self.directory / "cover.png"
        if not path.exists():
            path.write_bytes(self.PNG)
        return (str(path), "sha")

    def store_file(self, *a, **k):
        return self._store()

    def store_bytes(self, *a, **k):
        return self._store()


class FakeProbe:
    def __init__(self):
        self.calls = []
        self.chapters = {}

    def __call__(self, path, want_artwork=False):
        self.calls.append(str(path))
        meta = FileMetadata(duration_ns=60_000_000_000, title=Path(path).stem,
                            track="1", disc="1", codec="MPEG 1", format="audio/mpeg",
                            ok=True)
        if want_artwork:
            meta.artwork = FakeArtwork.PNG
            meta.artwork_mime = "image/png"
        meta.chapters = list(self.chapters.get(os.path.basename(path), []))
        return meta


class LibraryTestBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "Audiobooks"
        self.root.mkdir()
        self.db = Database(memory=True)
        self.repo = Repository(self.db)
        self.probe = FakeProbe()
        self.artwork = FakeArtwork(Path(self.tmp.name) / "art")
        self.lib = LibraryService(self.repo, artwork=self.artwork, probe=self.probe)

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def _book(self, name):
        return self.repo.book_by_folder(str((self.root / name).resolve()))


class OpenNeverIndexedTest(LibraryTestBase):
    def test_new_book_is_indexed_and_playable(self):
        make_tree(self.root, ["New Book/01.mp3", "New Book/02.mp3"])
        self.repo.add_root(self.root)
        report = self.lib.scan()
        self.assertEqual(report["status"], "ok")
        self.assertEqual(report["added"], 1)
        book = self._book("New Book")
        self.assertIsNotNone(book)
        self.assertEqual(len(self.repo.files(book.id)), 2)
        self.assertEqual(book.total_duration_ns, 120_000_000_000)

    def test_already_indexed_book_rescan_is_stable(self):
        make_tree(self.root, ["Indexed/a.mp3"])
        self.repo.add_root(self.root)
        self.lib.scan()
        first = self._book("Indexed")
        report = self.lib.scan()
        second = self._book("Indexed")
        self.assertEqual(report["added"], 0)
        self.assertEqual(report["updated"], 1)
        self.assertEqual(report["probed"], 0)
        self.assertEqual(first.id, second.id)
        self.assertEqual(len(self.repo.files(second.id)), 1)
        self.assertFalse(second.missing)

    def test_resolved_cover_is_not_reprobed(self):
        make_tree(self.root, ["Indexed/a.mp3"])
        self.repo.add_root(self.root)
        self.lib.scan()
        book = self._book("Indexed")
        # A resolved cover (here: the freshly cached embedded artwork) means a
        # rescan must not touch the audio files at all.
        self.assertTrue(book.cover_file)
        calls = len(self.probe.calls)
        self.lib.scan()
        self.assertEqual(len(self.probe.calls), calls)


class PathsWithSpacesAndApostrophesTest(LibraryTestBase):
    def test_spaces_apostrophes_and_unicode(self):
        names = ["Hacker's Revolution/Chapter 01.mp3",
                 "Hacker's Revolution/Chapter 02 - Déjà vu.mp3",
                 "American Kingpin The Epic Hunt/Part 1.mp3",
                 "Zoë's Book/Café.mp3"]
        make_tree(self.root, names)
        self.repo.add_root(self.root)
        report = self.lib.scan()
        self.assertEqual(report["status"], "ok")
        folders = {b.folder_path for b in self.repo.books()}
        self.assertIn(str((self.root / "Hacker's Revolution").resolve()), folders)
        self.assertIn(str((self.root / "Zoë's Book").resolve()), folders)
        book = self._book("Hacker's Revolution")
        rels = [f.rel_path for f in self.repo.files(book.id)]
        self.assertEqual(rels, ["Chapter 01.mp3", "Chapter 02 - Déjà vu.mp3"])


class MultipleBooksAndRootsTest(LibraryTestBase):
    def test_multiple_books_stay_separate(self):
        make_tree(self.root, ["Book A/01.mp3", "Book A/02.mp3", "Book B/01.mp3"])
        self.repo.add_root(self.root)
        report = self.lib.scan()
        self.assertEqual(report["added"], 2)
        self.assertEqual(len(self.repo.books()), 2)
        self.assertEqual({b.title for b in self.repo.books()}, {"Book A", "Book B"})

    def test_root_and_nested_root_do_not_duplicate(self):
        make_tree(self.root, ["Book A/01.mp3", "Book B/01.mp3"])
        self.repo.add_root(self.root)
        self.repo.add_root(self.root / "Book A")
        report = self.lib.scan()
        self.assertEqual(report["added"], 2)
        self.assertEqual(len(self.repo.books()), 2)

    def test_two_roots_registered_together(self):
        other = Path(self.tmp.name) / "Music2"
        make_tree(other, ["Book C/01.mp3"])
        make_tree(self.root, ["Book A/01.mp3"])
        self.repo.add_root(self.root)
        self.repo.add_root(other)
        report = self.lib.scan()
        self.assertEqual(report["status"], "ok")
        self.assertEqual(report["added"], 2)
        self.assertEqual(len(self.repo.books()), 2)


class ScanLifecycleTest(LibraryTestBase):
    def test_cancelled_scan_never_marks_existing_books_missing(self):
        make_tree(self.root, ["Keep A/01.mp3", "Keep B/01.mp3"])
        self.repo.add_root(self.root)
        self.lib.scan()
        before = {b.id: b.missing for b in self.repo.books()}
        # Simulate a scan that is cancelled before it can observe anything.
        self.lib.cancel()
        report = self.lib.scan()
        self.assertEqual(report["status"], "cancelled")
        after = {b.id: b.missing for b in self.repo.books()}
        self.assertEqual(before, after)
        self.assertTrue(all(not m for m in after.values()))

    def test_inaccessible_root_does_not_mark_books_missing(self):
        make_tree(self.root, ["Book/01.mp3"])
        gone = Path(self.tmp.name) / "Gone"
        make_tree(gone, ["Old/01.mp3"])
        self.repo.add_root(self.root)
        self.repo.add_root(gone)
        self.lib.scan()
        self.assertEqual(len(self.repo.books()), 2)
        import shutil
        shutil.rmtree(gone)
        report = self.lib.scan()
        self.assertEqual(report["status"], "ok")
        self.assertTrue(report["errors"])
        self.assertTrue(report["uncovered_roots"])
        self.assertFalse(any(b.missing for b in self.repo.books()))

    def test_removed_folder_is_marked_missing(self):
        make_tree(self.root, ["Keep/01.mp3", "Remove/01.mp3"])
        self.repo.add_root(self.root)
        self.lib.scan()
        import shutil
        shutil.rmtree(self.root / "Remove")
        report = self.lib.scan()
        self.assertEqual(report["missing"], 1)
        self.assertTrue(self._book("Remove").missing)

    def test_concurrent_scan_is_busy(self):
        make_tree(self.root, ["Book/01.mp3"])
        self.repo.add_root(self.root)
        self.lib._scan_lock.acquire()
        try:
            self.assertEqual(self.lib.scan()["status"], "busy")
        finally:
            self.lib._scan_lock.release()

    def test_unreadable_book_folder_does_not_abort_scan(self):
        make_tree(self.root, ["Good/01.mp3"])
        self.repo.add_root(self.root)
        original = self.lib._index_book
        calls = []

        def flaky(scan_book, report):
            calls.append(scan_book.name)
            if "Boom" in scan_book.folder:
                raise RuntimeError("synthetic")
            return original(scan_book, report)

        make_tree(self.root, ["Boom/01.mp3"])
        self.lib._index_book = flaky
        report = self.lib.scan()
        self.assertEqual(report["status"], "ok")
        self.assertTrue(report["errors"])
        self.assertIsNotNone(self._book("Good"))


class IncrementalScanTest(LibraryTestBase):
    def test_changed_file_is_reprobed(self):
        make_tree(self.root, ["Book/01.mp3"])
        self.repo.add_root(self.root)
        self.lib.scan()
        calls = len(self.probe.calls)
        path = self.root / "Book" / "01.mp3"
        path.write_bytes(b"x" * 4096)
        os.utime(path, ns=(1, 1))
        report = self.lib.scan()
        self.assertEqual(report["probed"], 1)
        self.assertEqual(len(self.probe.calls), calls + 1)

    def test_partial_rescan_preserves_embedded_chapters(self):
        from nuxel_bookplayer.metadata import ChapterInfo
        make_tree(self.root, ["M4B/01.m4b"])
        self.repo.add_root(self.root)
        self.probe.chapters["01.m4b"] = [
            ChapterInfo("Intro", 0, 10_000_000_000),
            ChapterInfo("Main", 10_000_000_000, None),
        ]
        self.lib.scan()
        book = self._book("M4B")
        chapters = self.repo.chapters(book.id)
        self.assertEqual([c.title for c in chapters], ["Intro", "Main"])
        self.assertTrue(all(c.source == "embedded" for c in chapters))
        # A second, partial rescan (nothing re-probed) must keep them.
        self.lib.scan()
        chapters = self.repo.chapters(book.id)
        self.assertEqual([c.title for c in chapters], ["Intro", "Main"])
        self.assertTrue(all(c.source == "embedded" for c in chapters))


class DetailInPointerTest(LibraryTestBase):
    def test_repo_persists_file_size_and_mtime(self):
        make_tree(self.root, ["Book/01.mp3"])
        self.repo.add_root(self.root)
        self.lib.scan()
        book = self._book("Book")
        f = self.repo.files(book.id)[0]
        st = os.stat(self.root / "Book" / "01.mp3")
        self.assertEqual(f.file_size, st.st_size)
        self.assertEqual(f.mtime_ns, st.st_mtime_ns)


if __name__ == "__main__":
    unittest.main()

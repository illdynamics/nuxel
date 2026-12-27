import os
import tempfile
import unittest
from pathlib import Path

from nuxel_bookplayer.scanner import (
    ScanOptions, ExclusionMatcher, discover, sort_files_with_tags,
)
from util_helpers import make_tree


SAMPLE = [
    "No Place to Hide - Glenn Greenwald/Chapter 01.mp3",
    "No Place to Hide - Glenn Greenwald/Chapter 02.mp3",
    "No Place to Hide - Glenn Greenwald/cover.jpg",
    "Phil Lapsley - Exploding the Phone/Exploding the Phone.mp3",
    "Steven Levy - Hackers Heroes of the Computer Revolution/position.sabp.dat",
    "Steven Levy - Hackers Heroes of the Computer Revolution/Hackers - 24.mp3",
    "Steven Levy - Hackers Heroes of the Computer Revolution/Hackers - 25.mp3",
    "The Hitchhikers Guide to the Galaxy - BBC Radio/Episode 01.mp3",
    "The Hitchhikers Guide to the Galaxy - BBC Radio/Episode 02.mp3",
    "American Kingpin/Chapter 2.mp3",
    "American Kingpin/Chapter 10.mp3",
    "!Smart AudioBook Player Statistics/whatever.mp3",
]


class ScannerTests(unittest.TestCase):
    def test_sample_library(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_tree(tmp, SAMPLE)
            result = discover(tmp)
            names = [b.name for b in result.books]
            self.assertIn("No Place to Hide - Glenn Greenwald", names)
            self.assertIn("American Kingpin", names)
            self.assertNotIn("!Smart AudioBook Player Statistics", names)
            kingpin = next(b for b in result.books if b.name == "American Kingpin")
            self.assertEqual([os.path.basename(f.rel_path) for f in kingpin.files],
                             ["Chapter 2.mp3", "Chapter 10.mp3"])

    def test_single_file_book(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_tree(tmp, ["Hacker/enjoy.m4b"])
            result = discover(tmp)
            self.assertEqual(len(result.books), 1)
            self.assertEqual(result.books[0].name, "Hacker")

    def test_disc_folders(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_tree(tmp, ["Big Book/CD 1/01.mp3", "Big Book/CD 1/02.mp3",
                            "Big Book/CD 2/01.mp3", "Big Book/CD 10/01.mp3"])
            result = discover(tmp)
            self.assertEqual(len(result.books), 1)
            files = [os.path.relpath(f.rel_path) for f in result.books[0].files]
            self.assertEqual(files[0], "CD 1/01.mp3")
            self.assertEqual(files[-1], "CD 10/01.mp3")

    def test_nested_chapter_folders(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_tree(tmp, ["Book/Chapter 1/part.mp3", "Book/Chapter 2/part.mp3"])
            result = discover(tmp)
            self.assertEqual(len(result.books), 1)
            self.assertEqual(len(result.books[0].files), 2)

    def test_symlink_loop_and_pruning(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_tree(tmp, ["Book/a.mp3"])
            os.symlink(tmp, os.path.join(tmp, "loop"))
            os.symlink(os.path.join(tmp, "Book"), os.path.join(tmp, "linkdir"))
            result = discover(tmp)
            self.assertEqual(len(result.books), 1)
            self.assertEqual(result.errors, [])

    def test_hidden_dirs(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_tree(tmp, [".hidden/Hidden Book/a.mp3", "Visible/b.mp3"])
            visible = discover(tmp)
            self.assertEqual([b.name for b in visible.books], ["Visible"])
            with_hidden = discover(tmp, ScanOptions(hidden=True))
            self.assertEqual(sorted(b.name for b in with_hidden.books), ["Hidden Book", "Visible"])

    def test_admin_variants(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_tree(tmp, ["!Smart AudioBook Player Statistics/x.mp3", "!Smart AudioBook Player/y.mp3"])
            result = discover(tmp)
            self.assertEqual(result.books, [])

    def test_exclusions(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_tree(tmp, ["Keep/a.mp3", "Skip/b.mp3"])
            result = discover(tmp, ScanOptions(
                exclusions=[os.path.realpath(tmp) + "/Skip"]))
            self.assertEqual([b.name for b in result.books], ["Keep"])

    def test_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_tree(tmp, ["Book/a.mp3"])
            os.chmod(os.path.join(tmp, "Book"), 0o500)
            try:
                result = discover(tmp)
                self.assertEqual(len(result.books), 1)
            finally:
                os.chmod(os.path.join(tmp, "Book"), 0o700)

    def test_unicode_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_tree(tmp, ["Søren Kierkegaard – Enten/Eller 1.mp3",
                            "毛泽东选集/第一卷.mp3"])
            result = discover(tmp)
            self.assertEqual(len(result.books), 2)

    def test_author_grouping(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_tree(tmp, ["Author/Book One/a.mp3", "Author/Book Two/b.mp3", "Solo/c.mp3"])
            opts = ScanOptions(author_grouping=True)
            result = discover(tmp, opts)
            hints = {b.name: b.author_hint for b in result.books}
            self.assertEqual(hints.get("Book One"), "Author")
            self.assertEqual(hints.get("Book Two"), "Author")

    def test_natural_sort_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_tree(tmp, [f"Book/c{i}.mp3" for i in [1, 2, 3, 9, 10, 11]])
            result = discover(tmp)
            names = [os.path.basename(f.rel_path) for f in result.books[0].files]
            self.assertEqual(names, ["c1.mp3", "c2.mp3", "c3.mp3", "c9.mp3",
                                     "c10.mp3", "c11.mp3"])

    def test_ignores_partial_and_cover_audio_like_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_tree(tmp, ["Book/a.mp3", "Book/a.mp3.part", "Book/._a.mp3",
                            "Book/cover.jpg", "Book/notes.txt"])
            result = discover(tmp)
            self.assertEqual(len(result.books[0].files), 1)

    def test_exclusion_glob(self):
        m = ExclusionMatcher(["glob:*/Skip/*"])
        self.assertTrue(m.matches("/a/Skip/x"))
        self.assertFalse(m.matches("/a/Keep/x"))

    def test_tag_sort(self):
        class F:
            def __init__(self, rel):
                self.rel_path = rel
        files = [F("10.mp3"), F("2.mp3"), F("1.mp3")]
        tags = {"10.mp3": {"track": "1", "disc": "1"}, "2.mp3": {"track": "2", "disc": "1"},
                "1.mp3": {"track": "3", "disc": "1"}}
        ordered = sort_files_with_tags(files, tag_lookup=lambda r: tags.get(r))
        self.assertEqual([f.rel_path for f in ordered], ["10.mp3", "2.mp3", "1.mp3"])

    def test_inaccessible_root(self):
        with self.assertRaises(ValueError):
            discover("/nonexistent/audiobooks/nope")


if __name__ == "__main__":
    unittest.main()

import unittest

from nuxel_bookplayer import timeline
from nuxel_bookplayer.util import NS


class TimelineTests(unittest.TestCase):
    def setUp(self):
        self.d = [3600 * NS, 1800 * NS, 2400 * NS, 1200 * NS]

    def test_total(self):
        self.assertEqual(timeline.total(self.d), 9000 * NS)

    def test_resolve(self):
        self.assertEqual(timeline.resolve(self.d, 0), (0, 0))
        self.assertEqual(timeline.resolve(self.d, 3600 * NS), (1, 0))
        self.assertEqual(timeline.resolve(self.d, 3600 * NS + 5), (1, 5))
        self.assertEqual(timeline.resolve(self.d, 8999 * NS), (3, 1199 * NS))

    def test_clamp_past_end(self):
        idx, within = timeline.resolve(self.d, 10 ** 15)
        self.assertEqual(idx, 3)
        self.assertEqual(within, 1200 * NS - 1)

    def test_cross_file_rewind(self):
        # 20s into file 1, rewind 60s -> 40s before end of file 0
        idx, within = timeline.relative_seek(self.d, 1, 20 * NS, -60 * NS)
        self.assertEqual(idx, 0)
        self.assertEqual(within, 3600 * NS - 40 * NS)

    def test_never_before_zero(self):
        idx, within = timeline.relative_seek(self.d, 0, 5 * NS, -60 * NS)
        self.assertEqual((idx, within), (0, 0))

    def test_forward_cross_file(self):
        idx, within = timeline.relative_seek(self.d, 0, 3590 * NS, 20 * NS)
        self.assertEqual(idx, 1)
        self.assertEqual(within, 10 * NS)

    def test_unknown_durations_are_skipped(self):
        self.assertEqual(timeline.resolve([0, 100 * NS, 0, 100 * NS], 150 * NS),
                         (3, 50 * NS))

    def test_chapter_lookup(self):
        chapters = timeline.build_file_chapters([100 * NS, 200 * NS], ["A", "B"])
        self.assertEqual(timeline.chapter_at(chapters, 150 * NS)["title"], "B")
        self.assertEqual(timeline.chapter_at(chapters, 50 * NS)["title"], "A")

    def test_embedded_to_book(self):
        class C:
            def __init__(self, t, s, e):
                self.title, self.start_ns, self.end_ns = t, s, e
        chapters = timeline.embedded_to_book([100 * NS, 300 * NS], 1,
                                             [C("x", 0, 50 * NS), C("y", 50 * NS, 0)])
        self.assertEqual(chapters[0]["book_start_ns"], 100 * NS)
        self.assertEqual(chapters[1]["book_start_ns"], 150 * NS)
        self.assertEqual(chapters[1]["duration_ns"], 250 * NS)

    def test_next_previous(self):
        chapters = timeline.build_file_chapters([100 * NS, 100 * NS, 100 * NS])
        self.assertEqual(timeline.next_chapter(chapters, 50 * NS)["book_start_ns"], 100 * NS)
        # deep inside chapter 2 -> restart chapter 2
        self.assertEqual(timeline.previous_chapter(chapters, 150 * NS)["book_start_ns"], 100 * NS)
        # just after chapter 2 start -> go back to chapter 1
        self.assertEqual(timeline.previous_chapter(chapters, 101 * NS)["book_start_ns"], 0)
        # deep inside chapter 3 -> restart chapter 3
        self.assertEqual(timeline.previous_chapter(chapters, 280 * NS)["book_start_ns"], 200 * NS)


if __name__ == "__main__":
    unittest.main()

import unittest

from nuxel_bookplayer.util import (
    NS, faster_remaining, format_clock, format_human, natural_key,
    parse_lrc_time, parse_srt_time, parse_timestamp,
)


class NaturalSortTests(unittest.TestCase):
    def test_chapters(self):
        names = ["Chapter 1.mp3", "Chapter 10.mp3", "Chapter 2.mp3", "Chapter 9.mp3",
                 "Chapter 11.mp3", "Chapter 3.mp3"]
        ordered = sorted(names, key=natural_key)
        self.assertEqual(ordered, [
            "Chapter 1.mp3", "Chapter 2.mp3", "Chapter 3.mp3", "Chapter 9.mp3",
            "Chapter 10.mp3", "Chapter 11.mp3"])

    def test_leading_zeros(self):
        names = ["part-2.mp3", "part-10.mp3", "part-1.mp3", "part-01.mp3"]
        ordered = sorted(names, key=natural_key)
        self.assertEqual(ordered[:2], ["part-1.mp3", "part-01.mp3"])
        self.assertEqual(ordered[2:], ["part-2.mp3", "part-10.mp3"])

    def test_unicode(self):
        names = ["Ægir 2.mp3", "Ægir 10.mp3", "Ægir 1.mp3"]
        self.assertEqual(sorted(names, key=natural_key),
                         ["Ægir 1.mp3", "Ægir 2.mp3", "Ægir 10.mp3"])


class TimeTests(unittest.TestCase):
    def test_clock_over_24h(self):
        self.assertEqual(format_clock(30 * 3600 * NS), "30:00:00")
        self.assertEqual(format_clock(25 * 3600 * NS + 61 * NS), "25:01:01")

    def test_remaining_sign(self):
        self.assertEqual(format_clock(90 * NS, remaining=True), "-0:01:30")
        self.assertEqual(format_clock(-5 * NS, remaining=True), "0:00:00")

    def test_human(self):
        self.assertEqual(format_human(3600 * NS + 120 * NS), "1h 02m")

    def test_faster_remaining(self):
        self.assertEqual(faster_remaining(6 * 3600 * NS, 1.5), 4 * 3600 * NS)
        self.assertEqual(faster_remaining(6 * 3600 * NS, 0), 6 * 3600 * NS)

    def test_parse_timestamp(self):
        self.assertEqual(parse_timestamp("1:02:03"), 3723 * NS)
        self.assertEqual(parse_timestamp("12:34"), (12 * 60 + 34) * NS)
        self.assertEqual(parse_timestamp("90"), 90 * NS)
        self.assertEqual(parse_timestamp("1h 2m 3s"), 3723 * NS)
        self.assertIsNone(parse_timestamp("nonsense"))

    def test_subtitle_times(self):
        self.assertEqual(parse_srt_time("00:01:02,500"), 62 * NS + 500_000_000)
        self.assertEqual(parse_lrc_time("[01:02.50]"), 62 * NS + 500_000_000)
        self.assertIsNone(parse_srt_time("bad"))


if __name__ == "__main__":
    unittest.main()

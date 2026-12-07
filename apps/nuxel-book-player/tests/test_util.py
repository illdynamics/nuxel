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


class RewindAndSleepTests(unittest.TestCase):
    def test_rewind_tiers(self):
        from nuxel_bookplayer.smartrewind import compute_rewind
        from nuxel_bookplayer.util import NS
        self.assertEqual(compute_rewind(5 * NS), 0)
        self.assertEqual(compute_rewind(30 * NS), 3)
        self.assertEqual(compute_rewind(300 * NS), 10)
        self.assertEqual(compute_rewind(1800 * NS), 20)
        self.assertEqual(compute_rewind(7200 * NS), 30)
        self.assertEqual(compute_rewind(7200 * NS, enabled=False), 0)

    def test_rewind_rapid_toggle_guard(self):
        from nuxel_bookplayer.smartrewind import RewindTracker
        from nuxel_bookplayer.util import NS
        t = RewindTracker()
        t.mark_paused("pause", at_ns=0)
        self.assertEqual(t.take(at_ns=2 * NS)[0], 0)        # too short
        t.mark_paused("pause", at_ns=10 * NS)
        self.assertEqual(t.take(at_ns=40 * NS)[0], 3 * NS)  # 30 s pause
        t.mark_paused("pause", at_ns=41 * NS)
        self.assertEqual(t.take(at_ns=50 * NS)[0], 0)       # rapid toggle

    def test_sleep_timer_countdown_and_fade(self):
        from nuxel_bookplayer.sleeptimer import SleepTimer
        from nuxel_bookplayer.util import NS
        expired = []
        st = SleepTimer(on_expire=lambda m: expired.append(m), fade_seconds=10)
        st.start_duration(60, at_ns=0)
        self.assertEqual(st.remaining_ns(30 * NS), 30 * NS)
        self.assertAlmostEqual(st.fade_factor(55 * NS), 0.5)
        self.assertEqual(st.fade_factor(49 * NS), 1.0)
        st.check(at_ns=61 * NS)
        self.assertTrue(expired)

    def test_sleep_timer_end_of_chapter(self):
        from nuxel_bookplayer.sleeptimer import SleepTimer, MODE_CHAPTER
        from nuxel_bookplayer.util import NS
        expired = []
        st = SleepTimer(on_expire=lambda m: expired.append(m))
        st.start_condition(MODE_CHAPTER, target_book_ns=100 * NS)
        self.assertFalse(st.check(book_ns=50 * NS))
        self.assertTrue(st.check(book_ns=100 * NS))
        self.assertEqual(expired, [MODE_CHAPTER])

    def test_statistics_summary(self):
        from nuxel_bookplayer.stats import summarize_sessions
        from nuxel_bookplayer.util import NS
        rows = [{"elapsed_ns": 3600 * NS, "content_ns": 7200 * NS, "speed_sum": 2.0,
                 "speed_samples": 1},
                {"elapsed_ns": 1800 * NS, "content_ns": 1800 * NS, "speed_sum": 1.0,
                 "speed_samples": 1}]
        out = summarize_sessions(rows)
        self.assertEqual(out["elapsed_ns"], 5400 * NS)
        self.assertEqual(out["content_ns"], 9000 * NS)
        self.assertEqual(out["sessions"], 2)
        self.assertAlmostEqual(out["average_speed"], 1.5)

    def test_speed_remaining(self):
        from nuxel_bookplayer.timeline import remaining_at_speed
        from nuxel_bookplayer.util import NS
        self.assertEqual(remaining_at_speed(6 * 3600 * NS, 1.5), 4 * 3600 * NS)
        self.assertEqual(remaining_at_speed(6 * 3600 * NS, 0.0), 6 * 3600 * NS)

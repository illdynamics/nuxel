"""MPRIS 2.2 semantics: Position/Seeked length are per *track* (chapter),
PropertiesChanged excludes Position, SetPosition validates the track id.
"""
import unittest
from types import SimpleNamespace

from nuxel_bookplayer.mpris import MprisService, PLAYER_IFACE


class FakeBus:
    def __init__(self):
        self.signals = []

    def emit_signal(self, *args):
        self.signals.append(args)

    def register_object(self, *a, **k):
        return object()

    def unregister_object(self, *a, **k):
        return True


def make_service(status="Paused", book_ns=90 * 10**9, chapter_start=60 * 10**9,
                 chapter_len=300 * 10**9, total=3600 * 10**9):
    book = SimpleNamespace(uuid="abcd-1234", display_title="Book", author="Author",
                           narrator="", genre=None, cover_file=None,
                           cover_embedded_cache=None, cover_online_cache=None)
    chapter = {"title": "Chapter 2", "ordinal": 1, "duration_ns": chapter_len,
               "book_start_ns": chapter_start}
    c = SimpleNamespace(book=book, book_ns=book_ns, total_ns=total, speed=1.0,
                        repeat_mode="off",
                        current_chapter=lambda: chapter,
                        settings=SimpleNamespace(get=lambda a, b: 0.8),
                        engine=SimpleNamespace(state=status),
                        seek_book=lambda ns: None,
                        pause=lambda *a: None, play=lambda: None, toggle=lambda: None,
                        stop=lambda: None, next_chapter=lambda: None,
                        previous_chapter=lambda: None, seek_relative=lambda d: None,
                        callbacks=None)
    svc = MprisService.__new__(MprisService)
    svc.Gio = SimpleNamespace()
    from gi.repository import GLib
    svc.GLib = GLib
    svc.controller = c
    svc.on_quit = None
    svc.path = "/org/mpris/MediaPlayer2"
    svc._bus = FakeBus()
    svc.raise_callback = None
    svc._last_publish = None
    return svc, c


class TrackPositionTest(unittest.TestCase):
    def test_position_is_relative_to_chapter(self):
        svc, _ = make_service(book_ns=90 * 10**9, chapter_start=60 * 10**9)
        self.assertEqual(svc._position_us(), 30 * 10**6)

    def test_metadata_length_is_chapter_duration(self):
        svc, _ = make_service(chapter_len=300 * 10**9)
        meta = svc._metadata_variant().unpack()
        self.assertEqual(meta["mpris:length"], 300 * 10**6)
        self.assertEqual(meta["xesam:title"], "Book")

    def test_track_path_changes_per_chapter(self):
        svc, _ = make_service()
        self.assertTrue(svc._track_path().endswith("/ch1"))

    def test_setposition_validates_track_id(self):
        svc, c = make_service()
        seen = []
        c.seek_book = lambda ns: seen.append(ns)
        inv = unittest.mock.Mock()
        params = unittest.mock.Mock()
        params.unpack.return_value = ("/wrong/track", 5 * 10**6)
        svc._player_call(None, None, None, None, "SetPosition", params, inv)
        self.assertEqual(seen, [])
        params.unpack.return_value = (svc._track_path(), 5 * 10**6)
        svc._player_call(None, None, None, None, "SetPosition", params, inv)
        self.assertEqual(seen, [60 * 10**9 + 5 * 10**9])


class PropertiesChangedTest(unittest.TestCase):
    def test_publish_excludes_position_and_collapses_unchanged(self):
        svc, _ = make_service()
        svc.publish()
        svc.publish()
        sig = [s for s in svc._bus.signals
               if s[2] == "org.freedesktop.DBus.Properties"]
        self.assertEqual(len(sig), 1)  # second publish had nothing new
        payload = sig[0][4].unpack()
        self.assertEqual(payload[0], PLAYER_IFACE)
        self.assertNotIn("Position", payload[1])
        self.assertIn("PlaybackStatus", payload[1])
        self.assertIn("Metadata", payload[1])


if __name__ == "__main__":
    unittest.main()

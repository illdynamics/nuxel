"""Headless regression tests for playback policy (no GStreamer needed)."""
import unittest

from nuxel_bookplayer import engine as eng
from nuxel_bookplayer.controller import PlaybackController, ControllerCallbacks
from nuxel_bookplayer.smartrewind import RewindTracker


class FakeEngine:
    """Minimal stand-in for PlaybackEngine state/pause semantics."""

    def __init__(self):
        self.state = eng.IDLE
        self.callbacks = None
        self.loaded = []
        self.plays = 0
        self.pauses = 0
        self.seeks = []

    # controller wiring
    def load(self, path, play=True, position_ns=0, autoplay=True):
        self.loaded.append((path, position_ns, autoplay))
        self.state = eng.PLAYING if autoplay else eng.PAUSED

    def play(self):
        if self.state == eng.INTERRUPTED:
            return
        self.plays += 1
        self.state = eng.PLAYING

    def pause(self):
        self.pauses += 1
        if self.state in (eng.PLAYING, eng.BUFFERING, eng.SEEKING):
            self.state = eng.PAUSED

    def interrupted_pause(self):
        if self.state in (eng.PLAYING, eng.BUFFERING, eng.SEEKING):
            self.state = eng.INTERRUPTED

    def seek_absolute(self, pos):
        self.seeks.append(int(pos))

    def stop(self):
        self.state = eng.IDLE

    def set_speed(self, speed, pitch_preserve=True):
        self.speed = speed

    def set_audio_settings(self, settings):
        self.audio = settings

    def set_volume(self, volume):
        pass

    def set_state(self, state):
        self.state = state


class FakeSettings:
    def __init__(self):
        self.values = {
            "playback": {
                "default_speed": 1.0, "smart_rewind": False,
                "smart_rewind_tiers": [], "auto_continue_file": True,
                "resume_after_interruption": True, "queue_continue": False,
                "progress_interval_s": 10, "on_finish": "stop",
            },
            "sleep": {"fade_seconds": 0},
            "interface": {"toolbar_items": []},
            "audio": {},
            "general": {},
        }

    def get(self, section, key=None, default=None):
        sec = self.values.get(section, {})
        if key is None:
            return dict(sec)
        return sec.get(key, default)

    def progress_interval_ns(self):
        return 10_000_000_000


class FakeRepo:
    def __init__(self):
        self.history = []
        self.paused = []
        self.saved_progress = []
        self.settings = {}
        self.files_map = {}
        self.book_obj = None
        from nuxel_bookplayer.models import AudioFile
        self._AudioFile = AudioFile
        self._progress = {}

    def book(self, book_id):
        return self.book_obj

    def files(self, book_id):
        return self.files_map.get(book_id, [])

    def chapter_dicts(self, book_id):
        return []

    def progress(self, book_id):
        return self._progress.get(book_id, {})

    def all_book_settings(self, book_id):
        return {}

    def save_progress(self, *a, **k):
        self.saved_progress.append((a, k))

    def set_paused_at(self, book_id, ns):
        self.paused.append((book_id, ns))

    def add_history(self, *a, **k):
        self.history.append((a, k))

    def queue_next(self, book_id):
        return None

    def mark_finished(self, book_id, finished=True):
        pass

    def add_session(self, *a, **k):
        pass


def make_book(repo, book_id=1, durations=(60_000_000_000, 60_000_000_000)):
    from nuxel_bookplayer.models import AudioFile, Book
    book = Book(id=book_id, uuid=f"u{book_id}", folder_path="/x",
                title="Hacker's Revolution")
    repo.book_obj = book
    repo.files_map[book_id] = [
        AudioFile(id=i + 1, book_id=book_id, ordinal=i, rel_path=f"c{i+1}.mp3",
                  abs_path=f"/x/c{i+1}.mp3", duration_ns=d)
        for i, d in enumerate(durations)
    ]
    return book


class ControllerBase(unittest.TestCase):
    def setUp(self):
        self.engine = FakeEngine()
        self.repo = FakeRepo()
        self.settings = FakeSettings()
        self.events = []
        cbs = ControllerCallbacks(on_event=lambda kind, detail: self.events.append((kind, detail)))
        self.c = PlaybackController(self.engine, self.repo, self.settings, cbs)
        make_book(self.repo)

    def playing(self):
        self.c.open_book(1, autoplay=True)
        self.assertEqual(self.engine.state, eng.PLAYING)


class InterruptionTest(ControllerBase):
    def test_call_interruption_pauses_and_resumes(self):
        self.playing()
        self.c.interrupt("call")
        self.assertEqual(self.engine.state, eng.INTERRUPTED)
        self.c.resume_after_interruption("call")
        self.assertEqual(self.engine.state, eng.PLAYING)

    def test_overlapping_interruptions_do_not_resume_early(self):
        self.playing()
        self.c.interrupt("call")
        self.c.interrupt("output_change")
        self.assertEqual(self.engine.state, eng.INTERRUPTED)
        self.c.resume_after_interruption("call")
        # Output change still active: playback must stay paused.
        self.assertEqual(self.engine.state, eng.INTERRUPTED)
        self.assertTrue(self.c.interrupted)
        self.c.resume_after_interruption("output_change")
        self.assertEqual(self.engine.state, eng.PLAYING)

    def test_overlapping_suspend_and_call(self):
        self.playing()
        self.c.interrupt("call")
        self.c.interrupt("suspend")
        self.c.resume_after_interruption("call")
        self.assertEqual(self.engine.state, eng.INTERRUPTED)
        self.c.resume_after_interruption("suspend")
        self.assertEqual(self.engine.state, eng.PLAYING)

    def test_manual_pause_cancels_auto_resume(self):
        self.playing()
        self.c.interrupt("call")
        self.c.pause("user")
        self.assertFalse(self.c.interrupted)
        self.c.resume_after_interruption("call")
        self.assertNotEqual(self.engine.state, eng.PLAYING)

    def test_manual_pause_during_interruption_leaves_restartable_engine(self):
        self.playing()
        self.c.interrupt("call")
        self.c.pause("user")
        self.assertFalse(self.c.interrupted)
        self.assertFalse(self.c._interruptions)
        self.assertNotEqual(self.engine.state, eng.INTERRUPTED)
        self.c.play()
        self.assertEqual(self.engine.state, eng.PLAYING)

    def test_interruption_when_already_paused_does_nothing(self):
        self.c.open_book(1, autoplay=False)
        state = self.engine.state
        self.c.interrupt("call")
        self.assertEqual(self.engine.state, state)
        self.assertFalse(self.c.interrupted)

    def test_resume_disabled_stays_paused(self):
        self.settings.values["playback"]["resume_after_interruption"] = False
        self.playing()
        self.c.interrupt("output_change")
        self.c.resume_after_interruption("output_change")
        self.assertEqual(self.engine.state, eng.INTERRUPTED)


class PositionPlausibilityTest(ControllerBase):
    def test_wild_clock_jump_is_ignored(self):
        self.playing()
        self.c.position_in_file = 10_000_000_000
        self.c._engine_position(396_000_000_000, 9_958_000_000_000)
        self.assertEqual(self.c.position_in_file, 10_000_000_000)

    def test_backwards_jump_is_ignored(self):
        self.playing()
        self.c.position_in_file = 60_000_000_000
        self.c._engine_position(-5_000_000_000, 9_958_000_000_000)
        self.assertEqual(self.c.position_in_file, 60_000_000_000)

    def test_normal_progress_is_accepted(self):
        self.playing()
        self.c.position_in_file = 10_000_000_000
        self.c._engine_position(12_500_000_000, 9_958_000_000_000)
        self.assertEqual(self.c.position_in_file, 12_500_000_000)


class CommandTargetingTest(ControllerBase):
    def test_seek_relative_back_is_clamped(self):
        self.playing()
        self.c.seek_book(5_000_000_000)
        self.c.seek_relative(-10_000_000_000)
        self.assertEqual(self.c.book_ns, 0)
        self.assertEqual(self.c.file_index, 0)

    def test_back_to_back_forward_seeks_cross_files(self):
        self.playing()
        # Two forwarded commands must accumulate (not both start from zero).
        self.c.seek_relative(50_000_000_000)
        self.c.seek_relative(50_000_000_000)
        self.assertEqual(self.c.book_ns, 100_000_000_000)
        self.assertEqual(self.c.file_index, 1)
        self.assertEqual(self.c.position_in_file, 40_000_000_000)

    def test_seek_absolute_lands_in_second_file(self):
        self.playing()
        self.c.seek_book(0)
        self.c.seek_book(90_000_000_000)
        self.assertEqual(self.c.file_index, 1)
        self.assertEqual(self.c.position_in_file, 30_000_000_000)

    def test_commands_without_open_never_target_other_book(self):
        # No book open: commands must be harmless, not target a restored book.
        self.c.book = None
        self.c.files = []
        self.c.seek_relative(10_000_000_000)
        self.c.seek_book(10_000_000_000)
        self.assertEqual(self.engine.seeks, [])


class CheckpointedResumeTest(ControllerBase):
    def test_second_open_restores_exact_position(self):
        self.playing()
        self.c.seek_book(75_000_000_000)
        self.c.pause("user")
        self.repo._progress[1] = {"file_index": self.c.file_index,
                                  "position_ns": self.c.position_in_file, "speed": 1.0}
        self.c.open_book(1, autoplay=False)
        self.assertEqual(self.c.file_index, 1)
        self.assertEqual(self.c.position_in_file, 15_000_000_000)


if __name__ == "__main__":
    unittest.main()

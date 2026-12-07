"""Sleep timer logic (pure).

The GUI drives ticks; this module only computes remaining time and whether an
end-of-chapter/file/book condition has been reached.  Fade-out is a linear
volume envelope so the last seconds are not a hard cut.
"""
from .util import now_ns

NS = 1_000_000_000

MODE_DURATION = "duration"
MODE_CHAPTER = "chapter"
MODE_FILE = "file"
MODE_BOOK = "book"

PRESETS_MINUTES = [5, 10, 15, 20, 30, 45, 60, 90, 120]


class SleepTimer:
    def __init__(self, on_expire=None, fade_seconds=10):
        self.on_expire = on_expire
        self.fade_seconds = int(fade_seconds or 0)
        self.mode = None
        self.deadline_ns = 0
        self.started_ns = 0
        self.target_book_ns = None
        self.active = False
        self._warned = False

    def start_duration(self, seconds, at_ns=None):
        at_ns = now_ns() if at_ns is None else at_ns
        self.mode = MODE_DURATION
        self.started_ns = at_ns
        self.deadline_ns = at_ns + int(seconds * NS)
        self.target_book_ns = None
        self.active = True
        self._warned = False

    def start_condition(self, mode, target_book_ns=None, estimate_ns=0, at_ns=None):
        at_ns = now_ns() if at_ns is None else at_ns
        self.mode = mode
        self.started_ns = at_ns
        self.target_book_ns = target_book_ns
        self.deadline_ns = at_ns + int(estimate_ns or 0)
        self.active = True
        self._warned = False

    def remaining_ns(self, at_ns=None):
        if not self.active:
            return 0
        at_ns = now_ns() if at_ns is None else at_ns
        return max(0, self.deadline_ns - at_ns)

    def extend(self, seconds):
        if self.active:
            self.deadline_ns += int(seconds * NS)

    def restart(self, seconds):
        self.start_duration(seconds)

    def cancel(self):
        self.active = False
        self.mode = None
        self.deadline_ns = 0
        self.target_book_ns = None

    def fade_factor(self, at_ns=None):
        """1.0 outside the fade window, decreasing to 0.0 at the deadline."""
        if not self.active or self.fade_seconds <= 0:
            return 1.0
        at_ns = now_ns() if at_ns is None else at_ns
        fade_ns = self.fade_seconds * NS
        rem = self.deadline_ns - at_ns
        if rem <= 0:
            return 0.0
        if rem >= fade_ns:
            return 1.0
        return max(0.0, rem / fade_ns)

    def warning_due(self, at_ns=None, warn_seconds=30):
        if not self.active or self._warned:
            return False
        at_ns = now_ns() if at_ns is None else at_ns
        if self.remaining_ns(at_ns) <= warn_seconds * NS:
            self._warned = True
            return True
        return False

    def check(self, at_ns=None, book_ns=None, chapter_end_ns=None,
              file_end_ns=None, book_end_ns=None):
        if not self.active:
            return False
        at_ns = now_ns() if at_ns is None else at_ns
        expire = False
        if self.mode == MODE_DURATION:
            expire = at_ns >= self.deadline_ns
        elif self.mode == MODE_CHAPTER and chapter_end_ns is not None:
            expire = book_ns is not None and book_ns >= chapter_end_ns
        elif self.mode == MODE_FILE and file_end_ns is not None:
            expire = book_ns is not None and book_ns >= file_end_ns
        elif self.mode == MODE_BOOK and book_end_ns is not None:
            expire = book_ns is not None and book_ns >= book_end_ns
        elif self.target_book_ns is not None and book_ns is not None:
            expire = book_ns >= self.target_book_ns
        if expire:
            self.active = False
            if self.on_expire:
                self.on_expire(self.mode)
            return True
        return False

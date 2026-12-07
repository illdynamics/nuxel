"""Playback controller.

Owns the current book, the file timeline, chapter mapping and all persistence
and policy around the raw :class:`~nuxel_bookplayer.engine.PlaybackEngine`:

* cross-file seeking and chapter navigation on the whole-book timeline,
* periodic + event checkpointing (never overwriting a confirmed position with
  a transient zero),
* smart rewind on resume,
* listening sessions and statistics accounting,
* sleep-timer and interruption handling,
* queue continuation,
* A-B repeat.

The UI observes it via callbacks (marshalled to the main thread by the UI).
"""
from dataclasses import dataclass
from pathlib import Path

from . import engine as eng_mod
from . import timeline
from . import util
from .smartrewind import RewindTracker
from .sleeptimer import SleepTimer, MODE_CHAPTER, MODE_FILE, MODE_BOOK

NS = 1_000_000_000


@dataclass
class ControllerCallbacks:
    on_book_changed: object = None       # (book, files, chapters)
    on_state: object = None              # (state, detail)
    on_progress: object = None           # (book_ns, total_ns, file_index, in_file_ns)
    on_seeked: object = None             # (book_ns,) after a user seek
    on_event: object = None              # (kind, detail)
    on_error: object = None              # (message, actionable)


class PlaybackController:
    def __init__(self, engine, repo, settings, callbacks=None):
        self.engine = engine
        self.repo = repo
        self.settings = settings
        self.callbacks = callbacks or ControllerCallbacks()
        self.book = None
        self.files = []
        self.durations = []
        self.chapters = []
        self.file_index = 0
        self.position_in_file = 0
        self.speed = float(settings.get("playback", "default_speed") or 1.0)
        self.rewind = RewindTracker(
            enabled=settings.get("playback", "smart_rewind"),
            tiers=[(t[0], t[1]) for t in settings.get("playback", "smart_rewind_tiers")])
        self.sleep = SleepTimer(on_expire=self._sleep_expired,
                                fade_seconds=settings.get("sleep", "fade_seconds"))
        self.last_checkpoint = 0
        self.session_started = 0
        self.session_elapsed_base = 0
        self.session_content_base = 0
        self.session_speed_sum = 0.0
        self.session_speed_samples = 0
        self.session_last_tick = 0
        self.session_last_pos_book = 0
        self._paused_at_book_ns = None
        self.ab_start = None
        self.ab_end = None
        self.repeat_mode = "off"          # off | chapter | file | book
        self.finished_handled = False
        self._load_token = 0
        self._pending_resume_ns = 0
        self._pending_auto_continue = False
        self.interrupted = False
        self._was_playing = False
        self.current_subtitle = None
        self.volume_scale = 1.0
        self.quick_toolbar = list(settings.get("interface", "toolbar_items"))
        self.queue_continue = settings.get("playback", "queue_continue")
        self._wire_engine()
        self._last_emit = 0

    # ------------------------------------------------------------ wiring
    def _wire_engine(self):
        e = self.engine
        e.callbacks = eng_mod.EngineCallbacks(
            on_state_change=self._engine_state,
            on_position=self._engine_position,
            on_eos=self._engine_eos,
            on_error=self._engine_error,
            on_buffering=self._engine_buffering,
            on_seek_done=self._engine_seek_done,
        )

    # ---------------------------------------------------------- opening books
    def open_book(self, book_id, autoplay=False, force_restart=False, start_ns=None):
        book = self.repo.book(book_id)
        if not book:
            self._error("Audiobook not found", "It may have been removed from the library.")
            return False
        self.save_checkpoint("book_change")
        self._end_session()
        self.book = book
        self.files = self.repo.files(book_id)
        if not self.files:
            self._error("No audio files", "This audiobook has no readable audio files. Re-scan the library.")
            return False
        self.durations = [f.duration_ns for f in self.files]
        self.chapters = self.repo.chapter_dicts(book_id)
        state = self.repo.progress(book_id) or {}
        resume_file = int(state.get("file_index") or 0)
        resume_pos = int(state.get("position_ns") or 0)
        if force_restart:
            resume_file, resume_pos = 0, 0
        resume_file = max(0, min(len(self.files) - 1, resume_file))
        if resume_pos >= (self.durations[resume_file] or 0) > 0:
            resume_pos = 0
        if start_ns is not None:
            resume_file, resume_pos = timeline.resolve(self.durations, start_ns)
        self.file_index = resume_file
        self.position_in_file = resume_pos
        self.finished_handled = False
        speed = float(state.get("speed") or self.speed or 1.0)
        self._apply_speed(speed)
        book_state = self.repo.all_book_settings(book_id)
        if book_state.get("audio"):
            try:
                self.apply_book_audio(book_state["audio"])
            except Exception:
                pass
        self._start_session()
        if self.callbacks.on_book_changed:
            self.callbacks.on_book_changed(book, self.files, self.chapters)
        self._load_index(resume_file, resume_pos, autoplay=autoplay)
        self.repo.add_history(book_id, "open", resume_file, self.files[resume_file].rel_path,
                              resume_pos, self.book_ns, "opened audiobook")
        self._emit_progress(force=True)
        return True

    def _load_index(self, index, position, autoplay=False):
        self.file_index = max(0, min(len(self.files) - 1, index))
        f = self.files[self.file_index]
        self.position_in_file = max(0, int(position))
        self._pending_resume_ns = self.position_in_file
        self._load_token += 1
        path = f.abs_path
        if not Path(path).exists():
            path = str(Path(self.book.folder_path or "") / f.rel_path) if self.book.folder_path else path
        self.engine.load(path, autoplay=autoplay, position_ns=self.position_in_file)

    # -------------------------------------------------------------- playback
    def play(self):
        if self.book is None:
            if self.callbacks.on_event:
                self.callbacks.on_event("needs_book", None)
            return
        if self.interrupted:
            self.interrupted = False
        if self.engine.state == eng_mod.INTERRUPTED:
            # The engine refuses play() while interrupted; releasing the
            # interruption is the controller's decision, so lift it first.
            try:
                self.engine.resume_interrupted()
            except Exception:
                pass
            if self.engine.state == eng_mod.INTERRUPTED:
                self.engine.set_state(eng_mod.PAUSED)
        if self.engine.state == eng_mod.IDLE:
            self._load_index(self.file_index, self.position_in_file, autoplay=True)
            return
        if self.engine.state == eng_mod.FINISHED:
            self.seek_book(0)
        rewind_ns, reason = self.rewind.take()
        if rewind_ns and self.engine.state in (eng_mod.PAUSED, eng_mod.INTERRUPTED):
            self._seek_relative_confirmed(-rewind_ns)
            self.repo.add_history(self.book.id, "smart_rewind", self.file_index,
                                  self.files[self.file_index].rel_path,
                                  self.position_in_file, self.book_ns,
                                  f"-{rewind_ns // NS}s after {reason}")
            if self.callbacks.on_event:
                self.callbacks.on_event("smart_rewind", rewind_ns)
        self.engine.play()
        self._was_playing = True
        self.repo.add_history(self.book.id, "resume", self.file_index,
                              self.files[self.file_index].rel_path,
                              self.position_in_file, self.book_ns, "resume")

    INTERRUPT_REASONS = ("interrupt", "suspend", "output_change", "call")

    def pause(self, reason="pause"):
        # A manual pause while an external interruption is active must also
        # cancel the automatic resume when the interruption ends.
        manual = reason not in self.INTERRUPT_REASONS
        if manual and self.interrupted:
            self.interrupted = False
            self.__dict__.setdefault("_interruptions", set()).clear()
        if self.engine.state == eng_mod.INTERRUPTED and manual:
            # The engine refuses play() after an interruption; a manual pause
            # must still leave a restarted pipeline behind.
            self._load_index(self.file_index, self.position_in_file, autoplay=False)
        self.engine.pause()
        if self.book:
            self.save_checkpoint(reason)
            self.rewind.mark_paused(reason)
            self.repo.set_paused_at(self.book.id, util.now_ns())
            self.repo.add_history(self.book.id, "pause", self.file_index,
                                  self.files[self.file_index].rel_path,
                                  self.position_in_file, self.book_ns, reason)
        if manual:
            self._was_playing = False

    def toggle(self):
        if self.engine.state in (eng_mod.PLAYING, eng_mod.BUFFERING, eng_mod.SEEKING):
            self.pause()
        else:
            self.play()

    def stop(self):
        self.save_checkpoint("stop")
        self._end_session()
        self.engine.stop()
        self._was_playing = False

    # ---------------------------------------------------------------- seek
    def seek_book(self, book_ns, record=True):
        if not self.files:
            return
        from . import timeline as tl
        idx, within = tl.resolve(self.durations, int(book_ns))
        self._seek_confirmed(idx, within, record)
        self._note_seek()

    def seek_relative(self, delta_ns, record=True):
        if not self.files:
            return
        idx, within = timeline.relative_seek(self.durations, self.file_index,
                                             self.position_in_file, int(delta_ns))
        self._seek_confirmed(idx, within, record, kind="seek")
        self._note_seek()

    def _note_seek(self):
        cb = getattr(self.callbacks, "on_seeked", None)
        if cb:
            try:
                cb(self.book_ns)
            except Exception:
                pass

    def _seek_relative_confirmed(self, delta_ns):
        self.seek_relative(delta_ns, record=False)

    def _seek_confirmed(self, index, within, record=True, kind="seek"):
        index = max(0, min(len(self.files) - 1, int(index)))
        if index != self.file_index:
            self._transition_to(index, within, record=record, kind=kind)
            return
        self.position_in_file = max(0, int(within))
        if self.engine.state == eng_mod.IDLE:
            self._load_index(index, self.position_in_file, autoplay=False)
        else:
            self.engine.seek_absolute(self.position_in_file)
        if record and self.book:
            self.save_checkpoint(kind)
            self.repo.add_history(self.book.id, kind, index,
                                  self.files[index].rel_path, self.position_in_file,
                                  self.book_ns, None)
        self._emit_progress(force=True)

    def _transition_to(self, index, within, record=True, kind="file_change"):
        old = (self.file_index, self.position_in_file)
        was_playing = self._was_playing or self.engine.state in (
            eng_mod.PLAYING, eng_mod.BUFFERING)
        self.save_checkpoint("file_change")
        playing = was_playing and self.settings.get("playback", "auto_continue_file")
        self._load_index(index, within, autoplay=playing)
        if record and self.book:
            new_book_ns = timeline.to_book(self.durations, index, within)
            self.repo.add_history(self.book.id, kind, index, self.files[index].rel_path,
                                  within, new_book_ns, f"{old[0]} -> {index}")
        self._emit_progress(force=True)

    def next_file(self):
        if self._has_next():
            self._transition_to(self.file_index + 1, 0)
            if self.engine.state in (eng_mod.PAUSED, eng_mod.IDLE):
                self.engine.play()
                self._was_playing = True
        else:
            self._book_finished(user=False)

    def previous_file(self):
        if self.file_index > 0:
            self._transition_to(self.file_index - 1, 0)

    def _has_next(self):
        return 0 <= self.file_index < len(self.files) - 1

    # -------------------------------------------------------------- chapters
    def current_chapter(self):
        if not self.chapters:
            return None
        return timeline.chapter_at(self.chapters, self.book_ns)

    def next_chapter(self):
        ch = timeline.next_chapter(self.chapters, self.book_ns)
        if ch:
            self.seek_book(int(ch.get("book_start_ns") or 0), record=False)
        else:
            self.seek_book(timeline.total(self.durations))

    def previous_chapter(self):
        ch = timeline.previous_chapter(self.chapters, self.book_ns)
        if ch:
            self.seek_book(int(ch.get("book_start_ns") or 0), record=False)

    def go_to_chapter(self, ordinal):
        for ch in self.chapters:
            if ch["ordinal"] == ordinal:
                self.seek_book(int(ch.get("book_start_ns") or 0), record=False)
                return

    # ----------------------------------------------------------------- speed
    def _apply_speed(self, speed):
        self.speed = max(0.5, min(3.0, float(speed)))
        self.engine.set_speed(self.speed,
                              pitch_preserve=self.settings.get("audio", "pitch_preserve"))

    def set_speed(self, speed, persist=True):
        self._apply_speed(speed)
        if persist and self.book:
            self.repo.save_progress(
                self.book.id, self.file_index, self.files[self.file_index].rel_path,
                self.position_in_file, self.book_ns, timeline.total(self.durations),
                self.percent, self.speed, confirmed=False)
        self._emit_progress(force=True)

    # ---------------------------------------------------------------- volume
    def set_volume(self, volume):
        volume = max(0.0, min(2.0, float(volume)))
        self.engine.set_volume(volume * self.volume_scale)
        self.settings.set("audio", "volume", volume)

    def set_audio_settings(self, audio_settings):
        audio_settings.volume = audio_settings.volume * self.volume_scale
        self.engine.set_audio_settings(audio_settings)

    def apply_book_audio(self, audio_dict):
        from .engine import AudioSettings
        base = AudioSettings(**{k: v for k, v in audio_dict.items()
                                if k in AudioSettings.__dataclass_fields__})
        self.engine.set_audio_settings(base)

    # ------------------------------------------------------------ properties
    @property
    def book_ns(self):
        return timeline.to_book(self.durations, self.file_index, self.position_in_file)

    @property
    def total_ns(self):
        return timeline.total(self.durations)

    @property
    def percent(self):
        total = self.total_ns
        return 100.0 * self.book_ns / total if total else 0.0

    @property
    def remaining_ns(self):
        return max(0, self.total_ns - self.book_ns)

    @property
    def actual_remaining_ns(self):
        return timeline.remaining_at_speed(self.remaining_ns, self.speed)

    def current_file(self):
        return self.files[self.file_index] if self.files else None

    # ------------------------------------------------------------ persistence
    def save_checkpoint(self, reason="periodic", confirmed=True):
        if not self.book or not self.files:
            return
        if self.engine.state in (eng_mod.LOADING,):
            return
        pos = self.position_in_file
        best = getattr(self, "_best_confirmed", {})
        if pos <= 0 and best.get("file_index") == self.file_index and \
                best.get("position_ns", 0) > 5 * NS and reason in ("periodic", "error"):
            pos = best.get("position_ns", 0)
        if confirmed:
            self._best_confirmed = {"file_index": self.file_index, "position_ns": pos}
        total = timeline.total(self.durations)
        book_ns = timeline.to_book(self.durations, self.file_index, pos)
        pct = (100.0 * book_ns / total) if total else 0.0
        finished = pct >= 99.5 and reason in ("book_end", "finished", "eos")
        self.repo.save_progress(
            self.book.id, self.file_index, self.files[self.file_index].rel_path,
            pos, book_ns, total, pct, self.speed,
            chapter_ordinal=(self.current_chapter() or {}).get("ordinal"),
            confirmed=confirmed, finished=True if finished else None)
        self.last_checkpoint = util.now_ns()

    def maybe_checkpoint(self):
        interval = self.settings.progress_interval_ns()
        now = util.now_ns()
        if now - self.last_checkpoint >= interval and self.engine.state in (
                eng_mod.PLAYING, eng_mod.PAUSED):
            self.save_checkpoint("periodic")

    # ------------------------------------------------------------- callbacks
    _MAX_TRUSTED_STEP_NS = 3 * NS

    def _plausible_step(self, pos, dur):
        """Reject position jumps a normal clock cannot produce.

        The PipeWire sink build on the S10+ reports a transient clock that can
        jump backwards or by minutes.  A single position update must stay
        within a few seconds of the last one; larger jumps are ignored (a real
        user seek goes through seek_book/seek_relative, which set the position
        explicitly).
        """
        pos = int(pos)
        step = pos - int(self.position_in_file)
        if abs(step) > self._MAX_TRUSTED_STEP_NS:
            return False
        return True

    def _engine_position(self, pos, dur):
        if self.book is None or self.engine.state == eng_mod.SEEKING:
            return
        if not self._plausible_step(pos, dur):
            return
        self.position_in_file = int(pos)
        if self._pending_resume_ns:
            self._pending_resume_ns = 0
        self._session_tick()
        self.maybe_checkpoint()
        self._check_ab_repeat()
        self._check_sleep()
        if self._last_emit == 0 or util.now_ns() - self._last_emit > 200 * NS // 1:
            self._emit_progress()
            self._last_emit = util.now_ns()

    def _engine_state(self, state, detail):
        if self.callbacks.on_state:
            self.callbacks.on_state(state, detail)
        if state == eng_mod.PLAYING:
            self.rewind.mark_playing()
        if state == eng_mod.ERROR and self.book:
            self.repo.add_history(self.book.id, "error", self.file_index,
                                  self.files[self.file_index].rel_path if self.files else None,
                                  self.position_in_file, self.book_ns, detail)

    def _engine_error(self, message, actionable):
        self._error(message, actionable)

    def _engine_buffering(self, percent):
        if self.callbacks.on_state:
            self.callbacks.on_state(eng_mod.BUFFERING, f"{percent}%")

    def _engine_seek_done(self, pos):
        self.position_in_file = int(pos)
        if self._pending_resume_ns:
            self._pending_resume_ns = 0

    def _engine_eos(self):
        if self.book is None:
            return
        if self.ab_end is not None:
            return
        if self._has_next():
            nxt = self.file_index + 1
            self.save_checkpoint("file_end")
            self._transition_to(nxt, 0, record=True)
            if self.repeat_mode == "file":
                pass
            self.engine.play()
            self._was_playing = True
        else:
            self._book_finished(user=False)

    def _book_finished(self, user=True):
        if self.finished_handled and not user:
            return
        self.finished_handled = True
        total = self.total_ns
        self.position_in_file = max(0, (self.durations[-1] if self.durations else 0))
        self.file_index = max(0, len(self.files) - 1)
        self.repo.save_progress(self.book.id, self.file_index,
                                self.files[-1].rel_path if self.files else None,
                                self.position_in_file, total, total, 100.0, self.speed,
                                confirmed=True, finished=True)
        self.repo.mark_finished(self.book.id, True)
        self.repo.add_history(self.book.id, "finished", self.file_index,
                              self.files[-1].rel_path if self.files else None,
                              self.position_in_file, total, "audiobook completed")
        self._end_session(finished=True)
        if self.callbacks.on_event:
            self.callbacks.on_event("book_finished", self.book.id)
        on_finish = self.settings.get("playback", "on_finish")
        if on_finish == "next" and self.queue_continue:
            nxt = self.repo.queue_next(self.book.id)
            if nxt:
                self.open_book(nxt.id, autoplay=True)
                return
        if on_finish == "replay":
            self.seek_book(0)
            self.engine.play()

    # ------------------------------------------------------ sleep + AB repeat
    def start_sleep_duration(self, minutes):
        self.sleep.start_duration(int(minutes * 60))
        self._emit_event("sleep_started", minutes * 60)

    def start_sleep_condition(self, mode):
        ch = self.current_chapter()
        if mode == MODE_CHAPTER and ch:
            target = int(ch["book_start_ns"]) + int(ch["duration_ns"])
            self.sleep.start_condition(mode, target)
        elif mode == MODE_FILE:
            end = sum(self.durations[:self.file_index + 1])
            self.sleep.start_condition(mode, end)
        elif mode == MODE_BOOK:
            self.sleep.start_condition(mode, self.total_ns)

    def extend_sleep(self, seconds):
        self.sleep.extend(seconds)

    def cancel_sleep(self):
        self.sleep.cancel()
        self._emit_event("sleep_cancelled", None)

    def _check_sleep(self):
        if not self.sleep.active:
            self.engine.volume_scale = 1.0
            return
        factor = self.sleep.fade_factor()
        self.engine.set_volume(self.settings.get("audio", "volume") * factor)
        if self.sleep.check(book_ns=self.book_ns, book_end_ns=self.total_ns):
            pass

    def _sleep_expired(self, mode):
        if not self.book:
            return
        self.save_checkpoint("sleep")
        pos = self.book_ns
        self.repo.add_bookmark(self.book.id, "Sleep timer", f"Stopped by sleep timer ({mode})",
                               self.file_index, self.files[self.file_index].rel_path,
                               self.position_in_file, pos,
                               chapter=(self.current_chapter() or {}).get("title"),
                               kind="sleep")
        self.engine.set_volume(self.settings.get("audio", "volume"))
        self.engine.pause()
        self.rewind.enabled = self.rewind.enabled
        self.rewind.mark_paused("sleep")
        self.repo.add_history(self.book.id, "sleep_timer", self.file_index,
                              self.files[self.file_index].rel_path,
                              self.position_in_file, pos, mode)
        self._emit_event("sleep_expired", mode)
        self._end_session()

    def sleep_remaining(self):
        return self.sleep.remaining_ns()

    def set_ab_repeat(self, start_ns, end_ns):
        self.ab_start = int(start_ns)
        self.ab_end = int(end_ns)

    def clear_ab_repeat(self):
        self.ab_start = self.ab_end = None

    def _check_ab_repeat(self):
        if self.ab_start is None or self.ab_end is None:
            return
        if self.book_ns >= self.ab_end:
            from . import timeline as tl
            idx, within = tl.resolve(self.durations, self.ab_start)
            self._seek_confirmed(idx, within, record=False)

    # ------------------------------------------------------------- repeat
    def set_repeat(self, mode):
        self.repeat_mode = mode

    # ------------------------------------------------------- interruptions
    def interrupt(self, reason="interruption"):
        """Pause for an external event and remember which events are active.

        Call, suspend and audio-output changes can overlap (a call during sleep
        or a headset removal during a call).  Playback is only resumed by
        :meth:`resume_after_interruption` once *every* active interruption has
        ended, and only if the user had not paused in the meantime.
        """
        active = self.__dict__.setdefault("_interruptions", set())
        if self.engine.state in (eng_mod.PLAYING, eng_mod.BUFFERING, eng_mod.SEEKING):
            self._was_playing = True
        elif self.engine.state in (eng_mod.INTERRUPTED,) and active:
            # Already paused by another event: keep the intent to resume.
            pass
        else:
            return
        first = not active
        active.add(reason)
        self.interrupted = True
        if first:
            self.engine.interrupted_pause()
            self.save_checkpoint("interrupt")
            self.rewind.mark_paused(reason)
            if self.book:
                self.repo.set_paused_at(self.book.id, util.now_ns())
        self._emit_event("interrupted", reason)

    def resume_after_interruption(self, reason=None):
        active = self.__dict__.setdefault("_interruptions", set())
        if reason is not None:
            active.discard(reason)
        elif not reason:
            active.clear()
        if active:
            # Another interruption is still active; keep playback paused.
            return
        if not self.interrupted:
            return
        self.interrupted = False
        if not self.settings.get("playback", "resume_after_interruption"):
            return
        if self._was_playing:
            self.play()

    def handle_suspend(self):
        self.interrupt("suspend")

    def handle_resume_from_suspend(self):
        # apply the suspend-specific rewind even if smart rewind tiers differ
        if self.engine.state in (eng_mod.PAUSED, eng_mod.INTERRUPTED):
            secs = int(self.settings.get("playback", "quick_rewind_after_suspend_s") or 0)
            if secs and self.book:
                self._seek_relative_confirmed(-secs * NS)
            self.rewind.paused_at = None
        self.resume_after_interruption("suspend")

    # -------------------------------------------------------------- sessions
    def _start_session(self):
        now = util.now_ns()
        self.session_started = now
        self.session_last_tick = now
        self.session_last_pos_book = self.book_ns
        self.session_speed_sum = 0.0
        self.session_speed_samples = 0
        self.session_content_base = self.book_ns
        self.session_elapsed_base = 0

    def _session_tick(self):
        if not self.book or not self.settings.get("privacy", "statistics"):
            return
        if self.engine.state != eng_mod.PLAYING:
            return
        now = util.now_ns()
        delta = now - self.session_last_tick
        if delta <= 0 or delta > 5 * NS:
            self.session_last_tick = now
            self.session_last_pos_book = self.book_ns
            return
        self.session_elapsed_base += delta
        self.session_speed_sum += self.speed
        self.session_speed_samples += 1
        self.session_last_tick = now
        self.session_last_pos_book = self.book_ns

    def _end_session(self, finished=False):
        if not self.book or not self.session_started:
            return
        if not self.settings.get("privacy", "statistics"):
            self.session_started = 0
            return
        elapsed = int(self.session_elapsed_base)
        content = max(0, self.book_ns - self.session_content_base) if self.book_ns >= self.session_content_base else 0
        if elapsed < 5 * NS:
            self.session_started = 0
            return
        self.repo.add_session(self.book.id, self.session_started, util.now_ns(),
                              elapsed, content, self.session_speed_sum,
                              self.session_speed_samples, finished)
        self.repo.add_daily(util.date_key(self.session_started), self.book.id,
                            elapsed, content)
        self.session_started = 0

    def finalize(self):
        """Called on shutdown: persist everything and close the session."""
        self.save_checkpoint("shutdown")
        self._end_session()
        self.engine.shutdown()

    # ---------------------------------------------------------- emission/misc
    def _emit_progress(self, force=False):
        if self.callbacks.on_progress:
            self.callbacks.on_progress(self.book_ns, self.total_ns, self.file_index,
                                       self.position_in_file)

    def _emit_event(self, kind, detail):
        if self.callbacks.on_event:
            self.callbacks.on_event(kind, detail)

    def _error(self, message, actionable=None):
        if self.callbacks.on_error:
            self.callbacks.on_error(message, actionable)

    def set_queue_continue(self, value):
        self.queue_continue = bool(value)

    def current_bookmark_anchor(self):
        return {"file_index": self.file_index,
                "file_rel_path": self.files[self.file_index].rel_path if self.files else None,
                "position_ns": self.position_in_file,
                "book_position_ns": self.book_ns,
                "chapter": (self.current_chapter() or {}).get("title")}

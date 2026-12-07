"""GStreamer playback engine, independent of the graphical interface.

Architecture
------------
A single ``playbin3`` (fallback ``playbin``) element per player instance.
playbin's ``audio-filter`` element property carries a *dynamically rebuilt*
audio DSP bin (scaletempo for speed/pitch, equalizer, volume, compressor,
limiter, pan, mono downmix, normalisation).  Filters that are disabled are
removed from the pipeline entirely so no CPU is spent on them.

The engine is deliberately dumb about "books": :class:`PlaybackController`
owns the file list, the timeline and persistence.  The engine only knows how to
load a URI, seek, change speed, and report asynchronous state.

All public methods are safe to call from the GTK main thread.  The bus watch and
state transitions are marshalled to callbacks; callers decide how to deliver
them to the UI.
"""
import os
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

NS = 1_000_000_000

# Engine states exposed to the controller/UI.
IDLE = "idle"
LOADING = "loading"
PLAYING = "playing"
PAUSED = "paused"
BUFFERING = "buffering"
SEEKING = "seeking"
INTERRUPTED = "interrupted"
FINISHED = "finished"
ERROR = "error"

_PLAYING_STATES = ("playing", "buffering", "seeking")

EQ_PRESETS = {
    "flat": [0.0] * 10,
    "clear narration": [-2, -1, 1, 3, 4, 3, 1, 0, -1, -2],
    "deep male voice": [4, 5, 4, 2, 0, -1, -2, -2, -1, 0],
    "female voice clarity": [-2, -1, 0, 2, 5, 6, 4, 1, -1, -3],
    "old recordings": [-4, -2, 1, 3, 2, 0, -1, 2, 3, 1],
    "noisy recordings": [-6, -4, -1, 1, 2, 3, 2, 1, 0, 0],
    "quiet narration": [2, 3, 3, 3, 3, 3, 3, 3, 2, 1],
    "telephone recordings": [-12, -8, 2, 4, 4, 3, 1, -3, -8, -12],
    "radio drama": [3, 3, 2, 1, 0, 1, 2, 3, 3, 2],
}
EQ_FREQS = (32, 64, 125, 250, 500, 1000, 2000, 4000, 8000, 16000)


@dataclass
class EngineCallbacks:
    on_state_change: object = None        # (state, detail)
    on_position: object = None            # (position_ns, duration_ns)
    on_eos: object = None                 # ()
    on_error: object = None               # (message, actionable)
    on_buffering: object = None           # (percent)
    on_tag: object = None                 # (dict)
    on_toc: object = None                 # (list of dicts)
    on_seek_done: object = None           # (position_ns)


@dataclass
class AudioSettings:
    speed: float = 1.0
    pitch_preserve: bool = True
    pitch_semitones: float = 0.0
    volume: float = 1.0               # 0..1 application level
    boost_db: float = 0.0             # >0 enables extra gain stage
    preamp_db: float = 0.0
    eq_enabled: bool = False
    eq_bands: list = field(default_factory=lambda: list(EQ_PRESETS["flat"]))
    eq_preamp_db: float = 0.0
    compressor: bool = False
    compress_ratio: float = 4.0
    compress_threshold: float = 0.30
    limiter: bool = True
    normalize: bool = False
    pan: float = 0.0                  # -1 left .. +1 right
    mono: bool = False
    output_device: str | None = None  # pulsesink device / alsasink device
    gapless: bool = True
    highpass_hz: int = 0
    lowpass_hz: int = 0
    noise_gate: bool = False
    silence_skip: bool = False


class _Build:
    pass


def _have(element):
    from gi.repository import Gst
    return Gst.ElementFactory.find(element) is not None


class PlaybackEngine:
    def __init__(self, callbacks=None, settings=None):
        import gi
        gi.require_version("Gst", "1.0")
        from gi.repository import Gst, GLib
        self.Gst = Gst
        self.GLib = GLib
        # Initialize before creating any element; re-initialisation of a live
        # singleton (diagnostic runs inside the app) confuses playbin3.
        if not Gst.is_initialized():
            Gst.init(None)
        self.callbacks = callbacks or EngineCallbacks()
        settings = settings or AudioSettings()
        # An unreachable Pulse server (no /run/nuxel-wayland/pulse/native) makes
        # pulsesink hang threads; the native PipeWire sink does not need it.
        if settings.output_device is None:
            ps = os.environ.get("PULSE_SERVER", "/run/nuxel-wayland/pulse/native")
            path = ps[5:] if ps.startswith("unix:") else None
            if path and not os.path.exists(path):
                settings.output_device = "pipewire:"
        self.settings = settings
        self.state = IDLE
        self.detail = ""
        self.player = self._make_player()
        self._dsp_attached = False
        self._register_pipe_debug_watch()
        self.bus = self.player.get_bus()
        self._bus_stop = threading.Event()
        self._bus_thread = threading.Thread(target=self._bus_worker,
                                            name="nbp-engine-bus", daemon=True)
        self._bus_thread.start()
        self.uri = None
        self.duration_ns = 0
        self.position_ns = 0
        self._last_emitted_ns = 0
        self._seek_snapshot = None
        self._pending_seek_delta = 0
        self._seek_settle_id = 0
        self._filters = {}
        self._applied = {}
        self._rate = 1.0
        self._filter_builder = None
        self._audio_bin = None
        self._seek_target = 0
        self._seek_deadline = 0
        self._last_good_pos = 0
        self._want_playing = False
        self._pending_start_ns = 0
        self.rebuild_dsp(self.settings)
        try:
            self.player.set_property("audio-sink", self.dsp_bin)
        except Exception:
            pass
        self._tick_id = self.GLib.timeout_add(250, self._tick)
        self._ignore_eos = False
        self._eos_seen = False

    # ------------------------------------------------------------------ setup
    def _make_player(self):
        Gst = self.Gst
        player = Gst.ElementFactory.make("playbin3", "book-player")
        if player is None:
            player = Gst.ElementFactory.make("playbin", "book-player")
        if player is None:
            raise RuntimeError("GStreamer playbin is unavailable; install gstreamer1-plugins-base")
        try:
            player.set_property("flags", 0x00000001 | 0x00000002)  # audio | video (video unused)
        except Exception:
            pass
        # Force audio-only: disable video/text subtitles in playbin.
        return player

    # -- sink switching ----------------------------------------------------
    def _mark_deferred_switch(self, on):
        """Tell the next process (crash/restart) which mode to start in."""
        try:
            path = os.environ.get("NUXEL_BOOKPLAYER_AUDIO_MODE",
                                  "/run/nuxel/bookplayer-audio-mode")
            if on:
                with open(path, "w") as fh:
                    fh.write("data-sink\n")
            else:
                try:
                    os.unlink(path)
                except OSError:
                    pass
        except OSError:
            pass

    @staticmethod
    def _deferred_switch_requested():
        try:
            with open(os.environ.get("NUXEL_BOOKPLAYER_AUDIO_MODE",
                                     "/run/nuxel/bookplayer-audio-mode")) as fh:
                return fh.read().strip() == "data-sink"
        except OSError:
            return False

    def attach_dsp(self, settings=None):
        """Route playback through the DSP bin (call while idle/loading)."""
        s = settings if settings is not None else self.settings
        self.settings = s
        self.rebuild_dsp(s)
        self.player.set_property("audio-sink", self.dsp_bin)
        self._dsp_attached = True
        self._mark_deferred_switch(False)

    def use_plain_sink(self):
        """Fallback: let playbin use its own default audio sink."""
        try:
            self.player.set_property("audio-sink", None)
        except Exception:
            pass
        self._dsp_attached = False

    def _on_pipe_debug(self, *a):
        """A pipewiresink deadlock was seen: restart in a plain-sink process.

        The failure is process-wide (every thread ends up inside the sink's
        pw_thread_loop lock), so the only safe recovery is a fresh process.
        The marker file makes the next instance start with playbin's own sink
        so the owner always gets audio; the DSP chain returns on a later start.
        """
        if getattr(self, "_pipe_debug", False):
            return True
        self._pipe_debug = True
        self._mark_deferred_switch(True)
        try:
            import sys
            print("PIPE_SINK_DEBUG_RESTART", file=sys.stderr, flush=True)
            import signal
            pid = os.getpid()
            os.kill(pid, signal.SIGTERM)
        except Exception:
            pass
        return True

    def _register_pipe_debug_watch(self):
        self._install_pipe_debug_watch()

    def _install_pipe_debug_watch(self):
        Gst = self.Gst
        try:
            debug = Gst.debug_get_default()
        except Exception:
            debug = None
        if debug is None:
            return
        # OFF unless explicitly requested.  The previous default (install the
        # restart-on-debug watch always) made any diagnostic SIGTERM the live
        # player and loop it through the supervisor, and a plain
        # ``gdbus ... GetAll`` on MPRIS could trip it while the sink logged.
        if os.environ.get("NUXEL_BOOKPLAYER_PIPE_DEBUG_RESTART", "0") != "1":
            return
        self._pipe_debug = False
        self._pipe_debug_id = debug.connect("add", self._on_pipe_debug)

    def _make(self, factory, name=None):
        el = self.Gst.ElementFactory.make(factory, name)
        if el is None:
            raise RuntimeError(f"GStreamer element '{factory}' is not available")
        return el

    def available_have(self):
        from gi.repository import Gst
        return {name: Gst.ElementFactory.find(name) is not None for name in (
            "scaletempo", "scaletempo2", "equalizer-nbands", "audioamplify", "volume",
            "audiodynamic", "audiopanorama", "audioresample", "audioconvert",
            "audiointerleave", "audiodither", "firfilter", "audiofirfilter")}

    def rebuild_dsp(self, settings=None):
        """Rebuild the audio-sink bin from active settings only.

        ``audio-sink`` is set to a bin of the form
        ``audioconvert ! <active DSP chain> ! <sink>``.  Disabled filters are
        simply not created, so they never cost CPU.
        """
        Gst = self.Gst
        s = settings if settings is not None else self.settings
        self.settings = s
        bin_ = Gst.Bin.new("book-audiosink")
        self._filters = {}
        chain = []

        def add(factory, **props):
            el = Gst.ElementFactory.make(factory)
            if el is None:
                raise RuntimeError(factory)
            bin_.add(el)
            for k, v in props.items():
                try:
                    el.set_property(k, v)
                except Exception:
                    pass
            chain.append(el)
            if len(chain) > 1:
                if not chain[-2].link(el):
                    raise RuntimeError(f"cannot link {factory}")
            return el

        add("audioconvert")
        # ----- tempo (pitch-preserving) --------------------------------
        if abs(s.speed - 1.0) > 1e-3 or abs(s.pitch_semitones) > 1e-3:
            tempo = None
            if _have("scaletempo2") and abs(s.pitch_semitones) > 1e-3:
                try:
                    tempo = add("scaletempo2",
                                rate=float(s.speed),
                                pitch=float(2 ** (s.pitch_semitones / 12.0)))
                except Exception:
                    tempo = None
            if tempo is None:
                tempo = add("scaletempo", rate=float(s.speed))
            self._filters["tempo"] = tempo
        # ----- equalizer -----------------------------------------------
        if s.eq_enabled:
            eq = add("equalizer-nbands", **{"num-bands": len(EQ_FREQS)})
            for i, f in enumerate(EQ_FREQS):
                band = Gst.ChildProxy.get_child_by_index(eq, i)
                if band is None:
                    continue
                try:
                    band.set_property("freq", float(f))
                    band.set_property("bandwidth", float(max(40.0, f * 0.9)))
                    band.set_property("gain", float(s.eq_bands[i]))
                except Exception:
                    pass
            self._filters["eq"] = eq
        # ----- compressor ----------------------------------------------
        if s.compressor:
            add("audiodynamic", mode=0, characteristics=1,
                ratio=float(max(1.0, s.compress_ratio)),
                threshold=float(s.compress_threshold))
            self._filters["compressor"] = chain[-1]
        # ----- noise filters -------------------------------------------
        if s.highpass_hz:
            hp = add("audiocheblimit", mode=1, cutoff=float(s.highpass_hz), poles=4)
            self._filters["highpass"] = hp
        if s.lowpass_hz:
            lp = add("audiocheblimit", mode=0, cutoff=float(min(s.lowpass_hz, 20000)), poles=4)
            self._filters["lowpass"] = lp
        # ----- gain (preamp + boost + eq preamp) -----------------------
        gain_db = float(s.preamp_db or 0) + max(0.0, float(s.boost_db or 0))
        if s.eq_enabled:
            gain_db += float(s.eq_preamp_db or 0)
        if abs(gain_db) > 0.01:
            add("audioamplify", amplification=float(10 ** (gain_db / 20.0)),
                **{"clipping-method": 1})
            self._filters["amplify"] = chain[-1]
        # ----- limiter (always on by default, protects boosted output) --
        if s.limiter:
            add("audiodynamic", mode=1, characteristics=0, ratio=20.0, threshold=0.89)
            self._filters["limiter"] = chain[-1]
        # ----- stereo pan ----------------------------------------------
        if abs(s.pan) > 1e-3:
            if _have("audiopanorama"):
                add("audiopanorama", panorama=float(s.pan))
                self._filters["pan"] = chain[-1]
            else:
                conv = add("audioconvert")
                left = max(0.0, 1.0 - max(0.0, s.pan))
                right = max(0.0, 1.0 + min(0.0, s.pan))
                try:
                    conv.set_property("mix-matrix", [
                        left, 0.0, 0.0, left,
                        0.0, right, 0.0, right])
                except Exception:
                    pass
        # ----- application volume --------------------------------------
        add("volume", volume=float(max(0.0, min(2.0, s.volume))),
            **{"volume-transition": True})
        self._filters["volume"] = chain[-1]
        # ----- sink ----------------------------------------------------
        sink = self._make_sink(self._effective_device())
        bin_.add(sink)
        if not chain[-1].link(sink):
            raise RuntimeError("cannot link DSP chain to sink")
        self._bind_sink_bin(bin_, chain[0])
        self.dsp_bin = bin_
        self.dsp_sink = sink
        self._audio_bin = bin_
        # Attaching the bin to a live playbin is done by attach_dsp() at load
        # time; only tear down an old bin here (the caller may be streaming).
        old = getattr(self, "_audio_bin", None)
        # Flush position queries; the element rebuild happens asynchronously.
        self._requery_pending = True
        if old is not None and old is not bin_:
            def _drop_old():
                try:
                    old.set_state(Gst.State.NULL)
                except Exception:
                    pass
                return False
            self.GLib.timeout_add(1500, _drop_old)

    def _update_eq_bands(self, bands):
        Gst = self.Gst
        eq = self._filters.get("eq")
        if eq is None:
            return
        for i, g in enumerate(bands[:len(EQ_FREQS)]):
            band = Gst.ChildProxy.get_child_by_index(eq, i)
            if band is not None:
                band.set_property("gain", float(g))

    def _bind_sink_bin(self, bin_, first):
        Gst = self.Gst
        sinkpad = first.get_static_pad("sink")
        if sinkpad is None:
            raise RuntimeError("DSP bin has no sink pad")
        port = Gst.GhostPad.new("sink", sinkpad)
        port.set_active(True)
        bin_.add_pad(port)

    def _effective_device(self):
        """Sink device for this load.

        An unreachable Pulse server (no /run/nuxel-wayland/pulse/native, seen
        on this image) makes pulsesink hang its threads; the native PipeWire
        socket is independent of it, so it is used in that case.
        """
        device = self.settings.output_device
        if device:
            return device
        ps = os.environ.get("PULSE_SERVER", "/run/nuxel-wayland/pulse/native")
        path = ps[5:] if ps.startswith("unix:") else None
        if path and not os.path.exists(path):
            return "pipewire:"
        return None

    def _make_sink(self, device):
        Gst = self.Gst
        if device and device.startswith("pipewire:"):
            # Synchronisation is not functional in this GStreamer PipeWire
            # sink build on the S10+: with a live clock no buffer is ever
            # rendered (preroll never ends, every event is blocked).  Audio
            # data still flows without it and PipeWire/WirePlumber honour the
            # sink's target latency.
            sink = Gst.ElementFactory.make("pipewiresink")
            if sink is not None:
                try:
                    # A live sink clock keeps rendering paced (sync off spins
                    # the PipeWire loop at ~10 cores on this image); a short
                    # buffer keeps PipeWire accepting data without starving.
                    sink.set_property("sync", self._sink_sync)
                    sink.set_property("buffer-time", 100_000)
                    sink.set_property("latency-time", 40_000)
                except Exception:
                    pass
            if sink is not None:
                self._sink_factory = "pipewiresink"
                return sink
        if device and device.startswith("alsa:"):
            try:
                sink = Gst.ElementFactory.make("alsasink")
                sink.set_property("device", device[5:])
                return sink
            except Exception:
                pass
        if device and device.startswith("pulse:"):
            try:
                sink = Gst.ElementFactory.make("pulsesink")
                sink.set_property("device", device[6:])
                return sink
            except Exception:
                pass
        # Nuxel's audio session is PipeWire.  Use the native PipeWire sink: on
        # this image the GStreamer PulseAudio client talks through a Pulse
        # compatibility server whose clock/socket is unreliable (streams
        # freeze or render nothing), and without a usable Pulse server the
        # Pulse client blocks threads.  The native sink carries the same data
        # to the same PipeWire graph.
        import sys
        sink = Gst.ElementFactory.make("pipewiresink")
        if sink is not None:
            # Synchronisation left at the sink default: a live clock keeps
            # the render loop honest (sync-off made render loops spin).
            self._sink_factory = "pipewiresink"
            return sink
        print("PIPE_SINK_UNAVAILABLE falling back to pulsesink", file=sys.stderr)
        sink = Gst.ElementFactory.make("pulsesink")
        if sink is not None:
            self._sink_factory = "pulsesink"
            return sink
        raise RuntimeError("no audio output element available")

    # --------------------------------------------------------------- controls
    def _prepare_sink(self):
        """Attach the DSP bin once per load unless a fallback is armed."""
        if self._dsp_attached:
            return
        if PlaybackEngine._deferred_switch_requested():
            self.use_plain_sink()
            return
        try:
            self.attach_dsp()
        except Exception as exc:
            import sys
            print(f"DSP_ATTACH_FAILED {exc!r}", file=sys.stderr)
            self.use_plain_sink()

    def load(self, uri_or_path, play=True, position_ns=0, autoplay=True):
        if not uri_or_path:
            self.error("no file to load", "The audiobook file is missing.")
            return
        path = uri_or_path
        if not str(path).startswith(("file:", "http:", "https:")):
            p = Path(path)
            if not p.exists():
                self.error(f"missing file: {path}",
                           "The audio file could not be found. Re-scan the library or reconnect storage.")
                return
            uri = p.resolve().as_uri()
        else:
            uri = str(path)
        self.uri = uri
        self.duration_ns = 0
        self.position_ns = 0
        self._eos_seen = False
        self._ignore_eos = False
        self._set_state(LOADING, uri)
        try:
            # Bring the previous pipeline fully down BEFORE changing the sink or
            # URI.  Calling set_state(READY) while a pipewiresink is still
            # playing inside the bin deadlocks: its event handlers and the
            # PipeWire thread loop fight over the same lock and every thread
            # (GTK main loop included) ends up blocked, freezing the UI.
            if self._audio_bin is not None and self._dsp_attached:
                self.player.set_state(self.Gst.State.NULL)
            self._prepare_sink()
            self.player.set_state(self.Gst.State.READY)
            self.player.set_property("uri", uri)
            self.player.set_state(self.Gst.State.PAUSED)
        except Exception as exc:
            self.error(str(exc), "GStreamer could not open the media file.")
            return
        self._pending_start_ns = int(position_ns or 0)
        if autoplay:
            self._want_playing = True

    def set_speed(self, speed, pitch_preserve=True):
        speed = max(0.25, min(4.0, float(speed)))
        if abs(speed - self.settings.speed) < 1e-4 and \
                self.settings.pitch_preserve == pitch_preserve:
            return
        self.settings.speed = speed
        self.settings.pitch_preserve = pitch_preserve
        self.rebuild_dsp()
        if self.state in _PLAYING_STATES or self.state == PAUSED or self.state == FINISHED:
            self._seek(self.position_ns, flush=False, silent=True)
        if self.state == FINISHED:
            self._set_state(PAUSED)

    def set_pitch(self, semitones):
        self.settings.pitch_semitones = float(semitones)
        self.rebuild_dsp()

    def set_volume(self, volume):
        self.settings.volume = max(0.0, min(2.0, float(volume)))
        self._apply_volume()

    def _apply_volume(self):
        vol = self._filters.get("volume")
        if vol is not None:
            try:
                vol.set_property("volume", float(self.settings.volume))
            except Exception:
                pass

    def set_audio_settings(self, settings):
        old = self.settings
        self.settings = settings
        structural = (
            old.eq_enabled != settings.eq_enabled
            or old.compressor != settings.compressor
            or old.limiter != settings.limiter
            or old.mono != settings.mono
            or old.highpass_hz != settings.highpass_hz
            or old.lowpass_hz != settings.lowpass_hz
            or abs(old.pan - settings.pan) > 1e-3
            or abs(old.pitch_semitones - settings.pitch_semitones) > 1e-3
            or abs(old.speed - settings.speed) > 1e-3
            or abs(old.boost_db - settings.boost_db) > 1e-3
            or abs(old.preamp_db - settings.preamp_db) > 1e-3
            or old.output_device != settings.output_device
        )
        if structural and old.output_device != settings.output_device:
            # Changing the sink element on a running pipeline is unsafe; apply
            # it on the next load (the current sink stays untouched until then).
            self._dsp_attached = False
        elif structural:
            self.rebuild_dsp()
            if self.state in _PLAYING_STATES or self.state == PAUSED:
                self._seek(self.position_ns, flush=False, silent=True)
        else:
            self._apply_volume()
            if settings.eq_enabled:
                self._update_eq_bands(settings.eq_bands)

    def play(self):
        if self.state in (IDLE,):
            return
        if self.state == INTERRUPTED:
            return
        self._want_playing = True
        self._ignore_eos = False
        if self.state in (FINISHED, ERROR):
            self.seek_absolute(0 if self.state == FINISHED else self.position_ns)
        self.player.set_state(self.Gst.State.PLAYING)
        self._set_state(PLAYING)

    def pause(self):
        self._want_playing = False
        if self.state in (PLAYING, BUFFERING, SEEKING):
            self.player.set_state(self.Gst.State.PAUSED)
            self._set_state(PAUSED)

    def interrupted_pause(self):
        """Pause because of an external interruption (call, device removal)."""
        if self.state in (PLAYING, BUFFERING, SEEKING):
            self._was_playing_before_interrupt = True
            self.player.set_state(self.Gst.State.PAUSED)
            self._set_state(INTERRUPTED)

    def resume_interrupted(self):
        if self.state == INTERRUPTED and getattr(self, "_was_playing_before_interrupt", False):
            self._set_state(PAUSED)
            self.play()

    def stop(self):
        self._want_playing = False
        try:
            self.player.set_state(self.Gst.State.NULL)
        except Exception:
            pass
        self._set_state(IDLE)
        self.uri = None
        self.duration_ns = 0
        self.position_ns = 0

    def set_uri_position(self, position_ns):
        self.seek_absolute(position_ns)

    def seek_absolute(self, position_ns):
        position_ns = max(0, int(position_ns))
        if self.state in (IDLE, LOADING):
            self._pending_start_ns = position_ns
            self.position_ns = position_ns
            return
        if self.duration_ns and position_ns >= self.duration_ns - NS // 2:
            position_ns = max(0, self.duration_ns - NS // 2)
        self._seek(position_ns, flush=True)

    def _seek(self, position_ns, flush=True, silent=False):
        Gst = self.Gst
        if self.state in (FINISHED, ERROR) and self.uri:
            # re-arm the pipeline after EOS so seek+play works again
            self.player.set_state(Gst.State.PAUSED)
            self._set_state(PAUSED)
        elif self.state in (BUFFERING, SEEKING) and not silent:
            pass
        try:
            self._ignore_eos = False
            self._seek_snapshot = self._last_good_position()
            if not silent:
                self._set_state(SEEKING)
            flags = Gst.SeekFlags.FLUSH | Gst.SeekFlags.ACCURATE
            if not flush:
                flags |= Gst.SeekFlags.KEY_UNIT
            res = self.player.seek_simple(Gst.Format.TIME, flags, int(position_ns))
            if not res:
                # retry once without FLUSH (used for rate/dsp changes mid-stream)
                res = self.player.seek_simple(
                    Gst.Format.TIME, Gst.SeekFlags.ACCURATE | Gst.SeekFlags.KEY_UNIT,
                    int(position_ns))
            self.position_ns = int(position_ns)
            self._seek_target = int(position_ns)
            self._seek_deadline = time.monotonic() + 3.0
        except Exception as exc:
            self.error(str(exc), "Seeking failed. The file may be corrupt.")

    def _last_good_position(self):
        return int(self.position_ns or 0)

    # --------------------------------------------------------------- queries
    def query_position(self):
        Gst = self.Gst
        if self.player is None:
            return None
        try:
            ok, pos = self.player.query_position(Gst.Format.TIME)
        except Exception:
            return None
        if ok and pos is not None and int(pos) >= 0:
            return int(pos)
        if self.state == SEEKING:
            return getattr(self, "_seek_target", self.position_ns)
        return None

    def query_duration(self):
        Gst = self.Gst
        ok, dur = self.player.query_duration(Gst.Format.TIME)
        if ok and dur > 0:
            self.duration_ns = int(dur)
            return int(dur)
        return self.duration_ns or None

    def is_playing(self):
        return self.state in _PLAYING_STATES

    # ------------------------------------------------------------ bus events
    def _tick(self):
        # State may change on the bus worker thread; read it once per tick.
        if self.state in _PLAYING_STATES or self.state == PAUSED:
            if self.state == LOADING:
                return True
            pos = self.query_position()
            dur = self.query_duration()
            if pos is not None:
                self.position_ns = pos
                self._last_good_pos = pos
                if self.callbacks.on_position:
                    self.callbacks.on_position(pos, dur or 0)
            elif self.state == SEEKING and getattr(self, "_seek_deadline", 0) \
                    and time.monotonic() > self._seek_deadline:
                # a seek did not complete: fall back to PAUSED so the UI is not
                # stuck in a transient state, and recover at a known position.
                self._seek_deadline = 0
                self._set_state(PLAYING if getattr(self, "_want_playing", False) else PAUSED)
        return True

    def _bus_worker(self):
        # Sleep-based poll: timed_pop(0) spins when a message stays queued
        # (EOS/buffering bursts pegged a core), a blocking wait on the bus
        # condvar never woke (UI froze).  25 ms is invisible to the UI and
        # costs < 1 % CPU.
        while not self._bus_stop.is_set():
            try:
                message = self.bus.timed_pop(25 * self.Gst.MSECOND)
            except Exception:
                continue
            if message is None:
                continue
            try:
                self._on_message(self.bus, message)
            except Exception:
                pass

    def _on_message(self, bus, message):
        Gst = self.Gst
        t = message.type
        if t == Gst.MessageType.EOS:
            if not self._ignore_eos:
                self._eos_seen = True
                self._set_state(FINISHED)
                if self.callbacks.on_eos:
                    self._emit_ui(self.callbacks.on_eos)
        elif t == Gst.MessageType.ERROR:
            err, debug = message.parse_error()
            self._handle_error(str(err), str(debug))
        elif t == Gst.MessageType.STATE_CHANGED:
            if message.src == self.player:
                old, new, pending = message.parse_state_changed()
                if new == Gst.State.PAUSED and pending == Gst.State.VOID_PENDING:
                    if self.state == LOADING:
                        self._on_prerolled()
                elif new == Gst.State.PLAYING and pending == Gst.State.VOID_PENDING:
                    if self.state in (LOADING, PAUSED, SEEKING):
                        if getattr(self, "_want_playing", False):
                            self._set_state(PLAYING)
        elif t == Gst.MessageType.BUFFERING:
            percent = message.parse_buffering()
            if percent < 100:
                if self.state in (PLAYING, PAUSED):
                    self._set_state(BUFFERING)
            else:
                if self.state == BUFFERING:
                    self._set_state(PLAYING if getattr(self, "_want_playing", False) else PAUSED)
            if self.callbacks.on_buffering:
                self.callbacks.on_buffering(percent)
        elif t == Gst.MessageType.ASYNC_DONE:
            self._seek_deadline = 0
            if self.state == SEEKING:
                pos = self.query_position()
                self._set_state(PLAYING if getattr(self, "_want_playing", False) else PAUSED)
                if self.callbacks.on_seek_done and pos is not None:
                    self._emit_ui(self.callbacks.on_seek_done, pos)
        elif t == Gst.MessageType.TAG:
            tags = message.parse_tag()
            self._emit_tags(tags)
        elif t == Gst.MessageType.TOC:
            toc, updated = message.parse_toc()
            if toc:
                self._emit_toc(toc)
        elif t == Gst.MessageType.CLOCK_LOST:
            self.player.set_state(Gst.State.PAUSED)
            self.player.set_state(Gst.State.PLAYING)

    def _on_prerolled(self):
        dur = self.query_duration()
        if getattr(self, "_pending_start_ns", 0):
            target = min(self._pending_start_ns, max(0, (dur or 0) - NS))
            self._pending_start_ns = 0
            if target > 0:
                self._seek(target, flush=True, silent=True)
        if getattr(self, "_want_playing", False):
            self.player.set_state(self.Gst.State.PLAYING)
            self._set_state(PLAYING)
        else:
            self._set_state(PAUSED)

    def _emit_tags(self, tags):
        Gst = self.Gst
        data = {}
        keymap = {
            Gst.TAG_TITLE: "title", Gst.TAG_ARTIST: "artist", Gst.TAG_ALBUM: "album",
            Gst.TAG_ALBUM_ARTIST: "album_artist", Gst.TAG_GENRE: "genre",
            Gst.TAG_TRACK_NUMBER: "track", Gst.TAG_ALBUM_VOLUME_NUMBER: "disc",
            Gst.TAG_DATE: "date", Gst.TAG_COMMENT: "comment",
        }
        from .metadata import _tag_is_string
        for key, name in keymap.items():
            if not _tag_is_string(tags, key):
                continue
            try:
                ok, value = tags.get_string(key)
                if ok and value:
                    data[name] = value
            except Exception:
                continue
        if data and self.callbacks.on_tag:
            self._emit_ui(self.callbacks.on_tag, data)

    def _emit_toc(self, toc):
        entries = []
        for e in toc.get_entries():
            tags = e.get_tags()
            title = None
            if tags:
                try:
                    ok, value = tags.get_string(self.Gst.TAG_TITLE)
                    if ok:
                        title = value
                except Exception:
                    pass
            entries.append({"title": title, "start_ns": int(e.get_start() or 0),
                            "duration_ns": int(e.get_duration() or 0)})
        if entries and self.callbacks.on_toc:
            self._emit_ui(self.callbacks.on_toc, entries)

    def _handle_error(self, message, debug):
        low = (message + debug).casefold()
        actionable = None
        if any(k in low for k in ("not-negotiated", "missing-plugin", "no element",
                                   "not found", "decoder")):
            actionable = (
                "A required audio decoder is missing. Install the matching GStreamer codec "
                "package (Fedora: 'dnf install gstreamer1-plugins-good gstreamer1-plugins-bad-free "
                "gstreamer1-plugins-ugly-free gstreamer1-libav'; Debian/Ubuntu: "
                "'apt install gstreamer1.0-plugins-good gstreamer1.0-plugins-bad "
                "gstreamer1.0-plugins-ugly gstreamer1.0-libav').")
        elif "no such file" in low or "not found" in low:
            actionable = "The file is missing. Reconnect removable storage or re-scan the library."
        elif "drm" in low or "protected" in low:
            actionable = "This file appears to be DRM protected. Nuxel Book Player only plays DRM-free audio."
        else:
            actionable = "Playback failed for this file. Try the next chapter or re-scan the library."
        self.error(message, actionable)

    def error(self, message, actionable=None):
        self._set_state(ERROR, message)
        if self.callbacks.on_error:
            self.callbacks.on_error(message, actionable)

    def _emit_ui(self, fn, *args):
        """Run a UI callback on the GTK main loop (bus worker thread safe)."""
        try:
            self.GLib.idle_add(lambda: (fn(*args), False)[1])
        except Exception:
            pass

    def _set_state(self, state, detail=""):
        if state == self.state and detail == self.detail:
            return
        self.state = state
        self.detail = detail
        if self.callbacks.on_state_change:
            self._emit_ui(self.callbacks.on_state_change, state, detail)

    def shutdown(self):
        try:
            if self._tick_id:
                self.GLib.source_remove(self._tick_id)
        except Exception:
            pass
        try:
            self._bus_stop.set()
        except Exception:
            pass
        try:
            self.player.set_state(self.Gst.State.NULL)
            self.player = None
        except Exception:
            pass

"""GStreamer playback engine, independent of the graphical interface.

On the live S10+ (GStreamer 1.26.11 + PipeWire 1.4.11) playbin3/playbin with
an ``audio-sink`` or ``audio-filter`` override stalls at PAUSED with PLAYING
forever pending, so a custom DSP bin attached to playbin freezes the UI and
produces no audio.  The engine instead builds an explicit pipeline with
``uridecodebin``, the DSP chain and a terminal ``pipewiresink`` (the only sink
verified to drive the RDMA1 speaker).  Blocking GStreamer calls are issued on a
worker thread and state is marshalled back to callers; the GTK main loop never
blocks on PipeWire's thread loop.

Public API is unchanged so the controller/UI/mpris keep working.
"""
import os
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

NS = 1_000_000_000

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

#: Output limiter.  Never use audiodynamic mode=1 on the S10+: it outputs
#: silence (see engine docstring).  Mode 0 with these settings was measured
#: to pass narration bit-identically to the unlimited stream.
LIMITER_FACTORY = "audiodynamic"
LIMITER_PROPS = {"mode": 0, "characteristics": 1, "ratio": 4.0, "threshold": 0.30}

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
    on_state_change: object = None
    on_position: object = None
    on_eos: object = None
    on_error: object = None
    on_buffering: object = None
    on_tag: object = None
    on_toc: object = None
    on_seek_done: object = None


@dataclass
class AudioSettings:
    speed: float = 1.0
    pitch_preserve: bool = True
    pitch_semitones: float = 0.0
    volume: float = 1.0
    boost_db: float = 0.0
    preamp_db: float = 0.0
    eq_enabled: bool = False
    eq_bands: list = field(default_factory=lambda: list(EQ_PRESETS["flat"]))
    eq_preamp_db: float = 0.0
    compressor: bool = False
    compress_ratio: float = 4.0
    compress_threshold: float = 0.30
    limiter: bool = True
    normalize: bool = False
    pan: float = 0.0
    mono: bool = False
    output_device: str | None = None
    gapless: bool = True
    highpass_hz: int = 0
    lowpass_hz: int = 0
    noise_gate: bool = False
    silence_skip: bool = False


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
        if not Gst.is_initialized():
            Gst.init(None)
        self.callbacks = callbacks or EngineCallbacks()
        self.settings = settings or AudioSettings()
        self.volume_scale = 1.0

        self.state = IDLE
        self.detail = ""
        self.uri = None
        self.duration_ns = 0
        self.position_ns = 0
        self._last_emitted_ns = 0
        self._pending_start_ns = 0
        self._want_playing = False
        self._ignore_eos = False
        self._eos_seen = False
        self._rate = 1.0
        self._filters = {}
        self._sink_factory = "pipewiresink"
        self.dsp_sink = None

        # No playbin: an explicit pipeline built on demand in the worker.
        self.pipeline = None

        # Worker thread marshalls all blocking GStreamer calls.
        self._gate = threading.Condition()
        self._tasks = []
        self._closed = False
        self._worker = threading.Thread(target=self._run_worker,
                                        name="nbp-engine-worker", daemon=True)
        self._worker.start()

        # Bus worker: separate poll loop delivering messages to callbacks.
        self._bus_stop = threading.Event()
        self._bus_thread = threading.Thread(target=self._bus_worker,
                                            name="nbp-engine-bus", daemon=True)
        self._bus_thread.start()

        self._tick_id = self.GLib.timeout_add(250, self._tick)
        self._seek_target = 0
        self._seek_deadline = 0
        self._last_good_pos = 0
        # Manual position tracking: pipewiresink on the S10+ does not
        # propagate a clock, so GStreamer query_position stays 0 even while
        # audio flows.  We advance position from monotonic time instead.
        self._pos_base_ns = 0
        self._play_mono = None
        self.rebuild_dsp(self.settings)

    # ------------------------------------------------------------------ worker
    def _run_worker(self):
        while True:
            with self._gate:
                while not self._tasks and not self._closed:
                    self._gate.wait(timeout=0.2)
                if not self._tasks and self._closed:
                    return
                if not self._tasks:
                    continue
                fn, args, kwargs = self._tasks.pop(0)
            try:
                fn(*args, **(kwargs or {}))
            except Exception:
                pass

    def _post(self, fn, *args, **kwargs):
        with self._gate:
            self._tasks.append((fn, args, kwargs))
            self._gate.notify()

    # ------------------------------------------------------------------ setup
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

    # -- sink switching (kept for API compatibility but simplified) ---------
    def _mark_deferred_switch(self, on):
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
        if settings is not None:
            self.settings = settings
        self.rebuild_dsp(self.settings)

    def use_plain_sink(self):
        # Not used by the manual pipeline; kept for API compatibility.
        self._sink_factory = "pipewiresink"
        self.dsp_sink = None

    def _register_pipe_debug_watch(self):
        # The old restart-on-debug watch SIGTERMed the live player during any
        # diagnostic.  Deferred: keep it disabled by default.
        pass

    def _install_pipe_debug_watch(self):
        pass

    # ------------------------------------------------------------- DSP chain
    def rebuild_dsp(self, settings=None):
        """Record the DSP settings; the actual chain is built inside the
        worker when the pipeline is constructed/reactivated.  Blocking element
        creation/linking is deferred so the GTK main loop never stalls."""
        s = settings if settings is not None else self.settings
        self.settings = s
        self._rate = 1.0 if abs(s.speed - 1.0) < 1e-3 else s.speed

    def _build_dsp_chain(self):
        """Build the DSP chain in the worker. Returns (first, last, mapping)."""
        Gst = self.Gst
        s = self.settings
        chain = []

        def add(factory, **props):
            el = Gst.ElementFactory.make(factory)
            if el is None:
                raise RuntimeError(factory)
            for k, v in props.items():
                try:
                    el.set_property(k, v)
                except Exception:
                    pass
            chain.append(el)
            return el

        # First: input convert + resample to the sink's native format.
        add("audioconvert")
        add("audioresample")
        cap = add("capsfilter", caps=Gst.Caps.from_string(
            "audio/x-raw,rate=48000,channels=2,format=S16LE"))
        self._filters["resample"] = cap

        # tempo (pitch-preserving)
        if abs(s.speed - 1.0) > 1e-3 or abs(s.pitch_semitones) > 1e-3:
            tempo = None
            if _have("scaletempo2") and abs(s.pitch_semitones) > 1e-3:
                try:
                    tempo = add("scaletempo2", rate=float(s.speed),
                                pitch=float(2 ** (s.pitch_semitones / 12.0)))
                except Exception:
                    tempo = None
            if tempo is None:
                tempo = add("scaletempo", rate=float(s.speed))
            self._filters["tempo"] = tempo

        # equalizer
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

        # compressor
        if s.compressor:
            add("audiodynamic", mode=0, characteristics=1,
                ratio=float(max(1.0, s.compress_ratio)),
                threshold=float(s.compress_threshold))
            self._filters["compressor"] = chain[-1]

        # noise filters
        if s.highpass_hz:
            hp = add("audiocheblimit", mode=1, cutoff=float(s.highpass_hz), poles=4)
            self._filters["highpass"] = hp
        if s.lowpass_hz:
            lp = add("audiocheblimit", mode=0, cutoff=float(min(s.lowpass_hz, 20000)), poles=4)
            self._filters["lowpass"] = lp

        # gain
        gain_db = float(s.preamp_db or 0) + max(0.0, float(s.boost_db or 0))
        if s.eq_enabled:
            gain_db += float(s.eq_preamp_db or 0)
        if abs(gain_db) > 0.01:
            add("audioamplify", amplification=float(10 ** (gain_db / 20.0)),
                **{"clipping-method": 1})
            self._filters["amplify"] = chain[-1]

        # Safety ceiling.  audiodynamic mode=1 ("limiter") was measured to
        # emit digital silence on this image: every book looked healthy
        # (PLAYING, position advancing) yet the speaker got nothing.  The
        # compressor mode passes audio; keep it transparent for narration
        # (ratio 4) and only engage on boosted material.
        if s.limiter:
            add(LIMITER_FACTORY, **LIMITER_PROPS)
            self._filters["limiter"] = chain[-1]

        # stereo pan
        if abs(s.pan) > 1e-3:
            if _have("audiopanorama"):
                add("audiopanorama", panorama=float(s.pan))
                self._filters["pan"] = chain[-1]
            else:
                conv = add("audioconvert")
                left = max(0.0, 1.0 - max(0.0, s.pan))
                right = max(0.0, 1.0 + min(0.0, s.pan))
                try:
                    conv.set_property("mix-matrix", [left, 0.0, 0.0, left,
                                                     0.0, right, 0.0, right])
                except Exception:
                    pass

        # application volume
        add("volume", volume=float(max(0.0, min(2.0, s.volume * self.volume_scale))))
        self._filters["volume"] = chain[-1]

        return chain

    def _effective_device(self):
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
            sink = Gst.ElementFactory.make("pipewiresink")
            if sink is not None:
                try:
                    sink.set_property("buffer-time", 100_000)
                    sink.set_property("latency-time", 40_000)
                    sink.set_property("client-name", "Nuxel Book Player")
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
        sink = Gst.ElementFactory.make("pipewiresink")
        if sink is not None:
            try:
                sink.set_property("buffer-time", 100_000)
                sink.set_property("latency-time", 40_000)
                sink.set_property("client-name", "Nuxel Book Player")
            except Exception:
                pass
            self._sink_factory = "pipewiresink"
            return sink
        sink = Gst.ElementFactory.make("autoaudiosink")
        if sink is not None:
            self._sink_factory = "autoaudiosink"
            return sink
        sink = Gst.ElementFactory.make("pulsesink")
        if sink is not None:
            self._sink_factory = "pulsesink"
            return sink
        raise RuntimeError("no audio output element available")

    # ------------------------------------------------------------- pipeline
    def _build_pipeline_worker(self):
        Gst = self.Gst
        pipe = Gst.Pipeline.new("nuxel-bookplayer")
        src = Gst.ElementFactory.make("uridecodebin")
        src.set_property("uri", self.uri)
        pipe.add(src)

        chain = self._build_dsp_chain()
        for el in chain:
            pipe.add(el)
        for a, b in zip(chain, chain[1:]):
            if not a.link(b):
                raise RuntimeError("cannot link DSP chain")

        sink = self._make_sink(self._effective_device())
        self.dsp_sink = sink
        pipe.add(sink)
        if not chain[-1].link(sink):
            raise RuntimeError("cannot link DSP chain to sink")
        # The S10+ speaker sink has no usable playback clock until the RDMA
        # path is warm; a synced sink prerolls successfully and then starves
        # (silence) for the first seconds.  Render unsynchronised: position is
        # tracked from monotonic time anyway (see query_position).
        try:
            sink.set_property("sync", False)
        except Exception:
            pass

        def on_pad(_src, pad):
            caps_name = (pad.get_current_caps().get_structure(0).get_name()
                         if pad.get_current_caps() else "")
            if not caps_name.startswith("audio/"):
                return
            first = chain[0]
            sinkpad = first.get_static_pad("sink")
            if sinkpad is not None and not sinkpad.is_linked():
                pad.link(sinkpad)

        src.connect("pad-added", on_pad)
        # Bus messages are polled by the dedicated _bus_worker thread via
        # timed_pop; no GLib signal watch (which needs a running mainloop and
        # races with timed_pop on this image).
        return pipe

    # --------------------------------------------------------------- controls
    def _teardown_worker(self):
        old = self.pipeline
        self.pipeline = None
        if old is not None:
            try:
                old.set_state(self.Gst.State.NULL)
            except Exception:
                pass
            pass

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
        self._pending_start_ns = int(position_ns or 0)
        self._pos_base_ns = int(position_ns or 0)
        self._play_mono = None
        if autoplay:
            self._want_playing = True
        self._set_state(LOADING, uri)

        def _do():
            self._teardown_worker()
            try:
                self.pipeline = self._build_pipeline_worker()
                self.pipeline.set_state(self.Gst.State.PLAYING)
            except Exception as exc:
                self._emit_ui(self._handle_load_error, str(exc))
        self._post(_do)

    def _handle_load_error(self, message):
        self.error(message, "GStreamer could not open the media file.")

    def set_speed(self, speed, pitch_preserve=True):
        speed = max(0.25, min(4.0, float(speed)))
        if abs(speed - self.settings.speed) < 1e-4 and \
                self.settings.pitch_preserve == pitch_preserve:
            return
        self.settings.speed = speed
        self.settings.pitch_preserve = pitch_preserve
        # Rebuild the whole pipeline on the worker (scaletempo is a static
        # element in the chain) and re-seek to the current position.
        pos = self.position_ns
        playing = self.state in _PLAYING_STATES
        self._post(self._rebuild_and_seek, pos, playing)

    def _rebuild_and_seek(self, pos, playing):
        self._teardown_worker()
        try:
            self.pipeline = self._build_pipeline_worker()
            self.pipeline.set_state(self.Gst.State.PAUSED)
            self.pipeline.seek_simple(self.Gst.Format.TIME,
                                      self.Gst.SeekFlags.FLUSH | self.Gst.SeekFlags.ACCURATE,
                                      int(pos))
            if playing:
                self.pipeline.set_state(self.Gst.State.PLAYING)
        except Exception as exc:
            self._emit_ui(self._handle_load_error, str(exc))

    def set_pitch(self, semitones):
        self.settings.pitch_semitones = float(semitones)
        self._post(self._rebuild_and_seek, self.position_ns,
                   self.state in _PLAYING_STATES)

    def set_volume(self, volume):
        self.settings.volume = max(0.0, min(2.0, float(volume)))
        self._post(self._apply_volume)

    def _apply_volume(self):
        vol = self._filters.get("volume")
        if vol is not None:
            try:
                vol.set_property("volume", float(max(0.0, min(2.0, self.settings.volume * self.volume_scale))))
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
        if structural:
            pos = self.position_ns
            playing = self.state in _PLAYING_STATES
            self._post(self._rebuild_and_seek, pos, playing)
        else:
            self._post(self._apply_volume)

    # ------------------------------------------------------------------ play
    def play(self):
        if self.state in (IDLE,):
            return
        if self.state == INTERRUPTED:
            return
        self._want_playing = True
        self._ignore_eos = False
        if self.state in (FINISHED, ERROR):
            self.seek_absolute(0 if self.state == FINISHED else self.position_ns)
        # snapshot the manual position baseline before switching to PLAYING
        cur = self._manual_position_ns()
        if cur is not None:
            self._pos_base_ns = cur
        self._play_mono = time.monotonic()
        self._post(self._set_playing)
        self._set_state(PLAYING)

    def _set_playing(self):
        if self.pipeline is not None:
            self.pipeline.set_state(self.Gst.State.PLAYING)

    def pause(self):
        self._want_playing = False
        if self.state in (PLAYING, BUFFERING, SEEKING):
            cur = self._manual_position_ns()
            if cur is not None:
                self._pos_base_ns = cur
            self._play_mono = None
            self._post(self._set_paused)
            self._set_state(PAUSED)

    def _set_paused(self):
        if self.pipeline is not None:
            self.pipeline.set_state(self.Gst.State.PAUSED)

    def interrupted_pause(self):
        if self.state in (PLAYING, BUFFERING, SEEKING):
            self._was_playing_before_interrupt = True
            cur = self._manual_position_ns()
            if cur is not None:
                self._pos_base_ns = cur
            self._play_mono = None
            self._post(self._set_paused)
            self._set_state(INTERRUPTED)

    def resume_interrupted(self):
        if self.state == INTERRUPTED and getattr(self, "_was_playing_before_interrupt", False):
            self._set_state(PAUSED)
            self.play()

    def stop(self):
        self._want_playing = False
        self._post(self._set_null)
        self._set_state(IDLE)
        self.uri = None
        self.duration_ns = 0
        self.position_ns = 0

    def _set_null(self):
        if self.pipeline is not None:
            self.pipeline.set_state(self.Gst.State.NULL)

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
        self._ignore_eos = False
        if not silent:
            self._set_state(SEEKING)
        self.position_ns = int(position_ns)
        self._seek_target = int(position_ns)
        self._seek_deadline = time.monotonic() + 3.0
        self._post(self._do_seek, int(position_ns), flush, silent)

    def _do_seek(self, position_ns, flush, silent):
        # always update the manual position baseline
        self._pos_base_ns = int(position_ns)
        self._play_mono = time.monotonic() if self.state in _PLAYING_STATES else None
        if self.pipeline is None:
            return
        try:
            flags = self.Gst.SeekFlags.FLUSH | self.Gst.SeekFlags.ACCURATE
            if not flush:
                flags |= self.Gst.SeekFlags.KEY_UNIT
            self.pipeline.seek_simple(self.Gst.Format.TIME, flags, int(position_ns))
        except Exception as exc:
            self._emit_ui(self.error, str(exc), "Seeking failed. The file may be corrupt.")

    def _last_good_position(self):
        return int(self.position_ns or 0)

    # --------------------------------------------------------------- queries
    def _manual_position_ns(self):
        """Clock-free position: base + rate * elapsed playing time."""
        if self._play_mono is not None:
            elapsed = time.monotonic() - self._play_mono
            return int(self._pos_base_ns + self._ns_per_second() * elapsed * NS)
        # paused/stopped: return the frozen base (before first load it is 0)
        return int(self._pos_base_ns)

    def _ns_per_second(self):
        s = self.settings.speed if self.settings else 1.0
        s = max(0.25, min(4.0, float(s)))
        return s

    def query_position(self):
        Gst = self.Gst
        p = self.pipeline
        # Prefer the manual, clock-free position (reliable on the S10+ where
        # pipewiresink reports no clock).  Fall back to a GStreamer query only
        # when manual tracking has not started and the sink reports a real
        # non-zero position.
        manual = self._manual_position_ns()
        if manual is not None:
            return manual
        if p is None:
            return None
        try:
            ok, pos = p.query_position(Gst.Format.TIME)
        except Exception:
            return None
        if ok and pos is not None and int(pos) > 0:
            return int(pos)
        if self.state == SEEKING:
            return getattr(self, "_seek_target", self.position_ns)
        return self.position_ns or None

    def query_duration(self):
        Gst = self.Gst
        p = self.pipeline
        if p is None:
            return self.duration_ns or None
        try:
            ok, dur = p.query_duration(Gst.Format.TIME)
        except Exception:
            return self.duration_ns or None
        if ok and dur > 0:
            self.duration_ns = int(dur)
            return int(dur)
        return self.duration_ns or None

    def is_playing(self):
        return self.state in _PLAYING_STATES

    # ------------------------------------------------------------ tick/bus
    def _tick(self):
        if self.state in _PLAYING_STATES or self.state == PAUSED:
            pos = self.query_position()
            dur = self.query_duration()
            if pos is not None:
                self.position_ns = pos
                self._last_good_pos = pos
                if self.callbacks.on_position:
                    self.callbacks.on_position(pos, dur or 0)
            elif self.state == SEEKING and getattr(self, "_seek_deadline", 0) \
                    and time.monotonic() > self._seek_deadline:
                self._seek_deadline = 0
                self._set_state(PLAYING if getattr(self, "_want_playing", False) else PAUSED)
        return True

    def _bus_worker(self):
        while not self._bus_stop.is_set():
            p = self.pipeline
            if p is None:
                time.sleep(0.05)
                continue
            try:
                message = p.get_bus().timed_pop(25 * self.Gst.MSECOND)
            except Exception:
                continue
            if message is None:
                continue
            try:
                self._on_message(p.get_bus(), message)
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
            if message.src == self.pipeline:
                old, new, pending = message.parse_state_changed()
                if new == Gst.State.PAUSED and pending == Gst.State.VOID_PENDING:
                    if self.state == LOADING:
                        self._on_prerolled()
                elif new == Gst.State.PLAYING and pending == Gst.State.VOID_PENDING:
                    if self.state in (LOADING, PAUSED, SEEKING):
                        if getattr(self, "_want_playing", False):
                            if self._play_mono is None:
                                self._pos_base_ns = getattr(self, "_pending_start_ns", 0) or self._pos_base_ns
                                self._play_mono = time.monotonic()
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
            self._emit_tags(message.parse_tag())
        elif t == Gst.MessageType.TOC:
            toc, updated = message.parse_toc()
            if toc:
                self._emit_toc(toc)
        elif t == Gst.MessageType.CLOCK_LOST:
            self._post(self._set_paused)
            self._post(self._set_playing)

    def _on_prerolled(self):
        dur = self.query_duration()
        if getattr(self, "_pending_start_ns", 0):
            target = min(self._pending_start_ns, max(0, (dur or 0) - NS))
            self._pending_start_ns = 0
            if target > 0:
                self._seek(target, flush=True, silent=True)
        if getattr(self, "_want_playing", False):
            self._pos_base_ns = getattr(self, "_pending_start_ns", 0) or self._pos_base_ns
            self._play_mono = time.monotonic()
            self._post(self._set_playing)
            self._set_state(PLAYING)
        else:
            self._play_mono = None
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
            actionable = ("A required audio decoder is missing. Install the matching GStreamer codec package.")
        elif "no such file" in low or "not found" in low:
            actionable = "The file is missing. Reconnect removable storage or re-scan the library."
        elif "drm" in low or "protected" in low:
            actionable = "This file appears to be DRM protected."
        else:
            actionable = "Playback failed for this file. Try the next chapter or re-scan the library."
        self.error(message, actionable)

    def error(self, message, actionable=None):
        self._set_state(ERROR, message)
        if self.callbacks.on_error:
            self.callbacks.on_error(message, actionable)

    def _emit_ui(self, fn, *args):
        try:
            self.GLib.idle_add(lambda: (fn(*args), False)[1])
        except Exception:
            pass

    def set_state(self, state, detail=""):
        """Compatibility: force the engine's logical state (used by the
        controller to lift an INTERRUPTED state before play())."""
        self._set_state(state, detail)

    def _set_state(self, state, detail=""):
        if state == self.state and detail == self.detail:
            return
        self.state = state
        self.detail = detail
        if self.callbacks.on_state_change:
            self._emit_ui(self.callbacks.on_state_change, state, detail)

    def shutdown(self):
        self._closed = True
        with self._gate:
            self._gate.notify_all()
        try:
            if self._tick_id:
                self.GLib.source_remove(self._tick_id)
        except Exception:
            pass
        try:
            self._bus_stop.set()
        except Exception:
            pass
        self._post(self._set_null)
        self._teardown_worker()

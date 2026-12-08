"""Nuxel Amp GStreamer playback engine.

On the live S10+ (GStreamer 1.26.11, PipeWire 1.4.11, static ALSA RDMA1 sink)
playbin3/playbin with an ``audio-sink`` or ``audio-filter`` override stalls the
pipeline at PAUSED with PLAYING forever pending: any custom bin overridden
onto playbin prevents it from ever leaving preroll, so no audio is rendered
and every synchronous ``set_state`` call blocks the GTK main loop (the "dead
play button" / "silent app" regression).

The engine builds the graph explicitly with ``uridecodebin`` and the DSP chain
and a terminal ``pipewiresink`` (the only sink element verified to drive the
RDMA1 speaker).  Blocking GStreamer calls are issued from a small worker
thread; results are marshalled back through the callback on the glib main
loop, so the UI never blocks on PipeWire's thread loop.
"""
import struct
import threading
import time

import gi
gi.require_version("Gst", "1.0")
from gi.repository import Gst, GLib

Gst.init(None)

# The custom pure-Python "amp_limiter" (limiter.py) fails BaseTransform caps
# negotiation for 44.1 kHz F32LE decoded audio on the live S10+ (GStreamer
# 1.26.11 logs "FAILED to configure ... not-negotiated (-4)" and halts the
# stream).  The native audiodynamic LIMITER is proven on this device and is
# equivalent for ceiling purposes, so it is the default here.  The custom
# limiter remains available for offline verification only.
try:
    from .limiter import Limiter  # noqa: F401  (registers "amp_limiter")
    _AMP_LIMITER_AVAILABLE = True
except Exception:  # pragma: no cover
    _AMP_LIMITER_AVAILABLE = False
# Use the native limiter on Linux; the custom one may be re-enabled by setting
# the NUXEL_AMP_USE_PY_LIMITER env var to 1 (offline/CI only).
import os as _os
LIMITER_ELEMENT = "amp_limiter" if (_AMP_LIMITER_AVAILABLE and _os.environ.get("NUXEL_AMP_USE_PY_LIMITER") == "1") else "audiodynamic"

FREQS = (60, 170, 310, 600, 1000, 3000, 6000, 12000, 14000, 16000)


def _make(factory, name=None):
    el = Gst.ElementFactory.make(factory, name)
    if el is None:
        raise RuntimeError("Missing GStreamer plugin: " + factory)
    return el


class Engine:
    def __init__(self, callback):
        self.callback = callback
        self.closed = False
        self.uri = None
        self.pipeline = None
        self._normal = 0.8
        self._boost = 1.0
        self._logical = 80
        self.pcm_enabled = False
        self._rate = 1.0
        self._pos_base = 0.0
        self._play_mono = None
        self._duration = 0.0

        # Pending DSP configuration (applied on each rebuild from the worker).
        self._cfg = {"enabled": False, "gains": [0.0] * 10, "preamp": 0.0,
                     "balance": 0.0, "volume": self._normal, "boost": self._boost}

        # Current element refs (owned/valid only while a pipeline is live).
        self._cur = {"pre": None, "boost": None, "eq": None, "pan": None,
                     "valve": None, "spec": None, "pcm": None}

        self._worker = threading.Thread(target=self._run_worker, name="amp-engine-worker", daemon=True)
        self._gate = threading.Condition()
        self._tasks = []
        self._started = threading.Event()
        self._worker.start()
        self._started.wait(timeout=5.0)

        # Reliable state delivery: GStreamer STATE_CHANGED bus messages are
        # not always delivered on this image, so a lightweight GLib timeout
        # polls the live pipeline state and emits "state" on change.
        self._last_state = None
        self._state_timer = GLib.timeout_add(200, self._poll_state)

    # ------------------------------------------------------------------ worker
    def _run_worker(self):
        self._started.set()
        while True:
            with self._gate:
                while not self._tasks and not self.closed:
                    self._gate.wait(timeout=0.2)
                if not self._tasks and self.closed:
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

    def _poll_state(self):
        p = self.pipeline
        st = None
        if p is not None:
            try:
                _, cur, _ = p.get_state(0)
                st = cur
            except Exception:
                st = None
        if st != self._last_state:
            self._last_state = st
            if st is not None:
                self._emit_glib("state", st)
        return True

    def _emit_glib(self, kind, value=None):
        try:
            GLib.idle_add(lambda: (self._safe_cb(kind, value), False)[1])
        except Exception:
            pass

    def _safe_cb(self, kind, value):
        try:
            self.callback(kind, value)
        except Exception:
            pass

    # --------------------------------------------------------------- pipeline
    def _build_dsp(self, pipe):
        """Create + link the DSP chain (fresh elements) inside `pipe`."""
        c = _make("audioconvert")
        pre = _make("volume")
        eq = _make("equalizer-nbands"); eq.set_property("num-bands", 10)
        for i, f in enumerate(FREQS):
            Gst.ChildProxy.get_child_by_index(eq, i).set_property("freq", float(f))
            Gst.ChildProxy.get_child_by_index(eq, i).set_property("bandwidth", float(max(60, f * 0.7)))
        pan = _make("audiopanorama")
        boost = _make("volume")
        try:
            boost.set_property("volume-transition", True)
        except (TypeError, AttributeError):
            pass
        limiter = _make(LIMITER_ELEMENT)
        if LIMITER_ELEMENT == "audiodynamic":
            # audiodynamic mode=1 ("limiter") outputs digital silence on the
            # S10+ image: Amp stayed "Playing" with advancing position and
            # no audio reached the speaker.  Mode 0 passes audio.
            limiter.set_property("mode", 0)
            limiter.set_property("characteristics", 1)
            limiter.set_property("ratio", 4.0)
            limiter.set_property("threshold", 0.30)
        # NOTE: no GstSpectrum here.  A spectrum element in the main chain
        # stalled caps negotiation for the sink on this image (stream went
        # PLAYING but no audio was rendered).  Visualisation is driven by the
        # PCM analyser tap below instead.
        tee = _make("tee")
        mainq = _make("queue")

        for el in (c, pre, eq, pan, boost, limiter, tee, mainq):
            pipe.add(el)
        chain = [c, pre, eq, pan, boost, limiter, tee, mainq]
        for a, b in zip(chain, chain[1:]):
            if not a.link(b):
                raise RuntimeError("Could not link DSP")

        # analyser branch
        tapq = _make("queue")
        tapq.set_property("leaky", 2); tapq.set_property("max-size-buffers", 2)
        tapq.set_property("max-size-bytes", 0); tapq.set_property("max-size-time", 0)
        valve = _make("valve"); valve.set_property("drop", True); valve.set_property("drop-mode", 2)
        tapconvert = _make("audioconvert")
        tapresample = _make("audioresample")
        tapcaps = _make("capsfilter")
        tapcaps.set_property("caps", Gst.Caps.from_string("audio/x-raw,format=F32LE,channels=1,rate=8000,layout=interleaved"))
        pcm = _make("appsink")
        pcm.set_property("max-buffers", 1); pcm.set_property("drop", True)
        pcm.set_property("sync", False); pcm.set_property("async", False)
        pcm.set_property("wait-on-eos", False)

        for el in (tapq, valve, tapconvert, tapresample, tapcaps, pcm):
            pipe.add(el)
        branch = [tapq, valve, tapconvert, tapresample, tapcaps, pcm]
        for a, b in zip(branch, branch[1:]):
            if not a.link(b):
                raise RuntimeError("Could not link analyser branch")
        # tee request pad -> tapq
        tspad = tee.get_request_pad("src_%u")
        if tspad:
            sinkpad = tapq.get_static_pad("sink")
            if sinkpad and not sinkpad.is_linked():
                tspad.link(sinkpad)

        self._cur = {"pre": pre, "boost": boost, "eq": eq, "pan": pan,
                     "valve": valve, "pcm": pcm}
        # apply pending config
        self._apply_cfg_locked()
        pre.set_property("volume", self._normal)
        boost.set_property("volume", self._boost)
        return c, mainq

    def _apply_cfg_locked(self):
        cfg = self._cfg
        pre = self._cur.get("pre"); boost = self._cur.get("boost")
        eq = self._cur.get("eq"); pan = self._cur.get("pan")
        if pre is not None:
            pre.set_property("volume", 10 ** (cfg["preamp"] / 20) if cfg["enabled"] else 1.0)
        if boost is not None:
            try:
                boost.set_property("volume", cfg["boost"])
            except Exception:
                pass
        if eq is not None:
            for i, g in enumerate(cfg["gains"]):
                Gst.ChildProxy.get_child_by_index(eq, i).set_property(
                    "gain", float(g if cfg["enabled"] else 0))
        if pan is not None:
            try:
                pan.set_property("panorama", float(cfg["balance"]))
            except Exception:
                pass

    def _build_pipeline(self):
        pipe = Gst.Pipeline.new("nuxel-amp")
        src = Gst.ElementFactory.make("uridecodebin")
        src.set_property("uri", self.uri)
        pipe.add(src)

        first, mainq = self._build_dsp(pipe)

        sink = self._make_sink()
        pipe.add(sink)
        if not mainq.link(sink):
            raise RuntimeError("Could not link sink")

        def on_pad(_src, pad):
            caps_name = (pad.get_current_caps().get_structure(0).get_name()
                         if pad.get_current_caps() else "")
            if not caps_name.startswith("audio/"):
                return
            sinkpad = first.get_static_pad("sink")
            if sinkpad is not None and not sinkpad.is_linked():
                pad.link(sinkpad)

        src.connect("pad-added", on_pad)
        bus = pipe.get_bus()
        bus.add_signal_watch()
        bus.connect("message", self._on_message)
        return pipe

    def _make_sink(self):
        sink = Gst.ElementFactory.make("pipewiresink")
        if sink is not None:
            try:
                sink.set_property("client-name", "Nuxel Amp")
                sink.set_property("buffer-time", 100_000)
                sink.set_property("latency-time", 40_000)
            except Exception:
                pass
            return sink
        sink = Gst.ElementFactory.make("autoaudiosink")
        if sink is not None:
            return sink
        return _make("pulsesink")

    # ------------------------------------------------------------- messaging
    def _on_message(self, bus, msg):
        t = msg.type
        if t == Gst.MessageType.ERROR:
            err, debug = msg.parse_error()
            self._emit_glib("error", err.message)
        elif t == Gst.MessageType.EOS:
            self._emit_glib("eos", None)
        elif t == Gst.MessageType.TAG:
            tags = msg.parse_tag()
            data = {}
            for key in ("title", "artist", "album", "bitrate", "audio-codec"):
                if tags.get_tag_size(key):
                    data[key] = tags.get_value_index(key, 0)
            self._emit_glib("tags", data)
        elif t == Gst.MessageType.STATE_CHANGED and msg.src == self.pipeline:
            old, new, pending = msg.parse_state_changed()
            self._emit_glib("state", new)
        elif t == Gst.MessageType.ELEMENT:
            s = msg.get_structure()
            if s and s.get_name() == "spectrum":
                try:
                    v = s.get_value("magnitude")
                    self._emit_glib("spectrum", [float(x) for x in v])
                except Exception:
                    try:
                        v = s.get_value("magnitude")
                        self._emit_glib("spectrum", [float(Gst.ValueList.get_value(v, i)) for i in range(Gst.ValueList.get_size(v))])
                    except Exception:
                        pass

    # -------------------------------------------------------------- controls
    def load(self, uri):
        self.uri = uri
        self._pos_base = 0.0
        self._play_mono = None
        self._duration = 0.0

        def _do():
            old = self.pipeline
            self.pipeline = None
            if old is not None:
                try:
                    old.set_state(Gst.State.NULL)
                except Exception:
                    pass
                try:
                    old.get_bus().remove_signal_watch()
                except Exception:
                    pass
            try:
                self.pipeline = self._build_pipeline()
                self.pipeline.set_state(Gst.State.PLAYING)
            except Exception as e:
                self._emit_glib("error", getattr(e, "message", str(e)))
        self._pos_base = 0.0
        self._play_mono = time.monotonic()
        self._post(_do)

    def play(self):
        if self._play_mono is not None:
            self._pos_base += self._rate * (time.monotonic() - self._play_mono)
        self._play_mono = time.monotonic()
        # A stopped stream (pipeline torn down at NULL) cannot be resumed by a
        # set_state(); rebuild it from the selected URI.  Without this the Play
        # button "worked" but produced no audio after a stop/finish.
        if self.uri and self.pipeline is None and not self.closed:
            self.load(self.uri)
            return
        self._post(self._set_playing)

    def _set_playing(self):
        if self.pipeline is not None:
            self.pipeline.set_state(Gst.State.PLAYING)

    def pause(self):
        if self._play_mono is not None:
            self._pos_base += self._rate * (time.monotonic() - self._play_mono)
        self._play_mono = None
        self._post(self._set_paused)

    def _set_paused(self):
        if self.pipeline is not None:
            self.pipeline.set_state(Gst.State.PAUSED)

    def stop(self):
        self._pos_base = 0.0
        self._play_mono = None
        self._post(self._set_null)

    def _set_null(self):
        if self.pipeline is not None:
            self.pipeline.set_state(Gst.State.NULL)

    def close(self):
        self.closed = True
        with self._gate:
            self._gate.notify_all()
        old = self.pipeline
        self.pipeline = None
        if old is not None:
            try:
                old.set_state(Gst.State.NULL)
            except Exception:
                pass
            try:
                old.get_bus().remove_signal_watch()
            except Exception:
                pass

    def seek(self, seconds):
        self._post(self._do_seek, seconds)
        return True

    def _do_seek(self, seconds):
        self._pos_base = float(max(0, seconds))
        self._play_mono = time.monotonic()
        if self.pipeline is not None:
            self.pipeline.seek_simple(
                Gst.Format.TIME,
                Gst.SeekFlags.FLUSH | Gst.SeekFlags.KEY_UNIT,
                int(max(0, seconds) * Gst.SECOND))

    def timing(self):
        p = self.pipeline
        # duration via query (works after preroll)
        dur = 0.0
        if p is not None:
            b, d = p.query_duration(Gst.Format.TIME)
            if b and d > 0:
                self._duration = d / Gst.SECOND
                dur = self._duration
            else:
                dur = self._duration
        # position via manual clock-free tracking (pipewiresink reports no clock)
        if self._play_mono is not None:
            pos = self._pos_base + self._rate * (time.monotonic() - self._play_mono)
        else:
            pos = self._pos_base
        return (max(0.0, pos), max(0.0, dur))

    # ------------------------------------------------------------ DSP/config
    @staticmethod
    def split(percent):
        v = float(max(0.0, min(250.0, float(percent))))
        return min(v, 100.0) / 100.0, 1.0

    def logical_volume(self, percent):
        try:
            pct = int(round(float(percent)))
        except (TypeError, ValueError):
            pct = 80
        pct = max(0, min(250, pct))
        normal, boost = self.split(pct)
        self._logical = pct
        self._normal = normal
        self._boost = boost
        self._cfg["volume"] = normal
        self._cfg["boost"] = boost
        # apply pre/boost live (worker) — volume is applied via pre only
        self._post(self._apply_volume_live, normal, boost)
        return pct

    def _apply_volume_live(self, normal, boost):
        pre = self._cur.get("pre")
        boost_el = self._cur.get("boost")
        if pre is not None:
            try:
                pre.set_property("volume", self._normal)
            except Exception:
                pass
        if boost_el is not None:
            try:
                boost_el.set_property("volume", boost)
            except Exception:
                pass

    def volume(self, value):
        v = float(value)
        return self.logical_volume(v * 100.0 if v <= 1.0 else v)

    def gains(self):
        return {"logical_percent": self._logical, "playbin_volume": self._normal,
                "software_gain": self._boost, "limiter_element": LIMITER_ELEMENT}

    def balance(self, value):
        self._cfg["balance"] = float(value)
        self._post(self._apply_balance, float(value))

    def _apply_balance(self, value):
        pan = self._cur.get("pan")
        if pan is not None:
            pan.set_property("panorama", value)

    def eq_update(self, enabled, gains, preamp):
        self._cfg["enabled"] = bool(enabled)
        self._cfg["gains"] = list(gains)
        self._cfg["preamp"] = float(preamp)
        self._post(self._apply_cfg_locked)

    def visual(self, on, pcm=False):
        on = bool(on)
        pcm_enabled = bool(on and pcm)
        if pcm_enabled != self.pcm_enabled:
            self.pcm_enabled = pcm_enabled
            valve = self._cur.get("valve")
            pcm_el = self._cur.get("pcm")
            if valve is not None:
                valve.set_property("drop", not pcm_enabled)
            if not pcm_enabled and pcm_el is not None:
                try:
                    pcm_el.emit("try-pull-sample", 0)
                except Exception:
                    pass

    def waveform(self):
        if not self.pcm_enabled:
            return None
        pcm = self._cur.get("pcm")
        if pcm is None:
            return None
        sample = pcm.emit("try-pull-sample", 0)
        if not sample:
            return None
        buf = sample.get_buffer()
        size = buf.get_size() // 4
        if not size:
            return None
        n = min(size, 128)
        raw = buf.extract_dup((size - n) * 4, n * 4)
        vals = struct.unpack("<%df" % n, raw)
        return [vals[min(n - 1, i * n // 128)] for i in range(128)]

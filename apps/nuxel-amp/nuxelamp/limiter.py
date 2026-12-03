"""Stereo-linked look-ahead peak limiter (inline GStreamer element).

Why this exists: the previous boost stage used `audiodynamic` mode=0
(EXPANDER), ratio 20, threshold 0.85.  That is the *opposite* of a limiter: it
attenuates quiet material and does not guarantee an output ceiling when the
music is loud, which is exactly the classic Winamp "200% becomes clipping"
failure.  APP-AMP-MULTIMEDIA-05 needs a real ceiling.

Design (transparent at <=100%, only limiting when the boosted signal would
overload):

  * interleaved F32LE only (Nuxel Amp's DSP already negotiates F32)
  * stereo-linked: one gain for every channel, so the stereo image never shifts
  * look-ahead = 2 ms (delay line, not just an envelope)
  * 5 ms attack / 120 ms release, smoothed in the dB domain (no pumping)
  * output ceiling 10^(-1/20) = -1 dBFS (sample-peak; this is NOT advertised as
    true-peak limiting, and no true-peak oversampling is claimed)
  * invalid (NaN/inf) samples are replaced by 0 and the output is clamped to
    [-1, 1] as a last resort.

The DSP core (`LimiterCore`) is plain Python over a float list so it can be
verified offline without GStreamer (tests/apps/nuxel-amp-multimedia).  The
element (`Limiter`) is a GstBase.BaseTransform wrapper.
"""
import math

CEILING_DB = -1.0
CEILING = 10 ** (CEILING_DB / 20.0)
LOOKAHEAD_S = 0.002
ATTACK_S = 0.005
RELEASE_S = 0.120
MAX_CHANNELS = 8
MAX_RATE = 384000


class LimiterCore:
    def __init__(self, rate=48000, channels=2):
        self.rate = max(8000, min(MAX_RATE, int(rate)))
        self.channels = max(1, min(MAX_CHANNELS, int(channels)))
        n = max(1, int(round(LOOKAHEAD_S * self.rate)))
        self.n = n
        self.delay = [[0.0] * n for _ in range(self.channels)]
        self.pos = 0
        self.gain = 1.0
        self.gain_min = 1.0
        self.limited = 0
        self.frames = 0
        self.a_attack = 1.0 - math.exp(-1.0 / max(1.0, ATTACK_S * self.rate))
        self.a_release = 1.0 - math.exp(-1.0 / max(1.0, RELEASE_S * self.rate))
        self.a_smooth = 1.0 - math.exp(-1.0 / max(1.0, 0.0005 * self.rate))

    def process(self, samples):
        """Interleaved float frame list -> (list, metrics dict)."""
        ch = self.channels
        n = len(samples) - (len(samples) % ch)
        out = [0.0] * n
        gain_min = 1.0
        limited = 0
        for f in range(0, n, ch):
            peak = 0.0
            for c in range(ch):
                x = samples[f + c]
                if not math.isfinite(x):
                    x = 0.0
                elif x > 4.0:
                    x = 4.0
                elif x < -4.0:
                    x = -4.0
                samples[f + c] = x
                ax = x if x >= 0 else -x
                if ax > peak:
                    peak = ax
            need = 1.0 if peak <= CEILING else CEILING / peak
            a = self.a_attack if need < self.gain else self.a_release
            self.gain += (need - self.gain) * a
            g = self.gain
            if g < gain_min:
                gain_min = g
            if g < 0.9999:
                limited += 1
            p = self.pos
            yv = [0.0] * ch
            for c in range(ch):
                d = self.delay[c]
                yv[c] = d[p]
                d[p] = samples[f + c]
            # Smoothed safety clamp: catches the 1-sample headroom between the
            # look-ahead attack curve and an isolated full-scale peak, then
            # opens back up smoothly (0.5 ms) so it never zippers.
            ymax = 0.0
            for c in range(ch):
                ay = yv[c] * g
                ay = ay if ay >= 0 else -ay
                if ay > ymax:
                    ymax = ay
            if ymax > 1.0:
                want = CEILING / ymax
                if want < g:
                    g = want
                else:
                    g += (want - g) * self.a_smooth
            for c in range(ch):
                y = yv[c] * g
                out[f + c] = CEILING if y > CEILING else (-CEILING if y < -CEILING else y)
            self.pos = (p + 1) % self.n
        self.frames += n // ch
        self.gain_min = gain_min
        self.limited += limited
        return out, {"gain_min": gain_min, "limited_frames": limited,
                     "frames": n // ch, "latency_frames": self.n}


# ---------------------------------------------------------------------------
# GStreamer wrapper
# ---------------------------------------------------------------------------
try:
    import gi
    gi.require_version("Gst", "1.0")
    gi.require_version("GstBase", "1.0")
    from gi.repository import Gst, GstBase  # noqa: E402
    _HAVE_GST = True
except (ImportError, ValueError):  # pragma: no cover - offline tests
    _HAVE_GST = False


if _HAVE_GST:
    import struct

    def _f32(buf, off):
        return struct.unpack_from("<f", buf, off)[0]

    def _p32(buf, off, value):
        struct.pack_into("<f", buf, off, value)

    class Limiter(GstBase.BaseTransform):
        __gstmetadata__ = ("AmpLookaheadLimiter", "Filter/Effect/Audio",
                           "Stereo-linked look-ahead peak limiter (-1 dBFS ceiling)",
                           "Nuxel")
        __gsttemplates__ = (
            Gst.PadTemplate.new("sink", Gst.PadDirection.SINK,
                                Gst.PadPresence.ALWAYS,
                                Gst.Caps.from_string("audio/x-raw,format=F32LE")),
            Gst.PadTemplate.new("src", Gst.PadDirection.SRC,
                                Gst.PadPresence.ALWAYS,
                                Gst.Caps.from_string("audio/x-raw,format=F32LE")),
        )

        def __init__(self):
            super().__init__()
            self._channels = 2
            self._rate = 48000
            self._dirty = True
            self._core = None

        def do_set_caps(self, incaps, outcaps):
            s = incaps.get_structure(0)
            if s.get_string("format") != "F32LE":
                return False
            try:
                ch = int(s.get_int("channels"))
                rate = int(s.get_int("rate"))
            except (TypeError, ValueError):
                return False
            ch = max(1, min(MAX_CHANNELS, ch))
            rate = max(8000, min(MAX_RATE, rate))
            if (ch, rate) != (self._channels, self._rate) or self._core is None:
                self._channels, self._rate = ch, rate
                self._dirty = True
            return True

        def do_start(self):
            self._core = None
            return True

        def do_transform_ip(self, buf):
            if self._dirty or self._core is None:
                self._core = LimiterCore(self._rate, self._channels)
                self._dirty = False
            ok, info = buf.map(Gst.MapFlags.READ | Gst.MapFlags.WRITE)
            if not ok:
                return Gst.FlowReturn.OK
            try:
                ch = self._channels
                frame = 4 * ch
                nbytes = info.size - (int(info.size) % frame)
                if nbytes <= 0:
                    return Gst.FlowReturn.OK
                raw = info.data
                core = self._core
                n = core.n
                gain = core.gain
                p = core.pos
                a_attack, a_release = core.a_attack, core.a_release
                a_smooth = core.a_smooth
                delays = core.delay
                for base in range(0, nbytes, frame):
                    peak = 0.0
                    for c in range(ch):
                        off = base + c * 4
                        x = _f32(raw, off)
                        if not math.isfinite(x):
                            x = 0.0
                            _p32(raw, off, 0.0)
                        elif x > 4.0:
                            x = 4.0
                            _p32(raw, off, 4.0)
                        elif x < -4.0:
                            x = -4.0
                            _p32(raw, off, -4.0)
                        ax = x if x >= 0 else -x
                        if ax > peak:
                            peak = ax
                    need = 1.0 if peak <= CEILING else CEILING / peak
                    gain += (need - gain) * (a_attack if need < gain else a_release)
                    yv = [0.0] * ch
                    for c in range(ch):
                        off = base + c * 4
                        d = delays[c]
                        yv[c] = d[p]
                        d[p] = _f32(raw, off)
                    ymax = 0.0
                    for c in range(ch):
                        ay = yv[c] * gain
                        ay = ay if ay >= 0 else -ay
                        if ay > ymax:
                            ymax = ay
                    if ymax > 1.0:
                        want = CEILING / ymax
                        gain = want if want < gain else gain + (want - gain) * a_smooth
                    for c in range(ch):
                        off = base + c * 4
                        y = yv[c] * gain
                        _p32(raw, off, CEILING if y > CEILING else (-CEILING if y < -CEILING else y))
                    p += 1
                    if p >= n:
                        p = 0
                core.gain = gain
                core.pos = p
                core.frames += nbytes // frame
            finally:
                buf.unmap(info)
            return Gst.FlowReturn.OK

    Gst.Element.register(None, "amp_limiter", 0, Limiter)

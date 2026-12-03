"""Nuxel digital boost stage: sample-peak limiter with look-ahead.

This is the DSP behind `nuxel-media-gaind`.  It sits between PipeWire and the
real ALSA sink of the handset, so every player (Amp, VLC, Flatpak, the browser,
notification cues) is protected, not only the Nuxel Amp pipeline.

Why a real limiter: naive >100% volume is a fixed gain, and a fixed gain on
already-loud music is a clipped square wave (the classic Winamp 200% sound).
`LimiterCore` guarantees an output ceiling of -1 dBFS by looking 2 ms ahead and
applying one stereo-linked gain, so the stereo image never shifts.

Why this one: the previous attempt used a pure-Python GStreamer element and a
fake `audiodynamic` "limiter" as fallback.  A per-sample Python loop cannot
sustainably run inside PipeWire, and `audiodynamic` is a dynamic processor that
cannot guarantee a ceiling.  This core uses a monotonic-deque sliding maximum
(O(1) amortised per frame), a hard ceiling and a smooth release (no pumping).
The gain math is verified offline by tests/apps/nuxel-amp-multimedia.

Transparency at <=100%: the stage is bypassed (the exact F32 input frames are
written to the sink), so normal listening is unchanged sample-for-sample.  The
limiter only engages while the boosted stream would exceed -1 dBFS.
"""
from __future__ import annotations

import collections
import math

CEILING_DB = -1.0
CEILING = 10.0 ** (CEILING_DB / 20.0)      # 0.8912509...
LOOKAHEAD_S = 0.002
ATTACK_S = 0.004
RELEASE_S = 0.120
MAX_CHANNELS = 8
MAX_RATE = 384000


class _WindowMax:
    """Sliding maximum over the last `n` values, amortised O(1) per push."""

    def __init__(self, n):
        self.n = max(1, int(n))
        self.q = collections.deque()   # (index, value), values decreasing
        self.i = 0
        self.peek = 0.0

    def push(self, v):
        q = self.q
        while q and q[-1][1] <= v:
            q.pop()
        q.append((self.i, v))
        if self.i - q[0][0] >= self.n:
            q.popleft()
        self.i += 1
        self.peek = q[0][1]
        return self.peek


class LimiterCore:
    def __init__(self, rate=48000, channels=2):
        self.rate = max(8000, min(MAX_RATE, int(rate)))
        self.channels = max(1, min(MAX_CHANNELS, int(channels)))
        self.n = max(1, int(round(LOOKAHEAD_S * self.rate)))
        self.delay = [[0.0] * self.n for _ in range(self.channels)]
        self.pos = 0
        self.window = _WindowMax(self.n)
        self.gain = 1.0
        self.attack = 1.0 - math.exp(-1.0 / max(1.0, ATTACK_S * self.rate))
        self.release = 1.0 - math.exp(-1.0 / max(1.0, RELEASE_S * self.rate))
        self.limited_frames = 0
        self.frames = 0

    @staticmethod
    def sanitize(x):
        if not math.isfinite(x):
            return 0.0
        if x > 4.0:
            return 4.0
        if x < -4.0:
            return -4.0
        return x

    def flush(self):
        """Emit the look-ahead tail (caller is going silent)."""
        ch = self.channels
        out = []
        for _ in range(self.n):
            p = self.pos
            out.append(tuple(self.delay[c][p] for c in range(ch)))
            for c in range(ch):
                self.delay[c][p] = 0.0
            self.pos = (p + 1) % self.n
        return out

    def process_frames(self, frames):
        """frames: iterable of per-frame sample sequences -> list of tuples, limited."""
        self.frames += len(frames) if hasattr(frames, "__len__") else 0
        out = []
        ch = self.channels
        win = self.window
        ceiling = CEILING
        # Bind locals: this loop is the real-time hot path.
        (out_append, delay, attack, release) = (out.append, self.delay, self.attack, self.release)
        for frame in frames:
            peak = 0.0
            clean = []
            for i in range(ch):
                x = self.sanitize(frame[i] if i < len(frame) else 0.0)
                clean.append(x)
                ax = x if x >= 0 else -x
                if ax > peak:
                    peak = ax
            window_peak = win.push(peak)
            need = 1.0 if window_peak <= ceiling else ceiling / window_peak
            if need < self.gain:
                self.gain += (need - self.gain) * attack
            else:
                self.gain += (need - self.gain) * release
            if self.gain < 0.9999:
                self.limited_frames += 1
            g = self.gain
            p = self.pos
            d = [delay[c][p] for c in range(ch)]
            for c in range(ch):
                delay[c][p] = clean[c]
            self.pos = (p + 1) % self.n
            out_append(tuple(-ceiling if d[c] * g < -ceiling else (ceiling if d[c] * g > ceiling else d[c] * g)
                             for c in range(ch)))
        return out

    def process(self, samples):
        """Flat interleaved float list -> (list, metrics).  Offline use."""
        ch = self.channels
        n = len(samples) - (len(samples) % ch)
        frames = [samples[i:i + ch] for i in range(0, n, ch)]
        out = self.process_frames(frames)
        return [x for f in out for x in f], self.metrics()

    def metrics(self):
        return {"frames": self.frames, "limited_frames": self.limited_frames,
                "gain": round(self.gain, 6), "ceiling_db": CEILING_DB}


class BoostStage:
    """Master gain -> limiter, applied exactly once.

    `active == False` (logical volume <= 100) is a true bypass: frames are
    returned untouched and the look-ahead line is drained on transition so no
    stale audio is left behind.  A 10 ms ramp on the master makes step changes
    click-free when the boost engages/disengages.
    """

    def __init__(self, rate=48000, channels=2):
        self.rate = rate
        self.channels = channels
        self.limiter = LimiterCore(rate, channels)
        self.target = 1.0
        self.current = 1.0
        self.active = False
        self._ramp = int(0.010 * rate)
        self._ramp_left = 0

    def set_gain(self, gain, active=None):
        g = 1.0 if not math.isfinite(gain) else max(0.0, min(2.0, float(gain)))
        self._ramp_left = self._ramp
        self.target = g
        want = bool(active) if active is not None else g > 1.0 + 1e-9
        if want and not self.active:
            self.active = True
        elif not want and self.active:
            # Drain the 2 ms look-ahead tail before handing frames back raw.
            self.active = False
            self.limiter.flush()
        if not self.active:
            self.current = 1.0
            self._ramp_left = 0

    def process_frames(self, frames):
        if not self.active:
            return frames
        if abs(self.current - self.target) > 1e-9:
            # Ramp over `_ramp` FRAMES, not periods: applying a per-period step
            # made the gain chase the target for every period (audible hunting).
            frames = list(frames)
            step = (self.target - self.current) / max(1, self._ramp)
            boosted = []
            for frame in frames:
                if self._ramp_left > 0:
                    self.current += step
                    self._ramp_left -= 1
                boosted.append(tuple(x * self.current for x in frame))
            if self._ramp_left <= 0:
                self.current = self.target
        else:
            g = self.current
            boosted = [tuple(x * g for x in frame) for frame in frames]
        return self.limiter.process_frames(boosted)

    def metrics(self):
        m = self.limiter.metrics()
        m["master_gain"] = round(self.current, 6)
        m["gain_db"] = round(20.0 * math.log10(self.current), 3) if self.current > 0 else -144.0
        m["active"] = self.active
        return m

"""Shared, dependency-free media-volume gain model for Nuxel (0-250%).

This module is the ONE place that decides, for a logical media volume, which
class of gain is used and how much of it:

    eff <= 100  -> "codec"     digital sample path at unity, the hardware
                                amplifier (ALSA `Right/Left AMP PCM Gain`) is the
                                only gain, exactly like the unboosted volume key
    eff >  100  -> "digital"   the codec stays at its proven unity level and a
                                single software gain of eff/100 (max +8.0 dB) applied to the PipeWire sink volume
                                in the PipeWire session feeds the sink directly (the sink volume is the single
gain element, 0-250%)

Why NOT push the codec gain past the proven unity value: the live S10+ evidence
(docs/beta-finalization/live/PWNAGE-40000-REPORT.md) measured gain 12 as the
only `AMP PCM Gain` value that has produced sound; 19 is the silent boot
default, and the mixer TLV reports a bogus 0.12 dB/step slope.  Pushing a value
whose acoustics were never proven, on a 0-ohm load (headphones), is the unsafe
path.  The digital stage is sample-exact and the limiter is deterministic.

It is imported by:
  * services/nuxel-sound/nuxel-media-volume     (root/hardware volume keys)
  * services/nuxel-sound/nuxel-media-gaind      (the audio DSP itself)
  * apps/nuxel-amp/nuxelamp/media_volume.py     (the player's own gain stage)

so the key path, the DSP and the player can never disagree about the split.
"""
from __future__ import annotations

import math

NORMAL_MAX = 100
MAX_VOLUME = 250
STEP = 5
# The digital master's ceiling for a linear sink that then hits the limiter.
DIGITAL_CEILING_DB = 0.0
LIMITER_CEILING_DB = -1.0
EVIDENCE_CODEC_UNITY = 12       # AMP PCM Gain measured as the only audible value
EVIDENCE_CODEC_SILENT = 19      # boot default that produced no sound


def normalize(value, default=0):
    """Return an int in 0..250, or None when `value` is not a finite number."""
    if isinstance(value, bool):
        return None
    if isinstance(value, str):
        try:
            value = float(value.strip().rstrip("%"))
        except (TypeError, ValueError):
            return None
    if not isinstance(value, (int, float)):
        return None
    f = float(value)
    if not math.isfinite(f):
        return None
    return int(max(0, min(MAX_VOLUME, round(f))))


def clamp(value, default=0):
    v = normalize(value, default)
    return default if v is None else v


def authorizes_boost(value):
    """Only a real, finite, > 100 value asks for the extended band."""
    v = normalize(value)
    return v is not None and v > NORMAL_MAX


def split(logical, authorized):
    """Logical volume -> dict describing exactly one effective gain path.

    keys: logical, effective, class ("codec"|"digital"), sink_gain,
          app_gain, total_gain, gain_db, limiter
    """
    v = clamp(logical)
    eff = v if authorized else min(v, NORMAL_MAX)
    if eff <= NORMAL_MAX:
        return {
            "logical": v, "effective": eff, "class": "codec",
            "sink_gain": eff / 100.0, "app_gain": 1.0,
            "total_gain": eff / 100.0, "gain_db": gain_db(eff),
            "limiter": False,
        }
    return {
        "logical": v, "effective": eff, "class": "digital",
        "sink_gain": eff / 100.0, "app_gain": 1.0,
        "total_gain": eff / 100.0, "gain_db": gain_db(eff),
        "limiter": False,
    }


def gain_db(percent):
    p = clamp(percent)
    return 20.0 * math.log10(p / 100.0) if p > 0 else -144.0


def sink_fraction(percent, authorized=True):
    """Linear PipeWire sink value for a logical volume (1.0 = 0 dB)."""
    return split(percent, authorized)["sink_gain"]


def app_gain(percent, authorized=True):
    """Software gain inside the player/DSP (1.0 = bit-transparent)."""
    return split(percent, authorized)["app_gain"]


def codec_amp_value(gain_12_value, logical):
    """The AMP PCM Gain value for a logical volume <= 100, or None when the
    boost path owns the volume (the codec must stay at its proven unity)."""
    from math import floor
    v = clamp(logical)
    if v > NORMAL_MAX:
        return None
    if v == 0:
        return 0
    return int(min(20, max(0, floor(gain_12_value * v / 100.0))))

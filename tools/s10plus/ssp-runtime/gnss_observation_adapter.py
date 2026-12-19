#!/usr/bin/env python3
"""Normalization adapter: Broadcom MEIF observations -> native SPP solver.

This module is the *contract* between the recovered Broadcom MEIF measurement
stream (``meif_codec.py``, which decodes the compact batching blobs) and the
native single-point-positioning engine (``gnss_navigation.py``).

It exists to make the epistemic boundary explicit and enforceable:

* The solver requires an ABSOLUTE pseudorange in metres, a receiver time
  (GPS week + seconds-of-week), and a per-satellite broadcast ephemeris.
* The compact MEIF measurement stream carries a 17-bit RESIDUAL and a
  24-bit code-phase/doppler word — these are NOT absolute pseudoranges.  They
  are phase deltas referenced to an unknown epoch and must never be passed to
  the solver as ranges.
* Therefore this adapter refuses (raises ``MeasurementNotAbsoluteError``)
  unless it is handed a *complete, reconstructed* absolute observation.

This is not a guessed decoder: it is a validated gate that says exactly what
the normal continuous-measurement path must still produce before a genuine
position can be computed.  No fabricated time, unit, or ephemeris passes.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, fields
from typing import Dict, List, Optional, Tuple

GPS_WEEK_SECONDS = 604800.0
# Conservative initial GPS LNAV gate: nominal four-hour fit interval.
# Wider fit intervals need explicit decoded/validated fit metadata.
MAX_EPHEMERIS_AGE_S = 7200.0

from gnss_navigation import (
    C_LIGHT,
    Observation,
    GpsEphemeris,
    FixResult,
    SolveConfig,
    solve_spp,
)


class MeasurementNotAbsoluteError(ValueError):
    """Raised when a compact/residual measurement is mistaken for a range."""


# ---------------------------------------------------------------------------
# Normalized observation (the contract the normal MEIF path must satisfy)
# ---------------------------------------------------------------------------
@dataclass
class NormalizedObservation:
    """One satellite observation with an ABSOLUTE, reconstructible pseudorange.

    Every field is independently range-checked; the adapter does not trust a
    caller that merely asserts a value is "absolute".  ``pseudorange_m`` must
    be a finite, physical pseudorange (roughly 19e6..40e6 m for GPS MEO), and
    ``gps_week``/``tow`` must be a plausible GPS time (full integer week >= 800, tow in
    [0, 604800)). Absolute time freshness must be checked by the live producer.
    """
    prn: int
    pseudorange_m: float
    gps_week: int
    tow: float
    # optional per-observation quality metadata, all independently bounded
    snr: Optional[float] = None
    carrier_doppler_hz: Optional[float] = None

    def validate(self) -> None:
        if type(self.prn) is not int or not (1 <= self.prn <= 32):
            raise ValueError("PRN out of range: %r" % (self.prn,))
        if not math.isfinite(self.pseudorange_m):
            raise ValueError("non-finite pseudorange")
        # GPS MEO pseudorange in metres: satellite altitude ~20,200 km plus
        # receiver clock/atmosphere; a generous physical envelope is ~18e6..42e6.
        if not (18.0e6 < self.pseudorange_m < 42.0e6):
            raise MeasurementNotAbsoluteError(
                "pseudorange %.3f m is outside the physical GPS range envelope; "
                "a compact residual/code-phase word is not an absolute range"
                % (self.pseudorange_m,))
        if not valid_gps_time(self.gps_week, self.tow):
            raise ValueError("invalid full GPS week or seconds-of-week")
        if self.snr is not None and not (math.isfinite(self.snr) and 0.0 <= self.snr <= 70.0):
            raise ValueError("SNR implausible: %r" % (self.snr,))
        if self.carrier_doppler_hz is not None and not (
                math.isfinite(self.carrier_doppler_hz) and abs(self.carrier_doppler_hz) <= 20000.0):
            raise ValueError("Doppler implausible: %r" % (self.carrier_doppler_hz,))


@dataclass
class NormalizedEpoch:
    """A set of normalized observations at one receiver epoch.

    ``tow`` is the receiver time (seconds of the GPS week); it must be
    coherent for all observations.  ``ephemerides`` holds the broadcast
    ephemeris per PRN (its ``toe``/``toc`` are used for satellite position and
    clock)."""
    gps_week: int
    tow: float
    observations: List[NormalizedObservation] = field(default_factory=list)
    ephemerides: Dict[int, GpsEphemeris] = field(default_factory=dict)

    def to_solver_inputs(self) -> Tuple[List[Observation], Dict[int, GpsEphemeris], float]:
        if not valid_gps_time(self.gps_week, self.tow):
            raise ValueError("invalid normalized epoch time")
        seen = set()
        for o in self.observations:
            o.validate()
            if o.prn in seen:
                raise ValueError("duplicate GPS PRN in one epoch: %d" % o.prn)
            seen.add(o.prn)
            if o.gps_week != self.gps_week or abs(o.tow - self.tow) > 1e-6:
                raise ValueError("observation is from a different receiver epoch")
        # Require explicit full-week provenance at this boundary. Do not silently
        # substitute the observation week for missing/stale navigation data.
        for prn, eph in self.ephemerides.items():
            if (type(prn) is not int or not 1 <= prn <= 32 or
                    type(eph.prn) is not int or eph.prn != prn or
                    type(eph.health) is not int or eph.health != 0 or
                    not eph.valid() or not valid_gps_time(eph.week, eph.toe) or
                    not valid_gps_time(eph.week, eph.toc) or
                    not all(math.isfinite(getattr(eph, f.name))
                            for f in fields(eph) if f.name not in ("week", "health"))):
                raise ValueError("invalid, unhealthy or unidentified ephemeris for PRN %r" % prn)
            age = ((self.gps_week - eph.week) * GPS_WEEK_SECONDS +
                   self.tow - eph.toe)
            if abs(age) > MAX_EPHEMERIS_AGE_S:
                raise ValueError("ephemeris outside conservative fit interval for PRN %d" % prn)
        if not seen.issubset(self.ephemerides):
            raise ValueError("missing ephemeris for normalized observation")
        obs = [Observation(prn=o.prn, pseudorange_m=o.pseudorange_m, snr=o.snr)
               for o in self.observations]
        return obs, dict(self.ephemerides), self.tow

    def solve(self, config: Optional[SolveConfig] = None,
              approx_ecef: Optional[Tuple[float, float, float]] = None) -> FixResult:
        obs, ephs, tow = self.to_solver_inputs()
        return solve_spp(obs, ephs, tow, config=config, approx_ecef=approx_ecef)


# ---------------------------------------------------------------------------
# Rejection of the compact measurement path (the thing that is NOT a range)
# ---------------------------------------------------------------------------
def reject_compact_measurement(
    residual_17bit: int,
    code_phase: Optional[int] = None,
) -> None:
    """Explicitly reject the compact batching fields as non-absolute.

    The recovered compact decoder (``meif_codec.py`` DecodeGnssBlob) yields a
    17-bit residual and a 24-bit code-phase/doppler word.  A phase delta is not
    an absolute pseudorange: it lacks the integer code-phase ambiguity (the
    "chips" / milliseconds count) and the receiver-clock reconstruction.  Any
    caller that would feed these into the SPP solver is stopped here so that no
    fake position results.
    """
    raise MeasurementNotAbsoluteError(
        "compact measurement residual (%d) / code-phase (%r) are phase deltas, "
        "not absolute pseudoranges; the full-range normal MEIF measurement and "
        "the receiver transmit-time/clock reconstruction are required before a "
        "position can be computed" % (residual_17bit, code_phase)
    )


# ---------------------------------------------------------------------------
# Validation helpers for the normal-path fields the decoder must still produce
# ---------------------------------------------------------------------------
def valid_gps_time(gps_week: int, tow: float) -> bool:
    return (type(gps_week) is int and gps_week >= 800 and
            math.isfinite(tow) and 0.0 <= tow < GPS_WEEK_SECONDS)


def plausible_absolute_pseudorange_m(p_m: float) -> bool:
    return math.isfinite(p_m) and 18.0e6 < p_m < 42.0e6


def pseudorange_from_transmit_receive_times(
    t_tx_gps: float,      # satellite transmit time, seconds of GPS week
    t_rx_gps: float,      # receiver receive time, seconds of GPS week
) -> float:
    """Reconstruct an absolute pseudorange from transmit/receive GPS times.

    Receiver clock bias is part of a pseudorange and can be estimated by SPP;
    perfect receiver time is not required. The transmit time and integer-code
    ambiguity must nevertheless be resolved and both timestamps must refer to
    the same physical observation. This is not a shortcut around that decode.
    Adjacent-week rollover is supported for seconds-of-week inputs.
    """
    if not all(math.isfinite(t) and 0.0 <= t < GPS_WEEK_SECONDS
               for t in (t_tx_gps, t_rx_gps)):
        raise ValueError("invalid transmit/receive seconds-of-week")
    dt = t_rx_gps - t_tx_gps
    if dt < -GPS_WEEK_SECONDS / 2:
        dt += GPS_WEEK_SECONDS
    if not (0.05 < dt < 0.20):   # MEO range is ~19,000..25,500 km => 63..85 ms
        raise ValueError("transmit/receive time delta %.6f s outside MEO range" % dt)
    return dt * C_LIGHT




# ---------------------------------------------------------------------------
# Normal MEIF 0x000b bridge (structural only)
# ---------------------------------------------------------------------------
LOCKOUT_SECONDS = 0.080  # nominal GPS MEO light time 63..85 ms


def reconstruct_absolute_pseudorange_m(
    *,
    receiver_time_s,
    satellite_transmit_time_s,
    integer_code_phase_ms,
    expected_min_m: float = 18.0e6,
    expected_max_m: float = 42.0e6,
) -> float:
    """Combine absolute epoch and integer code phase into one pseudorange.

    All three inputs must already be verified from the receiver's normal
    measurement path.  This function deliberately refuses missing/unknown
    provenance: it cannot turn a compact 17-bit residual into a range.
    """
    if not all(math.isfinite(float(x)) for x in
               (receiver_time_s, satellite_transmit_time_s, integer_code_phase_ms)):
        raise ValueError("non-finite pseudorange reconstruction input")
    dt = float(receiver_time_s) - float(satellite_transmit_time_s)
    if not (0.0 < dt < 0.5):
        raise ValueError("receive/transmit time delta outside physical envelope")
    # integer_code_phase_ms is the whole-millisecond code-phase ambiguity;
    # the sub-ms word is carried in satellite_transmit_time_s.
    p = (dt * 1000.0 + float(integer_code_phase_ms)) * 1e-3 * C_LIGHT
    if not plausible_absolute_pseudorange_m(p):
        raise MeasurementNotAbsoluteError(
            "reconstructed pseudorange %.3f m outside physical range" % p)
    return p


def normal_meif_raw_to_struct(raw_message):
    """Return a diagnostic summary of a bounded 0x000b parser result.

    This is intentionally not a solver observation: clock/week/ambiguity and
    ephemeris provenance are still required before ``NormalizedObservation``
    may be constructed.
    """
    return {
        "message_id": 0x000B,
        "declared_length": getattr(raw_message, "declared_length", None),
        "sequence": getattr(raw_message, "sequence", None),
        "completion_word": getattr(raw_message, "completion_word", None),
        "receiver_time_raw": getattr(raw_message, "receiver_time_raw", None),
        "blocks": len(getattr(raw_message, "blocks", ()) or ()),
        "satellites": sum(len(getattr(b, "satellites", ()) or ())
                          for b in (getattr(raw_message, "blocks", ()) or ())),
        "absolute_fields_resolved": False,
    }

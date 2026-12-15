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
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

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
    ``gps_week``/``tow`` must be a plausible GPS time (week 800..2600, tow in
    [0, 604800)).
    """
    prn: int
    pseudorange_m: float
    gps_week: int
    tow: float
    # optional per-observation quality metadata, all independently bounded
    snr: Optional[float] = None
    carrier_doppler_hz: Optional[float] = None

    def validate(self) -> None:
        if not (1 <= self.prn <= 64):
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
        if not (800 <= self.gps_week <= 2600):
            raise ValueError("GPS week implausible: %d" % (self.gps_week,))
        if not (0.0 <= self.tow < 604800.0):
            raise ValueError("GPS seconds-of-week out of range: %r" % (self.tow,))
        if self.snr is not None and (self.snr < 0.0 or self.snr > 70.0):
            raise ValueError("SNR implausible: %r" % (self.snr,))
        if self.carrier_doppler_hz is not None and abs(self.carrier_doppler_hz) > 20000.0:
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
        for o in self.observations:
            o.validate()
        for prn, eph in self.ephemerides.items():
            if not eph.valid():
                raise ValueError("invalid ephemeris for PRN %d" % prn)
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
    return 800 <= gps_week <= 2600 and 0.0 <= tow < 604800.0


def plausible_absolute_pseudorange_m(p_m: float) -> bool:
    return math.isfinite(p_m) and 18.0e6 < p_m < 42.0e6


def pseudorange_from_transmit_receive_times(
    t_tx_gps: float,      # satellite transmit time, seconds of GPS week
    t_rx_gps: float,      # receiver receive time, seconds of GPS week
) -> float:
    """Reconstruct an absolute pseudorange from transmit/receive GPS times.

    This is a *valid* reconstruction (range = c * (t_rx - t_tx)) but it requires
    the receiver already knows its own time to sub-nanosecond accuracy, which
    consumer receivers do not have before a fix.  It is provided only to make
    the requirement explicit and is NOT a shortcut around the normal MEIF
    absolute-range word.
    """
    dt = t_rx_gps - t_tx_gps
    if not (0.05 < dt < 0.20):   # MEO range is ~19,000..25,500 km => 63..85 ms
        raise ValueError("transmit/receive time delta %.6f s outside MEO range" % dt)
    return dt * C_LIGHT



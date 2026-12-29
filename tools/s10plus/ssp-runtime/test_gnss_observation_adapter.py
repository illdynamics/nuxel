#!/usr/bin/env python3
"""Deterministic tests for the MEIF -> SPP normalization adapter.

These tests prove the epistemic gate: compact/residual measurements are refused
as absolute ranges, physically implausible values are rejected, and a validly
normalized epoch flows through to the solver with no fake data.
"""
from __future__ import annotations

import math
import unittest
from dataclasses import replace

from gnss_navigation import GpsEphemeris, SolveConfig, geodetic_to_ecef, ecef_to_geodetic
from gnss_observation_adapter import (
    MeasurementNotAbsoluteError,
    NormalizedEpoch,
    NormalizedObservation,
    plausible_absolute_pseudorange_m,
    reject_compact_measurement,
    valid_gps_time,
    pseudorange_from_transmit_receive_times,
)


def _eph(prn: int) -> GpsEphemeris:
    return GpsEphemeris(
        prn=prn, toc=432000.0, af0=1e-4, af1=0.0, af2=0.0, iode=1.0,
        crs=0.0, delta_n=0.0, m0=0.0, cuc=0.0, e=0.01, cus=0.0,
        sqrt_a=5153.0, toe=432000.0, cic=0.0, omega0=0.0, cis=0.0,
        i0=0.96, crc=0.0, omega=0.0, omega_dot=0.0, idot=0.0, tgd=0.0, week=2448,
    )


class ValidationTests(unittest.TestCase):
    def test_rejects_compact_residual(self):
        with self.assertRaises(MeasurementNotAbsoluteError):
            reject_compact_measurement(12345, code_phase=0x1234)

    def test_rejects_invalid_prn(self):
        o = NormalizedObservation(prn=0, pseudorange_m=24e6, gps_week=2448, tow=432000.0)
        with self.assertRaises(ValueError):
            o.validate()

    def test_rejects_implausible_range(self):
        o = NormalizedObservation(prn=1, pseudorange_m=1000.0, gps_week=2448, tow=432000.0)
        with self.assertRaises(MeasurementNotAbsoluteError):
            o.validate()

    def test_rejects_bad_time(self):
        o = NormalizedObservation(prn=1, pseudorange_m=24e6, gps_week=10, tow=432000.0)
        with self.assertRaises(ValueError):
            o.validate()

    def test_plausible_range_helper(self):
        self.assertTrue(plausible_absolute_pseudorange_m(24e6))
        self.assertFalse(plausible_absolute_pseudorange_m(1000.0))
        self.assertFalse(plausible_absolute_pseudorange_m(float("nan")))

    def test_valid_gps_time_helper(self):
        self.assertTrue(valid_gps_time(2448, 432000.0))
        self.assertFalse(valid_gps_time(0, 0.0))
        self.assertFalse(valid_gps_time(2448, 604800.0))


class EpochFlowTests(unittest.TestCase):
    def test_valid_epoch_routes_to_solver(self):
        eph = _eph(1)
        o = NormalizedObservation(prn=1, pseudorange_m=24327214.077,
                                  gps_week=2448, tow=432000.0, snr=45.0)
        epoch = NormalizedEpoch(gps_week=2448, tow=432000.0,
                                observations=[o], ephemerides={1: eph})
        obs, ephs, tow = epoch.to_solver_inputs()
        self.assertEqual(len(obs), 1)
        self.assertEqual(obs[0].pseudorange_m, 24327214.077)
        self.assertEqual(tow, 432000.0)

    def test_invalid_ephemeris_rejected(self):
        eph = GpsEphemeris(prn=1, toc=0, af0=0, af1=0, af2=0, iode=0,
                           crs=0, delta_n=0, m0=0, cuc=0, e=0, cus=0,
                           sqrt_a=0, toe=0, cic=0, omega0=0, cis=0, i0=0,
                           crc=0, omega=0, omega_dot=0, idot=0, tgd=0)
        o = NormalizedObservation(prn=1, pseudorange_m=24e6, gps_week=2448, tow=432000.0)
        epoch = NormalizedEpoch(gps_week=2448, tow=432000.0,
                                observations=[o], ephemerides={1: eph})
        with self.assertRaises(ValueError):
            epoch.to_solver_inputs()


class EndToEndTests(unittest.TestCase):
    def test_normalized_epoch_solve_routes(self):
        """The adapter's solve() routes a normalized epoch into the solver and
        returns a FixResult (validity depends on the provided geometry, which
        is exercised in the solver's own tests)."""
        ephs = {i: _eph(i) for i in range(1, 5)}
        obs = [
            NormalizedObservation(prn=1, pseudorange_m=24327214.077, gps_week=2448, tow=432000.0),
            NormalizedObservation(prn=2, pseudorange_m=22044541.768, gps_week=2448, tow=432000.0),
            NormalizedObservation(prn=3, pseudorange_m=21440574.555, gps_week=2448, tow=432000.0),
            NormalizedObservation(prn=4, pseudorange_m=24047296.449, gps_week=2448, tow=432000.0),
        ]
        epoch = NormalizedEpoch(gps_week=2448, tow=432000.0, observations=obs, ephemerides=ephs)
        result = epoch.solve()
        self.assertIsInstance(result.valid, bool)
        # routing succeeded and produced a FixResult; validity/n_sat depend on
        # the (here deliberately simple) ephemeris geometry
        self.assertLessEqual(result.n_sat, 4)


class StrictEpochTests(unittest.TestCase):
    def setUp(self):
        self.obs = NormalizedObservation(1, 24e6, 2448, 432000.0)
        self.eph = _eph(1)

    def inputs(self, obs=None, eph=None, week=2448, tow=432000.0):
        return NormalizedEpoch(week, tow, [self.obs] if obs is None else obs,
                               {1: self.eph} if eph is None else eph).to_solver_inputs()

    def test_epoch_mismatch_and_duplicate_rejected(self):
        for observations in ([self.obs, self.obs],
                             [replace(self.obs, tow=432001.0)],
                             [replace(self.obs, gps_week=2449)]):
            with self.subTest(observations=observations), self.assertRaises(ValueError):
                self.inputs(obs=observations)
        with self.assertRaises(ValueError):
            self.inputs(week=2448.5)

    def test_invalid_observation_metadata(self):
        for bad in (replace(self.obs, prn=33), replace(self.obs, prn=True),
                    replace(self.obs, snr=float("nan")),
                    replace(self.obs, carrier_doppler_hz=float("nan"))):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                bad.validate()

    def test_invalid_ephemeris_metadata(self):
        for bad in (replace(self.eph, prn=2), replace(self.eph, health=1),
                    replace(self.eph, week=None), replace(self.eph, week=2447),
                    replace(self.eph, toe=400000.0), replace(self.eph, omega=float("nan"))):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.inputs(eph={1: bad})
        with self.assertRaises(ValueError):
            self.inputs(eph={})

    def test_week_rollover_age_and_range(self):
        self.inputs(obs=[replace(self.obs, gps_week=2449, tow=10.0)],
                    eph={1: replace(self.eph, toe=604790.0, toc=604790.0)},
                    week=2449, tow=10.0)
        self.assertAlmostEqual(
            pseudorange_from_transmit_receive_times(604799.95, 0.03),
            0.08 * 299792458.0, delta=0.1)


if __name__ == "__main__":
    unittest.main(verbosity=2)

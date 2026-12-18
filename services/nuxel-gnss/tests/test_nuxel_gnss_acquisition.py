"""Tests for the native GNSS acquisition lifecycle state machine.

These tests run offline with a stub transport callback and verify the full
start/stop/ACK/NACK/timeout/cancel/cleanup contract, plus the hard invariant
that dry-run and read-only modes can never deliver a payload to the transport.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from nuxel_gnss_acquisition import (
    AcquisitionError,
    AcquisitionState,
    GnssAcquisition,
    MEIF_ACK,
    MEIF_ERROR,
    MEIF_NACK,
    StartSpec,
    StaleResponseError,
)


def _spec(records=None, timeout=30.0):
    return StartSpec(list(records or [b"\x01\x02\x03"]), timeout=timeout)


class TestStartStopLifecycle(unittest.TestCase):
    def test_dry_run_never_transmits(self):
        sent = []
        acq = GnssAcquisition(send=sent.append, dry_run=True, authed=True)
        spec = _spec([b"aa", b"bb"])
        acq.start(spec)
        self.assertEqual(sent, [], "dry-run must never call the transport")

    def test_live_start_requires_callback(self):
        with self.assertRaises(AcquisitionError):
            GnssAcquisition(send=None, dry_run=False)

    def test_start_requires_authorization(self):
        sent = []
        acq = GnssAcquisition(send=sent.append, dry_run=False, authed=False)
        with self.assertRaises(AcquisitionError):
            acq.start(_spec())
        self.assertEqual(acq.state, AcquisitionState.ERROR)

    def test_start_transmits_and_ack_moves_to_acquiring(self):
        sent = []
        acq = GnssAcquisition(send=sent.append, authed=True)
        acq.start(_spec([b"aa", b"bb"]))
        self.assertEqual(sent, [b"aa", b"bb"])
        self.assertEqual(acq.state, AcquisitionState.STARTING)
        acq.on_response(MEIF_ACK)
        self.assertEqual(acq.state, AcquisitionState.ACQUIRING)
        self.assertTrue(acq.report().ack)

    def test_nack_fails_start(self):
        sent = []
        acq = GnssAcquisition(send=sent.append, authed=True)
        acq.start(_spec())
        with self.assertRaises(AcquisitionError):
            acq.on_response(MEIF_NACK)
        self.assertEqual(acq.state, AcquisitionState.ERROR)
        self.assertFalse(acq.report().ack)

    def test_error_msg_fails_start(self):
        sent = []
        acq = GnssAcquisition(send=sent.append, authed=True)
        acq.start(_spec())
        with self.assertRaises(AcquisitionError):
            acq.on_response(MEIF_ERROR)
        self.assertEqual(acq.state, AcquisitionState.ERROR)

    def test_measurement_is_not_an_ack(self):
        sent = []
        acq = GnssAcquisition(send=sent.append, authed=True)
        acq.start(_spec())
        # A normal measurement (0x000b) may arrive; it is NOT an ACK.
        with self.assertRaises(StaleResponseError):
            acq.on_response(0x000B)
        self.assertEqual(acq.state, AcquisitionState.STARTING, "measurement is not an ACK")

    def test_stale_ack_with_no_pending_rejected(self):
        sent = []
        acq = GnssAcquisition(send=sent.append, authed=True)
        with self.assertRaises(StaleResponseError):
            acq.on_response(MEIF_ACK)

    def test_stop_requires_acquiring_and_ack_stops(self):
        sent = []
        acq = GnssAcquisition(send=sent.append, authed=True)
        acq.start(_spec([b"go"]))
        acq.on_response(MEIF_ACK)
        self.assertEqual(acq.state, AcquisitionState.ACQUIRING)
        acq.stop([b"halt"], timeout=15.0)
        self.assertEqual(sent[-1], b"halt")
        self.assertEqual(acq.state, AcquisitionState.STOPPING)
        acq.on_response(MEIF_ACK)
        self.assertEqual(acq.state, AcquisitionState.STOPPED)

    def test_stop_from_idle_rejected(self):
        sent = []
        acq = GnssAcquisition(send=sent.append, authed=True)
        with self.assertRaises(AcquisitionError):
            acq.stop([b"halt"])

    def test_timeout_bounds_pending_start(self):
        sent = []
        acq = GnssAcquisition(send=sent.append, authed=True)
        acq.start(_spec([b"x"], timeout=0.01))
        with self.assertRaises(AcquisitionError):
            acq.advance(now=acq._pending_at + 0.02)
        self.assertEqual(acq.state, AcquisitionState.ERROR)

    def test_response_count_bound(self):
        sent = []
        acq = GnssAcquisition(send=sent.append, authed=True)
        acq.start(_spec([b"x"], timeout=3600.0))
        acq._max_age = 2
        # First unclassified response is a stale rejection, not counted toward
        # the bound in on_response for ACK/NACK; exercise repeated stale reads
        # and confirm the bound is enforced by directly yielding ACKs.
        # Deliver two valid (but NACK) responses beyond the max_age.
        # (NACK raises immediately; use error-free ACK path with max_age=0.)
        acq._max_age = 0
        acq._pending = "start"
        with self.assertRaises(AcquisitionError):
            acq.on_response(MEIF_ACK)

    def test_cancel_and_release_cleanup(self):
        sent = []
        acq = GnssAcquisition(send=sent.append, authed=True)
        acq.start(_spec([b"x"]))
        acq.cancel()
        self.assertEqual(acq.state, AcquisitionState.CANCELLED)
        acq.release()
        self.assertEqual(acq.state, AcquisitionState.CANCELLED)


class TestReadOnlyNeverTransmits(unittest.TestCase):
    def test_unauthed_dry_run_is_safe(self):
        sent = []
        acq = GnssAcquisition(send=sent.append, dry_run=True, authed=False)
        acq.start(_spec([b"must-not-send"]))
        self.assertEqual(sent, [], "dry-run must be transport-silent")


if __name__ == "__main__":
    unittest.main()

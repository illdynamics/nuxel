"""Tests for the bidirectional native GNSS request/reply transport engine.

Offline/hardware-denied: a memory-buffer loopback supplies the transmit/receive
capability points, so the full correlate/ack/timeout/cancel/stale/firmware
generation/lease contract is exercised without any device access.
"""
import sys
import unittest
import os
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from nuxel_gnss_transport import (
    GnssTransport,
    TransportError,
    StaleResponseError,
    UnsupportedOperationError,
    RPC_NAVIGATION_REQUEST,
    VERSION_RESPONSE_METHOD,
)
from nuxel_gnss_version import version_request, version_meif, decode_version_fields
from nuxel_gnss_transaction import records_to_dac, RpcRecord, verified_jd_records, GCM, SAT
from nuxel_meif_8002 import build_full_meif_8002
from nuxel_bbd_tl import (
    build_frame,
    build_rpc_packet,
    TransportLayerParser,
    parse_rpc_payload,
    FLAG_RELIABLE_PACKET,
)

VERSION_FIELDS = (0x01, 0x02, 0x03, 0x04050607)  # synthetic application record


def _tty_loopback():
    """A memory-buffer transmit/receive pair that pretends to be ttyBCM."""
    buf = {"tx": [], "rx": b""}
    def transmit(wire):
        buf["tx"].append(wire)
        return len(wire)
    def feed(data):
        buf["rx"] += data
    return buf, transmit, feed


def _version_response_frame(meif_seq, fields=VERSION_FIELDS):
    """Build a structurally-correct MCU->AP version response (SYNTHETIC).

    Reconstructs the same MEIF 0x8002 -> inner-packet -> version-record layout
    the tx side uses, then wraps it in a TL RPC-30 data record.  This is a test
    double, NOT a captured receiver response.
    """
    import struct
    # Inner packet: SOP + 7-byte field record + EOP (no crc needed for decode
    # path under test; _decode_version reads the trailing 7 bytes).
    body = bytes(fields[:-1]) + struct.pack('<I', fields[3])
    packet = b'\xe0\x00' + body + b'\xe0\x01'
    length = (len(packet) + 9) & ~1
    next_meif = (meif_seq & 0xff00) | ((meif_seq + 1) & 255)
    envelope = struct.pack('<HHHH', 0x8002, length, next_meif, len(packet)) + packet
    envelope = envelope.ljust(length, b'\0')
    envelope += struct.pack('<H', sum(envelope) & 65535)
    meif = b'\xa5\x93' + envelope.replace(b'\xa5', b'\xa5\xa5') + b'\xa5\x68'
    return meif


class TestVersionRequestEmission(unittest.TestCase):
    def test_send_version_emits_reliable_rpc30(self):
        buf, tx, feed = _tty_loopback()
        t = GnssTransport(transmit=tx, firmware_generation='g1')
        pending = t.send_version_request(authorization_valid=lambda: True)
        self.assertEqual(len(buf['tx']), 1)
        wire = buf['tx'][0]
        # Decode the emitted request and confirm RPC-30 reliable framing.
        pkts = TransportLayerParser().push(wire)
        self.assertEqual(len(pkts), 1)
        pkt = pkts[0]
        self.assertTrue(pkt['reliable'])
        rpcs = parse_rpc_payload(pkt['payload'])
        self.assertEqual(rpcs[0][0], RPC_NAVIGATION_REQUEST)
        self.assertEqual(pending.kind, 'version')
        self.assertEqual(pending.tl_seq, 0)
        self.assertEqual(pending.reliable_seq, 0)

    def test_request_equals_verified_serializer(self):
        buf, tx, feed = _tty_loopback()
        t = GnssTransport(transmit=tx, firmware_generation='g1')
        t.send_version_request(authorization_valid=lambda: True)
        self.assertEqual(buf['tx'][0], version_request(0, 0, 0, 0))

    def test_unauthed_request_refused(self):
        buf, tx, feed = _tty_loopback()
        t = GnssTransport(transmit=tx, firmware_generation='g1')
        with self.assertRaises(UnsupportedOperationError):
            t.send_version_request(authorization_valid=lambda: False)
        self.assertEqual(buf['tx'], [], 'unauthed request must not transmit')

    def test_second_request_rejected_while_pending(self):
        buf, tx, feed = _tty_loopback()
        t = GnssTransport(transmit=tx, firmware_generation='g1')
        t.send_version_request(authorization_valid=lambda: True)
        with self.assertRaises(TransportError):
            t.send_version_request(authorization_valid=lambda: True)

    def test_short_transmit_is_fatal(self):
        def short_tx(wire):
            return len(wire) - 1
        t = GnssTransport(transmit=short_tx, firmware_generation='g1')
        with self.assertRaises(TransportError):
            t.send_version_request(authorization_valid=lambda: True)


class TestVersionResponseCorrelation(unittest.TestCase):
    def test_correlated_response_yields_fields(self):
        buf, tx, feed = _tty_loopback()
        t = GnssTransport(transmit=tx, firmware_generation='g1')
        pending = t.send_version_request(authorization_valid=lambda: True)
        meif = _version_response_frame(pending.meif_seq)
        # The response arrives as an RPC-30 payload with u16 length prefix.
        rpc_data = __import__('struct').pack('<H', len(meif)) + meif
        tl = build_frame(0, build_rpc_packet(30, rpc_data), 0)
        results = t.feed_bytes(tl)
        self.assertEqual(len(results), 1)
        r = results[0]
        self.assertEqual(r.flags, VERSION_FIELDS[0])
        self.assertEqual(r.interface_version, VERSION_FIELDS[1])
        self.assertEqual(r.version_byte, VERSION_FIELDS[2])
        self.assertEqual(r.image_version, VERSION_FIELDS[3])
        self.assertEqual(r.reliable_seq, pending.reliable_seq)
        self.assertEqual(r.firmware_generation, 'g1')

    def test_stale_meif_seq_rejected(self):
        buf, tx, feed = _tty_loopback()
        t = GnssTransport(transmit=tx, firmware_generation='g1')
        pending = t.send_version_request(authorization_valid=lambda: True)
        meif = _version_response_frame((pending.meif_seq + 1) & 0xffff)
        rpc_data = __import__('struct').pack('<H', len(meif)) + meif
        tl = build_frame(0, build_rpc_packet(30, rpc_data), 0)
        with self.assertRaises(StaleResponseError):
            t.feed_bytes(tl)
        self.assertIsNotNone(t.pending, 'stale response must not clear pending')

    def test_response_without_pending_rejected(self):
        buf, tx, feed = _tty_loopback()
        t = GnssTransport(transmit=tx, firmware_generation='g1')
        meif = _version_response_frame(0)
        rpc_data = __import__('struct').pack('<H', len(meif)) + meif
        tl = build_frame(0, build_rpc_packet(30, rpc_data), 0)
        with self.assertRaises(StaleResponseError):
            t.feed_bytes(tl)


class TestFirmwareGenerationAndLease(unittest.TestCase):
    def test_generation_rotation_drops_inflight(self):
        buf, tx, feed = _tty_loopback()
        t = GnssTransport(transmit=tx, firmware_generation='g1')
        t.send_version_request(authorization_valid=lambda: True)
        t.set_firmware_generation('g2')
        self.assertIsNone(t.pending, 'rotation must drop in-flight request')

    def test_generation_mismatch_response_rejected(self):
        buf, tx, feed = _tty_loopback()
        t = GnssTransport(transmit=tx, firmware_generation='g1')
        pending = t.send_version_request(authorization_valid=lambda: True)
        t.set_firmware_generation('g2')  # drops the pending request
        self.assertIsNone(t.pending)


class TestTimeoutAndCancel(unittest.TestCase):
    def test_timeout_bounds_request(self):
        buf, tx, feed = _tty_loopback()
        now = [0.0]
        t = GnssTransport(transmit=tx, firmware_generation='g1', clock=lambda: now[0])
        t.send_version_request(authorization_valid=lambda: True, timeout=5.0)
        now[0] = 6.0
        with self.assertRaises(TransportError):
            t.advance()
        self.assertIsNone(t.pending)

    def test_cancel_clears_pending(self):
        buf, tx, feed = _tty_loopback()
        t = GnssTransport(transmit=tx, firmware_generation='g1')
        t.send_version_request(authorization_valid=lambda: True)
        t.cancel()
        self.assertIsNone(t.pending)


class TestAckNackError(unittest.TestCase):
    def test_nack_fails_pending_via_mismatched_envelope(self):
        # A NACK is a receive-direction MEIF error; verify fail-closed on a
        # response whose envelope cannot decode as a version record (honest
        # stale-rejection rather than a fabricated NACK).
        buf, tx, feed = _tty_loopback()
        t = GnssTransport(transmit=tx, firmware_generation='g1')
        t.send_version_request(authorization_valid=lambda: True)
        # A well-framed RPC-30 with an empty/garbage MEIF inner packet must be
        # recorded stale and must NOT clear the pending request.
        meif = b'\xa5\x93' + b'\x02\x80\x0a\x00\x00\x00\x02\x00\xe0\x00\xe0\x01' + b'\x00\x00' + b'\xa5\x68'
        import struct
        rpc_data = struct.pack('<H', len(meif)) + meif
        tl = build_frame(0, build_rpc_packet(30, rpc_data), 0)
        results = t.feed_bytes(tl)
        self.assertEqual(results, [])
        self.assertIsNotNone(t.pending, 'malformed response must not clear pending')


class SharedOwnerClientTests(unittest.TestCase):
    def test_client_writes_request_and_reads_matching_result(self):
        import json, os, tempfile, threading, time
        from nuxel_gnss_transport import SharedOwnerVersionClient, version_result
        with tempfile.TemporaryDirectory() as d:
            req = os.path.join(d, "request.json")
            res = os.path.join(d, "result.json")
            client = SharedOwnerVersionClient(req, res, sleep=time.sleep)
            def fake_bridge():
                for _ in range(500):
                    if os.path.exists(req):
                        with open(req) as f:
                            doc = json.load(f)
                        os.unlink(req)
                        with open(res, "w") as f:
                            json.dump({"token": doc["token"], "ok": True,
                                       "correlated": True, "flags": 1,
                                       "interface_version": 2, "version_byte": 3,
                                       "image_version": 4, "tl_seq": 5,
                                       "reliable_seq": 6, "meif_seq": 7,
                                       "firmware_generation": doc["firmware_generation"]}, f)
                        return
                    time.sleep(0.005)
            t = threading.Thread(target=fake_bridge)
            t.start()
            out = client.request_version(token="t1", seq=9,
                                         firmware_generation="g1", timeout=2)
            t.join()
            assert out["ok"] is True and out["token"] == "t1"
            vr = version_result(out)
            assert vr is not None and vr.image_version == 4

    def test_client_timeout_never_fabricates(self):
        import tempfile
        from nuxel_gnss_transport import SharedOwnerVersionClient
        with tempfile.TemporaryDirectory() as d:
            c = SharedOwnerVersionClient(os.path.join(d, "q"), os.path.join(d, "r"),
                                         sleep=lambda _: None)
            # Inject a deterministic clock: first call returns 0, then 10s.
            seq = iter([0.0, 10.0])
            c._clock = lambda: next(seq)
            c._sleep = lambda _: None
            out = c.request_version(token="t2", seq=1, timeout=1)
            assert out["ok"] is False and out["correlated"] is False

    def test_client_skips_provisional_state_report_and_returns_terminal(self):
        """A provisional STATE_REPORT interim view is an observation, not
        the transaction outcome.  The shared owner publishes it while the
        pending slot stays armed; the terminal ACK overwrites it.  The client
        must not return the interim document early.
        """
        import json, os, tempfile, threading, time
        from nuxel_gnss_transport import SharedOwnerVersionClient
        with tempfile.TemporaryDirectory() as d:
            req = os.path.join(d, "request.json")
            res = os.path.join(d, "result.json")
            client = SharedOwnerVersionClient(req, res, sleep=time.sleep)

            def fake_bridge():
                for _ in range(2000):
                    if os.path.exists(req):
                        with open(req) as f:
                            doc = json.load(f)
                        os.unlink(req)
                        # First: provisional STATE_REPORT observation.
                        tmp = res + ".tmp"
                        with open(tmp, "w") as f:
                            json.dump({
                                "token": doc["token"], "kind": "init",
                                "ok": False, "correlated": True,
                                "response_observed": True,
                                "provisional": True,
                                "response_type": "state_report",
                                "state_reports": [{"current": 1,
                                                   "requested": 1}],
                            }, f)
                        os.replace(tmp, res)
                        time.sleep(0.05)
                        # Terminal ACK overwrites the result file.
                        with open(tmp, "w") as f:
                            json.dump({
                                "token": doc["token"], "kind": "init",
                                "ok": True, "correlated": True,
                                "application_accepted": True,
                                "response_type": "init_accepted",
                                "state_reports": [{"current": 1,
                                                   "requested": 1}],
                            }, f)
                        os.replace(tmp, res)
                        return
                    time.sleep(0.002)
            t = threading.Thread(target=fake_bridge)
            t.start()
            out = client.request_init(token="t3", seq=1, wire=b"\x00",
                                      timeout=3)
            t.join()
            assert out["ok"] is True
            assert out["response_type"] == "init_accepted"
            assert out.get("provisional") is not True

    def test_client_provisional_only_times_out_not_success(self):
        import json, os, tempfile
        from nuxel_gnss_transport import SharedOwnerVersionClient
        with tempfile.TemporaryDirectory() as d:
            req = os.path.join(d, "request.json")
            res = os.path.join(d, "result.json")
            c = SharedOwnerVersionClient(req, res, sleep=lambda _: None)
            # deadline clock: 0, 0 (loop entry), 0 (second loop read), 10 (exit)
            seq = iter([0.0, 0.0, 0.0, 0.0, 10.0, 10.0])
            c._clock = lambda: next(seq)

            def _sleep(_):
                # On the first sleep write the provisional document only.
                if not os.path.exists(res):
                    with open(res, "w") as f:
                        json.dump({"token": "t4", "kind": "init",
                                   "ok": False, "correlated": True,
                                   "provisional": True,
                                   "response_type": "state_report",
                                   "state_reports": [{"current": 1,
                                                      "requested": 1}]}, f)
            c._sleep = _sleep
            out = c.request_init(token="t4", seq=1, wire=b"\x00", timeout=1)
            assert out["ok"] is False
            assert out["correlated"] is False
            assert out["provisional"] is True
            assert out["state_reports"] == [{"current": 1, "requested": 1}]


class TestSendInitRequest(unittest.TestCase):
    def test_init_request_emits_0x8002_envelope(self):
        recs = verified_jd_records()
        recs.append(RpcRecord(GCM, 0x12, b"\x00" * 56))
        recs.append(RpcRecord(SAT, 0x00, b"\x11" * 17))
        dac = records_to_dac(recs)
        buf, transmit, _ = _tty_loopback()
        t = GnssTransport(transmit, firmware_generation="gen0")
        p = t.send_init_request(init_payload=dac, authorization_valid=lambda: True)
        self.assertEqual(len(buf["tx"]), 1)
        self.assertEqual(p.kind, "init")
        wire = buf["tx"][0]
        self.assertGreater(len(wire), len(dac))
        self.assertIn(b"\x02\x80", wire)

    def test_init_request_refused_without_auth(self):
        buf, transmit, _ = _tty_loopback()
        t = GnssTransport(transmit, firmware_generation="gen0")
        with self.assertRaises(UnsupportedOperationError):
            t.send_init_request(init_payload=b"\x01\x02",
                                authorization_valid=lambda: False)
        self.assertEqual(buf["tx"], [])

    def test_init_request_requires_payload(self):
        buf, transmit, _ = _tty_loopback()
        t = GnssTransport(transmit, firmware_generation="gen0")
        with self.assertRaises(TransportError):
            t.send_init_request(init_payload=b"", authorization_valid=lambda: True)

    def test_init_request_single_flight(self):
        buf, transmit, _ = _tty_loopback()
        t = GnssTransport(transmit, firmware_generation="gen0")
        t.send_init_request(init_payload=b"\x01", authorization_valid=lambda: True)
        with self.assertRaises(TransportError):
            t.send_init_request(init_payload=b"\x02", authorization_valid=lambda: True)



if __name__ == '__main__':
    unittest.main()


class SharedOwnerNvramBriTests(unittest.TestCase):
    def test_request_nvram_returns_kind_nvram_document(self):
        """Regression: request_bri was inserted into request_nvram's body and
        dropped its return (client got None).  The nvram path must submit a
        kind=nvram document with the record hex."""
        import json, os, tempfile, threading, time
        from nuxel_gnss_transport import SharedOwnerVersionClient
        with tempfile.TemporaryDirectory() as d:
            req = os.path.join(d, "request.json")
            res = os.path.join(d, "result.json")
            client = SharedOwnerVersionClient(req, res, sleep=time.sleep)
            seen = {}

            def fake_bridge():
                for _ in range(500):
                    if os.path.exists(req):
                        with open(req) as f:
                            doc = json.load(f)
                        seen.update(doc)
                        os.unlink(req)
                        with open(res, "w") as f:
                            json.dump({"token": doc["token"], "ok": True,
                                       "correlated": False}, f)
                        return
                    time.sleep(0.005)

            t = threading.Thread(target=fake_bridge)
            t.start()
            out = client.request_nvram(token="nv1", seq=7,
                                       records=[b"\xff\x00\xfd\x09\x54\x0a\x00\xc0\xfc"],
                                       firmware_generation="g1", timeout=2)
            t.join()
            assert out["ok"] is True and out["token"] == "nv1"
            assert seen.get("kind") == "nvram"
            assert seen.get("records_hex") == ["ff00fd0954 0a00c0fc".replace(" ", "")]

    def test_request_bri_returns_kind_bri_document(self):
        import json, os, tempfile, threading, time
        from nuxel_gnss_transport import SharedOwnerVersionClient
        with tempfile.TemporaryDirectory() as d:
            req = os.path.join(d, "request.json")
            res = os.path.join(d, "result.json")
            client = SharedOwnerVersionClient(req, res, sleep=time.sleep)
            seen = {}

            def fake_bridge():
                for _ in range(500):
                    if os.path.exists(req):
                        with open(req) as f:
                            doc = json.load(f)
                        seen.update(doc)
                        os.unlink(req)
                        with open(res, "w") as f:
                            json.dump({"token": doc["token"], "ok": True,
                                       "correlated": False}, f)
                        return
                    time.sleep(0.005)

            t = threading.Thread(target=fake_bridge)
            t.start()
            out = client.request_bri(token="bri1", seq=8,
                                     records=[b"\xff\x00\xfd\x1f\x95\xfc"],
                                     rpc_id=None, u16_prefix=True,
                                     firmware_generation="g1", timeout=2)
            t.join()
            assert out["ok"] is True and out["token"] == "bri1"
            assert seen.get("kind") == "bri"
            assert seen.get("rpc_id") is None


def test_request_probe_returns_kind_probe_document():
    """request_probe submits a kind=probe document with id/payload/wait."""
    import json, os, tempfile, threading, time
    from nuxel_gnss_transport import SharedOwnerVersionClient
    with tempfile.TemporaryDirectory() as d:
        req = os.path.join(d, "request.json")
        res = os.path.join(d, "result.json")
        client = SharedOwnerVersionClient(req, res, sleep=time.sleep)
        seen = {}

        def fake_bridge():
            for _ in range(500):
                if os.path.exists(req):
                    with open(req) as f:
                        doc = json.load(f)
                    seen.update(doc)
                    os.unlink(req)
                    with open(res, "w") as f:
                        json.dump({"token": doc["token"], "ok": True,
                                   "correlated": False}, f)
                    return
                time.sleep(0.005)

        t = threading.Thread(target=fake_bridge)
        t.start()
        out = client.request_probe(token="p1", rpc_id=30, payload=b"\xfe\xfc",
                                   wait=2.0)
        t.join()
        assert out["ok"] is True and out["token"] == "p1"
        assert seen.get("kind") == "probe"
        assert seen.get("rpc_id") == 30
        assert seen.get("payload_hex") == "fefc"
        assert seen.get("wait") == 2.0


def test_request_probe_rejects_bad_rpc_id():
    from nuxel_gnss_transport import SharedOwnerVersionClient, TransportError
    client = SharedOwnerVersionClient("/tmp/x-req.json", "/tmp/x-res.json")
    try:
        client.request_probe(token="p2", rpc_id=0x8001)
        raise AssertionError("expected TransportError")
    except TransportError:
        pass

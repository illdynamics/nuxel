"""Tests for the corrected firmware GetVersion (RPC-0 -> RPC-3) encoder/decoder.

The response vectors here are the GENUINE bytes captured on the BCM47752 in
this session (hardware, correlated via sync token + reliable ACK through the
native shared-owner transport), not fabricated fixtures.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from nuxel_gnss_version import (
    RPC_GET_VERSION,
    RPC_GET_VERSION_RESPONSE,
    EXPECTED_ASIC_VERSION,
    firmware_get_version_request,
    decode_firmware_version,
    FirmwareVersion,
)
from nuxel_bbd_tl import TransportLayerParser, parse_rpc_payload


class TestFirmwareGetVersionRequest(unittest.TestCase):
    def test_request_is_reliable_rpc0_empty(self):
        wire = firmware_get_version_request(5, 0)
        pkts = TransportLayerParser().push(wire)
        self.assertEqual(len(pkts), 1)
        pkt = pkts[0]
        self.assertTrue(pkt['reliable'])
        self.assertEqual(pkt['reliable_seq'], 0)
        rpcs = parse_rpc_payload(pkt['payload'])
        self.assertEqual(rpcs, [(RPC_GET_VERSION, b"")], "RPC-0 with empty body")


class TestDecodeGenuineVersionResponse(unittest.TestCase):
    def _decode(self, payload_bytes):
        return decode_firmware_version(
            RPC_GET_VERSION_RESPONSE, bytes.fromhex(payload_bytes))

    def test_genuine_rom_phase_response(self):
        v = self._decode("b07547007c52040000000000")
        self.assertIsInstance(v, FirmwareVersion)
        self.assertEqual(v.asic, EXPECTED_ASIC_VERSION)
        self.assertEqual(v.image, 0x0004527c)
        self.assertEqual(v.original, 0x00000000)

    def test_genuine_app_phase_response(self):
        v = self._decode("b07547001f43060000000000")
        self.assertEqual(v.asic, EXPECTED_ASIC_VERSION)
        self.assertEqual(v.image, 0x0006431f)
        self.assertEqual(v.original, 0x00000000)

    def test_wrong_rpc_rejected(self):
        with self.assertRaises(ValueError):
            decode_firmware_version(0, b"\x00" * 12)

    def test_wrong_length_rejected(self):
        for bad in (b"", b"\x00" * 11, b"\x00" * 13, bytearray(12)):
            with self.assertRaises(ValueError):
                decode_firmware_version(RPC_GET_VERSION_RESPONSE, bad)


if __name__ == '__main__':
    unittest.main()

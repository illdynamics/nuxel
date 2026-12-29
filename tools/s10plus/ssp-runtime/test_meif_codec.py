#!/usr/bin/env python3
"""Regression tests for the recovered MEIF compact-measurement decoder.

These are offline fixtures only: they exercise the decoder against synthetic
byte vectors built with the module's own encoder plus hand-assembled
malformed/malicious inputs.  They do not claim any physical hardware result.

The decoded field set is validated against the disassembly-derived contract
documented in meif_codec.py (bit widths, LSB-first order, scaling constants,
constellation-conditional reads and envelope bounds).
"""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meif_codec as m


def _gnss_packet(reason=0, count=1, num_sv=1, sats=None, corrupt_len=False):
    """Build a valid BLOB_GNSS_MEAS envelope for round-trip tests."""
    if sats is None:
        sats = [{
            "raw_sv_code": 0,          # maps to sv_id 1 (GPS path)
            "meas_flags": 0x12,
            "cn0_raw": 22,
            "code_phase": 123456,
            "uncertainty": 8,
            "pseudorange": 32767,
            "last_field": 2,
        }]
    pkt = m.encode_envelope(reason, count, m.BLOB_GNSS_MEAS,
                            (num_sv, 0x00123456, 0x0, 0x0), sats)
    if corrupt_len:
        # corrupt the declared LE16 length to an impossible value
        raw = bytearray(pkt)
        raw[6:8] = struct.pack("<H", 0xFFFF)
        pkt = bytes(raw)
    return pkt


class BitBufferTests(unittest.TestCase):
    def test_lsb_first_read(self):
        # 0b1011 as 4 bits LSB-first -> value 13 (bit0=1,bit1=1,bit2=0,bit3=1)
        buf = m.BitBuffer(bytes([0x0B]))
        self.assertEqual(buf.get_u(4), 0x0B)

    def test_multibit_word_crossing(self):
        # 33 bits: word0 = all ones, bit32 = 1 -> value with 32 ones + 1
        data = struct.pack("<II", 0xFFFFFFFF, 0x1)
        buf = m.BitBuffer(data)
        self.assertEqual(buf.get_u(32), 0xFFFFFFFF)
        self.assertEqual(buf.get_u(1), 1)

    def test_get_s_sign_extend(self):
        buf = m.BitBuffer(bytes([0xFF, 0xFF, 0xFF]))  # 24 ones = -1
        self.assertEqual(buf.get_s(24), -1)
        buf = m.BitBuffer(bytes([0x00, 0x00, 0x00]))
        self.assertEqual(buf.get_s(24), 0)

    def test_get_u_width_bounds(self):
        buf = m.BitBuffer(bytes([0xFF]))
        with self.assertRaises(m.MeifDecodeError):
            buf.get_u(33)
        with self.assertRaises(m.MeifDecodeError):
            buf.get_u(-1)

    def test_get_u_overrun(self):
        buf = m.BitBuffer(bytes([0xFF]))  # only 8 bits available
        buf.get_u(8)
        with self.assertRaises(m.MeifDecodeError):
            buf.get_u(1)


class DecodeSvIdTests(unittest.TestCase):
    def test_gps_like(self):
        # no bit5 -> raw + 1
        self.assertEqual(m.decode_sv_id(0), 1)
        self.assertEqual(m.decode_sv_id(31), 32)

    def test_constellation_encoded(self):
        # bit5 set -> (raw & 0x1f) + 0x33
        self.assertEqual(m.decode_sv_id(0x20), 0x33)
        self.assertEqual(m.decode_sv_id(0x3F), 0x52)


class DecodeCompactmeasTests(unittest.TestCase):
    def test_roundtrip_gnss_gps_sv(self):
        pkt = _gnss_packet(num_sv=1)
        r = m.decode_compactmeas(pkt)
        self.assertTrue(r.is_gnss_meas())
        self.assertEqual(r.num_satellites, 1)
        self.assertEqual(r.batching_reason, 0)
        self.assertEqual(r.blob_type, m.BLOB_GNSS_MEAS)
        self.assertEqual(len(r.satellites), 1)
        s = r.satellites[0]
        self.assertEqual(s["sv_id"], 1)
        self.assertEqual(s["meas_flags"], 0x12)
        self.assertEqual(s["cn0_dbhz"], 44.0)          # 22*2
        self.assertAlmostEqual(s["code_phase_delta"], 123456 * 3.0 / 1e9)  # GPS path
        self.assertEqual(s["doppler_or_phase2"], 0.0)   # no GLONASS read
        self.assertEqual(s["uncertainty_raw"], 8)
        self.assertAlmostEqual(s["uncertainty_scaled"], 24 / m.SPEED_OF_LIGHT_M_S)
        self.assertEqual(s["phase_raw_24"], 123456)
        self.assertEqual(s["pseudorange_raw_17"], 32767)
        self.assertAlmostEqual(s["pseudorange_units"], 32767 / 1e10)
        self.assertAlmostEqual(s["last_field_scaled"], 3e-9)

    def test_roundtrip_glonass_sv(self):
        # raw_sv_code 0x20 -> bit5 set -> sv_id 0x33=51? No: 0x33 decodes to 51.
        # Use a code whose decode lands in 52..65: raw & 0x1f + 0x33 in 52..65
        # => raw&0x1f in 0x19..0x1e => raw in 0x39..0x3e with bit5 set (=0x20|..).
        sats = [{
            "raw_sv_code": 0x20 | 0x1a,   # (0x1a & 0x1f)+0x33 = 0x4d = 77? no
            # recompute: raw=0x20|n -> sv = n+0x33; want 52..65 => n in 0x19..0x1e
        }]  # placeholder, replaced below
        # choose raw=0x20|0x1a -> sv=0x4d out of range; use 0x20|0x19 -> 0x4c=76.
        # 0x33=51 base: 51+n; 52 -> n=1 => raw=0x20|1=0x21
        raw = 0x20 | 1          # sv_id = 1 + 0x33 = 52
        sats = [{
            "raw_sv_code": raw,
            "meas_flags": 0,
            "cn0_raw": 10,
            "phase2": 555,
            "uncertainty": 3,
            "pseudorange": 111,
            "last_field": 0,
        }]
        pkt = _gnss_packet(num_sv=1, sats=sats)
        r = m.decode_compactmeas(pkt)
        s = r.satellites[0]
        self.assertEqual(s["sv_id"], 52)
        self.assertEqual(s["code_phase_delta"], 0.0)   # no GPS read
        self.assertAlmostEqual(s["doppler_or_phase2"], 555 * 3.0 / 1e9)

    def test_empty_gnss_blob(self):
        # num_satellites == 0 -> decoder returns with no per-SV reads
        pkt = m.encode_envelope(0, 0, m.BLOB_GNSS_MEAS, (0, 123, 456, 789), [])
        r = m.decode_compactmeas(pkt)
        self.assertEqual((r.ref_time_ms, r.epoch_field_30, r.epoch_field_27), (123, 456, 789))
        self.assertEqual(r.num_satellites, 0)
        self.assertEqual(r.satellites, [])

    def test_non_gnss_blob_invalid_decodes_to_unknown(self):
        # type 7 is out of the enum range but within 3 bits
        words = m.encode_envelope(0, 0, 7, (0, 0, 0, 0), [])
        r = m.decode_compactmeas(words)
        self.assertEqual(r.blob_type, 7)
        self.assertEqual(r.blob_type_name, "UNKNOWN")

    def test_invalid_reason_reported(self):
        pkt = _gnss_packet(reason=0xC, num_sv=1)
        r = m.decode_compactmeas(pkt)
        self.assertEqual(r.batching_reason, 0xC)
        self.assertEqual(r.batching_reason_name, "BATCH_REASON_INVALID")
        self.assertFalse(r.is_gnss_meas())
        self.assertEqual(r.satellites, [])


class ReviewRegressionTests(unittest.TestCase):
    def test_explicit_bit_limit_cannot_exceed_storage(self):
        for limit in (-1, 9, 1.5, True):
            with self.subTest(limit=limit):
                with self.assertRaises(m.MeifDecodeError):
                    m.BitBuffer(b"\x00", max_bits=limit)

    def test_zero_sv_does_not_skip_required_time_fields(self):
        pkt = b"\x00" * 6 + struct.pack("<H", 4) + b"\x00" * 4
        with self.assertRaises(m.MeifDecodeError):
            m.decode_compactmeas(pkt)

    def test_single_envelope_rejects_trailing_bytes(self):
        with self.assertRaises(m.MeifDecodeError):
            m.decode_compactmeas(_gnss_packet() + b"\x00")

    def test_uncertainty_piecewise_codes(self):
        for q, expected in ((0, 0.0), (15, 45/m.SPEED_OF_LIGHT_M_S),
                            (16, 60/m.SPEED_OF_LIGHT_M_S),
                            (30, 340/m.SPEED_OF_LIGHT_M_S), (31, 0.001)):
            with self.subTest(q=q):
                sat = {"raw_sv_code": 0, "meas_flags": 0, "uncertainty": q,
                       "pseudorange": -1, "last_field": 0}
                result = m.decode_compactmeas(_gnss_packet(sats=[sat]))
                self.assertEqual(result.satellites[0]["uncertainty_raw"], q)
                self.assertAlmostEqual(result.satellites[0]["uncertainty_scaled"], expected, places=12)
                self.assertEqual(result.satellites[0]["pseudorange_raw_17"], -1)


class IndependentByteFixtureTests(unittest.TestCase):
    # Fixed synthetic vectors packed independently of the module's encoder.
    # These test bit alignment/word boundaries, NOT real receiver semantics.
    POSITION = bytes.fromhex("0000000000001200492331ad523c2b1a094c5d6e7f0000004001")
    MEASUREMENT = bytes.fromhex("000000000000170015328408192a3bd4c4b3a24386ca1eaa17418afe1f3f7f")

    def test_position_prefix_is_raw_not_a_fix(self):
        r = m.decode_compactmeas(self.POSITION)
        self.assertEqual((r.batching_reason, r.count, r.blob_type), (9, 0x1234, 3))
        self.assertFalse(r.is_gnss_meas())
        self.assertEqual(r.satellites, [])
        self.assertEqual(r.position_prefix.header_raw_16, 0xa55a)
        self.assertEqual(r.position_prefix.coordinate_words,
                         (0x12345678, 0xfedcba98, 0x80000000))
        self.assertEqual(r.position_prefix.selector_raw_2, 2)

    def test_truncated_position_prefix_with_matching_declared_length(self):
        data = bytearray(self.POSITION[:-1])
        data[6:8] = struct.pack("<H", len(data) - 8)
        with self.assertRaises(m.MeifDecodeError):
            m.decode_compactmeas(bytes(data))

    def test_fixed_measurement_vector(self):
        r = m.decode_compactmeas(self.MEASUREMENT)
        self.assertEqual((r.batching_reason, r.count, r.num_satellites), (5, 0x4321, 1))
        self.assertEqual((r.ref_time_ms, r.epoch_field_30, r.epoch_field_27),
                         (0x87654321, 0x3456789a, 0x7654321))
        sat = r.satellites[0]
        self.assertEqual((sat["sv_id"], sat["meas_flags"], sat["cn0_dbhz"]), (52, 42, 46))
        self.assertEqual(sat["phase_raw_24"], -765432)
        self.assertEqual(sat["uncertainty_raw"], 31)
        self.assertEqual(sat["pseudorange_raw_17"], -12345)
        self.assertEqual(sat["last_field_raw"], 15)

    def test_all_shortened_measurements_rejected(self):
        # Adjust length so each truncation exercises actual bit-reader bounds.
        for n in range(len(self.MEASUREMENT) - 8):
            data = self.MEASUREMENT[:6] + struct.pack("<H", n) + self.MEASUREMENT[8:8+n]
            with self.subTest(n=n), self.assertRaises(m.MeifDecodeError):
                m.decode_compactmeas(data)


class MalformedInputTests(unittest.TestCase):
    def test_packet_too_short(self):
        with self.assertRaises(m.MeifDecodeError):
            m.decode_compactmeas(b"\x00" * 4)

    def test_declared_length_exceeds_capacity(self):
        pkt = bytearray(_gnss_packet(num_sv=1))
        pkt[6:8] = struct.pack("<H", m.MAX_PAYLOAD_CAPACITY + 1)
        with self.assertRaises(m.MeifDecodeError):
            m.decode_compactmeas(bytes(pkt))

    def test_declared_length_exceeds_available(self):
        # declared length larger than the bytes actually present
        pkt = bytearray(_gnss_packet(num_sv=1))
        pkt = bytes(pkt[:m.PAYLOAD_OFFSET + 2])   # truncate payload to 2 bytes
        pkt = pkt[:6] + struct.pack("<H", 50) + pkt[8:]
        with self.assertRaises(m.MeifDecodeError):
            m.decode_compactmeas(pkt)

    def test_empty_payload(self):
        pkt = b"\x00" * 6 + struct.pack("<H", 0)
        with self.assertRaises(m.MeifDecodeError):
            m.decode_compactmeas(pkt)

    def test_truncated_satellite_payload_overrun(self):
        # build a valid 1-SV packet then chop off most payload bits
        full = bytearray(_gnss_packet(num_sv=1))
        # declare full length but supply fewer bytes: truncate payload
        declared = struct.unpack_from("<H", full, 6)[0]
        trunc = bytes(full[:8]) + bytes(full[8:8 + max(0, declared - 6)])
        with self.assertRaises(m.MeifDecodeError):
            m.decode_compactmeas(trunc)

    def test_huge_sv_count_overrun(self):
        # num_satellites bits set to max (15) with too little payload
        w = m.encode_envelope(0, 0, m.BLOB_GNSS_MEAS, (15, 0, 0, 0), [])
        # corrupt num_sv is 4 bits in the GNSS header; keep total small
        with self.assertRaises(m.MeifDecodeError):
            m.decode_compactmeas(w)


if __name__ == "__main__":
    unittest.main(verbosity=2)

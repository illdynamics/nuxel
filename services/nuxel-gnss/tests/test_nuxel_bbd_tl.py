"""Unit tests for the Nuxel BBD transport-layer port.

These are PURE host tests (no hardware). They verify the framing/CRC/RPC logic
against the exact byte vectors published in the GPL kernel driver
drivers/sensorhub/brcm/bbdpl/bbd_rpc_lh.c so the daemon's wire code is proven
correct before it ever touches /dev/ttyBCM.
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import nuxel_bbd_tl as tl


def test_crc_table():
    # CRC-8 of empty stream is 0; first entry maps 0^0 -> 0x00.
    assert tl.crc8(b"") == 0
    # Known vector from GlUtlCrc: crc of 0x00 starting at state 0 = CRC_TABLE[0] = 0x00
    assert tl.crc8(b"\x00") == 0x00
    # The table is exactly 256 entries.
    assert len(tl.CRC_TABLE) == 256


def test_crc8_packet_nibble_swap():
    # crc8_packet of a single 0x00 byte: crc=0x00, nibble-swap still 0x00
    assert tl.crc8_packet(b"\x00") == 0x00
    # crc8 over [0x01] = CRC_TABLE[0^1]=CRC_TABLE[1]=0x4d; nibble swap -> 0xd4
    assert tl.crc8(b"\x01") == 0x4d
    assert tl.crc8_packet(b"\x01") == 0xd4


def test_build_and_parse_roundtrip():
    payload = bytes(range(8))
    frame = tl.build_frame(seq_id=0, payload=payload)
    # Frame must start ESCAPE SOP and end ESCAPE EOP.
    assert frame[0] == tl.ESCAPE_CHARACTER
    assert frame[1] == tl.SOP_CHARACTER
    assert frame[-2] == tl.ESCAPE_CHARACTER
    assert frame[-1] == tl.EOP_CHARACTER

    parser = tl.TransportLayerParser()
    pkts = parser.push(frame)
    assert len(pkts) == 1, "expected exactly one packet, got %d" % len(pkts)
    pkt = pkts[0]
    assert pkt["seq_id"] == 0
    assert pkt["payload"] == payload
    assert pkt["payload_size"] == len(payload)


def test_escape_roundtrip():
    # Payload containing the escape byte and XON/XOFF must survive round-trip.
    payload = bytes([0xB0, 0x11, 0x13, 0x00, 0x01, 0x42])
    frame = tl.build_frame(seq_id=1, payload=payload)
    parser = tl.TransportLayerParser()
    pkts = parser.push(frame)
    assert len(pkts) == 1
    assert pkts[0]["payload"] == payload


def test_parse_kernel_sample1():
    # Exact sample packet comment from bbd_rpc_lh.c ("sample packet 1~4 are from
    # FW4773-368 which has sensor packet"). This is an ESCAPED stream as stored
    # in the driver; feed it through the parser and require a valid packet.
    sample1 = bytes([
        0x00, 0x2E, 0xB0, 0x00, 0x85, 0x26, 0x00, 0x21, 0x24, 0x22, 0x00, 0x02,
        0x00, 0x1E, 0x00, 0x37, 0x0E, 0xD3, 0x00, 0xCB, 0xFF, 0x50, 0x00, 0xDE,
        0x00, 0x56, 0x00, 0xC7, 0xFF, 0x02, 0x00, 0x00, 0x00, 0x37, 0x00, 0x90,
        0xFE, 0x18, 0xFF, 0xB7, 0x46, 0x02, 0x00, 0x00, 0x00, 0xB2, 0xB0, 0x01])
    parser = tl.TransportLayerParser()
    pkts = parser.push(sample1)
    assert len(pkts) >= 1, "sample1 should decode to at least one packet"


def test_parse_rpc_payload():
    # Build an RPC payload of two records and verify decode.
    a = tl.build_rpc_packet(0x01, b"\xaa\xbb")
    b = tl.build_rpc_packet(0x12, b"\xcc")
    payload = a + b
    rpcs = tl.parse_rpc_payload(payload)
    assert rpcs == [(0x01, b"\xaa\xbb"), (0x12, b"\xcc")]


def test_rpc_varint_wide_values():
    # rpc id/len >= 0x80 use the two-byte (0x80-marked) form.
    payload = tl.build_rpc_packet(0x123, b"x" * 300)
    rpcs = tl.parse_rpc_payload(payload)
    assert rpcs == [(0x123, b"x" * 300)]


def test_garbage_tolerance():
    # Garbage before the first SOP must be skipped without producing a packet.
    frame = tl.build_frame(0, b"\x01\x02\x03")
    parser = tl.TransportLayerParser()
    pkts = parser.push(b"\xAA\xBB\xCC" + frame)
    assert len(pkts) == 1
    assert pkts[0]["payload"] == b"\x01\x02\x03"
    # The kernel only counts garbage after a partial ESCAPE sequence (a lone
    # 0xB0 not followed by SOP/EOP); arbitrary pre-SOP bytes in WAIT_FOR_ESC_SOP
    # are simply ignored in both the kernel and this port. Assert the packet
    # was still decoded from a non-frame-aligned stream.
    assert parser.packets == 1





def test_crc_all_entries_against_polynomial():
    # Independent bitwise construction of the source's MSB-first 0x4d table.
    for value in range(256):
        crc = value
        for _ in range(8):
            crc = ((crc << 1) ^ (0x4d if crc & 0x80 else 0)) & 255
        assert tl.CRC_TABLE[value] == crc


def body_frame(body):
    # Specify decoded bytes directly; do not use build_frame to test decoder.
    return b'\xb0\x00' + tl.encode_escape(body + bytes([tl.crc8_packet(body[1:])])) + b'\xb0\x01'


def test_transport_ack_is_separate_from_rpc():
    pkt, = tl.TransportLayerParser().push(body_frame(bytes([7, 0, 5, 42, 9])))
    assert pkt['flags'] == 5 and pkt['ack_seq'] == 42
    assert pkt['reliable_ack_seq'] == 9 and pkt['reliable_nack_seq'] is None
    assert tl.parse_rpc_payload(pkt['payload']) == []
    pkt, = tl.TransportLayerParser().push(body_frame(bytes([8, 0, 8, 8])))
    assert pkt['reliable_nack_seq'] == 8 and not pkt['ack']


def test_extended_lengths_details_and_fragmentation():
    for size in (0, 127, 128, 255, 256, 2048):
        payload = b'\xb0' * size
        frame = tl.build_frame(255, payload, tl.FLAG_RELIABLE_PACKET,
                               {tl.FLAG_RELIABLE_PACKET: 4})
        parser = tl.TransportLayerParser()
        packets = []
        for byte in frame:
            packets += parser.push(bytes([byte]))
        pkt, = packets
        assert pkt['payload'] == payload and pkt['reliable_seq'] == 4
        assert bool(pkt['flags'] & tl.FLAG_SIZE_EXTENDED) == (size > 255)


def test_reject_invalid_headers_and_rpc():
    import pytest
    for body in (b'\x09\x01\x01\x2a', b'\x09\x00\x01',
                 b'\x09\x00\x80\x04\x00', b'\x09\x00\x00\x00'):
        assert tl.TransportLayerParser().push(body_frame(body)) == []
    for payload in (b'\x80', b'\x01', b'\x01\x80', b'\x01\x02\x00',
                    b'\x00\x00\x01'):
        with pytest.raises(ValueError):
            tl.parse_rpc_payload(payload)
    for flags, details in ((1, {}), (0, {1: 0}), (0x400, {})):
        with pytest.raises(ValueError):
            tl.build_frame(0, b'', flags, details)
    with pytest.raises(ValueError):
        tl.build_frame(0, b'x' * 2049)
    with pytest.raises(ValueError):
        tl.build_rpc_packet(0x8000, b'')


def test_restart_after_partial_or_overflow():
    frame = tl.build_frame(0, b'\x01\x00')
    for prefix in (b'\xb0\x00\x99\x20\x00',
                   b'\xb0\x00' + b'x' * 2063,
                   b'\xb0\x00' + b'\xb0\x03' * 2063):
        parser = tl.TransportLayerParser()
        assert parser.push(prefix) == []
        pkt, = parser.push(frame)
        assert pkt['payload'] == b'\x01\x00'


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-v"]))


# ---- Operation XLI: complete TL contract / golden vectors -----------------

def _session_process(session, seq, payload=b"", flags=0, details=None):
    wire = tl.build_frame(seq, payload, flags, details or {})
    return session.process(wire)


def test_xli_session_golden_vectors_identity_ack_order_duplicate_nack():
    """Golden vectors pinned to bbd_rpc_lh.c TransportLayer_PacketReceived."""
    s = tl.TransportLayerSession()
    # fresh reliable seq 1 -> accept + immediate PACKET_ACK|RELIABLE_ACK
    rel = tl.FLAG_RELIABLE_PACKET
    accepted, intents = _session_process(s, 10, b"one", rel, {rel: 1})
    assert [p["payload"] for p in accepted] == [b"one"]
    seq, flags, details = intents[0]
    assert seq == 10 and flags == (tl.FLAG_PACKET_ACK | tl.FLAG_RELIABLE_ACK)
    assert details == {tl.FLAG_PACKET_ACK: 10, tl.FLAG_RELIABLE_ACK: 1}
    # exact duplicate -> no re-delivery, re-ACK
    accepted, intents = _session_process(s, 10, b"one", rel, {rel: 1})
    assert accepted == []
    assert intents[0][1] & tl.FLAG_RELIABLE_ACK
    # next reliable seq 2
    accepted, intents = _session_process(s, 11, b"two", rel, {rel: 2})
    assert [p["payload"] for p in accepted] == [b"two"]
    # reliable gap (seq 5) -> PACKET_ACK|NACK detail = last accepted (2)
    accepted, intents = _session_process(s, 12, b"gap", rel, {rel: 5})
    assert accepted == []
    assert intents[0][1] == (tl.FLAG_PACKET_ACK | tl.FLAG_RELIABLE_NACK)
    assert intents[0][2][tl.FLAG_RELIABLE_NACK] == 2


def test_xli_session_out_of_order_packet_sequence_and_ignore_seqid():
    s = tl.TransportLayerSession()
    accepted, intents = _session_process(s, 1, b"a")
    assert accepted and intents == []
    # jump 1 -> 4 without IGNORE_SEQID: 2 missing packets (2,3) accounted
    accepted, intents = _session_process(s, 4, b"b")
    assert accepted and s.rx_packet_lost == 2
    # IGNORE_SEQID packet does not add loss but still advances last seq
    ign = tl.FLAG_IGNORE_SEQID
    accepted, intents = _session_process(s, 40, b"c", ign, {ign: 0})
    assert accepted and s.rx_packet_lost == 2 and s.last_rx_seq == 40
    accepted, intents = _session_process(s, 41, b"d")
    assert accepted and s.rx_packet_lost == 2


def test_xli_session_ack_only_frames_do_not_accumulate_delayed_ack():
    s = tl.TransportLayerSession()
    for seq in range(50):
        accepted, intents = _session_process(s, seq, b"", tl.FLAG_PACKET_ACK,
                                             {tl.FLAG_PACKET_ACK: seq})
        assert accepted and intents == []
    assert s.ack_received == 50 and s.delay_ack_count == 0
    # payload packet that ALSO contains a packet ACK still counts as outstanding
    accepted, intents = _session_process(
        s, 50, b"z", tl.FLAG_PACKET_ACK, {tl.FLAG_PACKET_ACK: 1})
    assert accepted and intents == [] and s.delay_ack_count == 1


def test_xli_session_delayed_ack_threshold_exact_200():
    s = tl.TransportLayerSession()
    for seq in range(200):
        _, intents = _session_process(s, seq, b"x")
        assert intents == []
    _, intents = _session_process(s, 200, b"x")
    assert intents == [(200, tl.FLAG_PACKET_ACK, {tl.FLAG_PACKET_ACK: 200})]
    assert s.delay_ack_count == 0


def test_xli_session_wraparound_and_generation_reset():
    s = tl.TransportLayerSession()
    rel = tl.FLAG_RELIABLE_PACKET
    # Start the reliable counter at its vendor-compatible last base=1 by
    # accepting the initial sequence, then walk it through wraparound.
    for seq in range(1, 256):
        _session_process(s, seq & 0xFF, b"w", rel, {rel: seq})
    assert s.reliable_seq == 255
    # packet seq wraps 255 -> 0 and reliable seq 255 -> 0
    accepted, intents = _session_process(s, 0, b"c", rel, {rel: 0})
    assert accepted and intents[0][2][tl.FLAG_RELIABLE_ACK] == 0
    assert s.rx_packet_lost == 0
    # new firmware generation drops all sequence/reliability expectations
    s.new_generation()
    assert s.last_rx_seq is None and s.reliable_seq == 0
    # New generation's first packet is sequence 0; its first reliable frame
    # is sequence 1 (per the vendor's initial 0 sentinel).
    accepted, intents = _session_process(s, 1, b"c", rel, {rel: 1})
    assert accepted and intents[0][2][tl.FLAG_RELIABLE_ACK] == 1
    assert s.rx_packet_lost == 0


def test_xli_session_internal_packet_and_sensor_navigation_interleave():
    s = tl.TransportLayerSession()
    # Sensor (RPC-33) and navigation (RPC-31) payloads interleaved on one TL
    # stream; ACK policy is independent of RPC id and internal packets still
    # get a single ACK intent (not filtered before policy).
    sensor = tl.build_rpc_packet(33, b"\x04\x00abcd")
    nav = tl.build_rpc_packet(31, b"nav")
    rel = tl.FLAG_RELIABLE_PACKET
    a, i1 = _session_process(s, 1, sensor, rel, {rel: 1})
    b, i2 = _session_process(s, 2, nav, rel, {rel: 2})
    assert len(a) == len(b) == 1
    assert i1[0][2][tl.FLAG_RELIABLE_ACK] == 1
    assert i2[0][2][tl.FLAG_RELIABLE_ACK] == 2
    # internal packet at seq 3 (unreliable, below delayed threshold) -> no ACK
    integ = tl.FLAG_INTERNAL_PACKET
    c, i3 = _session_process(s, 3, b"", integ, {integ: 0})
    assert len(c) == 1 and i3 == []


def test_xli_session_ack_after_reliable_gap_keeps_last_accepted_base():
    s = tl.TransportLayerSession()
    rel = tl.FLAG_RELIABLE_PACKET
    _session_process(s, 1, b"a", rel, {rel: 1})
    accepted, intents = _session_process(s, 2, b"gap", rel, {rel: 9})
    assert accepted == []
    nack = intents[0]
    assert nack[1] & tl.FLAG_RELIABLE_NACK
    assert nack[2][tl.FLAG_RELIABLE_NACK] == 1
    # retransmission of the same reliable seq 2 is accepted
    accepted, intents = _session_process(s, 3, b"b", rel, {rel: 2})
    assert [p["payload"] for p in accepted] == [b"b"]
    assert intents[0][2][tl.FLAG_RELIABLE_ACK] == 2


def test_xli_golden_wire_vector_kernel_sample_escape_crc():
    """Pinned golden wire vector: build_frame output is byte-stable and
    decodes back to the same body (CRC nibble swap + B0 stuffing)."""
    wire = tl.build_frame(0x2A, b"\xb0\x11\x13ABC", tl.FLAG_RELIABLE_PACKET,
                          {tl.FLAG_RELIABLE_PACKET: 0x07})
    assert wire == bytes.fromhex(
        "b000" "2a06" "0207"    # seq=42 size=6 flags=2 detail=7
        "b003b004b005414243"   # payload with B0/11/13 escaped
        "ab"                    # CRC (nibble-swapped)
        "b001")
    pkt, = tl.TransportLayerParser().push(wire)
    assert pkt["seq_id"] == 0x2A and pkt["reliable_seq"] == 7
    assert pkt["payload"] == b"\xb0\x11\x13ABC"


def test_internal_sync_request_payload():
    import nuxel_bbd_tl as tl
    assert tl.build_internal_sync_request(1) == b"\x00\x01"
    assert tl.build_internal_sync_request(0x10) == b"\x00\x10"
    # token is a u8; values wrap into the low byte
    assert tl.build_internal_sync_request(0x123) == b"\x00\x23"


def test_internal_sync_frame_roundtrip_and_flags():
    import nuxel_bbd_tl as tl
    wire = tl.build_internal_sync_frame(37, 1)
    pkt, = tl.TransportLayerParser().push(wire)
    assert pkt["internal"] is True
    assert pkt["ignore_seqid"] is True
    assert pkt["reliable"] is False
    assert pkt["payload"] == b"\x00\x01"
    # wire flags carry EXTENDED|INTERNAL|IGNORE_SEQID (0x380 with EXTENDED)
    assert pkt["flags"] & tl.FLAG_INTERNAL_PACKET
    assert pkt["flags"] & tl.FLAG_IGNORE_SEQID


def test_internal_sync_response_parse_and_reject():
    """Field layout pinned to the matched lhd opcode-1 apply path (0x40a9c)."""
    import nuxel_bbd_tl as tl
    resp = tl.parse_internal_sync_response(bytes([1, 2, 3, 4, 5, 6, 7, 8]))
    assert resp is not None
    assert resp["token"] == 2                       # d[1] token echo
    # +0xc56 (OUTBOUND packet seq) comes from d[2], per strb w9 = w21 + 1.
    assert resp["outbound_packet_seq_minus_one"] == 3
    assert resp["next_packet_seq"] == 4             # d[2]=3 -> +1
    assert resp["discarded"] == 4                   # d[3] read and discarded
    # Both reliable bases derive from the single d[4] byte.
    assert resp["reliable_base_byte"] == 5
    assert resp["next_reliable_send"] == 6          # d[4]=5 -> +1
    assert resp["next_reliable_receive"] == 5
    assert resp["f428"] == 6                        # d[5] -> our +0x428
    assert resp["f431_minus_one"] == 6              # d[6]=7 -> -1
    # wrong opcode / wrong length fail closed
    assert tl.parse_internal_sync_response(bytes([0, 1, 2, 3, 4, 5, 6, 7])) is None
    assert tl.parse_internal_sync_response(bytes([1, 2, 3])) is None
    assert tl.parse_internal_sync_response(b"") is None


def test_internal_sync_response_live_captured_bases():
    """Regression on the values captured live from the SM-G975F MCU.

    The handset answered the opcode-0 request with packet_seq_byte=213 and a
    reliable base byte of 0 (evidence/opxlv/SYNC-EXPERIMENT-RESULT.md).  Under the
    verified layout d[2] is the outbound packet-sequence base, so the owner must
    transmit from 214 -- not continue on its own stale counter.
    """
    import nuxel_bbd_tl as tl
    # [opcode=1, token=1, +0x428=213, discarded, +0x431=0, ...]
    resp = tl.parse_internal_sync_response(bytes([1, 1, 213, 0, 0, 0, 0, 0]))
    assert resp is not None
    assert resp["token"] == 1
    assert resp["outbound_packet_seq_minus_one"] == 213
    assert resp["next_packet_seq"] == 214           # MCU expects AP packets from 214
    assert resp["reliable_base_byte"] == 0
    assert resp["next_reliable_send"] == 1          # first reliable packet is seq 1
    assert resp["next_reliable_receive"] == 0


def test_internal_sync_response_sequence_wraparound():
    """d[2]=255 wraps the outbound sequence to 0, matching u8 strb semantics."""
    import nuxel_bbd_tl as tl
    resp = tl.parse_internal_sync_response(bytes([1, 9, 255, 0, 255, 0, 0, 0]))
    assert resp["next_packet_seq"] == 0
    assert resp["next_reliable_send"] == 0


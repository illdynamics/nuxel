#!/usr/bin/env python3
"""Bounded receive-side demultiplex for MEIF frames in the shared MCU bridge.

This module is deliberately offline-only and transport-free.  It recognizes the
verified host/firmware MEIF framing (WrapPacketAndSend: LE 0x93a5 start,
0xa5-stuffing, 0xa5 0x68 tail) and the verified normal 0x000b measurement
structure, and returns raw payloads to a caller.  It never invents a fix,
never fills an unknown time/ambiguity field and never publishes a position.
"""
from __future__ import annotations

import struct

FRAME_START = b"\xa5\x93"
TAIL = b"\xa5\x68"
STUFF = 0xA5
MAX_FRAME = 0x802
MAX_QUEUE = 64


def unescape_frame_body(body: bytes) -> bytes:
    out = bytearray()
    i = 0
    while i < len(body):
        b = body[i]
        if b == STUFF:
            if i + 1 >= len(body) or body[i + 1] != STUFF:
                raise ValueError("bad MEIF byte stuffing")
            out.append(STUFF)
            i += 2
        else:
            out.append(b)
            i += 1
    return bytes(out)


class MeifFrameParser:
    """Incremental, bounded parser for MEIF AP frames in one byte stream."""

    def __init__(self):
        self.buf = bytearray()
        self.frames = 0
        self.dropped = 0

    def push(self, data: bytes):
        if not isinstance(data, (bytes, bytearray)):
            raise TypeError("bytes required")
        self.buf.extend(data)
        if len(self.buf) > MAX_FRAME * 8:
            self.dropped += len(self.buf) - MAX_FRAME * 4
            del self.buf[:-MAX_FRAME * 4]
        out = []
        while True:
            start = self.buf.find(FRAME_START)
            if start < 0:
                # keep a possible partial start marker
                if self.buf.endswith(FRAME_START[:1]):
                    del self.buf[:-1]
                else:
                    self.buf.clear()
                break
            if start:
                del self.buf[:start]
            tail = self.buf.find(TAIL, len(FRAME_START))
            if tail < 0:
                if len(self.buf) > MAX_FRAME:
                    del self.buf[:len(FRAME_START)]
                    self.dropped += 1
                    continue
                break
            raw = bytes(self.buf[len(FRAME_START):tail])
            del self.buf[:tail + len(TAIL)]
            try:
                payload = unescape_frame_body(raw)
            except ValueError:
                self.dropped += 1
                continue
            if len(payload) < 2:
                self.dropped += 1
                continue
            self.frames += 1
            out.append(payload)
            if len(out) >= MAX_QUEUE:
                break
        return out


def decode_normal_measurement(payload: bytes):
    """Bounds-check a normal 0x000b payload with the recovered layout.

    This is a structural gate, not a fix producer.  It validates the message
    id, block count, 0x2003 satellite count and record stride before any
    downstream observation reconstruction is allowed.
    """
    if not isinstance(payload, bytes) or len(payload) < 20:
        raise ValueError("normal measurement payload too short")
    msg_id, declared = struct.unpack_from("<HH", payload, 0)
    if msg_id != 0x000B:
        raise ValueError("not a normal MEIF measurement")
    count = struct.unpack_from("<H", payload, 16)[0]
    if count > (len(payload) - 20) // 4:
        raise ValueError("impossible block count")
    pos = 20
    total_sv = 0
    for _ in range(count):
        if len(payload) - pos < 4:
            raise ValueError("truncated block header")
        kind, size = struct.unpack_from("<HH", payload, pos)
        if size < 8 or pos + size > len(payload) or kind not in (0x2001, 0x2002, 0x2003):
            raise ValueError("truncated block")
        block = payload[pos:pos + size]
        if kind == 0x2003:
            n = struct.unpack_from("<H", block, 6)[0]
            total_sv += n
            if total_sv > 48 or 8 + n * 40 > size:
                raise ValueError("satellite count exceeds block or bound")
        pos += size
    if pos != len(payload):
        raise ValueError("unaccounted trailing bytes")
    return {"message_id": msg_id, "declared_length": declared,
            "blocks": count, "satellites": total_sv}

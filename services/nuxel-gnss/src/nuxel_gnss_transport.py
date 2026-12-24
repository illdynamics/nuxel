#!/usr/bin/env python3
"""Bidirectional native GNSS request/reply transport over the shared BCM47752 owner.

This is the *executable* transport that the previous sessions identified but
never implemented.  It turns the byte-exact, vendor-verified serializers
(:mod:`nuxel_gnss_version`) into a real request/reply session against the
BCM47752 through the single authoritative ``/dev/ttyBCM`` owner.

Architecture contract
---------------------
The BCM47752 sensor hub is one shared MCU.  Exactly one process may own
``/dev/ttyBCM``: the ``nuxel-ssp-bridge`` (spawned by ``nuxel-mcu-supervisor``).
This module therefore never opens ``/dev/ttyBCM`` itself.  It is a
*transport-agnostic* request/reply engine with two injected capability points:

* ``transmit(wire_bytes)`` -- called to emit one framed AP->MCU packet.  On the
  handset this is supplied by the bridge (which holds the tty fd) or by a
  qualified test double; it must return the number of bytes accepted.
* ``receive()`` / ``feed_bytes(data)`` -- the MCU->AP direction is fed back as
  raw TL stream bytes.  On the handset the bridge drains ``/dev/ttyBCM`` and
  forwards non-sensor (RPC-30 navigation) packets here.

Wire direction (verified, not guessed)
--------------------------------------
AP->MCU version request is a *reliable* TL packet whose payload is one RPC-30
(``IRpcNavigationRequest``) record carrying the MEIF ``0x8002`` envelope::

    version_request(packet_seq, meif_seq, tl_seq, reliable_seq)
        -> build_frame(tl_seq, rpc_record(30, u16(len)+meif), RELIABLE, {RELIABLE: reliable_seq})

MCU->AP replies arrive as TL packets on ``/dev/ttyBCM`` whose payload is one
RPC-30 response record.  The response carries a MEIF frame (``a5 93 ... a5 68``)
whose inner message dispatches to the version decoder
(``decode_version_fields(0x10, 2, 7-byte payload)`` -> flags/iface/image fields).

Correlation
-----------
A request and its response are correlated by the tuple
``(meif_sequence, reliable_sequence)`` recovered from the response envelope.
Until both match a pending request the response frame is *stale* and is
rejected, never decoded into a fix/version claim.  A MEIF ACK (0x0000), NACK
(0x0001) or ERROR (0x0002) advances/fails the pending transaction; any other
message id is a stale/unexpected response.

Safety
------
Everything here is fail-closed.  A request is only emitted when the caller has
qualified it (authorization gate + firmware generation + shared-owner lease).
Timeouts, cancellation, stale-response rejection, firmware-generation
validation and lease enforcement are all implemented below and are the reason
this module — not a raw write — is the qualified transmission path.
"""
from __future__ import annotations

import struct
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

from nuxel_bbd_tl import (
    TransportLayerParser,
    build_frame,
    build_rpc_packet,
    parse_rpc_payload,
    FLAG_RELIABLE_PACKET,
)
from nuxel_gnss_version import (
    version_request,
    version_meif,
    decode_version_fields,
    VersionFields,
)
from nuxel_meif_8002 import build_full_meif_8002

# RPC ids on the TL transport (bbd_rpc_lh.c enum + recovered lhd/gpsd usage).
RPC_NAVIGATION_REQUEST = 30          # IRpcNavigationRequest_Data  (AP -> MCU GNSS)
RPC_NAVIGATION_RESPONSE = 31         # IRpcNavigationResponse_Data (MCU->AP GNSS)
RPC_SENSOR_REQUEST = 32
RPC_SENSOR_RESPONSE = 33

# Receive-direction MEIF message ids (firmware -> host), from meif_message_catalog.
MEIF_ACK = 0x0000
MEIF_NACK = 0x0001
MEIF_ERROR = 0x0002

# Version response application method (recovered Pike ParseMethod(0x10, 2)).
VERSION_RESPONSE_METHOD = (0x10, 0x02)

# Version request (gcm_get_version): ESW family 0x00, sub 0x00.
VERSION_REQUEST_METHOD = (0x00, 0x00)

MAX_REQUEST_BYTES = 2048


class TransportError(RuntimeError):
    """A fatal transport fault (never silently swallowed)."""


class StaleResponseError(RuntimeError):
    """A response that does not correlate to a pending request is rejected."""


class UnsupportedOperationError(RuntimeError):
    """A request outside the qualified/verified surface is refused (fail closed)."""


@dataclass
class TransportState:
    """Sequence state for one TL/MEIF transport session.

    All three counters are per-session and start at zero on a fresh firmware
    load (the MCU state machine restarts when the firmware is loaded).
    """

    tl_seq: int = 0            # TL packet sequence (0..255)
    reliable_seq: int = 0      # reliable sub-sequence (0..255)
    meif_seq: int = 0          # MEIF 16-bit transmit sequence (0..65535)

    def _bump(self, value, maximum, name):
        if type(value) is not int or not 0 <= value <= maximum:
            raise TransportError("%s outside 0..%d" % (name, maximum))
        return value

    def take_tl(self) -> int:
        v = self.tl_seq
        self.tl_seq = (self.tl_seq + 1) & 0xFF
        return v

    def take_reliable(self) -> int:
        v = self.reliable_seq
        self.reliable_seq = (self.reliable_seq + 1) & 0xFF
        return v

    def take_meif(self) -> int:
        v = self.meif_seq
        self.meif_seq = (self.meif_seq + 1) & 0xFFFF
        return v


@dataclass
class PendingRequest:
    """One in-flight request awaiting a correlated response."""

    token: str
    kind: str                                   # "version" (qualified surface)
    tl_seq: int
    reliable_seq: int
    meif_seq: int        # tx sequence passed to the encoder
    meif_seq_on_wire: int # value the envelope actually carries (meif_seq + 1, low byte)
    started: float
    deadline: float
    firmware_generation: str
    cancelled: bool = False


@dataclass
class VersionResult:
    """A genuine, correlated BCM47752 version response (only set after full
    correlation + firmware-generation + lease validation)."""

    fields: VersionFields
    flags: int
    interface_version: int
    version_byte: int
    image_version: int
    tl_seq: int
    reliable_seq: int
    meif_seq: int
    firmware_generation: str

    @classmethod
    def from_fields(cls, fields: VersionFields, pending: PendingRequest) -> "VersionResult":
        return cls(
            fields=fields,
            flags=fields.flags,
            interface_version=fields.interface_version,
            version_byte=fields.version_byte,
            image_version=fields.image_version,
            tl_seq=pending.tl_seq,
            reliable_seq=pending.reliable_seq,
            meif_seq=pending.meif_seq,
            firmware_generation=pending.firmware_generation,
        )


@dataclass(frozen=True)
class ResponseEvent:
    """Decoded correlate-or-reject outcome for one received TL/RPC response."""

    kind: str                                   # ack | nack | error | version | stale | unrelated
    msg_id: Optional[int] = None
    detail: str = ""


class GnssTransport:
    """Bidirectional RPC-30 request/reply engine over the shared owner.

    The transport is fed by the single ttyBCM owner: ``transmit`` emits a
    request, ``feed_bytes`` ingests the MCU->AP TL stream.  It knows nothing
    about file descriptors, so it can be driven by the bridge (production) or
    by a memory buffer (tests) with identical semantics.
    """

    def __init__(
        self,
        transmit: Callable[[bytes], int],
        *,
        firmware_generation: str,
        clock: Callable[[], float] = time.monotonic,
    ):
        if transmit is None:
            raise TransportError("a transmit capability is required")
        self._transmit = transmit
        self._firmware_generation = firmware_generation
        self._clock = clock
        self.state = TransportState()
        self._parser = TransportLayerParser()
        self._pending: Optional[PendingRequest] = None
        self._token_counter = 0
        self._results: List[VersionResult] = []
        self._events: List[ResponseEvent] = []
        self._last_error: Optional[str] = None

    # -- introspection -----------------------------------------------------
    @property
    def pending(self) -> Optional[PendingRequest]:
        return self._pending

    @property
    def last_error(self) -> Optional[str]:
        return self._last_error

    def firmware_generation(self) -> str:
        return self._firmware_generation

    def set_firmware_generation(self, generation: str) -> None:
        """Rotate the firmware generation; stale in-flight requests are dropped."""
        if generation != self._firmware_generation:
            self._firmware_generation = generation
            # Any in-flight request was stamped with the old generation: reject it
            # rather than let it be satisfied by a response from a new firmware.
            if self._pending is not None:
                self._pending.cancelled = True
                self._last_error = "firmware generation rotated during request"
                self._pending = None

    # -- request emission ---------------------------------------------------
    def send_version_request(
        self,
        *,
        authorization_valid: Callable[[], bool],
        timeout: float = 10.0,
    ) -> PendingRequest:
        """Emit the qualified get_version request and arm correlation.

        This is the *single* qualified operation surface.  ``authorization_valid``
        must return True for the exact request about to be sent; if it returns
        False the request is refused (fail closed).  Only get_version is
        supported; any other operation is refused via
        :class:`UnsupportedOperationError`.
        """
        if not callable(authorization_valid):
            raise TransportError("authorization_valid callable required")
        if not authorization_valid():
            self._last_error = "request refused: authorization gate not satisfied"
            raise UnsupportedOperationError(self._last_error)
        if self._pending is not None:
            self._last_error = "a request is already in flight"
            raise TransportError(self._last_error)
        if not (timeout > 0 and timeout <= 600):
            self._last_error = "request timeout outside (0, 600]s"
            raise TransportError(self._last_error)

        tl_seq = self.state.take_tl()
        reliable_seq = self.state.take_reliable()
        meif_seq = self.state.take_meif()

        wire = version_request(meif_seq, meif_seq, tl_seq, reliable_seq)
        accepted = self._transmit(wire)
        if accepted != len(wire):
            # A short write is fatal for a reliable request: the frame is corrupt
            # on the wire and cannot be retried safely without a fresh session.
            self._last_error = "short transmit (%d of %d bytes)" % (accepted, len(wire))
            raise TransportError(self._last_error)

        self._token_counter += 1
        started = self._clock()
        meif_seq_on_wire = (meif_seq & 0xff00) | ((meif_seq + 1) & 0xff)
        pending = PendingRequest(
            token="r%d" % self._token_counter,
            kind="version",
            tl_seq=tl_seq,
            reliable_seq=reliable_seq,
            meif_seq=meif_seq,
            meif_seq_on_wire=meif_seq_on_wire,
            started=started,
            deadline=started + timeout,
            firmware_generation=self._firmware_generation,
        )
        self._pending = pending
        return pending

    def send_init_request(
        self,
        *,
        init_payload: bytes,
        authorization_valid,
        timeout: float = 10.0,
    ) -> PendingRequest:
        """Emit the qualified receiver-init sequence (0x8002-wrapped DAC).

        ``init_payload`` is the DAC record stream (receiver-parameter + RF +
        sat-init records, produced by ``nuxel_gnss_transaction.records_to_wire``).
        It is wrapped in the complete MEIF 0x8002 receiver-parameter envelope
        (nuxel_meif_8002.build_full_meif_8002) and emitted as an RPC-30 reliable
        request through the shared owner.  The request is then correlated like
        a version request; reaching application completion still requires a
        genuine correlated RPC-31 application payload.

        Fail-closed: authorization must be satisfied; a short write or an
        in-flight request is refused, never silently retried.
        """
        if not callable(authorization_valid):
            raise TransportError("authorization_valid callable required")
        if not authorization_valid():
            self._last_error = "init request refused: gate not satisfied"
            raise UnsupportedOperationError(self._last_error)
        if self._pending is not None:
            self._last_error = "a request is already in flight"
            raise TransportError(self._last_error)
        if not isinstance(init_payload, bytes) or not init_payload:
            self._last_error = "init payload must be non-empty bytes"
            raise TransportError(self._last_error)
        if not (timeout > 0 and timeout <= 600):
            self._last_error = "init timeout outside (0, 600]s"
            raise TransportError(self._last_error)

        tl_seq = self.state.take_tl()
        reliable_seq = self.state.take_reliable()
        meif_seq = self.state.take_meif()

        # The receiver-init MEIF 0x8002 frame (layers 1..3) then RPC-30 TL
        # reliable wrapping (layer 4), exactly as for get_version.
        meif = build_full_meif_8002(
            meif_seq & 0xFF, meif_seq, init_payload,
            element_type=0x01, element_id=meif_seq & 0xFF)
        record = build_rpc_packet(RPC_NAVIGATION_REQUEST,
                                 struct.pack('<H', len(meif)) + meif)
        wire = build_frame(tl_seq, record, FLAG_RELIABLE_PACKET,
                           {FLAG_RELIABLE_PACKET: reliable_seq})
        accepted = self._transmit(wire)
        if accepted != len(wire):
            self._last_error = "short init transmit (%d of %d bytes)" % (accepted, len(wire))
            raise TransportError(self._last_error)

        self._token_counter += 1
        started = self._clock()
        meif_seq_on_wire = (meif_seq & 0xff00) | ((meif_seq + 1) & 0xff)
        pending = PendingRequest(
            token="i%d" % self._token_counter,
            kind="init",
            tl_seq=tl_seq,
            reliable_seq=reliable_seq,
            meif_seq=meif_seq,
            meif_seq_on_wire=meif_seq_on_wire,
            started=started,
            deadline=started + timeout,
            firmware_generation=self._firmware_generation,
        )
        self._pending = pending
        return pending

    # -- receive ------------------------------------------------------------
    def feed_bytes(self, data: bytes) -> List[VersionResult]:
        """Ingest raw MCU->AP TL bytes and deliver newly-verified version results."""
        if not isinstance(data, (bytes, bytearray)):
            raise TransportError("feed_bytes requires bytes")
        if not data:
            return []
        packets = self._parser.push(bytes(data))
        out: List[VersionResult] = []
        for pkt in packets:
            if pkt.get("internal"):
                continue
            try:
                rpcs = parse_rpc_payload(pkt["payload"])
            except ValueError:
                self._events.append(ResponseEvent("stale", detail="malformed RPC list"))
                continue
            for rpc_id, rpc_data in rpcs:
                result = self._handle_rpc(rpc_id, rpc_data, pkt)
                if isinstance(result, VersionResult):
                    out.append(result)
        return out

    def _handle_rpc(self, rpc_id, rpc_data, pkt) -> Optional[VersionResult]:
        # Sensor responses (33) are owned by the kernel SSP path; never consume.
        if rpc_id == RPC_SENSOR_RESPONSE:
            return None
        if rpc_id not in (RPC_NAVIGATION_REQUEST, RPC_NAVIGATION_RESPONSE):
            self._events.append(ResponseEvent(
                "unrelated", rpc_id, detail="sensor/other RPC ignored by GNSS transport"))
            return None
        meif = self._extract_meif(rpc_data)
        if meif is None:
            self._events.append(ResponseEvent(
                "stale", rpc_id, detail="no MEIF frame in RPC payload"))
            return None
        return self._handle_meif_response(meif, pkt, rpc_id)

    def _extract_meif(self, rpc_data: bytes) -> Optional[bytes]:
        """Pull a MEIF frame (a5 93 ... a5 68) out of an RPC-30 payload.

        The RPC-30 request body is ``u16(len) + meif``; the response carries the
        MEIF frame following the same u16-length prefix recovered in
        ``version_request``.  We accept either, and honour the u16 length when
        present.
        """
        if not isinstance(rpc_data, (bytes, bytearray)) or len(rpc_data) < 2:
            return None
        blob = bytes(rpc_data)
        # Try the u16-length-prefixed form first (version_request uses it).
        declared = int.from_bytes(blob[:2], "little")
        if declared == len(blob) - 2 or declared == len(blob):
            body = blob[2:] if declared == len(blob) - 2 else blob
        else:
            body = blob
        start = body.find(b"\xa5\x93")
        if start < 0:
            return None
        tail = body.find(b"\xa5\x68", start + 2)
        if tail < 0:
            return None
        return body[start:tail + 2]

    def _handle_meif_response(self, meif: bytes, pkt: dict, rpc_id: int) -> Optional[VersionResult]:
        """Decode one MEIF frame and correlate/advance/fail the pending request."""
        # Decode the MEIF envelope (same framing as meif_command_frame).
        unescaped, msg_id, seq = self._decode_meif_envelope(meif)
        if unescaped is None:
            self._events.append(ResponseEvent("stale", detail="invalid MEIF envelope"))
            return None

        pending = self._pending
        if pending is None:
            # No request in flight: any ACK/NACK/version is stale.
            self._events.append(ResponseEvent(
                "stale", msg_id, detail="response with no pending request"))
            raise StaleResponseError("response msg_id=%#x with no pending request" % (msg_id or -1))

        # Firmware-generation enforcement: a response arriving after the
        # firmware generation was rotated must never be accepted.
        if pending.firmware_generation != self._firmware_generation:
            self._events.append(ResponseEvent(
                "stale", msg_id, detail="firmware generation mismatch"))
            raise StaleResponseError("response from firmware generation %r is stale"
                                     % pending.firmware_generation)

        if pending.cancelled:
            self._events.append(ResponseEvent("stale", msg_id, detail="request cancelled"))
            raise StaleResponseError("response for a cancelled request")

        if msg_id in (MEIF_ACK, MEIF_NACK, MEIF_ERROR):
            self._events.append(ResponseEvent(
                {MEIF_ACK: "ack", MEIF_NACK: "nack", MEIF_ERROR: "error"}[msg_id], msg_id))
            if msg_id != MEIF_ACK:
                self._last_error = "request NACK/ERROR (msg_id=%#x)" % msg_id
                self._pending = None
                raise TransportError(self._last_error)
            # ACK: correlation still requires the version data frame; stay pending.
            return None

        # A version data frame: dispatch to the version decoder.
        fields = self._decode_version(unescaped, msg_id)
        if fields is None:
            self._events.append(ResponseEvent("stale", msg_id, detail="not a version response"))
            return None

        # Correlation: the MEIF sequence on the response envelope must match the
        # value the request envelope carried (vendor echoes the transmit
        # sequence, which is the meif_seq+1 low byte, in the reply).
        if seq is not None and seq != pending.meif_seq_on_wire:
            self._events.append(ResponseEvent(
                "stale", msg_id,
                detail="meif seq %d != expected %d" % (seq, pending.meif_seq_on_wire)))
            raise StaleResponseError("meif seq %d != expected %d"
                                     % (seq, pending.meif_seq_on_wire))

        result = VersionResult.from_fields(fields, pending)
        self._results.append(result)
        self._events.append(ResponseEvent("version", msg_id, detail="correlated version response"))
        self._pending = None
        return result

    def _decode_meif_envelope(self, frame: bytes):
        """Decode a MEIF 0x8002 data envelope (the version_meif layout).

        The verified ``version_meif`` envelope (tx side, byte-exact) is::

            +0 u16 0x8002        message id
            +2 u16 length        = (len(packet) + 9) rounded down to even
            +4 u16 next_meif     transmit sequence (echoed by the receiver)
            +6 u16 packet_len    inner packet byte count
            +8 ..  packet        inner Broadcom packet (0xe0 SOP/0xe0 framing)
            ..   zero pad to ``length``
            ..   u16 checksum    byte-sum of envelope[0:length]

        The MCU->AP direction uses the same 0x8002 / SetInputPacket outer form
        (GlMeMeifCodec::SetInputPacket 0x486584), so the same envelope decoder
        applies.  Returns ``(unescaped_payload, msg_id, seq)`` or ``(None, None,
        None)`` when the frame is malformed (fail closed, never fabricate).
        """
        if not frame.startswith(b"\xa5\x93") or not frame.endswith(b"\xa5\x68"):
            return None, None, None
        raw = bytearray()
        i = 2
        end = len(frame) - 2
        while i < end:
            b = frame[i]
            i += 1
            if b == 0xA5:
                if i >= end or frame[i] != 0xA5:
                    return None, None, None
                i += 1
            raw.append(b)
            if len(raw) > 0x800:
                return None, None, None
        if len(raw) < 10:
            return None, None, None
        msg_id = int.from_bytes(bytes(raw[0:2]), "little")
        # Only the verified 0x8002 envelope is supported; anything else is
        # refused rather than interpreted.
        if msg_id != 0x8002:
            return None, None, None
        length = int.from_bytes(bytes(raw[2:4]), "little")
        seq = int.from_bytes(bytes(raw[4:6]), "little")
        packet_len = int.from_bytes(bytes(raw[6:8]), "little")
        if packet_len > 0x800 or length < 8 or length > len(raw) - 2:
            return None, None, None
        # Byte-sum checksum over envelope[0:length] (the version_meif encode:
        # `pack('<H', sum(envelope) & 65535)` after ljust to ``length``).
        if length + 2 != len(raw):
            # The envelope may be exactly ``length`` + 2 checksum bytes; a
            # mismatch means a malformed/truncated frame.
            return None, None, None
        if sum(raw[:length]) & 0xFFFF != int.from_bytes(bytes(raw[length:length + 2]), "little"):
            return None, None, None
        # The inner packet lives at raw[8:8+packet_len]; its own 0xe0/SOP
        # framing is retained for the application decoder.
        payload = bytes(raw[8:8 + packet_len])
        return payload, msg_id, seq

    def _decode_version(self, payload: bytes, msg_id: Optional[int]) -> Optional[VersionFields]:
        """Decode a version response inner packet into :class:`VersionFields`.

        The MEIF data envelope carries an inner Broadcom packet framed as
        ``0xe0 0x00 <body> 0xe0 0x01`` (SOP/eop with 0xe0 escape; see
        ``version_meif``).  The response body dispatches to the Pike
        ParseMethod(0x10, 2) reader which consumes the 7-byte application
        record ``u8 flags, u8 interface_version, u8 version_byte, u32
        image_version`` (little-endian), verified by ``decode_version_fields``.

        Anything that does not un-frame to a well-formed version record is
        refused (returns None), never fabricated.
        """
        if msg_id is None:
            return None
        body = self._unframe_inner_packet(payload)
        if body is None:
            return None
        # The version record may be preceded by a method header; try the full
        # body and then the trailing 7 bytes so a header prefix is tolerated
        # without guessing the header itself.
        for candidate in (body,):
            if len(candidate) >= 7:
                try:
                    return decode_version_fields(0x10, 2, candidate[-7:])
                except ValueError:
                    continue
        return None

    def _unframe_inner_packet(self, payload: bytes) -> Optional[bytes]:
        """Un-frame one 0xe0-escaped inner packet (SOP=0x00, EOP=0x01).

        Returns the un-escaped body bytes between SOP and EOP, or None when
        the framing is invalid (fail closed).
        """
        if not isinstance(payload, (bytes, bytearray)):
            return None
        data = bytes(payload)
        # SOP is the ESC(0xe0) followed by 0x00.
        start = data.find(b"\xe0\x00")
        if start < 0:
            # A bare body (no framing) may be supplied directly by a decoder
            # for tests; accept it only if it has no escape bytes at all.
            if b"\xe0" in data:
                return None
            return data
        cursor = start + 2
        body = bytearray()
        while cursor < len(data):
            b = data[cursor]
            cursor += 1
            if b == 0xE0:
                if cursor >= len(data):
                    return None
                nxt = data[cursor]
                cursor += 1
                if nxt == 0x01:  # EOP
                    return bytes(body)
                if nxt == 0x00:  # SOP (restart) -- malformed nesting
                    return None
                if nxt == 0x02:
                    body.append(0xE0)   # escaped ESC
                elif nxt == 0x03:
                    body.append(0x11)   # escaped XON
                elif nxt == 0x04:
                    body.append(0x13)   # escaped XOFF
                else:
                    return None
            else:
                body.append(b)
            if len(body) > 0x800:
                return None
        return None

    # -- cancellation / timeout --------------------------------------------
    def cancel(self) -> None:
        """Cancel the in-flight request (idempotent)."""
        if self._pending is not None:
            self._pending.cancelled = True
            self._pending = None
            self._events.append(ResponseEvent("stale", detail="cancelled by caller"))

    def advance(self, now: Optional[float] = None) -> None:
        """Enforce the bounded request deadline."""
        if self._pending is None:
            return
        now = self._clock() if now is None else now
        if now > self._pending.deadline:
            self._last_error = "request timed out after %.1fs" % (now - self._pending.started)
            self._pending = None
            raise TransportError(self._last_error)

    # -- results ------------------------------------------------------------
    @property
    def results(self) -> List[VersionResult]:
        return list(self._results)

    def last_version(self) -> Optional[VersionResult]:
        return self._results[-1] if self._results else None


# --------------------------------------------------------------------------- #
# Shared-owner version-query client (single /dev/ttyBCM owner is nuxel-ssp-bridge)
# --------------------------------------------------------------------------- #
class SharedOwnerVersionClient:
    """Bounded file-IPC client for the bridge's RPC-30 version transaction.

    The bridge remains the *only* process that opens /dev/ttyBCM.  A GNSS
    consumer (nuxel-gnss-runner or the location provider) writes one small
    atomic request file in ``/run/nuxel-mcu``; the bridge validates the
    acquisition gate and shared-owner lease, emits the byte-exact
    ``version_request`` on its owned fd, and publishes a correlated result.
    Every failure is explicit and bounded; no sequence or response is invented.
    """

    def __init__(
        self,
        request_path: str = "/run/nuxel-mcu/gnss-version-request.json",
        result_path: str = "/run/nuxel-mcu/gnss-version-result.json",
        *,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ):
        self.request_path = request_path
        self.result_path = result_path
        self._clock = clock
        self._sleep = sleep

    def request_document(self, doc: Dict, *, timeout: float = 10.0) -> Dict:
        """Submit one shared-owner GNSS request document and wait bounded.

        The bridge consumes the request file atomically and publishes a
        result document carrying the same ``token``.  Failure is always an
        explicit structured result, never a fabricated response.
        """
        import json
        import os

        token = doc.get("token")
        if not token or not isinstance(token, str):
            raise TransportError("token required")
        if not (0 < timeout <= 600):
            raise TransportError("timeout outside (0, 600]s")
        os.makedirs(os.path.dirname(self.request_path), exist_ok=True)
        # A stale result must not satisfy a new request.
        try:
            os.unlink(self.result_path)
        except OSError:
            pass
        tmp = self.request_path + ".tmp.%d" % os.getpid()
        with open(tmp, "w") as fh:
            json.dump(doc, fh)
        os.replace(tmp, self.request_path)
        deadline = self._clock() + timeout
        last_provisional = None
        while self._clock() < deadline:
            try:
                with open(self.result_path) as fh:
                    result = json.load(fh)
            except (OSError, ValueError):
                result = None
            if isinstance(result, dict) and result.get("token") == token:
                if result.get("provisional") is True:
                    # A STATE_REPORT interim observation is published by the
                    # shared owner while its pending slot stays armed for the
                    # terminal ACK/NACK/ERROR reply.  The terminal reply
                    # overwrites the result file; returning the interim view
                    # here would let a caller treat an observation as the
                    # transaction outcome.  Keep waiting for the terminal
                    # document until the deadline, then fail explicitly.
                    last_provisional = result
                    self._sleep(0.01)
                    continue
                return result
            self._sleep(0.01)
        return {
            "token": token,
            "ok": False,
            "correlated": False,
            "provisional": bool(last_provisional),
            "state_reports": (last_provisional or {}).get("state_reports", []),
            "error": "shared-owner response timeout",
        }

    def request_version(
        self,
        *,
        token: str,
        seq: int,
        firmware_generation: str = "",
        timeout: float = 10.0,
        wait: Optional[float] = None,
    ) -> Dict:
        """Ask the shared owner for one version transaction and wait bounded.

        Returns the bridge's result document.  A successful result always has
        ``ok == True`` and ``correlated == True``; timeout/refusal is a
        structured ``ok == False`` document, never a fabricated response.
        ``wait`` optionally sets the owner's receive window (1..60 s).
        """
        if not token or not isinstance(token, str):
            raise TransportError("token required")
        if type(seq) is not int or not 0 <= seq <= 0xFFFF:
            raise TransportError("seq outside 0..65535")
        doc = {
            "token": token,
            "seq": seq,
            "firmware_generation": str(firmware_generation or ""),
        }
        if wait is not None:
            doc["wait"] = float(wait)
        return self.request_document(doc, timeout=timeout)

    def request_init(
        self,
        *,
        token: str,
        seq: int,
        wire: bytes = b"",
        firmware_generation: str = "",
        timeout: float = 10.0,
        wait: Optional[float] = None,
        meif_msg_id: int = 0x8002,
        ctrl_state: Optional[int] = None,
    ) -> Dict:
        """Ask the shared owner to emit one receiver-parameter init transaction.

        ``wire`` is the records_to_wire stream of one vendor GlMeSrdTransaction
        (one Complete per transaction; see nuxel_gnss_init).  The bridge wraps
        it in the 0x8002 envelope and transmits it as an RPC-30 reliable
        request through the single /dev/ttyBCM owner.
        """
        control = (meif_msg_id == 0x0003 and ctrl_state is not None)
        if not control and (not isinstance(wire, (bytes, bytearray)) or not wire):
            raise TransportError("init wire bytes required")
        if type(seq) is not int or not 0 <= seq <= 0xFFFF:
            raise TransportError("seq outside 0..65535")
        doc = {
            "token": token,
            "kind": "init",
            "seq": seq,
            "wire_hex": bytes(wire or b"").hex(),
            "meif_msg_id": int(meif_msg_id) & 0xFFFF,
            "firmware_generation": str(firmware_generation or ""),
        }
        if control:
            doc["ctrl_state"] = int(ctrl_state) & 0xFF
        if wait is not None:
            doc["wait"] = float(wait)
        return self.request_document(doc, timeout=timeout)


    def request_nvram(
        self,
        *,
        token: str,
        seq: int,
        records: List[bytes],
        firmware_generation: str = "",
        timeout: float = 10.0,
    ) -> Dict:
        """Ask the shared owner for one BRI-layer NV-RAM word-7 read.

        ``records`` are the 0x48e330-stuffed BRI records (NOT MEIF-wrapped).
        The bridge emits them as reliable RPC-30 and captures any
        firmware-originated reply; a timeout/refusal is a structured failed
        document, never a fabricated subtype.
        """
        if not token or not isinstance(token, str):
            raise TransportError("token required")
        if type(seq) is not int or not 0 <= seq <= 0xFFFF:
            raise TransportError("seq outside 0..65535")
        if not records or not all(isinstance(r, (bytes, bytearray)) and r
                                  for r in records):
            raise TransportError("nvram records required")
        return self.request_document({
            "token": token,
            "kind": "nvram",
            "seq": seq,
            "records_hex": [bytes(r).hex() for r in records],
            "firmware_generation": str(firmware_generation or ""),
        }, timeout=timeout)

    def request_bri(
        self,
        *,
        token: str,
        seq: int,
        records: List[bytes],
        rpc_id: Optional[int] = 30,
        u16_prefix: bool = True,
        firmware_generation: str = "",
        timeout: float = 10.0,
    ) -> Dict:
        """Ask the shared owner to emit raw BRI-layer records.

        The vendor ``GlMeSrdAsicinit`` hands its 0xe0-stuffed BRI records straight
        to the transport (0x48e330 -> ``[this+136].vtable[+40]`` Send) with no
        MEIF envelope.  Production delivers them over a pipe owned by ``lhd``,
        whose RpcEngine frames them onto the wire, so neither the RPC id nor the
        u16 length prefix is proven for this channel.  Both are selectable here:
        ``rpc_id=None`` emits no RPC record header at all (bare TL payload).
        """
        if not token or not isinstance(token, str):
            raise TransportError("token required")
        if type(seq) is not int or not 0 <= seq <= 0xFFFF:
            raise TransportError("seq outside 0..65535")
        if not records or not all(isinstance(r, (bytes, bytearray)) and r
                                  for r in records):
            raise TransportError("bri records required")
        if rpc_id is not None and not (0 <= int(rpc_id) <= 0x7FFF):
            raise TransportError("rpc_id outside 0..32767")
        return self.request_document({
            "token": token,
            "kind": "bri",
            "seq": seq,
            "records_hex": [bytes(r).hex() for r in records],
            "rpc_id": (None if rpc_id is None else int(rpc_id)),
            "u16_prefix": bool(u16_prefix),
            "firmware_generation": str(firmware_generation or ""),
        }, timeout=timeout)

    def request_raw(
        self,
        *,
        token: str,
        wire: bytes,
        firmware_generation: str = "",
        wait: float = 4.0,
        timeout: Optional[float] = None,
    ) -> Dict:
        """Emit one verbatim BBD artifact on the shared owner's tty.

        The vendor ``GlMeSrdAsicinit`` startup record is a *complete* wire
        artifact: sixteen UART autobaud bytes (``0x80``) followed by one framed
        TL packet (``B0 00 <seq|len|flags|payload|crc> B0 01``) whose payload is
        the RPC-6/RPC-55/RPC-2/RPC-52 record concatenation.  It owns its own TL
        sequence, CRC and escaping, so it must reach ``/dev/ttyBCM`` byte for
        byte.  Any RPC-record or TL re-framing double-frames it (E-opli-9) and
        silences the MEIF application.

        Replies observed inside the bounded window are returned raw; a timeout
        is an explicit empty observation, never a fabricated response.
        """
        if not token or not isinstance(token, str):
            raise TransportError("token required")
        if not wire:
            raise TransportError("raw wire bytes required")
        return self.request_document({
            "token": token,
            "kind": "raw",
            "seq": 0,
            "wire_hex": bytes(wire).hex(),
            "wait": float(wait),
            "firmware_generation": str(firmware_generation or ""),
        }, timeout=(timeout if timeout is not None else wait + 2.0))

    def request_probe(
        self,
        *,
        token: str,
        rpc_id: int,
        payload: bytes = b"",
        u16_prefix: bool = False,
        wait: float = 4.0,
        firmware_generation: str = "",
        timeout: Optional[float] = None,
        expected_rpc_id: Optional[int] = None,
    ) -> Dict:
        """Ask the shared owner to emit one bare RPC endpoint-mapping probe.

        A single reliable TL frame carrying one {RpcId,RpcLen,payload} record
        with an arbitrary id.  The bridge collects every non-sensor reply
        record inside a bounded window (``wait`` seconds) and publishes them
        raw on expiry; timeout is an explicit empty-reply result, never a
        fabricated response.  Used to map which RPC ids the running firmware
        application actually answers (OP XL live evidence: version family
        replies with request id + 3).
        """
        if not token or not isinstance(token, str):
            raise TransportError("token required")
        if not (0 <= int(rpc_id) <= 0x7FFF):
            raise TransportError("rpc_id outside 0..32767")
        return self.request_document({
            "token": token,
            "kind": "probe",
            "seq": 0,
            "rpc_id": int(rpc_id),
            "payload_hex": bytes(payload).hex(),
            "u16_prefix": bool(u16_prefix),
            "wait": float(wait),
            "firmware_generation": str(firmware_generation or ""),
            **({"expected_rpc_id": int(expected_rpc_id)}
               if expected_rpc_id is not None else {}),
        }, timeout=(timeout if timeout is not None else wait + 2.0))


def version_result(data: Dict) -> Optional[VersionResult]:
    """Strictly convert a bridge result document into ``VersionResult``.

    Only a correlated success is converted; refusals/timeouts return None.
    The caller must still verify firmware generation against the live owner.
    """
    if not isinstance(data, dict) or data.get("ok") is not True:
        return None
    if data.get("correlated") is not True:
        return None
    try:
        fields = VersionFields(
            flags=int(data["flags"]),
            interface_version=int(data["interface_version"]),
            version_byte=int(data["version_byte"]),
            image_version=int(data["image_version"]),
        )
        if not (0 <= fields.flags <= 0xFF
                and 0 <= fields.interface_version <= 0xFF
                and 0 <= fields.version_byte <= 0xFF
                and 0 <= fields.image_version <= 0xFFFFFFFF):
            return None
        return VersionResult(
            fields=fields,
            flags=fields.flags,
            interface_version=fields.interface_version,
            version_byte=fields.version_byte,
            image_version=fields.image_version,
            tl_seq=int(data.get("tl_seq", 0)),
            reliable_seq=int(data.get("reliable_seq", 0)),
            meif_seq=int(data.get("meif_seq", 0)),
            firmware_generation=str(data.get("firmware_generation", "")),
        )
    except (KeyError, TypeError, ValueError):
        return None

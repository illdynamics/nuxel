"""NV-RAM RF subtype query (Bri_RequestNvRamWord7) recovery + native model.

The RF init subtype that selects the exact Pike rf_apb register set lives in
``GlMeSrdAsicConfig`` field +0x14 (constructor sentinel 0xff) and is only
written by the firmware NV-RAM bring-up path (``Bri_RequestNvRamWord7`` 0x4878d8
during ``InitializeAsic``), NOT by any software SetRfType/SetHwAsicVersion/
SetConfigParameters path in the binary.

This module records the exact NV-RAM word-7 read request records recovered from
the hash-matched DTK9 gpsd machine code (offsets and bytes below), the request
serialization contract (0xe0 byte-stuffing + transport vtable slot +40), and a
typed, fail-closed model of the query.  It does NOT fabricate an NV-RAM
response: the RF subtype must come from a *genuine* firmware-originated reply
captured through the shared MCU owner.

Offline/hardware-denied reference: building a query plan or issuing it with a
stub transport never opens a device and never transmits.
"""
from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import List, Optional

# ---------------------------------------------------------------------------
# Recovered NV-RAM request records (byte-exact from gpsd rodata 0x1557a3/0x7b0/0x7b9)
# ---------------------------------------------------------------------------
# Bri_RequestNvRamWord7 (0x4878d8) selects the record set by the ASIC/RF word
# at [cfg+8] (read at [x19+152] -> [x8+8]):
#   value 2/3/4  -> Pike multi-carrier family (the beyond2lte gps.xml 0x22
#                   post-normalization path) -> 3 records (13B + 9B + 9B)
#   value 1      -> single-radio family -> 1 record (10B) + 2 x 6B words
# The 0xfe/0xff first byte and 0xfc trailing byte are NV-RAM record type
# markers written (not values); ``record`` here is the bytes passed verbatim
# to the NV-RAM request serializer 0x48e330.

# Pike family 3 records (13 + 9 + 9 bytes):
NV_RAM_WORD7_PIKE_RECORDS = (
    bytes.fromhex("fe00fd436c0000c007000000fc"),   # 13 bytes (record 1)
    bytes.fromhex("ff00fd096c0000c0fc"),           #  9 bytes (record 2)
    bytes.fromhex("ff00fd09680000c0fc"),           #  9 bytes (record 3)
)

# Single-radio family 1 record (10 bytes):
NV_RAM_WORD7_SINGLE_RECORD = bytes.fromhex("fe00fd001b07000000fc")

# The 0x80-filled 16-byte word selectors issued between the word-7 reads in the
# complete bri_wait4version wrapper (0x487838): `mov x8,#0x8080...8080` +
# `stp x8,x8,[sp,#8]`, len 0x10. This is the firmware opcode/selector word.
NV_RAM_WORD_SELECTOR_80 = bytes([0x80] * 16)


# ---------------------------------------------------------------------------
# Request serialization (0x48e330) + escape table (identical to PacketManager)
# ---------------------------------------------------------------------------
NV_ESCAPE = 0xE0
NV_ESC_ESCAPE = 0x02
NV_ESC_STATE_A = 0x03          # 0x11 -> e0 03
NV_ESC_STATE_B = 0x04          # 0x13 -> e0 04
NV_STATE_A = 0x11
NV_STATE_B = 0x13


def serialize_nvram_word_request(record: bytes) -> bytes:
    """Byte-stuff an NV-RAM word request the way 0x48e330 does (0xe0 escape).

    This produces the *inner* stuffed request body (the bytes handed to the
    transport vtable slot +40); it does not apply the 0x8002 envelope or the
    0x93a5 framing (the NV-RAM path uses the transport directly, not the MEIF
    codec envelope).
    """
    if not isinstance(record, bytes) or not record:
        raise ValueError("NV-RAM word record must be non-empty bytes")
    out = bytearray()
    for b in record:
        if b == NV_ESCAPE:
            out += bytes((NV_ESCAPE, NV_ESC_ESCAPE))
        elif b == NV_STATE_A:
            out += bytes((NV_ESCAPE, NV_ESC_STATE_A))
        elif b == NV_STATE_B:
            out += bytes((NV_ESCAPE, NV_ESC_STATE_B))
        else:
            out.append(b)
    return bytes(out)


# ---------------------------------------------------------------------------
# Query model (fail-closed; never fabricates a subtype)
# ---------------------------------------------------------------------------
class RfSubtypeState(enum.Enum):
    IDLE = "idle"
    QUERY_ISSUED = "query_issued"
    RESPONSE_RECEIVED = "response_received"    # genuine firmware-originated only
    UNKNOWN = "unknown"                        # sentinel 0xff still unset


@dataclass(frozen=True)
class NvRamQueryPlan:
    """A concrete NV-RAM word-7 query for the selected RF family."""

    records: List[bytes]

    @classmethod
    def pike(cls) -> "NvRamQueryPlan":
        return cls(list(NV_RAM_WORD7_PIKE_RECORDS))

    @classmethod
    def pike_full(cls) -> "NvRamQueryPlan":
        """The complete bri_wait4version ordering: word7 + 0x80 word + word7."""
        return cls([NV_RAM_WORD7_PIKE_RECORDS[0],
                    NV_RAM_WORD_SELECTOR_80,
                    NV_RAM_WORD7_PIKE_RECORDS[1],
                    NV_RAM_WORD7_PIKE_RECORDS[2]])

    @classmethod
    def single(cls) -> "NvRamQueryPlan":
        return cls([NV_RAM_WORD7_SINGLE_RECORD])

    def serialize(self) -> List[bytes]:
        """The stuffed request bodies, in order, for each record."""
        return [serialize_nvram_word_request(r) for r in self.records]


@dataclass
class RfSubtypeQuery:
    """Bounded state machine for the NV-RAM RF subtype query.

    ``send(bytes)`` emits one stuffed request body; ``on_response(subtype)``
    records a *genuine* firmware-originated subtype.  Without a response the
    state remains UNKNOWN (the 0xff sentinel is never substituted).
    """

    _sent: int = 0
    _state: RfSubtypeState = RfSubtypeState.IDLE
    _subtype: Optional[int] = None

    @property
    def state(self) -> RfSubtypeState:
        return self._state

    @property
    def subtype(self) -> Optional[int]:
        return self._subtype

    def issue(self, plan: NvRamQueryPlan, send=None) -> None:
        """Issue the query records.  send is required for a live query."""
        if self._state not in (RfSubtypeState.IDLE, RfSubtypeState.QUERY_ISSUED):
            raise RuntimeError("query already resolved")
        self._state = RfSubtypeState.QUERY_ISSUED
        self._sent = len(plan.serialize())
        if send is not None:
            for body in plan.serialize():
                send(body)

    def on_response(self, subtype: int) -> None:
        """A genuine firmware-originated RF subtype (from the NV-RAM reply).

        The subtype is the resolved value written to GlMeSrdAsicConfig +0x14
        (NOT the 0xff sentinel, NOT an assumed 0x22).  Reject the sentinel and
        out-of-range values rather than substituting a guess.
        """
        if not 0 <= subtype <= 0x1F:
            raise ValueError("RF subtype outside the 5-bit field")
        if subtype == 0xFF:
            raise ValueError("sentinel 0xff is not a genuine subtype")
        self._subtype = subtype
        self._state = RfSubtypeState.RESPONSE_RECEIVED


if __name__ == "__main__":
    import json
    plan = NvRamQueryPlan.pike()
    out = {
        "pike_records": [r.hex() for r in plan.records],
        "pike_stuffed": [r.hex() for r in plan.serialize()],
        "single_record": NV_RAM_WORD7_SINGLE_RECORD.hex(),
    }
    print(json.dumps(out, indent=2))

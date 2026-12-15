#!/usr/bin/env python3
"""Verified MEIF message-id catalog (Broadcom BCM4775x GLL StarFlagtail).

This module records the *send-direction* MEIF message ids recovered by direct
disassembly of the matched vendor ``gpsd`` (SHA-256 50244738…) for the
G975FXXS9DTK9 release, together with the exact producer function, its virtual
address and the host-object that owns it.  It is a catalog of
disassembly-verified facts, not a command sequencer: the acquisition ORDER and
every non-recovered payload field stay unclaimed until they are traced end to
end.

Three producer families own the 0x81xx ids in ``gpsd``:

* ``GlPePexHostEncoder`` (0x47d490..0x47e2f8) — the host position-engine (PEX)
  encoder that feeds the MicroNav low-power co-processor: host fixes,
  assisted time/position, LTO, NVMEM and MicroNav config.
* ``GlMeMeifCodec`` (0x485b08..0x487528) — the main MEIF wire codec: the
  0x93a5 framing, 0x8002/0x8004 envelopes, 0x8183/0x8185 control frames and
  the 0x818c host-reference frame.
* ``GlMeSrdReceiverParametersProgrammer`` (0x5497d4..0x54f000) — serializes the
  receiver search/track/common parameter blocks into the 0x8101..0x81f9
  message range through the transaction send helper at 0x5d0094.

Nothing below is inferred from a symbol name alone; every id was read from an
immediate ``mov wN,#0x81xx`` plus the enclosing producer that was identified
by symbol boundaries and its vtable call sites.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# PEX host encoder message ids (GlPePexHostEncoder, send direction)
# ---------------------------------------------------------------------------
PEX_HOST_ENCODER = {
    0x8181: ("SendMicroNavLto", 0x47D5C0, "MicroNav LTO aiding (first sub-message)"),
    0x8182: ("SendMicroNavLto", 0x47D5C0, "MicroNav LTO aiding (second sub-message)"),
    0x8183: ("SendMicroNavConfig", 0x47D974, "MicroNav config; j,t passthrough args"),
    0x8187: ("SendAsstTime", 0x47DBD0, "assisted reference time"),
    0x818B: ("SendAsstPos", 0x47DEC4, "assisted position"),
    0x818C: ("SendMicroNavFixStatus", 0x47DC78, "host fix status fed back to MicroNav"),
    0x818E: ("SendReqInfo / SendUtcTimeAiding", 0x47DFF0, "PEX request info / UTC time aiding"),
    0x81D0: ("SendNvMemInfoToMicroNav", 0x47DA64, "NVMEM info to MicroNav"),
}

# ---------------------------------------------------------------------------
# Main MEIF wire codec ids (GlMeMeifCodec)
# ---------------------------------------------------------------------------
MEIF_CODEC = {
    0x8002: ("EncodeData", 0x48637C, "general data envelope (0x8002)"),
    0x8004: ("SetInputPacket decode branch", 0x4865F8, "received 0x8004 branch id"),
    0x8183: ("SendMicroNavConfig", 0x487208, "18-byte control sub-frame, +0x114 checksum"),
    0x8185: ("SetHeartbeat", 0x48735C, "14-byte heartbeat sub-frame, +0x112 checksum"),
    0x818C: ("SetInputPacket host-ref frame", 0x485CC4, "host reference/position frame (0x818c)"),
}

# ---------------------------------------------------------------------------
# Receiver-parameters programmer message ids (send direction), recovered from
# the serialization walk at 0x74acd0..0x74b1c0 which funnels each block into
# the transaction send helper 0x5d0094.  The payload layouts and exact
# argument encodings are NOT yet individually recovered; only the id and the
# programmer sub-block that emits it are recorded here.
# ---------------------------------------------------------------------------
RECEIVER_PARAMETER_IDS = {
    0x8101, 0x810A, 0x8115, 0x811E, 0x8125, 0x812F, 0x813E, 0x8146, 0x814D,
    0x8150, 0x8168, 0x816D, 0x8171, 0x817C, 0x8185, 0x818D, 0x8194, 0x819F,
    0x81A0, 0x81A1, 0x81A2, 0x81AB, 0x81B1, 0x81B2, 0x81B5, 0x81B9, 0x81C0,
    0x81C1, 0x81C7, 0x81C8, 0x81CE, 0x81D8, 0x81E3, 0x81E6, 0x81EE, 0x81F9,
}

# 0x81b5 is by far the most-frequently referenced id in gpsd (27 immediate
# references); it is a common housekeeping/ack-adjacent message, but its exact
# role is not yet reduced to a single producer, so it is intentionally left
# with UNKNOWN semantic rather than guessed.
UNKNOWN_SEMANTIC_IDS = {
    0x81B5: "most-frequent id (27 refs); semantic not yet reduced to one producer",
}


# SetInputPacket branches are receive-side evidence, not AP encoders.
# The same numeric id can occur in multiple directions and families.
CODEC_RX_REFERENCES = frozenset({0x8004, 0x818C})


def producers_for(msg_id: int) -> list[str]:
    """Return catalog families that reference the id, not a send allowlist."""
    found: list[str] = []
    if msg_id in PEX_HOST_ENCODER:
        found.append("GlPePexHostEncoder")
    if msg_id in MEIF_CODEC:
        found.append("GlMeMeifCodec")
    if msg_id in RECEIVER_PARAMETER_IDS:
        found.append("GlMeSrdReceiverParametersProgrammer")
    if msg_id in UNKNOWN_SEMANTIC_IDS:
        found.append("unknown")
    return found


def catalog() -> dict:
    """Serializable, id-sorted view of the full verified catalog."""
    out = {}
    order = sorted(set(PEX_HOST_ENCODER) | set(MEIF_CODEC)
                   | RECEIVER_PARAMETER_IDS | set(UNKNOWN_SEMANTIC_IDS))
    for mid in order:
        entry = {"id": f"0x{mid:04x}", "producers": producers_for(mid)}
        if mid in PEX_HOST_ENCODER:
            fn, addr, meaning = PEX_HOST_ENCODER[mid]
            entry["pex"] = {"function": fn, "address": f"0x{addr:x}", "meaning": meaning}
        if mid in MEIF_CODEC:
            fn, addr, meaning = MEIF_CODEC[mid]
            entry["codec"] = {"function": fn, "address": f"0x{addr:x}", "meaning": meaning,
                              "direction": "rx" if mid in CODEC_RX_REFERENCES else "tx"}
        if mid in UNKNOWN_SEMANTIC_IDS:
            entry["unknown"] = UNKNOWN_SEMANTIC_IDS[mid]
        out[mid] = entry
    return out


if __name__ == "__main__":
    import json
    print(json.dumps(catalog(), indent=2, sort_keys=True))

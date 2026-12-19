"""Recovered Pike/BCM47752 RF calibration constants (native, zero-Android).

Every value here was dumped from relocated-image execution of the hash-matched
DTK9 ``gpsd`` (SHA-256
502447386fbf55b7174827d61bb8f5b32d53dcbddba860ab9c79b489e98133fd), not
guessed from static symbol names.  Sources and offsets are documented inline.

Offline/hardware-denied: importing this module never opens a device and never
transmits.  The values are fed to the byte-exact serializers in
``esw_rpc_stream`` by the native init orchestration.

The RF init subtype (``GlMeSrdAsicConfig`` offset +0x14, ctor sentinel 0xff)
is firmware/NV-RAM-gated and is NOT a constant recoverable offline; it is
declared as an explicit, unresolved input so no production caller can silently
default it.
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# rf_init_type (44 bytes) — constant for the Pike branch (RF version 3/4).
# Dumped from GlMeSrdRfInit4755::GetRfInit (0x4baffc); values trace to the
# rodata tables at 0xe2140 / 0xe2390.
# ---------------------------------------------------------------------------
RF_INIT_TYPE_BYTES = bytes.fromhex(
    "df3cc67e8457e9c1bc4fc4528bec2e90"
    "e77f5d04b30e0000"
    "eccbb12756c8ea88dc8f1577002b2d00"
    "22686300")

RF_INIT_U32S = (
    0x7EC63CDF, 0xC1E95784, 0x52C44FBC, 0x902EEC8B, 0x045D7FE7,
    0x00000EB3, 0x27B1CBEC, 0x88EAC856, 0x77158FDC, 0x002B2D00,
)
RF_INIT_U16 = 0x6822
RF_INIT_U8 = 0x63


# ---------------------------------------------------------------------------
# rf_rccal_type (11 bytes) — derived from the 26 MHz RF reference clock.
#   rccal[0]  = 26 = round(26_000_000 / 1_000_000)  (0x48d6f8)
#   rccal[1..8] = 0xD0640000 little-endian (constant, 0x48d98c stur x8)
#   rccal[9..10] = 0
# ---------------------------------------------------------------------------
RF_REF_CLOCK_HZ = 26_000_000
RF_RCCAL_BYTES = bytes.fromhex("1a000064d0000000000000")


# ---------------------------------------------------------------------------
# RF reference / CNTIN clock production values (Session XXIV / Op XXXI).
#   SetRefClockParams   (26_000_000 Hz, 2000 ppm-coeff, 300 ppb)
#   SetCntInClockParams (49_152_000 Hz,  300,            1000 ms)
# ---------------------------------------------------------------------------
RF_REF_CLOCK_COEFF_PPM = 2000
RF_REF_CLOCK_COEFF_PPB = 300
CNTIN_CLOCK_HZ = 49_152_000
CNTIN_COEFF_300 = 300
CNTIN_MI_LENGTH_MS = 1000


# ---------------------------------------------------------------------------
# rf_apb analog-radio register (GetAnalogRadioRegisters, RF v4 + external LNA).
# ---------------------------------------------------------------------------
RF_APB_ANALOG_ENTRIES = (
    (0xE0, 0x00EF, 0x00000080),
)


def rf_rccal_list() -> list:
    """rf_rccal 11 bytes as a list (for esw_rpc_stream.RfRccalType)."""
    return list(RF_RCCAL_BYTES)


def rf_init_multi_carr_u32s() -> list:
    """Return the recovered rf_init u32 prefix for the multi-carrier struct.

    The multi-carrier rf_init has 13 u32 slots; the first 10 are the recovered
    single-carrier rf_init u32s, the remaining 3 are firmware/NV-gated and are
    NOT fabricated here (returned as an explicit under-populated list that the
    caller must complete from genuine NV-RAM before transmission).
    """
    return list(RF_INIT_U32S)

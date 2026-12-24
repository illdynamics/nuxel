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
    0x00000EB3, 0x27B1CBEC, 0x88EAC856, 0x77158FDC, 0x002D2B00,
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


# ---------------------------------------------------------------------------
# Multi-carrier rf_init (the production BCM47752 / Pike path).
#
# Recovered byte-exact by executing GlMeSrdRfInit4755 ctor (0x4baf6c) +
# GetRfInit (0x4baffc) under Unicorn against the hash-matched DTK9 gpsd, with
# rf version 3 or 4 (the version the ProgramRfFrequencyPlanPike caller selects
# for the 26 MHz reference clock / RF subtype 1..3 -- see 0x48d3e8..0x48d430).
#
# The struct is FOURTEEN u32 words (not 13), then u16 at +56, u8 at +58:
#   0x7ec63cdf 0xc1e95784 0x52c44fbc 0x902eec8b 0x045d7fe7 0x00000eb3
#   0x27b1cbec 0x88eac856 0x77158fdc 0x002d2b00 0x00636822 0x01070108
#   0x00010002 0x00003030 ; u16 0x21a1 ; u8 = GetRfInit argument (3).
# The u8 is the GetRfInit argument the vendor passes (3); the pad is 0.
# ---------------------------------------------------------------------------
RF_MULTI_CARR_INIT_U32S = (
    0x7EC63CDF, 0xC1E95784, 0x52C44FBC, 0x902EEC8B, 0x045D7FE7,
    0x00000EB3, 0x27B1CBEC, 0x88EAC856, 0x77158FDC, 0x002D2B00,
    0x00636822, 0x01070108, 0x00010002, 0x00003030,
)
RF_MULTI_CARR_INIT_U16 = 0x21A1
RF_MULTI_CARR_INIT_U8 = 3          # the GetRfInit(3) argument, stored at +58

# radio_mode_type = GlMeSrdRfInit4755::GetESWRadioMode(GL_MULTI_CARR_RF_MODE_L1)
# = 0 (verified by executing 0x4bcd48 with the gps.xml MultiCarrRFMode=L1 = 1).
RF_MULTI_CARR_RADIO_MODE_L1 = 0
# cfg+553 flag (GlMeSrdAsicConfig::SetConfigParameters sets it from gps.xml; the
# beyond2lte gps.xml leaves it 1). Emitted as the serializer's w7 flag.
RF_MULTI_CARR_FLAG = 1
# Multi-carrier APB register list: GlMeSrdAsicConfig::GetDebugPokeArDrRegs
# returns 0 entries unless a debug override is configured (it is empty in
# production), so radio_count h = 0 and no APB array is emitted.
RF_MULTI_CARR_APB_ENTRIES = ()


def rf_init_multi_carr_u32s() -> list:
    """Return the 14 recovered multi-carrier rf_init u32 words (production).

    Dumped from relocated-image execution of GlMeSrdRfInit4755::GetRfInit
    (0x4baffc) at RF version 3/4 with the 26 MHz reference clock (the version
    ProgramRfFrequencyPlanPike selects for the beyond2lte frequency plan).
    """
    return list(RF_MULTI_CARR_INIT_U32S)

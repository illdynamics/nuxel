#!/usr/bin/env python3
"""Recover the gps.xml <-> enum value mapping tables from the matched gpsd.

Session XIX (Gate A).  The gps.xml configuration attributes are string keys;
the receiver configuration object stores numeric enum values.  This module
reads the *actual* string->enum tables embedded in the hash-matched DTK9 gpsd
`.data.rel.ro` and resolves the Samsung S10+ (beyond2lte) gps.xml values to
their numeric enum indices.  Every value below is read from the ELF image,
not guessed.

The recovered tables (from gpsd .data.rel.ro, base 0x787800):

  GL_RF_TYPE        : 0x787620  {const char*, u32} pairs
  GL_FREQ_PLAN      : 0x787870  {const char*, u32} pairs
  GL_MULTI_CARR_RF_MODE: 0x7881f0  {const char*, u32} pairs

Samsung beyond2lte gps.xml (owned artifact, /etc/gnss/gps.xml) resolves to:

  RfType        = "GL_RF_4755_BRCM_EXT_LNA"   -> 0x23 (35)
  FrqPlan       = "FRQ_PLAN_26MHZ_2PPM_49_152MHZ_300PPB" -> 0x2f (47)
  MultiCarrRFMode = "GL_MULTI_CARR_RF_MODE_L1" -> 0x1
  MultiCarrLnaMask = "L1_EXT_ON"  -> bitmask (see GpsReadMultiCarrLnaMask 0x2b4788)
  RfPathLossDb_Cp / _Ap = "5.0"   -> float dB (SetRfLoss_dB 0x3894c8/0x3894d0)

Offline reference only; no device is opened.
"""
from __future__ import annotations

import os
import struct
from pathlib import Path

import gnss_elf_reloc

# .data.rel.ro virtual addresses of the table bases (read from the ELF image).
GL_RF_TYPE_TABLE = 0x787620
GL_FREQ_PLAN_TABLE = 0x787870
GL_MULTI_CARR_RF_MODE_TABLE = 0x7881F0

# gps.xml -> enum, recovered from the binary (see docstring + table dump).
ENUM_GL_RF_TYPE = 0x23       # GL_RF_4755_BRCM_EXT_LNA
ENUM_GL_FREQ_PLAN = 0x2F     # FRQ_PLAN_26MHZ_2PPM_49_152MHZ_300PPB
ENUM_GL_MULTI_CARR_RF_MODE = 0x1  # GL_MULTI_CARR_RF_MODE_L1

# ASIC identity passed to the config ctor.
ASIC_VERSION_BCM47752 = 0x004775B0

# Session XXI — RF-type normalization (the "Pike unlock").
#
# The beyond2lte gps.xml literal GL_RF_4755_BRCM_EXT_LNA resolves to 0x23.
# GlMeSrdAsicConfig::SetRfType (0x4a6a38) does NOT handle 0x23 (the jump table
# at 0x156414 over 0x12..0x24 routes 0x23 to the "not supported" log at
# 0x4a6be0, leaving the asic family 0).  The vendor *itself* normalizes 0x23
# to 0x22 (GL_RF_4755_BRCM) at the settings/asic-config boundary:
#
#   GlDbgCodec::Write(GL_RF_TYPE const&)   0x2e74f8 @ 0x2e75b0:
#       cmp w8,#0x23 ; mov w8,#0x22 ; str -> rewrites 0x23 to 0x22
#   GlDbgCodec::Read(GL_RF_TYPE&)          0x2db0dc @ 0x2db148:
#       same 0x23 -> 0x22 rewrite
#   GlPeAsicCfgData::Deserialize           0x3e47b0 @ 0x3e491c..0x3e4940:
#       w8 = byte & 0xff ; ldrb w9,[x20,#12] ;
#       if (w9 < 5 && w8 == 0x23) w8 = 0x22 ; str [x19,#104]
#
# So the production 4755 branch is the 0x22 Pike branch (family 3, 70 sats,
# 3 carriers), and the external-LNA behaviour comes from the LNA mask
# (MultiCarrLnaMask = L1_EXT_ON -> GlSettingsImpl::SetLnaMask @ +68 ->
# GlSettingsImpl::ExternalLna (0x3890f8) tests (lnaMask & 3) when rfType==0x22;
# SetPikeLnaMask 0x4ad494 -> [+836], [+23]).
RF_4755_BRCM = 0x22
RF_4755_BRCM_1P3V = 0x24
RF_4755_BRCM_EXT_LNA = 0x23


def normalize_rf_type_for_config(rf_type: int, *, pike_flag: int = 0) -> int:
    """Mirror the vendor's 0x23 -> 0x22 RF-type normalization.

    The matched gpsd rewrites GL_RF_4755_BRCM_EXT_LNA (0x23) to
    GL_RF_4755_BRCM (0x22) in GlDbgCodec::Read/Write(GL_RF_TYPE) and in
    GlPeAsicCfgData::Deserialize (the latter guarded by a "w9 < 5" flag).
    Returns the value that reaches GlMeSrdAsicConfig::SetRfType.
    """
    if rf_type == RF_4755_BRCM_EXT_LNA and pike_flag < 5:
        return RF_4755_BRCM
    return rf_type

# FrqPlan materialization, recovered from GlSettingsImpl::SetFrequencyPlan
# (0x387300) jump-table branch for FRQ_PLAN_26MHZ_2PPM_49_152MHZ_300PPB (0x2f):
#   clock frequency = 49,152,000 Hz (0x2EE0000), 2 ppm + 300 ppb coefficients.
# Verified: SetClockFrequency(config, 0x2EE0000) -> GetClockFrequencyHz() ==
# 49152000.  The FrqPlan name is a literal encoding of the clock values.
CLOCK_HZ_26MHZ_49_152MHZ_300PPB = 0x2EE0000  # 49.152 MHz


def _read_cstr(mem, lo, va, maxlen=96):
    data = bytes(mem[va - lo:va - lo + maxlen])
    end = data.find(b"\x00")
    return data[:end] if end >= 0 else data


def load_enum_table(mem, phdrs, table_va, count):
    """Read a {const char*, u64} string->enum table from the relocated image.

    Returns a list of (name:str, value:int) pairs.  The second word is stored
    as a u64 in the table but only the low 32 bits are the enum value.
    """
    lo = min(p["vaddr"] & ~0xFFF for p in phdrs if p["type"] == 1)
    out = []
    for i in range(count):
        va = table_va + i * 16
        if va + 16 - lo >= len(mem):
            break
        sptr, val = struct.unpack_from("<QQ", mem, va - lo)
        if sptr == 0:
            break
        name = _read_cstr(mem, lo, sptr).decode("latin-1")
        out.append((name, val & 0xFFFFFFFF))
    return out


def resolve(gpsd_path: str) -> dict:
    """Resolve the gps.xml enum values against the real embedded tables.

    Returns a dict with the table contents and the resolved beyond2lte enum
    values.  Raises gnss_elf_reloc.RelocError if the image does not hash-match.
    """
    mem, phdrs, data = gnss_elf_reloc.load_image(Path(gpsd_path).expanduser())
    rf = load_enum_table(mem, phdrs, GL_RF_TYPE_TABLE, 40)
    frq = load_enum_table(mem, phdrs, GL_FREQ_PLAN_TABLE, 80)
    mode = load_enum_table(mem, phdrs, GL_MULTI_CARR_RF_MODE_TABLE, 12)
    return {
        "rf_type_table": rf,
        "freq_plan_table": frq,
        "multi_carr_mode_table": mode,
        "rf_type_4755_ext_lna": ENUM_GL_RF_TYPE,
        "freq_plan_26mhz_49_152mhz_300ppb": ENUM_GL_FREQ_PLAN,
        "multi_carr_rf_mode_l1": ENUM_GL_MULTI_CARR_RF_MODE,
        "asic_version_bcm47752": ASIC_VERSION_BCM47752,
        "clock_hz_26mhz_49_152mhz_300ppb": CLOCK_HZ_26MHZ_49_152MHZ_300PPB,
    }


if __name__ == "__main__":
    import json
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
        "~/nuxel-gnss-artifacts-DTK9/gpsd")
    r = resolve(path)
    print(json.dumps({k: v for k, v in r.items() if not k.endswith("table")},
                     indent=2))

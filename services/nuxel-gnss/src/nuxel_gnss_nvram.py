"""Recovered Bri_RequestNvRamWord7 (0x4878d8) NV-RAM request plan.

Vendor Graph:
  * 0x4878d8 chooses record set from GlMeSrdAsicConfig+0x8 (asic family):
    family 2/3/4 -> Pike three 13/9/9-byte records; family 1 -> single-radio.
  * Each record is passed to 0x48e330, which byte-stuffs 0xe0 -> e0 02 and
    delivers the result to GlMeSrdTransportIfc::Send (vtable+0x28).
  * The recovered records are exact for the real beyond2lte config object
    (family 3 / Pike).
"""
from nuxel_rf_subtype import (NvRamQueryPlan, NV_RAM_WORD7_PIKE_RECORDS,
                              NV_RAM_WORD7_SINGLE_RECORD, serialize_nvram_word_request)

PIKE_FAMILIES = (2, 3, 4)


def nvram_records_for_family(asic_family: int):
    if asic_family in PIKE_FAMILIES:
        return NvRamQueryPlan.pike().serialize()
    if asic_family == 1:
        return NvRamQueryPlan.single().serialize()
    raise ValueError("unknown asic family")

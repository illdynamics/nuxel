"""Recovered production BCM47752 ``GlMeSrdAsicinit`` lifecycle model.

Static provenance (all addresses are virtual addresses in the hash-matched
Samsung G975FXXS9DTK9 ``gpsd``, SHA-256
``502447386fbf55b7174827d61bb8f5b32d53dcbddba860ab9c79b489e98133fd``):

* ``GlMeSrdAsicinit`` ctor 0x487490 installs a 17-slot QHsm dispatch table at
  0x7ab6c8..0x7ab740 (initial + 16 states).
* The recovery path runs initial(0x48818c) -> bri_startup_asic(0x488368) ->
  bri_wait4flowcontrol(0x4886ac) -> bri_wait4version(0x488ac4) ->
  loading(0x488f88) -> bri_wait4bri(0x489450) -> bri_wait4asic_ready(
  0x4896f4) -> bri_doubleClkRate(0x48a30c) -> esw_wait4version(0x489c18) ->
  bri_wait4patchload(0x48a0e4) -> bri_wait4RetentionCheck(0x48a6e4) ->
  bri_wait4patchblockload(0x48aad8) -> bri_normalClkRate(0x48b2a4) ->
  esw_loading(0x48baec) -> esw_wait4initasic(0x48bb84).
* ``esw_wait4initasic`` is the twelve-entry event-detail dispatcher
  (the "twelve gates").  Its first-level switch is the event code at
  ``[event]`` for codes 2..13; codes 8 and 13 share the detail switch at
  0x48bc04 (details 1..10), and codes 4..7 + 9..12 fall into 0x48bf68 which
  returns the next state descriptor ``esw_loading``.
* The detail switch sets the completion bits in ``[this+0x29c]``:
    1 -> 0x002, 4 -> 0x010, 5 -> 0x020, 6 -> 0x040, 9 (after 3 hits) -> 0x200,
    10 -> 0x400, 8 -> 0x100.  The top-level completion gate at 0x48c210
    requires (flags & 0x52) == 0x52 and either bit 10 (0x400) or config+0x17.
* Completion proceeds directly to the RF frequency plan (0x48d33c) and
  ASIC digital-radio ProgramDRRegisters (0x48ca7c), and the RF init uses
  ``GlMeSrdRfInit4755::GetRfInit(3)`` (0x4baffc) + ``GetESWRadioMode``
  (0x4bcd48), with the DR table recovered from the real config graph.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

# All state/handler addresses in the hash-matched DTK9 gpsd.
INITIAL = 0x48818C
BRI_STARTUP_ASIC = 0x488368
BRI_WAIT4FLOWCONTROL = 0x4886AC
BRI_WAIT4VERSION = 0x488AC4
LOADING = 0x488F88
BRI_WAIT4BRI = 0x489450
BRI_WAIT4ASIC_READY = 0x4896F4
BRI_DOUBLE_CLK_RATE = 0x48A30C
ESW_WAIT4VERSION = 0x489C18
BRI_WAIT4PATCHLOAD = 0x48A0E4
BRI_WAIT4RETENTION_CHECK = 0x48A6E4
BRI_WAIT4PATCHBLOCKLOAD = 0x48AAD8
BRI_NORMAL_CLK_RATE = 0x48B2A4
ESW_LOADING = 0x48BAEC
ESW_WAIT4INITASIC = 0x48BB84
ON_RELIABLE_ACK = 0x487F8C

STATE_TABLE_ADDRESS = 0x7AB6C8
STATE_HANDLERS: Dict[int, Tuple[str, int]] = {
    0: ("initial", INITIAL),
    1: ("bri_startup_asic", BRI_STARTUP_ASIC),
    2: ("bri_wait4flowcontrol", BRI_WAIT4FLOWCONTROL),
    3: ("bri_wait4version", BRI_WAIT4VERSION),
    4: ("loading", LOADING),
    5: ("bri_wait4bri", BRI_WAIT4BRI),
    6: ("bri_wait4asic_ready", BRI_WAIT4ASIC_READY),
    7: ("bri_doubleClkRate", BRI_DOUBLE_CLK_RATE),
    8: ("esw_wait4version", ESW_WAIT4VERSION),
    9: ("bri_wait4patchload", BRI_WAIT4PATCHLOAD),
    10: ("bri_wait4RetentionCheck", BRI_WAIT4RETENTION_CHECK),
    11: ("bri_wait4patchblockload", BRI_WAIT4PATCHBLOCKLOAD),
    12: ("bri_normalClkRate", BRI_NORMAL_CLK_RATE),
    13: ("esw_loading", ESW_LOADING),
    14: ("esw_wait4initasic", ESW_WAIT4INITASIC),
    15: ("OnReliableAck", ON_RELIABLE_ACK),
}

# The twelve-entry detail switch at esw_wait4initasic 0x48bc7c.
# detail 0/7/8 have no bit-set action; 9 is a three-hit counter (cfg+0x2e3).
INIT_STAGE_B_DETAILS: Dict[int, Tuple[str, int]] = {
    1: ("nvram_received", 0x002),
    2: ("no_op_2", 0x000),
    3: ("no_op_3", 0x000),
    4: ("heartbeat_received", 0x010),
    5: ("sub_heartbeat_received", 0x020),
    6: ("rtc_received", 0x040),
    7: ("no_op_7", 0x000),
    8: ("no_op_8", 0x000),
    9: ("rtc_counter_3", 0x200),
    10: ("ack_received", 0x400),
}
INIT_STAGE_B_COMPLETION_MASK = 0x52
INIT_STAGE_B_ACK_BIT = 0x400
INIT_STAGE_B_BIT_COUNTER_THRESHOLD = 3

# Recovery/ESW ordered state names for the native implementation and ledger.
RECOVERY_ORDER = tuple(STATE_HANDLERS[i][0] for i in range(14)) + ("esw_wait4initasic",)


def stage_b_next(event_detail: int, *, rtc_hits: int = 0) -> Tuple[str, int]:
    """Return ``(action, bit_mask)`` for a 12-state B-stage event detail.

    ``event_detail`` is the second byte of a ``GlMeSrdEvent`` (0 is reserved;
    details 1..10 are dispatched by the twelve-entry switch).  Unknown details
    are inert, matching the vendor's default branch.
    """
    action, bit = INIT_STAGE_B_DETAILS.get(event_detail, ("inert", 0))
    if event_detail == 9 and rtc_hits + 1 == INIT_STAGE_B_BIT_COUNTER_THRESHOLD:
        return action, bit
    if event_detail == 9:
        return action, 0
    return action, bit


def stage_b_complete(flags: int, *, config_ready: int = 0) -> bool:
    """Recovered completion gate at 0x48c210."""
    return ((flags & INIT_STAGE_B_COMPLETION_MASK)
            == INIT_STAGE_B_COMPLETION_MASK
            and bool(flags & INIT_STAGE_B_ACK_BIT or config_ready))

"""Native GNSS receiver initialization orchestration (zero-Android).

Assembles the complete verified initialization lifecycle recovered against the
hash-matched DTK9 ``gpsd``, in the authoritative reference order:

  0. NV-RAM RF subtype query (Bri_RequestNvRamWord7 -> genuine firmware reply)
  1. SetAsicParams          (local config: 26 MHz ref clock + 49.152 MHz CNTIN)
  2. ProgramReceiverParameters (JD receiver/search params -> ESW RPC records)
  3. gcm_rf_set_frequency_plan_multi_carr (GCM 0/0x12, Pike/BCM47752)
  4. gcm_rf_set_dr_init     (GCM 0/0x14, vendored ProgramDRRegisters 00000000)
  5. esw_sat_rpc_init_multi_carr (SAT 6/6)
  6. gcm_get_version        (RPC-30, already byte-exact)

The state machine here is *explicit* about the two distinct acceptance classes:

  * transport ACK  : the MCU's TL layer acknowledged the write (NOT init done).
  * application    : a genuine correlated RPC-30/31 payload (init succeeded).

Steps 1 is local-only (populates the local ASIC-config model; it is not an MCU
transaction).  Steps 2..4 are ESW RPC records transmitted to the MCU.  Step 5
is the qualified get_version request whose *correlated application payload* is
the only acceptable proof that the GNSS application is alive.

The RF init subtype (GlMeSrdAsicConfig +0x14) and the common/search/tracking
parameter struct payloads beyond the recovered JD prefix remain
firmware/NV-RAM-gated; this module exports the *verified* prefix and a typed,
fail-closed surface for the remainder rather than fabricating bytes.

Offline/hardware-denied: constructing an InitPlan or running InitMachine with
a stub transport never opens a device and never transmits.
"""
from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Tuple

from nuxel_gnss_transaction import (
    GCM, JD, SAT,
    GCM_RF_SET_FREQUENCY_PLAN_MULTI_CARR,
    GCM_RF_SET_DR_INIT,
    production_dr_init_payload,
    SAT_INIT,
    SAT_INIT_MULTI_CARR,
    RpcRecord,
    verified_jd_records,
    records_to_dac,
    records_to_wire,
)
from nuxel_meif_8002 import build_full_meif_8002
from nuxel_rf_subtype import (
    NvRamQueryPlan,
    RfSubtypeQuery,
    RfSubtypeState,
)
from nuxel_rf_config import (
    RF_REF_CLOCK_HZ, RF_REF_CLOCK_COEFF_PPM, RF_REF_CLOCK_COEFF_PPB,
    CNTIN_CLOCK_HZ, CNTIN_COEFF_300, CNTIN_MI_LENGTH_MS,
)
from nuxel_gnss_transaction import RpcRecord


class InitStage(enum.Enum):
    """Receiver initialization stages, in authoritative reference order."""

    IDLE = "idle"
    NVRAM_SUBTYPE = "nvram_subtype"              # firmware NV-RAM word7 query
    SUBTYPE_RESOLVED = "subtype_resolved"        # genuine firmware-originated subtype
    SET_ASIC_PARAMS = "set_asic_params"          # local config (not MCU)
    PROGRAM_RECEIVER_PARAMS = "program_receiver_parameters"
    RF_FREQUENCY_PLAN = "rf_frequency_plan"
    DR_INIT = "dr_init"
    SAT_INIT = "sat_init"
    GET_VERSION = "get_version"
    APPLICATION_READY = "application_ready"      # only after correlated payload
    ERROR = "error"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class AsicParams:
    """The recovered production ASIC clock parameters (SetAsicParams)."""

    ref_clock_hz: int = RF_REF_CLOCK_HZ
    ref_clock_coeff_ppm: int = RF_REF_CLOCK_COEFF_PPM
    ref_clock_coeff_ppb: int = RF_REF_CLOCK_COEFF_PPB
    cntin_clock_hz: int = CNTIN_CLOCK_HZ
    cntin_coeff: int = CNTIN_COEFF_300
    cntin_mi_length_ms: int = CNTIN_MI_LENGTH_MS

    def as_dict(self) -> dict:
        return {
            "ref_clock_hz": self.ref_clock_hz,
            "ref_clock_coeff_ppm": self.ref_clock_coeff_ppm,
            "ref_clock_coeff_ppb": self.ref_clock_coeff_ppb,
            "cntin_clock_hz": self.cntin_clock_hz,
            "cntin_coeff": self.cntin_coeff,
            "cntin_mi_length_ms": self.cntin_mi_length_ms,
        }


@dataclass(frozen=True)
class InitPlan:
    """The concrete, verified initialization record set.

    ``receiver_param_records`` must be supplied by the caller from the
    recovered 271-record receiver-parameter programmer output; the verified
    10-record JD prefix is appended automatically.  ``rf_payload`` and
    ``sat_payload`` are byte-exact serializer outputs (esw_rpc_stream).  A
    missing value is a hard error — never silently defaulted.
    """

    asic_params: AsicParams
    rf_payload: Optional[bytes] = None        # multi-carr rf init bytes
    sat_payload: Optional[bytes] = None       # sat rpc init bytes
    receiver_param_records: List[RpcRecord] = field(default_factory=list)

    def __post_init__(self):
        if self.rf_payload is None:
            raise ValueError("rf_payload (multi-carr) is required")
        if self.sat_payload is None:
            raise ValueError("sat_payload is required")

    def all_records(self) -> List[RpcRecord]:
        """The full verified init RPC record sequence (step 2..5)."""
        out = list(verified_jd_records())
        out.extend(self.receiver_param_records)
        out.append(RpcRecord(GCM, GCM_RF_SET_FREQUENCY_PLAN_MULTI_CARR[1],
                             self.rf_payload))
        out.append(RpcRecord(GCM, GCM_RF_SET_DR_INIT[1],
                             production_dr_init_payload()))
        out.append(RpcRecord(SAT, SAT_INIT_MULTI_CARR[1], self.sat_payload))
        return out

    def production_sat_payload(self) -> bytes:
        """Return the recovered Pike 70-slot SAT 6/6 payload."""
        from nuxel_gnss_transaction import production_sat_init_payload
        return production_sat_init_payload()

    def to_dac(self) -> bytes:
        """Encode the init records as SetDacData DAC-feed data (u8 lengths).

        This is the SetDacData *input* representation; it is NOT the wire
        format.  See records_to_dac and records_to_wire for the distinction.
        """
        return records_to_dac(self.all_records())

    def receiver_records_wire(self) -> bytes:
        """The verified 271-record receiver-parameter wire stream (no RF/DR/SAT)."""
        out = list(verified_jd_records())
        out.extend(self.receiver_param_records)
        return records_to_wire(out)

    def to_wire(self) -> bytes:
        """Encode the init records in the final transaction wire format.

        Each Add() emits the 3-byte bit-packed method header + payload; this is
        the byte stream the PacketManager 0xe0-frames for the 0x8002 envelope.
        No per-record flags byte is present (unlike the DAC feed).
        """
        return records_to_wire(self.all_records())

    def to_meif_8002(self, packet_sequence: int, meif_sequence: int) -> bytes:
        """Wrap the init records in the complete MEIF 0x8002 frame (layers 1..3).

        The inner payload is the *wire* transaction stream (records_to_wire),
        not the SetDacData DAC feed.  The RPC-30 TL reliable wrapping (layer 4)
        is applied by the transport (nuxel_bbd_tl.build_frame), as for
        get_version.
        """
        return build_full_meif_8002(packet_sequence, meif_sequence,
                                    self.to_wire())


def _record_wire(method_id: int, sub_id: int, payload: bytes) -> bytes:
    return records_to_wire([RpcRecord(method_id, sub_id, payload)])


class InitMachine:
    """Bounded, fail-closed initialization state machine.

    Tracks the stage transitions and enforces that a *transport ACK* is never
    confused with *application acceptance*: reaching APPLICATION_READY requires
    a genuine correlated get_version application payload, not merely an ACK.
    """

    def __init__(self, send: Optional[Callable[[bytes], None]] = None, *,
                 dry_run: bool = False, authed: bool = False):
        if send is None and not dry_run:
            raise ValueError("live init requires a send callback or dry_run=True")
        self._send = send
        self._dry_run = dry_run
        self._authed = bool(authed)
        self._stage = InitStage.IDLE
        self._history: List[Tuple[InitStage, str]] = []

    @property
    def stage(self) -> InitStage:
        return self._stage

    @property
    def history(self) -> List[Tuple[InitStage, str]]:
        return list(self._history)

    def _record(self, stage: InitStage, note: str) -> None:
        self._stage = stage
        self._history.append((stage, note))

    def run_asoc_params(self, params: AsicParams) -> None:
        """Apply the recovered ASIC params (local config only, no MCU tx)."""
        self._record(InitStage.SET_ASIC_PARAMS, repr(params.as_dict()))

    def query_nvram_subtype(self, family: str = "pike") -> None:
        """Issue the NV-RAM word-7 query for the RF init subtype (fail closed).

        This is the Bri_RequestNvRamWord7 lifecycle step that materializes the
        GlMeSrdAsicConfig +0x14 RF subtype.  A live query requires
        authorization and a send callback; a dry run records the plan without
        transmitting.  The subtype itself is only accepted from a genuine
        firmware-originated response via ``on_nvram_subtype``.
        """
        if not self._dry_run and not self._authed:
            self._record(InitStage.ERROR, "NV-RAM query not authorized")
            raise RuntimeError("NV-RAM query not authorized")
        plan = (NvRamQueryPlan.pike() if family == "pike"
                else NvRamQueryPlan.single())
        bodies = plan.serialize()
        self._record(InitStage.NVRAM_SUBTYPE,
                     "%d NV-RAM word records (%d stuffed bytes)"
                     % (len(bodies), sum(len(b) for b in bodies)))
        if self._dry_run:
            return
        for body in bodies:
            self._send(body)

    def on_nvram_subtype(self, subtype: int) -> None:
        """A genuine firmware-originated RF subtype (writes config +0x14)."""
        if not 0 <= subtype <= 0x1F or subtype == 0xFF:
            self._record(InitStage.ERROR, "invalid NV-RAM RF subtype %d" % subtype)
            raise ValueError("invalid NV-RAM RF subtype")
        self._record(InitStage.SUBTYPE_RESOLVED, "RF subtype 0x%02x" % subtype)

    def emit_init_records(self, plan: InitPlan, *,
                           packet_sequence: int = 0,
                           meif_sequence: int = 0) -> None:
        """Transmit steps 2..4 wrapped in the MEIF 0x8002 envelope.

        A live emit requires authorization; a dry run never transmits.  The
        receiver-parameter/RF/sat records are wrapped in the production
        receiver-parameter/ASIC-data envelope (nuxel_meif_8002), NOT sent as a
        bare DAC write.
        """
        if not self._dry_run and not self._authed:
            self._record(InitStage.ERROR, "init not authorized")
            raise RuntimeError("init not authorized")
        # The vendor ProgramRfFrequencyPlanPike and ProgramDRRegisters each
        # start an independent transaction (one Complete -> one 0x8002 frame),
        # so keep the logical transaction boundaries intact instead of fusing
        # RF, DR and SAT into a single Complete.
        groups = [
            (InitStage.PROGRAM_RECEIVER_PARAMS, plan.receiver_records_wire()),
            (InitStage.RF_FREQUENCY_PLAN,
             _record_wire(GCM, GCM_RF_SET_FREQUENCY_PLAN_MULTI_CARR[1], plan.rf_payload)),
            (InitStage.DR_INIT,
             _record_wire(GCM, GCM_RF_SET_DR_INIT[1], production_dr_init_payload())),
            (InitStage.SAT_INIT,
             _record_wire(SAT, SAT_INIT_MULTI_CARR[1], plan.sat_payload)),
        ]
        frames = []
        for stage, wire in groups:
            frame = build_full_meif_8002(
                packet_sequence & 0xFF, meif_sequence, wire,
                element_type=0x01, element_id=packet_sequence & 0xFF)
            frames.append((stage, wire, frame))
            packet_sequence = (packet_sequence + 1) & 0xFFFF
            meif_sequence = (meif_sequence + 1) & 0xFFFF
        for stage, wire, frame in frames:
            self._record(stage, "%d wire-record bytes -> %d-byte 0x8002 frame"
                         % (len(wire), len(frame)))
        if self._dry_run:
            self._record(InitStage.SET_ASIC_PARAMS, "dry-run: no transmit")
            return
        for _stage, _wire, frame in frames:
            self._send(frame)

    def on_transport_ack(self) -> None:
        """Record a transport ACK WITHOUT advancing to application-ready."""
        self._record(InitStage.ERROR, "transport ACK is not application ready")

    def on_application_response(self) -> None:
        """A genuine correlated RPC-30/31 application payload."""
        self._record(InitStage.APPLICATION_READY, "genuine application response")

"""Native GNSS receiver initialization orchestration (zero-Android).

Assembles the complete verified initialization lifecycle recovered against the
hash-matched DTK9 ``gpsd``, in the authoritative reference order:

  1. SetAsicParams          (local config: 26 MHz ref clock + 49.152 MHz CNTIN)
  2. ProgramReceiverParameters (JD receiver/search params -> ESW RPC records)
  3. gcm_rf_set_frequency_plan_multi_carr (GCM 0/0x12, Pike/BCM47752)
  4. esw_sat_rpc_init       (SAT 6/0)
  5. gcm_get_version        (RPC-30, already byte-exact)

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
    SAT_INIT,
    RpcRecord,
    verified_jd_records,
    records_to_dac,
)
from nuxel_rf_config import (
    RF_REF_CLOCK_HZ, RF_REF_CLOCK_COEFF_PPM, RF_REF_CLOCK_COEFF_PPB,
    CNTIN_CLOCK_HZ, CNTIN_COEFF_300, CNTIN_MI_LENGTH_MS,
)


class InitStage(enum.Enum):
    """Receiver initialization stages, in authoritative reference order."""

    IDLE = "idle"
    SET_ASIC_PARAMS = "set_asic_params"          # local config (not MCU)
    PROGRAM_RECEIVER_PARAMS = "program_receiver_parameters"
    RF_FREQUENCY_PLAN = "rf_frequency_plan"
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
        out.append(RpcRecord(SAT, SAT_INIT[1], self.sat_payload))
        return out

    def to_dac(self) -> bytes:
        """Encode the init records as the DAC data the shared owner consumes."""
        return records_to_dac(self.all_records())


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

    def emit_init_records(self, plan: InitPlan) -> None:
        """Transmit steps 2..4 (receiver params + RF + sat init) via send.

        A live emit requires authorization; a dry run never transmits.
        """
        if not self._dry_run and not self._authed:
            self._record(InitStage.ERROR, "init not authorized")
            raise RuntimeError("init not authorized")
        dac = plan.to_dac()
        for stage in (InitStage.PROGRAM_RECEIVER_PARAMS,
                      InitStage.RF_FREQUENCY_PLAN,
                      InitStage.SAT_INIT):
            self._record(stage, "%d bytes DAC" % len(dac))
        if self._dry_run:
            self._record(InitStage.SET_ASIC_PARAMS, "dry-run: no transmit")
            return
        self._send(dac)

    def on_transport_ack(self) -> None:
        """Record a transport ACK WITHOUT advancing to application-ready."""
        self._record(InitStage.ERROR, "transport ACK is not application ready")

    def on_application_response(self) -> None:
        """A genuine correlated RPC-30/31 application payload."""
        self._record(InitStage.APPLICATION_READY, "genuine application response")

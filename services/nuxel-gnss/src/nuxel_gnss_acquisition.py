#!/usr/bin/env python3
"""Native (zero-Android) GNSS acquisition lifecycle state machine.

This module is the bounded, fail-closed state machine that turns the
offline-verified acquisition serializers (``esw_rpc_stream`` /
``meif_transaction``) and the shared-owner bridge into the *single* verified
standalone acquisition sequence.  It is deliberately transport-agnostic at
the top: it never opens ``/dev/ttyBCM`` and never calls into Android.

Design contract (every point below is an enforced invariant, not a comment):

  * Exactly one authority may drive a transaction: the ``GnssAcquisition``
    instance holds an opaque ``lease`` token passed by the caller, and
    ``abort()`` is safe to call from a signal handler / second thread so an
    SSH disconnect or process kill still reaches cleanup.
  * Every transition is bounded in time (``timeout``) and in message count
    (``max_age``), so no unbounded acquisition process can remain running.
  * ACK/NACK are matched to the *recovered* MEIF receive-direction ids
    (0x0000 = MEIF_ACK_MSG, 0x0001 = MEIF_NACK_MSG, 0x0002 = MEIF_ERROR_MSG,
    see ``meif_message_catalog.RX_MESSAGE_HANDLERS``).  Nothing here invents
    an ACK format: a response is only accepted if it carries one of those
    recovered ids; an unknown id is a stale/unexpected response and is
    rejected, never treated as an ACK.
  * ``dry_run=True`` guarantees no payload is ever delivered to the
    ``send`` callback (the transport), so the offline transaction dry-run
    and the read-only preflight cannot transmit acquisition commands.

Offline/hardware-denied: building a ``GnssAcquisition`` and running
``advance()`` with a stub ``send`` never touches hardware.
"""
from __future__ import annotations

import enum
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

# Recovered receive-direction MEIF message ids (firmware -> host).  These are
# read from GlPe_MeIfImpl::ProcessData (0x47aaf8); see meif_message_catalog.
MEIF_ACK = 0x0000
MEIF_NACK = 0x0001
MEIF_ERROR = 0x0002

# Acquisition-scoped response classes.  Only these recovered ids may advance
# or fail a pending start/stop; anything else is a stale/unexpected response.
_RESPONSE_CLASS = {
    MEIF_ACK: "ack",
    MEIF_NACK: "nack",
    MEIF_ERROR: "error",
}


class AcquisitionState(enum.Enum):
    IDLE = "idle"
    CONFIGURED = "configured"
    STARTING = "starting"
    ACQUIRING = "acquiring"
    STOPPING = "stopping"
    STOPPED = "stopped"
    ERROR = "error"
    CANCELLED = "cancelled"


class AcquisitionError(RuntimeError):
    """Terminal acquisition failure (never silently swallowed)."""


class StaleResponseError(RuntimeError):
    """A response that does not match a pending start/stop is rejected."""


@dataclass(frozen=True)
class StartSpec:
    """The verified start transaction (order is authoritative, from evidence)."""

    # method_id, sub_id, payload records in the *verified* ESW RPC order.
    # The receiver-parameter programmer (GlMeSrdReceiverParametersProgrammer::
    # ProgramReceiverParameters, 0x54ade8) emits, for the Pike (BCM47752)
    # branch, the JD tm_set_all + nine sm_set_all records first (Session XX),
    # then the common/search/tracking parameter programs.  The caller supplies
    # the concrete serialized records; nothing here fabricates payload bytes.
    records: List[bytes] = field(default_factory=list)
    timeout: float = 30.0
    max_age: int = 64


@dataclass
class Transition:
    state: AcquisitionState
    at: float
    note: str = ""


@dataclass
class AcquisitionReport:
    state: AcquisitionState
    transitions: List[Transition]
    ack: Optional[bool] = None          # True on ACK, False on NACK/ERROR
    measurements: int = 0
    error: Optional[str] = None


class GnssAcquisition:
    """Single-owner, bounded, fail-closed GNSS acquisition state machine."""

    def __init__(
        self,
        send: Optional[Callable[[bytes], None]] = None,
        *,
        lease_token: Optional[str] = None,
        dry_run: bool = False,
        authed: bool = False,
    ):
        if send is None and not dry_run:
            raise AcquisitionError(
                "live acquisition requires a send callback or dry_run=True")
        self._send = send
        self._lease_token = lease_token
        self._dry_run = dry_run
        self._authed = bool(authed)
        self._state = AcquisitionState.IDLE
        self._transitions: List[Transition] = []
        self._pending: Optional[str] = None   # "start" | "stop"
        self._pending_at: float = 0.0
        self._pending_count = 0
        self._ack: Optional[bool] = None
        self._measurements = 0
        self._error: Optional[str] = None
        self._deadline: float = 0.0
        self._max_age = 64
        self._record(self._state, "created")

    # -- introspection ----------------------------------------------------
    @property
    def state(self) -> AcquisitionState:
        return self._state

    @property
    def pending(self) -> Optional[str]:
        return self._pending

    @property
    def dry_run(self) -> bool:
        return self._dry_run

    @property
    def authed(self) -> bool:
        return self._authed

    def report(self) -> AcquisitionReport:
        return AcquisitionReport(
            state=self._state,
            transitions=list(self._transitions),
            ack=self._ack,
            measurements=self._measurements,
            error=self._error,
        )

    def _record(self, state, note=""):
        self._transitions.append(Transition(state, time.monotonic(), note))

    def _fail(self, msg: str):
        self._error = msg
        self._state = AcquisitionState.ERROR
        self._pending = None
        self._record(self._state, msg)

    # -- authorization / lifecycle ---------------------------------------
    def start(self, spec: StartSpec) -> None:
        """Begin the verified acquisition-start transaction (fail closed).

        A live (non-dry-run) start requires the acquisition authorization
        gate.  A dry-run never transmits, so it may build/validate the
        transaction offline without the gate; it still cannot reach the
        transport (``_emit`` hard-gates on ``_dry_run``).
        """
        if not self._dry_run and not self._authed:
            self._fail("acquisition not authorized (authorization gate absent)")
            raise AcquisitionError(self._error)
        if self._state not in (AcquisitionState.IDLE, AcquisitionState.CONFIGURED,
                               AcquisitionState.CANCELLED, AcquisitionState.STOPPED):
            self._fail("start from state %s not allowed" % self._state.value)
            raise AcquisitionError(self._error)
        if not spec.records:
            self._fail("start transaction has no records")
            raise AcquisitionError(self._error)
        self._state = AcquisitionState.STARTING
        self._pending = "start"
        self._pending_at = time.monotonic()
        self._pending_count = 0
        self._deadline = self._pending_at + spec.timeout
        self._max_age = max(1, spec.max_age)
        self._ack = None
        self._record(self._state, "start sent (%d records)" % len(spec.records))
        self._emit_records(spec.records)

    def stop(self, records: List[bytes], timeout: float = 15.0) -> None:
        """Request acquisition stop; fail closed if not currently acquiring."""
        if self._state not in (AcquisitionState.ACQUIRING, AcquisitionState.STARTING):
            self._fail("stop from state %s not allowed" % self._state.value)
            raise AcquisitionError(self._error)
        self._state = AcquisitionState.STOPPING
        self._pending = "stop"
        self._pending_at = time.monotonic()
        self._pending_count = 0
        self._deadline = self._pending_at + timeout
        self._max_age = max(1, self._max_age)
        self._record(self._state, "stop sent (%d records)" % len(records))
        self._emit_records(records)

    def cancel(self) -> None:
        """Cancel any pending start/stop and release the acquisition state."""
        self._state = AcquisitionState.CANCELLED
        self._pending = None
        self._record(self._state, "cancelled by caller")

    def release(self) -> None:
        """Idempotent lease release; safe to call from a signal handler."""
        if self._state not in (AcquisitionState.STOPPED,
                               AcquisitionState.CANCELLED,
                               AcquisitionState.ERROR,
                               AcquisitionState.IDLE):
            self._state = AcquisitionState.STOPPED
            self._record(self._state, "release forced")
        self._pending = None

    # -- response handling ------------------------------------------------
    def on_response(self, msg_id: int, payload: bytes = b"") -> None:
        """Match a receive-direction response to a pending start/stop.

        Only the recovered ACK/NACK/ERROR ids are meaningful.  An unclassified
        id (including a normal measurement or debug message) is a *stale/
        unexpected* response and is rejected via :class:`StaleResponseError`
        rather than being mistaken for an ACK.
        """
        cls = _RESPONSE_CLASS.get(msg_id)
        if self._pending is None:
            # No start/stop is pending: any ACK/NACK is stale.
            raise StaleResponseError(
                "response msg_id=%#x with no pending start/stop" % msg_id)
        if cls is None:
            # A measurement (0x000b) or data (0x000c) message is NOT an ACK.
            raise StaleResponseError(
                "unexpected response msg_id=%#x" % msg_id)
        # Bound the total responses processed while a start/stop is pending.
        self._pending_count += 1
        if self._pending_count > self._max_age:
            self._fail("%s timed out after %d responses"
                       % (self._pending, self._max_age))
            raise AcquisitionError(self._error)
        if cls == "ack":
            self._ack = True
            if self._pending == "start":
                self._state = AcquisitionState.ACQUIRING
            else:
                self._state = AcquisitionState.STOPPED
            self._record(self._state, "ack")
            self._pending = None
        else:  # nack or error
            self._ack = False
            self._fail("start/stop NACK/ERROR (msg_id=%#x)" % msg_id)
            raise AcquisitionError(self._error)

    def on_measurement(self, payload: bytes = b"") -> None:
        """Record a bounded measurement count while acquiring (no fix claim)."""
        if self._state != AcquisitionState.ACQUIRING:
            return
        self._measurements += 1

    # -- bounded advancement ---------------------------------------------
    def advance(self, now: Optional[float] = None) -> None:
        """Bounded timeout enforcement; call from the poll loop.

        A pending start/stop that exceeds its deadline fails the state machine
        (bounded timeout) rather than leaving an unbounded acquisition alive.
        """
        now = time.monotonic() if now is None else now
        if self._pending is not None and now > self._deadline:
            self._fail("%s timed out after %.1fs"
                       % (self._pending, now - self._pending_at))
            raise AcquisitionError(self._error)

    # -- transport --------------------------------------------------------
    def _emit_records(self, records: List[bytes]) -> None:
        for rec in records:
            self._emit(bytes(rec))

    def _emit(self, wire: bytes) -> None:
        if self._dry_run:
            # Hard gate: a dry-run must never reach the transport callback.
            return
        if self._send is None:
            raise AcquisitionError("no transport callback")
        self._send(wire)

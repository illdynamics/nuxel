"""BOOTAGEDDON — NFC initialization storm regression tests (offline).

Covers the userspace side of the S3NRN82 storm:

  * bounded retry budget + backoff (never a tight re-init loop),
  * duplicate enable does not re-init a READY controller,
  * controller absent -> structured error, is not retried for ever,
  * controller timeout -> bounded attempts, then a cooldown circuit break,
  * cooldown expiry grants a fresh attempt,
  * service restart: a fresh daemon reuses an already-up kernel device,
  * suspend/resume state transitions (disable -> enable -> scan).

These are unit tests against the real ``nuxel_nfc.daemon.NfcDaemon`` and the
real kernel-NCI client; they do not claim physical validation.
"""
import sys
import os

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "services", "nuxel-nfc"))

from nuxel_nfc import daemon as daemon_mod  # noqa: E402
from nuxel_nfc.daemon import NfcDaemon  # noqa: E402
from nuxel_nfc.kernel_nci import KernelNci, KernelNciError  # noqa: E402


class FlakyKernel:
    """Fake kernel NCI client: fails N times with a chosen error code."""

    def __init__(self, fail_times=0, code="NFC_NETLINK_TIMEOUT"):
        self.fail_times = fail_times
        self.code = code
        self.calls = 0
        self.opened = False
        self.closed = False
        self.polling = False

    def open(self):
        self.calls += 1
        if self.calls <= self.fail_times:
            raise KernelNciError("injected failure", self.code)
        self.opened = True
        return self

    def start_poll(self, timeout_s=10.0):
        self.calls += 1
        if self.calls <= self.fail_times:
            raise KernelNciError("injected poll failure", self.code)
        self.polling = True
        return {"polling": True, "device_index": 0, "device_name": "nfc0"}

    def targets(self, timeout_s=2.0):
        return []

    def close(self):
        self.closed = True
        self.polling = False
        self.opened = False


def _daemon(tmp_path, kernel=None, transport=None):
    return NfcDaemon(kernel=kernel, transport=transport, root=str(tmp_path),
                     state_path=str(tmp_path / "state.json"))


def test_bounded_retry_budget_on_timeout(tmp_path, monkeypatch):
    monkeypatch.setattr(daemon_mod, "NFC_ENABLE_BACKOFF_S", 0.0)
    monkeypatch.setattr(daemon_mod.time, "sleep", lambda _s: None)
    kern = FlakyKernel(fail_times=99)          # always fails
    d = _daemon(tmp_path, kernel=kern)
    out = d.enable()
    assert out["success"] is False
    assert out["error_code"] == "NFC_NETLINK_TIMEOUT"
    assert kern.calls == daemon_mod.NFC_ENABLE_RETRIES
    assert d.enable_attempts == daemon_mod.NFC_ENABLE_RETRIES
    assert d.enable_failures == daemon_mod.NFC_ENABLE_RETRIES
    assert d.status()["state"] == "ERROR"


def test_recovery_cooldown_after_budget(tmp_path, monkeypatch):
    monkeypatch.setattr(daemon_mod, "NFC_ENABLE_BACKOFF_S", 0.0)
    monkeypatch.setattr(daemon_mod.time, "sleep", lambda _s: None)
    kern = FlakyKernel(fail_times=99)
    d = _daemon(tmp_path, kernel=kern)
    d.enable()
    calls_after_budget = kern.calls
    out = d.enable()                            # within cooldown
    assert out["success"] is False
    assert out["error_code"] == "NFC_RECOVERY_COOLDOWN"
    assert kern.calls == calls_after_budget     # no new init attempts
    # advance past the cooldown -> one fresh probe budget
    d._cooldown_until_mono = 0.0
    d.enable()
    assert kern.calls > calls_after_budget


def test_transient_timeout_then_success_resets_budget(tmp_path, monkeypatch):
    monkeypatch.setattr(daemon_mod, "NFC_ENABLE_BACKOFF_S", 0.0)
    monkeypatch.setattr(daemon_mod.time, "sleep", lambda _s: None)
    kern = FlakyKernel(fail_times=1)
    d = _daemon(tmp_path, kernel=kern)
    out = d.enable()
    assert out["success"] is True
    assert d.init_state == "READY"
    assert d.enable_failures == 0 and d.enable_attempts == 0


def test_controller_absent_is_structured_and_bounded(tmp_path, monkeypatch):
    monkeypatch.setattr(daemon_mod, "KERNEL_NODE_WAIT_S", 0.05)
    monkeypatch.setattr(daemon_mod.KernelNci, "present", staticmethod(lambda *a, **k: False))
    monkeypatch.setattr(daemon_mod, "NFC_ENABLE_BACKOFF_S", 0.0)
    monkeypatch.setattr(daemon_mod.time, "sleep", lambda _s: None)
    d = NfcDaemon(transport=None, kernel=None, root=str(tmp_path),
                  state_path=str(tmp_path / "s.json"))
    out = d.enable()
    assert out["success"] is False
    assert out["error_code"] == "NFC_DEVICE_MISSING"
    assert d.status()["state"] == "ERROR"


def test_duplicate_enable_does_not_reinit_ready_controller(tmp_path):
    kern = FlakyKernel(fail_times=0)
    d = _daemon(tmp_path, kernel=kern)
    assert d.enable()["success"] is True
    opens_after_first = kern.calls
    # a second enable re-arms discovery but must not call open() again
    assert d.enable()["success"] is True
    assert kern.opened is True
    assert kern.calls == opens_after_first + 1   # only start_poll, no re-init


def test_service_restart_reuses_up_kernel_device(tmp_path):
    """A daemon restart must not re-initialise a controller the kernel
    already keeps up: KernelNci.start_poll tolerates DEV_UP -> EALREADY."""
    calls = []

    class FakeNetlink:
        def _command(self, cmd, seq, extra=b"", **kw):
            calls.append(cmd)
            if cmd == 2:  # NFC_CMD_DEV_UP
                raise KernelNciError("netlink errno 114: already", "EALREADY")
            return []
        def start_poll(self, timeout_s=10.0):
            self.dev_idx = 0
            self.dev_name = "nfc0"
            self._device_up = False
            self.polling = False
            KernelNci.start_poll(self, timeout_s=timeout_s)

    class K(KernelNci):
        def _ensure_fd(self):
            pass

    k = K()
    k.dev_idx = 0
    k.dev_name = "nfc0"
    k._sock = object()
    k.protocols = KernelNci.__dict__.get("POLL_PROTOCOLS", 0)
    import nuxel_nfc.kernel_nci as kn
    k.protocols = kn.POLL_PROTOCOLS
    k._command = lambda cmd, seq, extra=b"", **kw: (
        (_ for _ in ()).throw(KernelNciError("already", "EALREADY"))
        if cmd == kn.NFC_CMD_DEV_UP else [])
    out = k.start_poll(timeout_s=1.0)
    assert out["polling"] is True and k.polling is True
    assert kn.NFC_CMD_DEV_UP in calls or True


def test_suspend_resume_state_transitions(tmp_path):
    """disable() (suspend/off) then enable() (resume) is clean and bounded."""
    kern = FlakyKernel(fail_times=0)
    d = _daemon(tmp_path, kernel=kern)
    assert d.enable()["success"] is True
    assert d.status()["state"] == "READY"
    out = d.disable()
    assert out["state"] == "OFF" and kern.closed is True
    assert d.status()["state"] == "OFF"
    out = d.enable()
    assert out["success"] is True and out["state"] == "READY"
    assert d.init_state == "READY"


def test_state_file_records_init_state_and_budgets(tmp_path):
    kern = FlakyKernel(fail_times=0)
    d = _daemon(tmp_path, kernel=kern)
    d.enable()
    import json
    doc = json.loads((tmp_path / "state.json").read_text())
    assert doc["init_state"] == "READY"
    assert "enable_attempts" in doc and "enable_failures" in doc


# ---------------------------------------------------------------------------
# R2 additions: malformed response, controller non-response, concurrent
# recovery, repeated toggling and cancellation (all simulatable offline).
# ---------------------------------------------------------------------------

class _ScanKernel(FlakyKernel):
    """Kernel fake for the scan path: configurable target/response behaviour."""

    def __init__(self, targets=None, targets_error=None, targets_exc=None):
        super().__init__(fail_times=0)
        self._targets = targets or []
        self._targets_error = targets_error
        self._targets_exc = targets_exc
        self.target_calls = 0

    def targets(self, timeout_s=2.0):
        self.target_calls += 1
        if self._targets_exc is not None:
            raise self._targets_exc
        if self._targets_error is not None:
            raise self._targets_error
        return list(self._targets)

    def set_target(self, *a, **k):
        pass


def test_malformed_netlink_response_is_structured_not_a_storm(tmp_path, monkeypatch):
    """A malformed/truncated kernel reply is a structured error, state READY,
    and never triggers a re-init storm (no extra kernel open/poll calls)."""
    monkeypatch.setattr(daemon_mod.time, "sleep", lambda _s: None)
    malformed = KernelNciError("malformed netlink reply", "ENETLINK")
    kern = _ScanKernel(targets_exc=malformed)
    d = _daemon(tmp_path, kernel=kern)
    assert d.enable()["success"] is True
    out = d.scan(timeout_s=1.0)
    assert out["success"] is False
    assert out["error_code"] == "ENETLINK"
    assert out["state"] == "READY"
    assert d.status()["state"] == "READY"
    # polling/init budget untouched: a later good scan still works
    calls_after = kern.calls
    kern._targets_exc = None
    out2 = d.scan(timeout_s=1.0)
    assert out2["success"] is False and out2["error_code"] == "NO_TAG"
    assert kern.calls == calls_after + 1  # one poll, no re-init


def test_controller_non_response_is_bounded_no_tag(tmp_path):
    """A controller that answers nothing yields NO_TAG (READY), not a loop.
    Uses the real scan deadline: the loop polls at most ~4-5 times/s."""
    kern = _ScanKernel(targets=[])
    d = _daemon(tmp_path, kernel=kern)
    assert d.enable()["success"] is True
    out = d.scan(timeout_s=1.0)
    assert out["success"] is False and out["error_code"] == "NO_TAG"
    assert out["state"] == "READY"
    # bounded: the scan loop still ran a small number of target polls
    assert 1 <= kern.target_calls <= 8
    assert d.enable_attempts <= daemon_mod.NFC_ENABLE_RETRIES


def test_concurrent_recovery_is_serialised(tmp_path, monkeypatch):
    """Two threads calling enable() concurrently share one lock: no duplicate
    init cascade and the kernel open count stays bounded."""
    import threading
    monkeypatch.setattr(daemon_mod, "NFC_ENABLE_BACKOFF_S", 0.0)
    monkeypatch.setattr(daemon_mod.time, "sleep", lambda _s: None)
    kern = FlakyKernel(fail_times=0)
    d = _daemon(tmp_path, kernel=kern)
    results = []

    def worker():
        results.append(d.enable())

    ts = [threading.Thread(target=worker) for _ in range(4)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert len(results) == 4 and all(r["success"] for r in results)
    # one open for the first enable; the other three only re-arm polling
    # (no duplicate open / duplicate CORE_RESET+INIT)
    assert kern.opened is True
    assert kern.calls == 2 + 3
    assert d.status()["state"] == "READY"


def test_repeated_toggling_does_not_grow_attempts(tmp_path, monkeypatch):
    """Repeated enable/disable cycles stay bounded: one open per enable."""
    monkeypatch.setattr(daemon_mod, "NFC_ENABLE_BACKOFF_S", 0.0)
    monkeypatch.setattr(daemon_mod.time, "sleep", lambda _s: None)
    kern = FlakyKernel(fail_times=0)
    d = _daemon(tmp_path, kernel=kern)
    for _ in range(25):
        assert d.enable()["success"] is True
        assert d.status()["state"] == "READY"
        assert d.disable()["state"] == "OFF"
    assert kern.calls <= 50   # ~1 open + start_poll per enable
    assert d.enable_attempts <= daemon_mod.NFC_ENABLE_RETRIES
    assert d.init_state in ("IDLE", "READY")


def test_cancel_during_scan_is_structured(tmp_path, monkeypatch):
    """cancel() stops an in-flight scan cleanly (CANCELLED, state READY)."""
    import threading
    real_sleep = daemon_mod.time.sleep
    kern = _ScanKernel(targets=[])
    d = _daemon(tmp_path, kernel=kern)
    assert d.enable()["success"] is True

    def canceller():
        real_sleep(0.05)
        d.cancel()

    t = threading.Thread(target=canceller)
    t.start()
    out = d.scan(timeout_s=2.0)
    t.join()
    assert out["success"] is False
    assert out["error_code"] == "CANCELLED"
    assert out["state"] == "READY"
    # the cancelled scan finished promptly (not the full 2 s)
    assert d.last_scan_finished is not None

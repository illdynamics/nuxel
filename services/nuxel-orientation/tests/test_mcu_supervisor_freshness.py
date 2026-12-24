"""R9 reliability: supervisor freshness is value-change independent.

The BCM47752 SSP stream keeps delivering fresh samples while the handset lies
still.  The supervisor must NOT treat an unchanged stationary vector as proof
of failure, and must NOT accept a cached nonzero vector as proof of health.
"""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SPEC = importlib.util.spec_from_file_location(
    "nuxel_mcu_supervisor",
    ROOT / "services/nuxel-orientation/nuxel_mcu_supervisor.py")
sup = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sup)


SAMPLE_0 = "[ 1.0] [SSP] 0 : -36, 3299, 2347 (200ms, 0ms)"
SAMPLE_1 = "[ 1.0] [SSP] 1 : 10, -22, 8 (200ms, 0ms)"
RESET = "[ 1.0] [SSP]: reset_mcu"


def test_kernel_sample_count_only_counts_real_sample_lines():
    lines = [SAMPLE_0, SAMPLE_1,
             "[SSP] 0 : buffer_list of iio:device1 is empty!",
             "unrelated", RESET]
    assert sup.kernel_sample_count(lines) == 2


def test_unchanged_vector_is_not_a_failure_when_kernel_delivers_samples():
    lines = ["boot"]
    class Args:
        stale = 15.0
    s = sup.Supervisor(Args())
    raw = {"a": (-36, 3299, 2347), "g": (10, -22, 8)}
    sup.read_raw = lambda path: raw["a"] if "accel" in path else raw["g"]
    sup.dmesg_lines = lambda: lines
    s.note_activity()
    first = s.last_activity
    assert first > 0
    # Same vector again, but the kernel printed new sample lines -> healthy.
    lines.append(SAMPLE_0)
    import time as _t
    _t.sleep(0.002)
    s.note_activity()
    assert s.last_activity > first


def test_cached_nonzero_vector_without_fresh_evidence_is_not_health():
    lines = ["boot"]
    class Args:
        stale = 15.0
    s = sup.Supervisor(Args())
    sup.read_raw = lambda path: (-36, 3299, 2347) if "accel" in path else (0, 0, 0)
    sup.dmesg_lines = lambda: lines
    s.note_activity()
    first = s.last_activity
    # Same nonzero vector, kernel emits NO new samples: not proof of health.
    s.note_activity()
    assert s.last_activity == first


def test_zero_vector_is_never_health_even_with_sample_lines():
    lines = [SAMPLE_0]
    class Args:
        stale = 15.0
    s = sup.Supervisor(Args())
    sup.read_raw = lambda path: (0, 0, 0)
    sup.dmesg_lines = lambda: lines
    s.note_activity()
    assert s.last_activity == 0.0


def test_reset_in_flight_is_detected():
    assert sup.kernel_reset_in_flight(["x", RESET]) is True
    assert sup.kernel_reset_in_flight([RESET, SAMPLE_0]) is False

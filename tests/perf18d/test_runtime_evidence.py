import importlib.machinery
import importlib.util
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
loader = importlib.machinery.SourceFileLoader('gpu_status', str(ROOT/'tools/s10plus/a67/nuxel-gpu-status'))
spec = importlib.util.spec_from_loader(loader.name, loader)
status = importlib.util.module_from_spec(spec)
loader.exec_module(status)


def evidence(**changes):
    t = dict(pid=42, backend='dmabuf-screencopy-decon', monotonic_ms=1000,
             completed=100, fatal=False, secure_authorized=True, wake_pending=False, display_on=True)
    t.update(changes)
    return status.presentation_evidence([dict(pid=42,comm='nuxel-zc-presen',fd='7')], [], t, 1100, 42)


def test_runtime_requires_current_completed_authorized_frame():
    assert evidence()['zero_cpu_copy']
    assert evidence()['extra_gpu_blit']
    assert not evidence()['direct_compositor_output']
    for key, value in [('completed',0),('fatal',True),('wake_pending',True),
                       ('secure_authorized',False),('display_on',False),
                       ('monotonic_ms',-2000),('pid',43)]:
        assert not evidence(**{key:value})['zero_cpu_copy'], key


def test_cpu_fallback_or_wrong_owner_invalidates_dma_claim():
    t=evidence()['telemetry']
    writers=[dict(pid=42,comm='nuxel-zc-presen',fd='7')]
    for cpu, owner in [([50],42),([],None),([],99)]:
        result=status.presentation_evidence(writers,cpu,t,1100,owner)
        assert not result['zero_cpu_copy']
    writers.append(dict(pid=50,comm='nuxel-wl-fb',fd='8'))
    assert not status.presentation_evidence(writers,[],t,1100,42)['zero_cpu_copy']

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


def test_native_decon_phoc_backend_is_verified_and_zero_copy():
    # PERF18O: the built-in phoc DECON backend reports backend "native-decon"
    # (not "decon-native"). The name mismatch previously left telemetry
    # unverified and zero-copy falsely reported INACTIVE.
    t = dict(pid=70865, backend='native-decon', monotonic_ms=1000,
             completed=1543, fatal=False, secure_authorized=True,
             wake_pending=False, display_on=True)
    r = status.presentation_evidence([dict(pid=70865, comm='phoc', fd='9')], [], t, 1100, 70865)
    assert r['telemetry_verified']
    assert r['zero_cpu_copy']
    assert r['direct_compositor_output']
    assert not r['extra_gpu_blit']
    assert r['backend'] == 'native-decon'
    assert r['completed_presentations'] == 1543


def test_native_decon_stale_or_failed_frame_invalidates():
    t = dict(pid=70865, backend='native-decon', monotonic_ms=1000,
             completed=1543, fatal=False, secure_authorized=True,
             wake_pending=False, display_on=True)
    writers = [dict(pid=70865, comm='phoc', fd='9')]
    assert not status.presentation_evidence(writers, [], dict(t, completed=0), 1100, 70865)['zero_cpu_copy']
    assert not status.presentation_evidence(writers, [], dict(t, fatal=True), 1100, 70865)['zero_cpu_copy']
    # fatal=False but presents-zero: telemetry stays verified in the evidence
    # helper (fatal is the gate), while fb_status() derives frames_ok from
    # completed/failed_commits/fence_timeouts separately.


def test_stale_proof_file_cannot_certify_client_transport(tmp_path, monkeypatch):
    proof = tmp_path / 'old-proof.json'
    proof.write_text('{"passed": true}')
    monkeypatch.setattr(status, 'WEBKIT_DMABUF_PROOF', str(proof))
    doc = {key: {} for key in ('phoc', 'webkit', 'gtk3', 'gtk4', 'final_output',
                               'video', 'external_display', 'casting')}
    assert status.capabilities(doc)['webkit_dmabuf_presentation'] == 'NOT VERIFIED'


def test_render_node_is_not_a_transport_buffer(monkeypatch):
    monkeypatch.setattr(status, 'pids_matching', lambda _: [42])
    monkeypatch.setattr(status, 'fd_links', lambda _: ([(3, '/dev/dri/renderD128')], None))
    monkeypatch.setattr(status, 'mapping_paths', lambda *args: [])
    monkeypatch.setattr(status, 'read', lambda *args: '')
    result = status.webkit_status(False)
    assert result['transport'] == 'unknown'
    assert result['transport_fds'] == []


def test_panel_scanout_cannot_certify_level_four():
    doc = {'capabilities': {'phoc_mali_rendering': 'PASS'},
           'final_output': {'zero_cpu_copy': True, 'direct_compositor_output': True},
           'webkit': {'transport': 'dmabuf-candidate', 'transport_fds': [1, 2, 3]}}
    assert status.runtime_graphics_level(doc) == 3
    doc['final_output']['direct_compositor_output'] = False
    assert status.runtime_graphics_level(doc) == 2
    doc['capabilities']['phoc_mali_rendering'] = 'FAIL'
    assert status.runtime_graphics_level(doc) == 1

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


def _surface_snapshot(tmp_path, monkeypatch, **overrides):
    import json
    home = dict(pid=51, surface_id=41, generation=1, client_start_ticks=200,
                home_toplevel=True, current_imported_dmabuf=True, dmabuf_commits=180,
                shm_commits=0, unknown_commits=0, imported_commits=180,
                import_failures=0, dmabuf_draws=190, dmabuf_completed=189,
                draws=190, completed=189, discarded=1)
    doc = dict(schema=2, boot_id="boot-a", compositor_pid=42,
               compositor_start_ticks=100, monotonic_us=10000000, overflow=0,
               surfaces=[home])
    doc.update(overrides)
    path = tmp_path / "surface.json"
    path.write_text(json.dumps(doc))
    monkeypatch.setattr(status, "SURFACE_EVIDENCE", str(path))
    monkeypatch.setattr(status, "read", lambda *args: "boot-a")
    monkeypatch.setattr(status.time, "monotonic_ns", lambda: 11000000000)
    monkeypatch.setattr(status, "process_start_ticks",
                        lambda pid, name: {(42, "phoc"): 100,
                                           (51, "nuxel-pwa-host"): 200}.get((pid, name)))
    return doc, home, path


def test_identified_home_requires_fresh_specific_counters(tmp_path, monkeypatch):
    import json
    doc, home, path = _surface_snapshot(tmp_path, monkeypatch)
    assert status.surface_evidence_status()["qualified"]
    for field, value in (("boot_id", "other"), ("monotonic_us", 6000000),
                         ("monotonic_us", 12000000), ("overflow", 1),
                         ("schema", 1), ("compositor_start_ticks", 101)):
        altered = dict(doc, **{field: value})
        path.write_text(json.dumps(altered))
        assert not status.surface_evidence_status()["qualified"]
    for field, value in (("pid", 999), ("shm_commits", 1),
                         ("imported_commits", 179), ("dmabuf_completed", 0),
                         ("dmabuf_draws", True), ("home_toplevel", False),
                         ("current_imported_dmabuf", False), ("client_start_ticks", 201)):
        altered = dict(doc, surfaces=[dict(home, **{field: value})])
        path.write_text(json.dumps(altered))
        assert not status.surface_evidence_status()["qualified"]
    missing = dict(home)
    del missing["dmabuf_completed"]
    path.write_text(json.dumps(dict(doc, surfaces=[missing])))
    assert not status.surface_evidence_status()["qualified"]


def test_new_process_after_sample_is_not_old_surface(tmp_path, monkeypatch):
    _surface_snapshot(tmp_path, monkeypatch)
    monkeypatch.setattr(status, "process_start_ticks",
                        lambda pid, name: 201 if pid == 51 else 100)
    assert not status.surface_evidence_status()["qualified"]


def test_level_four_requires_same_compositor_and_healthy_output():
    doc = dict(capabilities={"phoc_mali_rendering": "PASS"},
               phoc={"pid": 42},
               surface_evidence={"available": True, "qualified": True,
                                 "compositor_pid": 42},
               final_output={"direct_compositor_output": True,
                             "zero_cpu_copy": True, "frames_ok": True,
                             "telemetry": {"pid": 42}})
    assert status.runtime_graphics_level(doc) == 4
    doc["final_output"]["telemetry"]["pid"] = 43
    assert status.runtime_graphics_level(doc) == 3
    doc["final_output"]["telemetry"]["pid"] = 42
    doc["final_output"]["frames_ok"] = False
    assert status.runtime_graphics_level(doc) == 3


def test_cpu_readback_and_buffer_release_telemetry_are_surfaced(tmp_path, monkeypatch):
    # The schema-2 producer emits measured counters, not null. The reader must
    # surface them verbatim without letting their presence or absence change
    # the DMA-BUF qualification verdict.
    doc, home, path = _surface_snapshot(tmp_path, monkeypatch, cpu_readbacks=0,
                                        buffer_releases=98)
    result = status.surface_evidence_status()
    assert result["qualified"]
    assert result["cpu_readbacks"] == 0
    assert result["buffer_releases"] == 98
    # A null (uninstrumented producer) must NOT be reported as zero.
    _surface_snapshot(tmp_path, monkeypatch)
    result2 = status.surface_evidence_status()
    assert result2["cpu_readbacks"] is None
    assert result2["buffer_releases"] is None

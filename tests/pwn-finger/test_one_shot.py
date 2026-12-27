"""Offline single-flight and no-retry checks. No hardware or real credential."""
import sys
import threading
import pytest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'services/nuxel-bridge/src'))
import native_tee_backend as native
import fingerprint_provider as fp


@pytest.fixture(autouse=True)
def _isolate_recognition_events(tmp_path, monkeypatch):
    import fingerprint_events as events
    monkeypatch.setattr(events, 'PATH', str(tmp_path / 'fingerprint-events.jsonl'))


def test_busy_gatekeeper_is_never_retried():
    with patch.object(native, '_run', return_value={'code': 4, 'stdout': '0xffff000d single-session'}) as run:
        result = native._run_gk(['fixture', '--verify'], stdin_data='fixture-only')
    assert result['code'] == 4
    assert run.call_count == 1


def test_gatekeeper_rejects_concurrent_verification_before_token_access():
    entered, release = threading.Event(), threading.Event()
    def held(*args):
        entered.set()
        assert release.wait(5)
        return {'success': False}
    with patch.object(native, '_gatekeeper_verify_once', side_effect=held) as once:
        worker = threading.Thread(target=native.gatekeeper_verify, args=('fixture-only',))
        worker.start()
        try:
            assert entered.wait(5)
            assert native.gatekeeper_verify('fixture-only')['error'] == 'authorization_in_progress'
            assert once.call_count == 1
        finally:
            release.set()
            worker.join(5)


def test_provider_rejects_duplicate_and_enrollment_during_recognition():
    p = fp.FingerprintProvider()
    entered, release = threading.Event(), threading.Event()
    def held(*args):
        entered.set()
        assert release.wait(5)
        return {'success': False, 'error': 'fixture'}
    with patch.object(p, '_test_once', side_effect=held) as once:
        worker = threading.Thread(target=p.test, kwargs={'credential': 'fixture-only'})
        worker.start()
        try:
            assert entered.wait(5)
            assert p.test(credential='fixture-only')['error'] == 'authorization_in_progress'
            assert not p.start_enrollment('fixture-only')['success']
            assert once.call_count == 1
            assert p.recognition_status()['stage'] == 'authorization'
        finally:
            release.set()
            worker.join(5)


def test_authorization_failure_stops_subsequent_attempts(monkeypatch):
    p = fp.FingerprintProvider()
    ready = {'ready': True, 'enrollment_supported': True, 'provider': {'qualified': True}}
    monkeypatch.setenv('NUXEL_FP_QUALIFIED', '1')
    class Backend:
        calls = 0
        def fingerprint_authorize_identify(self, credential):
            self.calls += 1
            return {'success': False, 'detail': 'gk_verify failed result=0xffff0000 origin=4'}
        def fingerprint_identify(self, **kwargs):
            raise AssertionError('No acquisition following failed authorization')
    backend = Backend()
    with patch.object(p, 'status', return_value=ready), patch.object(p, '_native', return_value=backend):
        first = p.test(credential='fixture-only')
        assert first['error'] == 'authorization_failed'
        assert first['detail'] == 'gk_verify failed result=0xffff0000 origin=4'
        assert p.test(credential='fixture-only')['error'] == 'authorization_stopped'
        assert backend.calls == 1


def test_progress_cannot_manufacture_contact_or_authentication():
    p = fp.FingerprintProvider()
    p._recognition_active = True
    p._recognition_line('TOUCH pass=1')
    assert p.recognition_status()['stage'] == 'idle'
    p._recognition_line('bauth_identify_init result=0x00000000 origin=3 status2=0x00000000')
    p._recognition_line('TOUCH pass=1')
    assert p.recognition_status()['stage'] == 'idle'
    p._recognition_line('bauth_identify_init result=0x00000000 origin=4 status2=0x00000000')
    assert p.recognition_status()['stage'] == 'waiting'
    p._recognition_line('TOUCH pass=1')
    assert p.recognition_status()['stage'] == 'acquisition'
    assert 'matched' not in p.recognition_status()
    p._cancel_event.set()
    p._recognition_line('MATCH_SUCCESS')
    assert 'matched' not in p.recognition_status()


def test_secure_reply_fields_are_exact_not_substrings():
    good = 'bauth_identify_final result=0x00000000 origin=4 status2=0x00000000'
    assert native.trusted_identify_reply(good, 'bauth_identify_final')
    for bad in [good.replace('origin=4', 'origin=40'),
                good.replace('result=0x00000000', 'result=0xffff0000'),
                good.replace('status2=0x00000000', 'status2=0x000000001'),
                good + ' origin=4', good + ' malformed']:
        assert not native.trusted_identify_reply(bad, 'bauth_identify_final')


def test_closed_owner_window_never_verifies(monkeypatch, tmp_path):
    monkeypatch.setenv('NUXEL_FP_OWNER_VERIFY_WINDOW', str(tmp_path / 'absent'))
    with patch.object(native, '_run_gk') as run:
        assert native.gatekeeper_verify('fixture-only', challenge='0123456789abcdef')['error'] == 'owner_storage_window_closed'
        run.assert_not_called()

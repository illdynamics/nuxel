"""Offline durable observation, with no credential or hardware operations."""
import json
import pytest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'services/nuxel-bridge/src'))
import fingerprint_events as events
import fingerprint_provider as fp


def test_failure_between_polls_survives_provider_restart(tmp_path, monkeypatch):
    path = tmp_path / 'events.jsonl'
    monkeypatch.setattr(events, 'PATH', str(path))
    p = fp.FingerprintProvider()
    assert p.recognition_status()['active'] is False
    monkeypatch.setattr(p, '_test_once', lambda *args: {
        'success': False, 'matched': False, 'authenticated': False,
        'error': 'secure_world_identify_failed', 'code': 2})
    result = p.test()
    assert p.recognition_status()['active'] is False
    del p
    records = [json.loads(line) for line in path.read_text().splitlines()]
    assert [r['stage'] for r in records] == ['submitted', 'completed']
    assert all(r['operation_id'] == result['operation_id'] for r in records)
    assert records[-1]['error'] == 'secure_world_identify_failed'
    assert records[-1]['timestamp'] >= records[0]['timestamp']
    assert path.stat().st_mode & 0o777 == 0o600


def test_arbitrary_error_text_is_not_recorded(tmp_path, monkeypatch):
    path = tmp_path / 'events.jsonl'
    monkeypatch.setattr(events, 'PATH', str(path))
    events.append('a' * 32, 'completed', error='token=SECRET credential=SECRET')
    assert 'SECRET' not in path.read_text()


def test_exception_is_terminal_and_restart_stops(tmp_path, monkeypatch):
    monkeypatch.setattr(events, 'PATH', str(tmp_path / 'events.jsonl'))
    p = fp.FingerprintProvider()
    def fail(*args):
        raise RuntimeError('SECRET')
    monkeypatch.setattr(p, '_test_once', fail)
    assert p.test()['error'] == 'unexpected_exception'
    assert events.latest()['stage'] == 'completed'
    assert 'SECRET' not in Path(events.PATH).read_text()
    assert fp.FingerprintProvider().recognition_status()['stopped'] is True


def test_telemetry_failure_prevents_authorization(tmp_path, monkeypatch):
    monkeypatch.setattr(events, 'PATH', str(tmp_path / 'missing' / 'events'))
    p = fp.FingerprintProvider()
    monkeypatch.setattr(p, '_test_once', lambda *args: pytest.fail('must not authorize'))
    assert p.test()['error'] == 'telemetry_unavailable'


def test_success_allows_future_operation_after_restart(tmp_path, monkeypatch):
    monkeypatch.setattr(events, 'PATH', str(tmp_path / 'events'))
    events.append('a' * 32, 'completed', matched=True)
    events.append('b' * 32, 'verify_clicked')
    assert fp.FingerprintProvider().recognition_status()['stopped'] is False


def test_click_does_not_clear_failed_operation(tmp_path, monkeypatch):
    monkeypatch.setattr(events, 'PATH', str(tmp_path / 'events'))
    events.append('a' * 32, 'completed', matched=False)
    events.append('b' * 32, 'verify_clicked')
    assert fp.FingerprintProvider().recognition_status()['stopped'] is True

"""Private durable recognition metadata. Never accepts arbitrary payload fields."""
import json
import os
import re
import time

PATH = '/var/lib/nuxel/security/fingerprint-events.jsonl'


def append(operation_id, stage, *, code=None, error=None, matched=None, diagnostic=None):
    event = {'operation_id': operation_id, 'stage': stage, 'timestamp': time.time()}
    if not re.fullmatch(r'[0-9a-f]{32}', operation_id):
        raise ValueError('invalid operation ID')
    if stage not in {'verify_clicked', 'monitor_probe', 'submitted', 'authorization_succeeded', 'authorization_failed',
                     'initialization_succeeded', 'initialization_failed', 'acquisition', 'completed'}:
        raise ValueError('invalid stage')
    if type(code) is int:
        event['code'] = code
    if isinstance(error, str) and re.fullmatch(r'[a-z][a-z0-9_]{0,95}', error):
        event['error'] = error
    if type(matched) is bool:
        event['matched'] = matched
    if isinstance(diagnostic, dict) and isinstance(diagnostic.get('reply'), dict):
        reply = diagnostic['reply']
        event['reply'] = {k: v for k, v in reply.items()
                          if k in ('result', 'origin', 'status2')
                          and isinstance(v, str) and re.fullmatch(r'0x[0-9a-fA-F]{8}', v)}
    fd = os.open(PATH, os.O_APPEND | os.O_CREAT | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    try:
        os.fchmod(fd, 0o600)
        data = (json.dumps(event, sort_keys=True) + '\n').encode()
        if os.write(fd, data) != len(data):
            raise OSError('incomplete diagnostic write')
        os.fsync(fd)
    finally:
        os.close(fd)
    return event


def latest():
    """Retain the complete append-only history; tolerate a torn final record."""
    last = None
    try:
        with open(PATH) as stream:
            for line in stream:
                try:
                    item = json.loads(line)
                    if isinstance(item, dict) and re.fullmatch(r'[0-9a-f]{32}', str(item.get('operation_id', ''))):
                        if item.get('stage') not in ('verify_clicked', 'monitor_probe'):
                            last = item
                except (ValueError, TypeError):
                    continue
    except FileNotFoundError:
        pass
    return last

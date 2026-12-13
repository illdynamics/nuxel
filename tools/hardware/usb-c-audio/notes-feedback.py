#!/usr/bin/env python3
"""On-device acceptance input. Reads ONLY the explicitly created attempt note."""
import argparse
import json
import os
from pathlib import Path
import time

ROOT = Path('/home/nuxel/Notes')
def response(doc):
    value = str(doc.get('body', '')).strip().lower()
    return value if value in ('yes', 'no') else None

def main():
    p = argparse.ArgumentParser()
    p.add_argument('action', choices=['prepare', 'wait'])
    p.add_argument('attempt')
    a = p.parse_args()
    if (not a.attempt.isascii() or not a.attempt.replace('-', '').isalnum()
            or len(a.attempt) > 85):
        p.error('invalid attempt identifier')
    path = ROOT / ('usbc-test-' + a.attempt + '.json')
    if a.action == 'prepare':
        doc = {'id': path.stem, 'title': 'NUXEL USB-C AUDIO TEST — ' + a.attempt,
               'body': '', 'createdAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
               'updatedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'pinned': True}
        with path.open('x') as f:
            json.dump(doc, f)
        os.chown(path, 1000, 1000)
        path.chmod(0o600)
        print(json.dumps({'attempt': a.attempt, 'prepared': True}))
        return
    # A unique, blank note is mandatory; a stale nonblank note cannot be re-armed.
    if path.is_symlink():
        p.error('attempt note must not be a symlink')
    baseline = path.stat().st_mtime_ns
    initial = json.loads(path.read_text())
    if str(initial.get('body', '')).strip():
        print(json.dumps({'attempt': a.attempt, 'owner_response': None,
                          'result': 'FAIL', 'outcome': 'STALE_NOTE',
                          'detail': 'prepare a new blank attempt note'}))
        return
    # The caller starts this window only after verifying playback and announcing it.
    start = time.time_ns()
    deadline = time.monotonic() + 30
    result = None
    while time.monotonic() < deadline:
        try:
            if path.is_symlink():
                break
            stat = path.stat()
            if stat.st_mtime_ns > max(start, baseline):
                result = response(json.loads(path.read_text()))
                if result:
                    break
        except (OSError, ValueError):
            pass
        time.sleep(.2)
    print(json.dumps({'attempt': a.attempt, 'owner_response': result,
                      'result': 'PASS' if result == 'yes' else 'FAIL',
                      'outcome': 'YES' if result == 'yes' else 'NO' if result == 'no' else 'TIMEOUT',
                      'detail': 'fresh response' if result else 'timeout; no physical confirmation'}))
if __name__ == '__main__':
    main()

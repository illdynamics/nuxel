#!/usr/bin/env python3
"""On-device 3.5 mm acceptance input. Reads ONLY the explicit attempt note."""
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
    if not a.attempt.replace('-', '').isalnum():
        p.error('invalid attempt identifier')
    path = ROOT / ('jack-test-' + a.attempt + '.json')
    if a.action == 'prepare':
        doc = {'id': path.stem, 'title': 'NUXEL 3.5 MM AUDIO TEST — ' + a.attempt,
               'body': '', 'createdAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
               'updatedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'pinned': True}
        with path.open('x') as f:
            json.dump(doc, f)
        os.chown(path, 1000, 1000)
        path.chmod(0o600)
        print(json.dumps({'attempt': a.attempt, 'prepared': True}))
        return
    baseline = path.stat().st_mtime_ns
    start = time.time_ns()
    deadline = time.monotonic() + 30
    result = None
    while time.monotonic() < deadline:
        try:
            stat = path.stat()
            if stat.st_mtime_ns > max(start, baseline):
                result = response(json.loads(path.read_text()))
                if result:
                    break
        except (OSError, ValueError):
            pass
        time.sleep(.2)
    print(json.dumps({'attempt': a.attempt, 'owner_response': result,
                      'result': 'PASS' if result == 'yes' else 'FAIL' if result == 'no' else 'TIMEOUT',
                      'detail': 'fresh yes' if result == 'yes' else 'fresh no' if result == 'no' else 'timeout; no physical confirmation'}))
if __name__ == '__main__':
    main()

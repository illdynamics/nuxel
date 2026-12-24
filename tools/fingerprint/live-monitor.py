#!/usr/bin/env python3
"""Run on device: durable metadata only, no screenshots or credential reads."""
import argparse
import json
import time
from pathlib import Path


def follow(path, seconds):
    offset = 0
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            with Path(path).open() as stream:
                stream.seek(offset)
                while True:
                    line = stream.readline()
                    if not line.endswith('\n'):
                        break
                    offset = stream.tell()
                    try:
                        event = json.loads(line)
                    except ValueError:
                        continue
                    # Revalidate via the same fixed metadata vocabulary; never echo raw lines.
                    import re
                    if not isinstance(event, dict):
                        continue
                    safe = {k: v for k, v in event.items() if (k in ('timestamp', 'code') and type(v) in (int, float)) or (k == 'matched' and type(v) is bool)}
                    for key, pattern in [('operation_id', r'[0-9a-f]{32}'), ('stage', r'[a-z_]{1,40}')]:
                        if re.fullmatch(pattern, str(event.get(key, ''))):
                            safe[key] = event[key]
                    if re.fullmatch(r'[a-z][a-z0-9_]{0,95}', str(event.get('error', ''))):
                        safe['error'] = event['error']
                    print(json.dumps(safe), flush=True)
        except FileNotFoundError:
            pass
        time.sleep(0.25)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--path', default='/var/lib/nuxel/security/fingerprint-events.jsonl')
    parser.add_argument('--seconds', type=float, default=600)
    args = parser.parse_args()
    follow(args.path, args.seconds)

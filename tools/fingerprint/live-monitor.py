#!/usr/bin/env python3
"""Follow fresh, sanitized recognition metadata. Never use events as authority."""
import argparse
import json
import math
import os
import re
import time
from pathlib import Path


def metadata(line):
    try:
        event = json.loads(line)
    except (ValueError, UnicodeError, RecursionError):
        return None
    if not isinstance(event, dict):
        return None
    safe = {}
    for key, pattern in [('operation_id', r'[0-9a-f]{32}'), ('stage', r'[a-z_]{1,40}'),
                         ('error', r'[a-z][a-z0-9_]{0,95}')]:
        value = event.get(key)
        if isinstance(value, str) and re.fullmatch(pattern, value):
            safe[key] = value
    if 'operation_id' not in safe or 'stage' not in safe:
        return None
    for key in ('timestamp', 'code'):
        value = event.get(key)
        if type(value) is int or (type(value) is float and math.isfinite(value)):
            safe[key] = value
    if type(event.get('matched')) is bool:
        safe['matched'] = event['matched']
    reply = event.get('reply')
    if isinstance(reply, dict):
        safe['reply'] = {key: value for key, value in reply.items()
                         if key in ('result', 'origin', 'status2') and isinstance(value, str)
                         and re.fullmatch(r'0x[0-9a-fA-F]{8}', value)}
    return safe


class Cursor:
    def __init__(self, history=False):
        self.tail = not history
        self.identity = None
        self.offset = 0
        self.discard = False

    def poll(self, path):
        try:
            stream = Path(path).open('rb')
        except FileNotFoundError:
            self.tail = False
            self.identity = None
            return
        with stream:
            st = os.fstat(stream.fileno())
            identity = (st.st_dev, st.st_ino)
            if identity != self.identity or st.st_size < self.offset:
                self.identity = identity
                self.offset = st.st_size if self.tail else 0
                self.discard = False
                if self.offset:
                    stream.seek(self.offset - 1)
                    self.discard = stream.read(1) != b'\n'
            self.tail = False
            stream.seek(self.offset)
            # Bound work per poll and retain unfinished records until newline.
            for _ in range(512):
                line = stream.readline(4097)
                if not line:
                    break
                if len(line) > 4096:
                    self.discard = True
                if not line.endswith(b'\n'):
                    if self.discard:
                        self.offset = stream.tell()
                        continue
                    break
                self.offset = stream.tell()
                if self.discard:
                    self.discard = False
                    continue
                event = metadata(line)
                if event:
                    yield event


def follow(path, seconds, history=False):
    cursor = Cursor(history)
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        for event in cursor.poll(path):
            print(json.dumps(event), flush=True)
        time.sleep(0.25)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--path', default='/var/lib/nuxel/security/fingerprint-events.jsonl')
    parser.add_argument('--seconds', type=float, default=600)
    parser.add_argument('--history', action='store_true', help='also read existing records')
    args = parser.parse_args()
    follow(args.path, args.seconds, args.history)

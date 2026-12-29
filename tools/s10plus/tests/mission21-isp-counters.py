#!/usr/bin/env python3
"""Bounded, read-only M21 ISP ownership trace for the exact running executable.

Run as root on beyond2lte while a test client owns the camera. Symbols are
resolved from /proc/PID/exe; no PipeWire or camera service is changed.
"""
import argparse
import json
import os
import re
import struct
import subprocess
import time

COUNTERS = {
    'rawq_head': ('I', 1), 'rawq_tail': ('I', 1),
    'gpu_dmabuf_negotiated': ('i', 1), 'pw_streaming_flag': ('i', 1),
    'gpu_dmabuf_pending': ('i', 12), 'gpu_dmabuf_fence': ('Q', 12),
    'pending_valid': ('B', 12), 'pub_nobuf': ('Q', 1),
    'pub_nobuf_busy': ('Q', 1), 'pub_nobuf_empty': ('Q', 1),
    'pub_queued': ('Q', 1), 'pub_triggers': ('Q', 1),
    'gpu_frames': ('Q', 1), 'gpu_dropped': ('Q', 1),
}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('pid', type=int)
    ap.add_argument('--seconds', type=float, default=20)
    ap.add_argument('--interval', type=float, default=0.25)
    args = ap.parse_args()
    if not (0 < args.seconds <= 60 and 0.05 <= args.interval <= 2):
        ap.error('duration or interval outside bounded range')
    if b'BEYOND2LTE EUR OPEN 26' not in open('/proc/device-tree/model', 'rb').read():
        ap.error('wrong board')
    exe = os.readlink('/proc/%d/exe' % args.pid)
    if not exe.endswith('/usr/libexec/nuxel/nuxel-isp'):
        ap.error('PID is not the installed ISP')
    symbols = {}
    for line in subprocess.check_output(['nm', '/proc/%d/exe' % args.pid],
                                        text=True).splitlines():
        match = re.fullmatch(r'([0-9a-fA-F]+) [bBdD] (\w+)', line)
        if match and match.group(2) in COUNTERS:
            symbols[match.group(2)] = int(match.group(1), 16)
    missing = COUNTERS.keys() - symbols.keys()
    if missing:
        ap.error('ISP counter symbols missing: ' + ', '.join(sorted(missing)))
    fd = os.open('/proc/%d/mem' % args.pid, os.O_RDONLY)
    try:
        end = time.monotonic() + args.seconds
        while time.monotonic() < end:
            row = {'mono_ns': time.monotonic_ns(), 'pid': args.pid}
            for name, (fmt, count) in COUNTERS.items():
                values = struct.unpack('<' + fmt * count,
                                       os.pread(fd, struct.calcsize(fmt) * count,
                                                symbols[name]))
                row[name] = values[0] if count == 1 else list(values)
            print(json.dumps(row, separators=(',', ':')), flush=True)
            time.sleep(args.interval)
    finally:
        os.close(fd)


if __name__ == '__main__':
    main()

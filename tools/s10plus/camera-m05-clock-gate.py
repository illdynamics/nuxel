#!/usr/bin/env python3
"""One bounded negative STREAMON test of the #13 26 MHz rate gate.

Run only on a fresh boot with the qualified guarded module and negotiated mode5.
No DQBUF, image output, CMU writes, or physical acceptance claims.
"""
import argparse
import errno
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import struct

spec = importlib.util.spec_from_file_location('light', Path(__file__).with_name('camera-first-light.py'))
light = importlib.util.module_from_spec(spec)
spec.loader.exec_module(light)


def run(device):
    light.allowed()
    fd = os.open(device, os.O_RDWR | os.O_NONBLOCK)
    allocated = False
    stream = False
    try:
        light.check_device(fd)
        req = bytearray(struct.pack('<5I', 3, 1, 1, 0, 0))
        fcntl.ioctl(fd, light.REQBUFS, req)
        allocated = True
        count, = struct.unpack_from('<I', req)
        light.require(count == 3, 'expected exactly three buffers')
        for index in range(count):
            fcntl.ioctl(fd, light.QBUF, light.buffer(index))
        try:
            fcntl.ioctl(fd, light.STREAMON, struct.pack('<I', 1))
        except OSError as exc:
            light.require(exc.errno == errno.ERANGE, f'unexpected STREAMON error: {exc}')
            result = {'streamon_errno': exc.errno, 'buffers': count, 'dqbuf': 0}
        else:
            stream = True
            raise RuntimeError('STREAMON unexpectedly succeeded; stopping immediately')
    finally:
        try:
            if stream:
                fcntl.ioctl(fd, light.STREAMOFF, struct.pack('<I', 1))
            if allocated:
                fcntl.ioctl(fd, light.REQBUFS, bytearray(struct.pack('<5I', 0, 1, 1, 0, 0)))
        finally:
            os.close(fd)
    result['buffers_released'] = True
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device', required=True)
    args = parser.parse_args()
    light.require(os.uname().release == '4.14.253-g73727632c863-dirty' and
                  os.uname().version.startswith('#13 '), 'requires kernel #13')
    run(args.device)

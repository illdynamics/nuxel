#!/usr/bin/env python3
"""Explicit owner diagnostic for #13 rear-main only. No fallback or automatic capture."""
import argparse
import contextlib
import fcntl
import hashlib
import json
import mmap
import os
from pathlib import Path
import re
import select
import stat
import struct
import sys
import time

# Linux LP64 single-plane UAPI. test-camera-first-light checks ioctl sizes,
# offsets and fourcc against the actual Linux headers using a C compiler.
QUERYCAP, GET_FMT = 0x80685600, 0xC0D05604
REQBUFS, QUERYBUF, QBUF, DQBUF = 0xC0145608, 0xC0585609, 0xC058560F, 0xC0585611
STREAMON, STREAMOFF = 0x40045612, 0x40045613
W, H = 2016, 1512
N = W * H * 2
POLICY = Path('/etc/nuxel/privacy/camera.json')
SYS = Path('/sys/class/video4linux')


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def allowed():
    require(json.loads(POLICY.read_bytes()).get('blocked') is False, 'camera privacy blocked')


def check_device(fd):
    cap = bytearray(104)
    fcntl.ioctl(fd, QUERYCAP, cap)
    fields = [s.split(b'\0')[0] for s in struct.unpack_from('<16s32s32s', cap)]
    require(fields == [b'exynos9820-csis', b'Exynos 9820 CSIS camera', b'platform:17030000.camera-csis'],
            'expected rear-main CSIS only')
    fmt = bytearray(208)
    struct.pack_into('<I', fmt, 0, 1)
    fcntl.ioctl(fd, GET_FMT, fmt)
    require(struct.unpack_from('<II4sIII', fmt, 8) == (W, H, b'BA10', 1, 2 * W, N),
            'set ACTIVE sensor and CSIS pads to GRBG10_1X10/2016x1512 and video to BA10 first')


def buffer(index=0):
    buf = bytearray(88)
    struct.pack_into('<II', buf, 0, index, 1)  # VIDEO_CAPTURE
    struct.pack_into('<I', buf, 60, 1)  # MEMORY_MMAP
    return buf


def frame_meta(buf, count, previous):
    index, _, size, flags = struct.unpack_from('<4I', buf)
    sec, usec = struct.unpack_from('<qq', buf, 24)
    seq, = struct.unpack_from('<I', buf, 56)
    us = sec * 1000000 + usec
    require(index < count and size == N and not flags & 0x40, 'invalid size, index or V4L2 error')
    require(flags & 0xe000 == 0x2000 and 0 <= usec < 1000000 and us > 0, 'bad monotonic timestamp')
    if previous:
        require(seq == previous[0] + 1 and us > previous[1], 'sequence gap or repeated timestamp')
    return index, (seq, us)


def diagnostic(raw, width=W, height=H):
    """Half-resolution GRBG bins, linear 10 to 8 bits. No ISP or calibrated color."""
    require(len(raw) == width * height * 2, 'truncated frame')
    pixels = memoryview(raw).cast('H')
    out = bytearray(f'P6\n{width//2} {height//2}\n255\n'.encode())
    low, high = 1023, 0
    for row in range(0, width * height, 2 * width):
        for i in range(row, row + width, 2):
            g, r, b, g2 = pixels[i], pixels[i+1], pixels[i+width], pixels[i+width+1]
            require((r | g | b | g2) <= 1023, 'expected right-aligned 10-bit GRBG')
            green = (g + g2) // 2
            low, high = min(low, green), max(high, green)
            out.extend((r >> 2, green >> 2, b >> 2))
    require(high - low >= 16, 'flat frame or unlit target')
    return out, [low, high]


def capture(fd, frames, buffers=3):
    # Two hardware slots and a queued replacement fit the measured CMA pool.
    # The driver retains a slot on starvation; no separate scratch allocation.
    req = bytearray(struct.pack('<5I', buffers, 1, 1, 0, 0))
    fcntl.ioctl(fd, REQBUFS, req)
    count, = struct.unpack_from('<I', req)
    require(3 <= count <= buffers, 'need two DMA slots and a queued replacement')
    maps = []
    previous = None
    samples = set()
    poller = select.poll()
    poller.register(fd, select.POLLIN)
    with contextlib.ExitStack() as stack:
        for index in range(count):
            buf = buffer(index)
            fcntl.ioctl(fd, QUERYBUF, buf)
            offset, length = struct.unpack_from('<Q I', buf, 64)
            require(N <= length <= N + 65536, 'unexpected mapping length')
            maps.append(stack.enter_context(mmap.mmap(fd, length, flags=mmap.MAP_SHARED,
                              prot=mmap.PROT_READ | mmap.PROT_WRITE, offset=offset)))
            fcntl.ioctl(fd, QBUF, buffer(index))
        allowed()
        print(f'CAMERA ACTIVE — rear-main {frames} frames. Ctrl-C to stop.', file=sys.stderr, flush=True)
        mode = struct.pack('<I', 1)
        fcntl.ioctl(fd, STREAMON, mode)
        stack.callback(fcntl.ioctl, fd, STREAMOFF, mode)
        deadline = time.monotonic() + (5 if frames == 1 else 30)
        for i in range(frames):
            allowed()
            events = poller.poll(3000)
            require(events and events[0][1] == select.POLLIN and time.monotonic() < deadline,
                    'CSIS error or timeout')
            buf = buffer()
            fcntl.ioctl(fd, DQBUF, buf)
            index, previous = frame_meta(buf, count, previous)
            if not i:
                start = previous[1]
            plane = maps[index]
            samples.add(hashlib.sha256(plane[:N:509]).digest())
            if i + 1 == frames:
                last = plane[:N]
            else:
                fcntl.ioctl(fd, QBUF, buffer(index))
    allowed()
    require(frames == 1 or len(samples) >= frames // 2, 'repeating buffers')
    return last, {'frames': frames, 'unique_samples': len(samples),
                  'elapsed_us': previous[1] - start, 'last_sequence': previous[0]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device', required=True)
    parser.add_argument('--frames', type=int, choices=(1, 2, 8, 300), required=True)
    parser.add_argument('--buffers', type=int, choices=range(3, 7), default=3)
    parser.add_argument('--output', type=Path, required=True, help='new private directory')
    parser.add_argument('--yes', required=True, action='store_true', help='owner present and ready')
    args = parser.parse_args()
    require(sys.byteorder == 'little' and struct.calcsize('P') == 8 and
            os.uname().release == '4.14.253-g73727632c863-dirty' and os.uname().version.startswith('#13 '),
            'requires qualified #13 LP64 kernel')
    require(re.fullmatch('/dev/video[0-9]+', args.device), 'use the node found in the media graph')
    allowed()
    names = [p.read_text().strip() for p in SYS.glob('v4l-subdev*/name')]
    for name in ('s5k2l4 0-0010', 'csis-17030000.camera-csis'):
        require(names.count(name) == 1, 'rear-main subdevice missing or ambiguous')
    require((SYS / Path(args.device).name / 'name').read_text().strip() == 'exynos9820-csis capture',
            'wrong capture device')
    require(not args.output.exists(), 'output already exists')
    fd = os.open(args.device, os.O_RDWR | os.O_NONBLOCK | os.O_NOFOLLOW)
    try:
        require(stat.S_ISCHR(os.fstat(fd).st_mode), 'expected character device')
        check_device(fd)
        raw, result = capture(fd, args.frames, args.buffers)
    finally:
        os.close(fd)
    ppm, result['green_range'] = diagnostic(raw)
    result.update(sha256=hashlib.sha256(raw).hexdigest(), geometry=[W, H], fourcc='BA10',
                  human_review_required=True)
    allowed()
    os.umask(0o077)
    args.output.mkdir(mode=0o700)
    for name, data in [('frame.ba10', raw), ('preview.ppm', ppm),
                       ('report.json', json.dumps(result, indent=2).encode())]:
        with (args.output / name).open('xb') as f:
            f.write(data)
    print(json.dumps(result))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, AttributeError) as exc:
        sys.exit(f'first light failed: {exc}')

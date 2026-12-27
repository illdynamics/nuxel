#!/usr/bin/env python3
"""Explicit owner diagnostic for #13 rear-main only. No fallback or automatic capture.

Mission 06 extends this contract with exact sampled metadata, Bayer/bit-depth
validation and bounded repeated start/stop cycles. Physical captures stay in a
private owner directory and are never committed.
"""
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
CAPTURE_MARKER = Path('/run/nuxel/privacy/camera-capture.active')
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
    require(flags & 0xe000 == 0x2000 and flags & 0x70000 == 0x10000 and 0 <= usec < 1000000 and us > 0,
            'bad monotonic or start-of-exposure timestamp')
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


def frame_stats(raw):
    """Return exact Bayer-container and temporal-distribution evidence.

    SGRBG10_1X10 is right-aligned in a little-endian 16-bit container. Every
    value must be <= 1023; the 2x2 GRBG checkerboard is preserved as stored.
    """
    require(len(raw) == N, 'truncated frame')
    pixels = memoryview(raw).cast('H')
    green_low, green_high = 1023, 0
    red_low, red_high = 1023, 0
    blue_low, blue_high = 1023, 0
    saturated = black = total = 0
    sample = hashlib.sha256(raw[::509])
    for row in range(0, W * H, 2 * W):
        for i in range(row, row + W, 2):
            g, r, b, g2 = pixels[i], pixels[i + 1], pixels[i + W], pixels[i + W + 1]
            require((r | g | b | g2) <= 1023, 'expected right-aligned 10-bit GRBG')
            green = (g + g2) // 2
            green_low, green_high = min(green_low, green), max(green_high, green)
            red_low, red_high = min(red_low, r), max(red_high, r)
            blue_low, blue_high = min(blue_low, b), max(blue_high, b)
            saturated += (r == 1023) + (b == 1023) + (g == 1023) + (g2 == 1023)
            black += (r == 0) + (b == 0) + (g == 0) + (g2 == 0)
            total += 4
    require(green_high - green_low >= 16, 'flat frame or unlit target')
    return {'green_range': [green_low, green_high], 'red_range': [red_low, red_high],
            'blue_range': [blue_low, blue_high], 'green_span': green_high - green_low,
            'saturated_fraction': saturated / total, 'black_fraction': black / total,
            'sample_sha256': sample.hexdigest()}


def cma_state():
    info = {}
    try:
        for line in Path('/proc/meminfo').read_text().splitlines():
            if line.startswith(('CmaTotal:', 'CmaFree:')):
                key, value = line.split(':', 1)
                info[key] = int(value.split()[0])
    except OSError:
        pass
    return {
        'total_kb': info.get('CmaTotal'),
        'free_kb': info.get('CmaFree'),
        'cma_reserved_used_pages': _read_int(Path('/sys/kernel/debug/cma/cma-reserved/used')),
        'cma_reserved_maxchunk_pages': _read_int(Path('/sys/kernel/debug/cma/cma-reserved/maxchunk')),
    }


def _read_int(path):
    try:
        return int(path.read_text().strip())
    except (OSError, ValueError):
        return None


def read_policy_state(device):
    return {
        'csis_runtime_status': Path('/sys/bus/platform/devices/17030000.camera-csis/power/runtime_status').read_text().strip(),
        'sensor_runtime_status': Path('/sys/bus/i2c/devices/0-0010/power/runtime_status').read_text().strip(),
        'capture_marker_present': CAPTURE_MARKER.exists(),
        'privacypolicy_blocked': json.loads(POLICY.read_bytes()).get('blocked'),
        'cma': cma_state(),
    }


def kernel_state(device):
    """Read-only identity/state evidence from the exact qualified path."""
    require(sys.byteorder == 'little' and struct.calcsize('P') == 8 and
            os.uname().release == '4.14.253-g73727632c863-dirty' and
            os.uname().version.startswith('#13 '), 'requires qualified #13 LP64 kernel')
    names = [p.read_text().strip() for p in SYS.glob('v4l-subdev*/name')]
    for name in ('s5k2l4 0-0010', 'csis-17030000.camera-csis'):
        require(names.count(name) == 1, 'rear-main subdevice missing or ambiguous')
    require(re.fullmatch('/dev/video[0-9]+', device), 'use the node found in the media graph')
    require((SYS / Path(device).name / 'name').read_text().strip() == 'exynos9820-csis capture',
            'wrong capture device')
    return {'release': os.uname().release, 'version': os.uname().version}


def set_capture_marker(active):
    """Mirror the privacy provider's active-capture marker while streaming.

    The kernel camera node is owner-only, so this is a diagnostic mirror of the
    provider contract, not a substitute for the portal or permission checks.
    """
    if active:
        CAPTURE_MARKER.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
        fd = os.open(CAPTURE_MARKER, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.close(fd)
    else:
        try:
            CAPTURE_MARKER.unlink()
        except FileNotFoundError:
            pass


def capture_metadata(fd, frames, buffers=3):
    # Kept as a small compatibility wrapper for the Mission 05 diagnostic.
    raw, result = capture(fd, frames, buffers)
    return raw, result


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
    exact_digests = []
    timestamps = []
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
        set_capture_marker(True)
        stack.callback(set_capture_marker, False)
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
            raw = bytes(plane[:N])
            exact = hashlib.sha256(raw).hexdigest()
            exact_digests.append(exact)
            timestamps.append(previous[1])
            samples.add(hashlib.sha256(raw[::509]).digest())
            if i + 1 == frames:
                last = plane[:N]
            else:
                fcntl.ioctl(fd, QBUF, buffer(index))
    allowed()
    require(frames == 1 or len(samples) >= frames // 2, 'repeating buffers')
    require(frames == 1 or len(set(exact_digests)) >= frames // 2, 'repeating full frames')
    return last, {'frames': frames, 'unique_samples': len(samples),
                  'unique_frames': len(set(exact_digests)),
                  'elapsed_us': previous[1] - start, 'last_sequence': previous[0],
                  'frame_sha256': exact_digests, 'frame_timestamps_us': timestamps}


def repeated_capture(device, frames, buffers=3, cycles=1):
    """Run bounded independent open/STREAMON/STREAMOFF cycles sequentially."""
    require(1 <= cycles <= 5, 'bounded cycles only')
    require(1 <= frames <= 300, 'bounded frames only')
    runs = []
    for cycle in range(cycles):
        allowed()
        fd = os.open(device, os.O_RDWR | os.O_NONBLOCK | os.O_NOFOLLOW)
        try:
            require(stat.S_ISCHR(os.fstat(fd).st_mode), 'expected character device')
            check_device(fd)
            raw, result = capture(fd, frames, buffers)
        finally:
            os.close(fd)
        result['cycle'] = cycle
        result['stats'] = frame_stats(raw)
        result['sha256'] = hashlib.sha256(raw).hexdigest()
        runs.append(result)
    require(len({r['sha256'] for r in runs}) == len(runs), 'repeated cycle returned old frame')
    require(all(r['last_sequence'] == frames - 1 for r in runs), 'sequence did not reset per start')
    return runs



def cleanup_output(path):
    """Remove a partially created private diagnostic directory on failure."""
    try:
        for child in path.iterdir():
            if child.is_file():
                child.unlink()
        path.rmdir()
    except FileNotFoundError:
        pass


def main_impl():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device', required=True)
    parser.add_argument('--frames', type=int, choices=(1, 2, 8, 300), required=True)
    parser.add_argument('--cycles', type=int, choices=range(1, 6), default=1)
    parser.add_argument('--buffers', type=int, choices=range(3, 7), default=3)
    parser.add_argument('--output', type=Path, required=True, help='new private directory')
    parser.add_argument('--yes', required=True, action='store_true', help='owner present and ready')
    args = parser.parse_args()
    kernel_state(args.device)
    allowed()
    require(not args.output.exists(), 'output already exists')
    cma = cma_state()
    require(cma['free_kb'] is None or cma['free_kb'] >= (N // 1024) * args.buffers,
            f"insufficient CMA for {args.buffers} buffers: {cma}")
    os.umask(0o077)
    args.output.mkdir(mode=0o700)
    try:
        before = read_policy_state(args.device)
        runs = repeated_capture(args.device, args.frames, args.buffers, args.cycles)
    except Exception:
        cleanup_output(args.output)
        raise
    try:
        after = read_policy_state(args.device)
        require(not after['capture_marker_present'], 'capture marker leaked after STREAMOFF')
    except Exception:
        cleanup_output(args.output)
        raise
    last = runs[-1]
    result = {k: last[k] for k in ('frames', 'unique_samples', 'unique_frames', 'elapsed_us',
                                   'last_sequence', 'frame_sha256', 'frame_timestamps_us',
                                   'stats', 'sha256') if k in last}
    result.update(cycles=args.cycles, cycle_reports=runs, geometry=[W, H], fourcc='BA10',
                  bytesperline=2 * W, sizeimage=N, kernel=kernel_state(args.device),
                  state_before=before, state_after=after, human_review_required=True)
    allowed()
    with (args.output / 'report.json').open('x') as f:
        json.dump(result, f, indent=2, sort_keys=True)
    print(json.dumps(result))


def main():
    main_impl()


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, AttributeError) as exc:
        sys.exit(f'first light failed: {exc}')

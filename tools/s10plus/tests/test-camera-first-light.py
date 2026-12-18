#!/usr/bin/env python3
"""Check the real diagnostic's UAPI, gate, conversion and stream teardown."""
import importlib.util
import json
from pathlib import Path
import struct
import stat
import subprocess
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('light', ROOT / 'tools/s10plus/camera-first-light.py')
light = importlib.util.module_from_spec(spec)
spec.loader.exec_module(light)


class TestLight(unittest.TestCase):
    def test_abi(self):
        names = 'QUERYCAP G_FMT REQBUFS QUERYBUF QBUF DQBUF STREAMON STREAMOFF'.split()
        src = """
#include <stddef.h>
#include <time.h>
#include <linux/videodev2.h>
#define CHECK(x) _Static_assert(x, #x)
CHECK(offsetof(struct v4l2_format, fmt.pix) == 8);
CHECK(offsetof(struct v4l2_buffer, timestamp) == 24);
CHECK(offsetof(struct v4l2_buffer, sequence) == 56);
CHECK(offsetof(struct v4l2_buffer, memory) == 60);
CHECK(offsetof(struct v4l2_buffer, m.offset) == 64);
CHECK(offsetof(struct v4l2_buffer, length) == 72);
CHECK(V4L2_PIX_FMT_SGRBG10 == v4l2_fourcc('B','A','1','0'));
""" + ''.join('CHECK(VIDIOC_%s == %du);\n' %
              (n, getattr(light, 'GET_FMT' if n == 'G_FMT' else n)) for n in names)
        subprocess.run(['cc', '-x', 'c', '-fsyntax-only', '-I', str(ROOT / 'tools/s10plus/v4l2-uapi'), '-'], input=src, text=True, check=True)

    def test_privacy(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(light, 'POLICY', Path(d)/'policy'):
            for value in (True, None, 0, 'false', []):
                light.POLICY.write_text(json.dumps({'blocked': value}))
                with self.assertRaises(ValueError):
                    light.allowed()
            light.POLICY.write_text('{"blocked":false}')
            light.allowed()

    def test_pixels(self):
        raw = struct.pack('<8H', 0, 1020, 512, 16, 8, 8, 4, 512)
        data, span = light.diagnostic(raw, 4, 2)
        self.assertEqual(span, [4, 512])
        self.assertEqual(data, b'P6\n2 1\n255\n' + bytes([255, 1, 2, 4, 128, 1]))
        for bad in (raw[:-1], bytes(16), bytes([255])*16):
            with self.assertRaises(ValueError):
                light.diagnostic(bad, 4, 2)

    def test_metadata(self):
        buf = light.buffer()
        struct.pack_into('<II', buf, 8, light.N, 0x12000)
        struct.pack_into('<qq', buf, 24, 10, 123)
        struct.pack_into('<I', buf, 56, 4)
        self.assertEqual(light.frame_meta(buf, 6, (3, 10)), (0, (4, 10000123)))
        for previous in ((3, 10000123), (2, 10)):
            with self.assertRaises(ValueError):
                light.frame_meta(buf, 6, previous)
        struct.pack_into('<I', buf, 12, 0x12040)
        with self.assertRaises(ValueError):
            light.frame_meta(buf, 6, None)
        struct.pack_into('<I', buf, 12, 0x2000)
        with self.assertRaises(ValueError):
            light.frame_meta(buf, 6, None)

    def test_frame_stats(self):
        raw = bytearray(light.N)
        vals = memoryview(raw).cast('H')
        for row in range(0, light.W * light.H, 2 * light.W):
            for i in range(row, row + light.W, 2):
                vals[i] = 100
                vals[i + 1] = 120
                vals[i + light.W] = 140
                vals[i + light.W + 1] = 160
        for i in range(0, light.W * light.H, 2 * light.W * 100):
            vals[i] = 200
            vals[i + 1] = 220
            vals[i + light.W] = 240
            vals[i + light.W + 1] = 260
        stats = light.frame_stats(raw)
        self.assertEqual(stats['green_range'], [130, 230])
        self.assertEqual(stats['red_range'], [120, 220])
        self.assertEqual(stats['blue_range'], [140, 240])
        flat = bytearray(light.N)
        with self.assertRaisesRegex(ValueError, 'flat frame'):
            light.frame_stats(flat)
        vals[0] = 1024
        with self.assertRaisesRegex(ValueError, 'right-aligned 10-bit'):
            light.frame_stats(raw)

    def test_repeated_cycles_reset_sequence(self):
        def fake_capture(fd, frames, buffers):
            call = len(seen)
            seen.append(call)
            raw = bytearray(light.N)
            memoryview(raw).cast('H')[0] = call
            return raw, {'frames': frames, 'unique_samples': frames, 'unique_frames': frames,
                         'elapsed_us': 100, 'last_sequence': frames - 1,
                         'frame_sha256': ['x'] * frames, 'frame_timestamps_us': [1] * frames}
        seen = []
        with mock.patch.object(light, 'allowed'), mock.patch.object(light.os, 'open', return_value=7), \
             mock.patch.object(light.os, 'fstat', return_value=type('S', (), {'st_mode': stat.S_IFCHR})()), \
             mock.patch.object(light.os, 'close'), mock.patch.object(light, 'check_device'), \
             mock.patch.object(light, 'capture', side_effect=fake_capture), \
             mock.patch.object(light, 'frame_stats', return_value={'green_range': [0, 20]}):
            runs = light.repeated_capture('/dev/video0', 2, 3, 2)
        self.assertEqual([r['cycle'] for r in runs], [0, 1])
        self.assertEqual(len(seen), 2)

    def test_wrong_device(self):
        with mock.patch.object(light.fcntl, 'ioctl') as ioctl:
            with self.assertRaisesRegex(ValueError, 'rear-main'):
                light.check_device(5)
            self.assertEqual(ioctl.call_count, 1)

    def test_allocation_failure_never_streams(self):
        calls = []

        def ioctl(fd, op, arg):
            calls.append(op)
            if op == light.REQBUFS:
                raise OSError(12, 'Cannot allocate memory')

        with mock.patch.object(light.fcntl, 'ioctl', ioctl):
            with self.assertRaises(OSError):
                light.capture(10, 1, buffers=1)
        self.assertEqual(calls, [light.REQBUFS])

    def test_single_buffer_never_streams(self):
        calls = []

        def ioctl(fd, op, arg):
            calls.append(op)
            if op == light.QUERYBUF:
                struct.pack_into('<I', arg, 72, light.N)

        with mock.patch.object(light.fcntl, 'ioctl', ioctl), mock.patch.object(light.mmap, 'mmap'), \
             mock.patch.object(light, 'allowed'), mock.patch.object(light.select, 'poll') as poll:
            poll.return_value.poll.return_value = []
            with self.assertRaisesRegex(ValueError, 'queued replacement'):
                light.capture(10, 1, buffers=1)
        self.assertEqual(calls, [light.REQBUFS])

    def test_timeout_unwinds(self):
        calls = []

        def ioctl(fd, op, arg):
            calls.append(op)
            if op == light.QUERYBUF:
                struct.pack_into('<I', arg, 72, light.N)

        with mock.patch.object(light.fcntl, 'ioctl', ioctl), mock.patch.object(light.mmap, 'mmap'), \
             mock.patch.object(light, 'allowed'), mock.patch.object(light, 'set_capture_marker'), \
             mock.patch.object(light.select, 'poll') as poll:
            poll.return_value.poll.return_value = []
            with self.assertRaisesRegex(ValueError, 'timeout'):
                light.capture(10, 1)
        self.assertEqual(calls[-2:], [light.STREAMON, light.STREAMOFF])


if __name__ == '__main__':
    unittest.main()

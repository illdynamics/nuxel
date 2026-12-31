#!/usr/bin/env python3
"""Bounded continuous raw dumper for ONYX mission 05.

Streams /dev/video0 (native vb2 only), writes every DQBUF frame to disk and
applies one live exposure/gain step on the sensor subdev mid-run, so the raw
sequence carries a physical scene change. Mirrors camera-first-light.py's
ioctl layout (LP64 #13 kernel; validated by test-camera-first-light.py::test_abi).
"""
import argparse, fcntl, hashlib, json, mmap, os, select, struct, sys, time

REQBUFS, QUERYBUF, QBUF, DQBUF = 0xC0145608, 0xC0585609, 0xC058560F, 0xC0585611
STREAMON, STREAMOFF = 0x40045612, 0x40045613
S_CTRL = 0xC008561C            # _IOWR('V', 28, struct v4l2_control{u32 id; s32 value})
CID_EXPOSURE = 0x00980911      # V4L2_CID_BASE(0x00980900) + 17
W, H = 2016, 1512
N = W * H * 2

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def buffer(index=0):
    buf = bytearray(88)
    struct.pack_into('<II', buf, 0, index, 1)   # index, type=VIDEO_CAPTURE
    struct.pack_into('<I', buf, 60, 1)          # memory=MMAP
    return bytes(buf)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seconds', type=int, default=34)
    ap.add_argument('--step-at', type=float, default=12.0)
    ap.add_argument('--exposure', type=int, required=True)
    ap.add_argument('--gain', type=int, required=True)
    ap.add_argument('--outdir', required=True)
    a = ap.parse_args()
    os.umask(0o077)
    os.mkdir(a.outdir, 0o700)

    fd = os.open('/dev/video0', os.O_RDWR | os.O_NONBLOCK | os.O_NOFOLLOW)
    sfd = os.open('/dev/v4l-subdev1', os.O_RDWR | os.O_NONBLOCK | os.O_NOFOLLOW)
    try:
        req = bytearray(struct.pack('<5I', 6, 1, 1, 0, 0))
        count = None
        for want in (6, 5, 4, 3):
            struct.pack_into('<I', req, 0, want)
            try:
                fcntl.ioctl(fd, REQBUFS, req)
                count, = struct.unpack_from('<I', req)
                break
            except OSError as exc:
                if exc.errno != 12:
                    raise
        require(count is not None and 3 <= count <= 6, 'not enough DMA slots')
        maps = []
        for index in range(count):
            buf = bytearray(88)
            struct.pack_into('<II', buf, 0, index, 1)
            struct.pack_into('<I', buf, 60, 1)
            fcntl.ioctl(fd, QUERYBUF, buf)
            offset, length = struct.unpack_from('<Q I', buf, 64)
            require(N <= length <= N + 65536, 'unexpected mapping length')
            maps.append(mmap.mmap(fd, length, flags=mmap.MAP_SHARED,
                                  prot=mmap.PROT_READ | mmap.PROT_WRITE, offset=offset & 0xFFFFFFFF))
            fcntl.ioctl(fd, QBUF, buffer(index))
        mode = struct.pack('<I', 1)
        fcntl.ioctl(fd, STREAMON, mode)
        poller = select.poll()
        poller.register(fd, select.POLLIN)
        t0 = time.monotonic()
        stepped = False
        prev_seq = None
        n = 0
        first_sha = last_sha = None
        gaps = []
        try:
            while True:
                now = time.monotonic() - t0
                if now >= a.seconds:
                    break
                if not stepped and now >= a.step_at:
                    fcntl.ioctl(sfd, S_CTRL, struct.pack('<Ii', CID_EXPOSURE, a.exposure))
                    fcntl.ioctl(sfd, S_CTRL, struct.pack('<Ii', 0x009e0903, a.gain))
                    stepped = True
                events = poller.poll(3000)
                require(events and events[0][1] == select.POLLIN, 'CSIS error or timeout')
                buf = bytearray(88)
                fcntl.ioctl(fd, DQBUF, buf)
                index, _, size, flags = struct.unpack_from('<4I', buf)
                sec, usec = struct.unpack_from('<qq', buf, 24)
                seq, = struct.unpack_from('<I', buf, 56)
                require(size == N and not flags & 0x40, 'invalid size or V4L2 error')
                if prev_seq is not None:
                    require(seq == prev_seq + 1, 'sequence gap at frame %d' % n)
                prev_seq = seq
                raw = bytes(maps[index][:N])
                with open(os.path.join(a.outdir, 'frame%04d.ba10' % n), 'wb') as f:
                    f.write(raw)
                if first_sha is None:
                    first_sha = hashlib.sha256(raw).hexdigest()
                last_sha = hashlib.sha256(raw).hexdigest()
                n += 1
                fcntl.ioctl(fd, QBUF, buffer(index))
        finally:
            fcntl.ioctl(fd, STREAMOFF, mode)
        elapsed = time.monotonic() - t0
        print(json.dumps({'frames': n, 'elapsed_s': round(elapsed, 2),
                          'fps': round(n / elapsed, 2), 'stepped_at_s': a.step_at,
                          'exposure_after_step': a.exposure, 'gain_after_step': a.gain,
                          'first_sha256': first_sha, 'last_sha256': last_sha}))
    finally:
        os.close(fd)
        os.close(sfd)

if __name__ == '__main__':
    main()

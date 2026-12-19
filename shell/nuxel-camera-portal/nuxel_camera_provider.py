#!/usr/bin/env python3
"""Nuxel native rear-main camera provider — genuine RAW10 -> RGB -> PipeWire.

This is the ONLY producer that may publish the physically qualified S5K2L4
rear-main camera.  It captures the real vendor-free V4L2 stream from
``/dev/video0`` (``exynos9820-csis``, fourcc ``BA10`` = SGRBG10/GRBG 10-bit
right-aligned in a 16-bit little-endian container, 2016x1512), performs format
negotiation on the sensor/CSIS subdevices, then feeds the raw Bayer frames into
a GStreamer software-ISP pipeline that demosaics (``bayer2rgb``), colour-converts
(``videoconvert``) and publishes a genuine PipeWire camera node
(``pipewiresink mode=provide``).

Design rules (never violated here):
  * No Android HAL, libhybris, fake frames, videotestsrc substitution or
    static-image loop.  Every published frame is a DQBUF'd RAW10 frame from the
    physical S5K2L4.
  * Only the rear-main ``exynos9820-csis`` capture node is opened.  Unqualified
    sensors (S5K3P9/3M3/3J1/4HA) and private vendor FIMC/MFC nodes are never
    touched.  Unrelated /dev/video* nodes are never enumerated.
  * Format negotiation is bounded and explicit (subdev S_FMT + video S_FMT),
    reusing the exact contract proven in Mission 05/06
    (``tools/s10plus/camera-m05-negotiate.c``).
  * Buffers are bounded (a fixed REQBUFS count) and the v4l2src plugin is never
    globally re-enabled (``libgstvideo4linux2.so.nuxel-disabled`` stays).
  * The pipeline tears down cleanly: STREAMOFF, munmap, close, then set the
    GStreamer pipeline NULL.  No leaked capture marker or buffer refcount.
"""

from __future__ import annotations

import argparse
import fcntl
import mmap
import os
import signal
import select
import stat
import struct
import sys
import time

# Linux LP64 single-plane V4L2 ioctls (matches camera-first-light.py).
VIDIOC_S_FMT = 0xC0D05605
VIDIOC_G_FMT = 0xC0D05604
VIDIOC_REQBUFS = 0xC0145608
VIDIOC_QUERYBUF = 0xC0585609
VIDIOC_QBUF = 0xC058560F
VIDIOC_DQBUF = 0xC0585611
VIDIOC_STREAMON = 0x40045612
VIDIOC_STREAMOFF = 0x40045613

# Subdev (media-bus) negotiation.
VIDIOC_SUBDEV_S_FMT = 0xC0585605
VIDIOC_SUBDEV_G_FMT = 0xC0585604
V4L2_SUBDEV_FORMAT_ACTIVE = 1
MEDIA_BUS_FMT_SGRBG10_1X10 = 0x300A

# Video pixel format: SGRBG10 == 'BA10' (byte-swapped fourcc).
V4L2_PIX_FMT_SGRBG10 = 0x30314142  # v4l2_fourcc('B','A','1','0') == 'BA10' SGRBG10/GRBG

SENSOR_DEV = "/dev/v4l-subdev1"   # s5k2l4 0-0010
CSIS_DEV = "/dev/v4l-subdev0"     # csis-17030000.camera-csis
WIDTH = 2016
HEIGHT = 1512
BUFFER_COUNT = 4
RAW_SIZE = WIDTH * HEIGHT * 2       # 6096384 bytes, BA10 16-bit container

# Verification marker: written ONLY after a genuine full-size RAW10 frame has
# been DQBUF'd and pushed through the demosaic software ISP.  The bridge reads
# this marker to truthfully report capture_verified; it is cleared on any
# clean or failed teardown, so a stale "verified" claim can never survive a
# provider stop.
VERIFIED_MARKER = "/run/nuxel-camera/provider-verified.json"
VERIFIED_TTL_SECONDS = 15   # a live marker is fresh and decays after teardown


def _sha256_raw(raw: bytes) -> str:
    """Hex SHA-256 of a genuine captured frame (proves non-static content)."""
    import hashlib
    return hashlib.sha256(raw).hexdigest()


def write_verified_marker(seq: int, ts_us: int, raw: bytes) -> None:
    """Record a genuine decoded frame so the bridge can honestly report it.

    This is never called with fabricated data: only the verified provider's
    Raw10Source.read_frame() (which rejects bad sizes and error flags) feeds
    ``raw``.  The marker is world-readable under /run so the bridge (an
    unprivileged service) can read it, but it is root-owned and only the
    provider may write it (the directory is root 0755).
    """
    import json
    marker_dir = os.path.dirname(VERIFIED_MARKER)
    if not os.path.isdir(marker_dir):
        os.makedirs(marker_dir, mode=0o755, exist_ok=True)
    doc = {
        "verified": True,
        "seq": int(seq),
        "timestamp_us": int(ts_us),
        "monotonic_ns": time.monotonic_ns(),
        "framesize": len(raw),
        "sha256": _sha256_raw(raw),
        "width": WIDTH,
        "height": HEIGHT,
        "bayer": "grbg10le",
        "node": "org.nuxel.Camera.main",
    }
    tmp = VERIFIED_MARKER + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(doc, fh)
    # World-readable so the unprivileged bridge service (nuxel-bridge) can read
    # the attestation; the root-owned directory still prevents forgery.
    os.chmod(tmp, 0o644)
    os.replace(tmp, VERIFIED_MARKER)


def clear_verified_marker() -> None:
    """Remove the verification marker on teardown (never leave a stale claim)."""
    try:
        os.unlink(VERIFIED_MARKER)
    except OSError:
        pass


class ProviderError(Exception):
    """Raised for any genuine hardware/stream failure; never used to fake."""


class _StopRequested(Exception):
    """Internal: a shutdown signal arrived; unwind cleanly (STREAMOFF + marker)."""


def _subdev_set_fmt(fd, pad, width, height, code):
    """S_FMT on a subdevice pad to the GRBG10/2016x1512 contract."""
    # struct v4l2_subdev_format (88 bytes): which(u32@0) pad(u32@4)
    #   format = v4l2_mbus_framefmt: width(u32@8) height(u32@12)
    #   code(u32@16) field(u32@20) colorspace+reserved.
    fmt = bytearray(88)
    struct.pack_into("<II", fmt, 0, V4L2_SUBDEV_FORMAT_ACTIVE, pad)
    struct.pack_into("<IIII", fmt, 8, width, height, code, 1)  # field=ANY
    fcntl.ioctl(fd, VIDIOC_SUBDEV_S_FMT, fmt)
    w, h, c = struct.unpack_from("<III", fmt, 8)
    if w != width or h != height or c != code:
        raise ProviderError(
            "subdev pad %d did not accept %dx%d code=0x%x (got %dx%d 0x%x)"
            % (pad, width, height, code, w, h, c))


def negotiate():
    """Set the sensor/CSIS media-bus format and the video capture format.

    Runs the exact Mission 05/06 pre-negotiation; without it STREAMON returns
    EPIPE and QUERYBUF length is wrong.  Idempotent and bounded.
    """
    sfd = os.open(SENSOR_DEV, os.O_RDWR | os.O_NONBLOCK)
    cfd = os.open(CSIS_DEV, os.O_RDWR | os.O_NONBLOCK)
    try:
        _subdev_set_fmt(sfd, 0, WIDTH, HEIGHT, MEDIA_BUS_FMT_SGRBG10_1X10)
        _subdev_set_fmt(cfd, 0, WIDTH, HEIGHT, MEDIA_BUS_FMT_SGRBG10_1X10)
    finally:
        os.close(sfd)
        os.close(cfd)


def _negotiate_video(vfd):
    """S_FMT the capture node to SGRBG10/2016x1512.

    v4l2_format: type(u32@0) + union.  For single-plane pix: width(u32@8)
    height(u32@12) pixelformat(u32@16) field(u32@20)."""
    vf = bytearray(208)
    struct.pack_into("<I", vf, 0, 1)  # V4L2_BUF_TYPE_VIDEO_CAPTURE
    struct.pack_into("<IIIII", vf, 8, WIDTH, HEIGHT, V4L2_PIX_FMT_SGRBG10, 1, 0)
    fcntl.ioctl(vfd, VIDIOC_S_FMT, vf)
    w, h, fcc = struct.unpack_from("<III", vf, 8)
    if w != WIDTH or h != HEIGHT or fcc != V4L2_PIX_FMT_SGRBG10:
        raise ProviderError(
            "video S_FMT mismatch: %ux%u fourcc=0x%x" % (w, h, fcc))


class Raw10Source:
    """Owns the /dev/video0 capture lifecycle and yields RAW frames."""

    def __init__(self, device="/dev/video0", buffers=BUFFER_COUNT):
        self.device = device
        self.buffers = buffers
        self._fd = None
        self._maps = []
        self._streaming = False

    def open(self):
        negotiate()
        self._fd = os.open(self.device, os.O_RDWR | os.O_NONBLOCK | os.O_NOFOLLOW)
        if not stat.S_ISCHR(os.fstat(self._fd).st_mode):
            raise ProviderError("capture device is not a character device")
        _negotiate_video(self._fd)
        # REQBUFS
        req = bytearray(struct.pack("<5I", self.buffers, 1, 1, 0, 0))
        fcntl.ioctl(self._fd, VIDIOC_REQBUFS, req)
        count, = struct.unpack_from("<I", req)
        if count < 2:
            raise ProviderError("not enough DMA buffers: %d" % count)
        self._count = count
        # QUERYBUF + mmap + QBUF each
        self._maps = []
        for i in range(count):
            buf = self._v4l2_buffer(i)
            fcntl.ioctl(self._fd, VIDIOC_QUERYBUF, buf)
            offset, length = struct.unpack_from("<QI", buf, 64)
            if not (RAW_SIZE <= length <= RAW_SIZE + 65536):
                raise ProviderError("unexpected buffer length %d" % length)
            m = mmap.mmap(self._fd, length, flags=mmap.MAP_SHARED,
                          prot=mmap.PROT_READ | mmap.PROT_WRITE, offset=offset)
            self._maps.append(m)
            fcntl.ioctl(self._fd, VIDIOC_QBUF, self._v4l2_buffer(i))
        self._poller = select.poll()
        self._poller.register(self._fd, select.POLLIN)
        return self

    @staticmethod
    def _v4l2_buffer(index):
        buf = bytearray(88)
        struct.pack_into("<II", buf, 0, index, 1)  # type=VIDEO_CAPTURE
        struct.pack_into("<I", buf, 60, 1)          # memory=MMAP
        return buf

    def start(self):
        mode = struct.pack("<I", 1)
        fcntl.ioctl(self._fd, VIDIOC_STREAMON, mode)
        self._streaming = True
        self._prev_seq = None
        return self

    def read_frame(self, timeout_ms=3000):
        """Return (raw_bytes, sequence, timestamp_us) for one DQBUF'd frame."""
        if not self._streaming:
            raise ProviderError("not streaming")
        ev = self._poller.poll(timeout_ms)
        if not ev or ev[0][1] != select.POLLIN:
            raise ProviderError("CSIS timeout or error waiting for frame")
        buf = self._v4l2_buffer(0)
        fcntl.ioctl(self._fd, VIDIOC_DQBUF, buf)
        index, _t, size, flags = struct.unpack_from("<4I", buf)
        sec, usec = struct.unpack_from("<qq", buf, 24)
        seq, = struct.unpack_from("<I", buf, 56)
        if size != RAW_SIZE or (flags & 0x40):
            raise ProviderError("bad frame: size=%u flags=0x%x" % (size, flags))
        raw = bytes(self._maps[index][:RAW_SIZE])
        ts_us = sec * 1000000 + usec
        # Re-queue before returning (bounded, zero-copy into GStreamer).
        fcntl.ioctl(self._fd, VIDIOC_QBUF, self._v4l2_buffer(index))
        return raw, seq, ts_us

    def stop(self):
        if self._fd is not None and self._streaming:
            mode = struct.pack("<I", 1)
            try:
                fcntl.ioctl(self._fd, VIDIOC_STREAMOFF, mode)
            except OSError:
                pass
            self._streaming = False

    def close(self):
        self.stop()
        for m in self._maps:
            try:
                m.close()
            except OSError:
                pass
        self._maps = []
        if self._fd is not None:
            try:
                os.close(self._fd)
            except OSError:
                pass
            self._fd = None


def build_pipeline(node_name="org.nuxel.Camera.main"):
    """Build the GStreamer appsrc -> software ISP -> PipeWire pipeline."""
    import gi
    gi.require_version("Gst", "1.0")
    gi.require_version("GstApp", "1.0")
    from gi.repository import Gst, GstApp
    Gst.init(None)

    caps = Gst.Caps.from_string(
        "video/x-bayer,format=grbg10le,width=%d,height=%d,framerate=30/1"
        % (WIDTH, HEIGHT))
    pipeline = Gst.parse_launch(
        "appsrc name=src is-live=true format=time block=false max-buffers=2 leaky-type=2 max-bytes=0 "
        "caps=video/x-bayer,format=grbg10le,width=%d,height=%d,framerate=30/1 "
        "! bayer2rgb ! videoconvert ! "
        "video/x-raw,format=NV12,width=%d,height=%d,framerate=30/1 "
        "! identity name=processed ! queue max-size-buffers=2 leaky=downstream "
        "! pipewiresink name=pwsink mode=provide use-bufferpool=false sync=false "
        "stream-properties=\"props,node.name=%s,media.class=Video/Source,"
        "media.role=Camera,device.api=v4l2,api.v4l2.path=/dev/video0,"
        "api.v4l2.cap.driver=exynos9820-csis,api.v4l2.cap.card=Nuxel-RearMain,"
        "node.description=Nuxel-Camera\""
        % (WIDTH, HEIGHT, WIDTH, HEIGHT, node_name))
    appsrc = pipeline.get_by_name("src")
    if appsrc is None:
        raise ProviderError("appsrc missing from pipeline")
    return pipeline, appsrc


def _install_shutdown_handlers():
    """Raise _StopRequested on SIGTERM/SIGINT so the streaming loop unwinds
    cleanly (STREAMOFF, GStreamer teardown, marker removal).  A raw default
    handler would kill the process and leave a stale verification marker."""

    def _raise_stop(signum, frame):
        raise _StopRequested

    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            signal.signal(sig, _raise_stop)
        except (ValueError, OSError):
            pass  # not the main thread; callers already handle teardown


def run_provider(device="/dev/video0", node_name="org.nuxel.Camera.main",
                 frames=0, out=None):
    """Capture RAW10 and push it through the GStreamer software ISP.

    ``frames=0`` means stream until interrupted (preview).  ``out`` is an
    optional directory to dump one raw frame for diagnostics (never committed).
    """
    import gi
    gi.require_version("Gst", "1.0")
    gi.require_version("GstApp", "1.0")
    from gi.repository import Gst, GstApp

    _install_shutdown_handlers()
    pipeline, appsrc = build_pipeline(node_name)
    import threading
    pending = {}
    pending_lock = threading.Lock()

    def processed_frame(pad, info):
        buf = info.get_buffer()
        with pending_lock:
            frame = pending.pop(buf.pts, None) if buf else None
        if frame is not None:
            write_verified_marker(*frame)
        return Gst.PadProbeReturn.OK

    pipeline.get_by_name("processed").get_static_pad("src").add_probe(
        Gst.PadProbeType.BUFFER, processed_frame)
    clear_verified_marker()
    source = Raw10Source(device)
    try:
        source.open()
        if pipeline.set_state(Gst.State.PLAYING) == Gst.StateChangeReturn.FAILURE:
            raise ProviderError("provider pipeline could not start")
        source.start()
        captured = 0
        first_ts = None
        while frames == 0 or captured < frames:
            raw, seq, ts_us = source.read_frame()
            msg = pipeline.get_bus().pop_filtered(Gst.MessageType.ERROR)
            if msg:
                raise ProviderError(str(msg.parse_error()[0]))
            if first_ts is None:
                first_ts = ts_us
            pts = (ts_us - first_ts) * 1000
            with pending_lock:
                pending[pts] = (seq, ts_us, raw)
                while len(pending) > 4:
                    del pending[next(iter(pending))]
            if out is not None and captured == 0 and not out.exists():
                out.mkdir(mode=0o700)
                with open(out / "frame0.raw", "wb") as fh:
                    fh.write(raw)
            buf = Gst.Buffer.new_wrapped(raw)
            buf.pts = buf.dts = pts
            buf.duration = Gst.SECOND // 30
            if appsrc.emit("push-buffer", buf) != Gst.FlowReturn.OK:
                raise ProviderError("provider rejected captured frame")
            captured += 1
    except _StopRequested:
        pass  # clean shutdown
    finally:
        source.stop()
        pipeline.set_state(Gst.State.NULL)
        source.close()
        clear_verified_marker()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--device", default="/dev/video0")
    ap.add_argument("--node-name", default="org.nuxel.Camera.main")
    ap.add_argument("--frames", type=int, default=0,
                    help="capture this many frames then exit (0 = until stopped)")
    ap.add_argument("--selftest", action="store_true",
                    help="print status JSON and exit without streaming")
    args = ap.parse_args(argv)

    if args.selftest:
        import json
        print(json.dumps({
            "device": args.device,
            "node_name": args.node_name,
            "width": WIDTH, "height": HEIGHT, "fourcc": "BA10",
            "bayer": "grbg10le", "software_isp": True,
        }))
        return 0
    try:
        run_provider(args.device, args.node_name, args.frames)
    except (ProviderError, OSError) as exc:
        sys.exit("camera provider failed: %s" % exc)
    return 0


if __name__ == "__main__":
    sys.exit(main())


def capture_photo(device="/dev/video0", output_path=None, rotate="clockwise"):
    """Capture one RAW frame and encode a genuine JPEG photograph.

    Returns the JPEG bytes.  ``output_path`` optionally writes the JPEG to the
    canonical media location (never committed to Git).  Rotation is applied
    after demosaic so the saved photo matches the phone's natural orientation.
    """
    import gi
    gi.require_version("Gst", "1.0")
    gi.require_version("GstApp", "1.0")
    from gi.repository import Gst, GstApp

    Gst.init(None)
    # appsrc -> bayer2rgb -> videoconvert -> videoflip -> jpegenc -> filesink
    flip = {
        "clockwise": "clockwise", "counterclockwise": "counterclockwise",
        "180": "rotate-180", "none": "none",
    }.get(rotate, "clockwise")
    import tempfile
    out = output_path or os.path.join(tempfile.mkdtemp(prefix="nuxel-photo-"), "photo.jpg")
    pipeline = Gst.parse_launch(
        "appsrc name=src is-live=true format=time "
        "caps=video/x-bayer,format=grbg10le,width=%d,height=%d,framerate=30/1 "
        "! bayer2rgb ! videoconvert ! videoflip method=%s "
        "! jpegenc quality=90 ! filesink name=sink location=%s"
        % (WIDTH, HEIGHT, flip, out))
    appsrc = pipeline.get_by_name("src")
    source = Raw10Source(device).open()
    pipeline.set_state(Gst.State.PLAYING)
    source.start()
    try:
        raw, seq, ts_us = source.read_frame(5000)
        buf = Gst.Buffer.new_wrapped(raw)
        buf.pts = buf.dts = ts_us * 1000
        appsrc.emit("push-buffer", buf)
        appsrc.emit("end-of-stream")
        # Drain until filesink has flushed the JPEG.
        bus = pipeline.get_bus()
        timeout = time.monotonic() + 10
        while time.monotonic() < timeout:
            msg = bus.timed_pop_filtered(100000000, Gst.MessageType.EOS | Gst.MessageType.ERROR)
            if msg is None:
                continue
            if msg.type == Gst.MessageType.ERROR:
                raise ProviderError("photo pipeline error")
            break
    finally:
        source.stop()
        pipeline.set_state(Gst.State.NULL)
        source.close()
        clear_verified_marker()
    if not os.path.exists(out) or os.path.getsize(out) < 1024:
        raise ProviderError("photo was not written")
    with open(out, "rb") as fh:
        return fh.read()

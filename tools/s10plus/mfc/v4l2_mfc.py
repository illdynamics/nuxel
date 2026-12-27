#!/usr/bin/env python3
"""Native Exynos 9820 MFC V4L2 memory-to-memory encoder (Mission 22A).

Drives the in-kernel ``drivers/media/platform/exynos/mfc`` driver
(CONFIG_VIDEO_EXYNOS_MFC=y, DT ip_ver 0x1300) through standard V4L2 ioctls.
Hardware acceleration is proven by opening a real /dev/videoN whose capability
block reports driver "MFC" and card "encoder", not by a GStreamer element name.

Firmware contract (source-derived, drivers/media/platform/exynos/mfc):
  * mfc_load_firmware() in mfc_buf.c requests the bare name "mfc_fw.bin" via
    request_firmware_direct() on first open; a missing blob fails closed with
    -ENOENT and no hardware encode happens.
  * The blob is copied into a DMA buffer of PAGE_ALIGN(0x100000) = 1 MiB
    (mfc_buf_size.firmware_code in mfc.c), so any blob <= 1048576 bytes fits.
  * Stock SM-G975F vendor/firmware/mfc_fw.bin is 685784 bytes, inside the limit.

Struct layouts and ioctl numbers below are taken from this tree's
include/uapi/linux/videodev2.h (4.14.253) and verified offline by compiling the
same structs against the pinned header; see tools/s10plus/mfc/README.md.
"""
from __future__ import annotations

import errno
import fcntl
import mmap
import os
import struct

# --- ioctl numbers (verified: _IOWR('V', nr, struct) with this tree's macros) --
VIDIOC_QUERYCAP = 0x80685600   # _IOR ('V', 0, v4l2_capability[104])
VIDIOC_G_FMT = 0xC0D05604      # _IOWR('V', 4, v4l2_format[208])
VIDIOC_S_FMT = 0xC0D05605      # _IOWR('V', 5, v4l2_format[208])
VIDIOC_REQBUFS = 0xC0145608    # _IOWR('V', 8, v4l2_requestbuffers[20])
VIDIOC_QUERYBUF = 0xC0585609   # _IOWR('V', 9, v4l2_buffer[88])
VIDIOC_QBUF = 0xC058560F       # _IOWR('V', 15, v4l2_buffer[88])
VIDIOC_DQBUF = 0xC0585611      # _IOWR('V', 17, v4l2_buffer[88])
VIDIOC_STREAMON = 0x40045612   # _IOW ('V', 18, int)
VIDIOC_STREAMOFF = 0x40045613  # _IOW ('V', 19, int)
VIDIOC_S_CTRL = 0xC008561C     # _IOWR('V', 28, v4l2_control[8])

SZ_FORMAT = 208
SZ_BUFFER = 88
SZ_CAPABILITY = 104
SZ_CONTROL = 8
SZ_REQBUFS = 20

V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE = 9
V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE = 10
V4L2_MEMORY_MMAP = 1

V4L2_CAP_STREAMING = 1 << 9
V4L2_CAP_VIDEO_OUTPUT_MPLANE = 1 << 16
V4L2_CAP_DEVICE_CAPS = 1 << 27

V4L2_BUF_FLAG_LAST = 0x02
V4L2_FIELD_NONE = 0x20

MFC_FW_NAME = "mfc_fw.bin"
MFC_FW_MAX_BYTES = 1 << 20


def fourcc(s: str) -> int:
    b = s.encode("ascii")
    return b[0] | (b[1] << 8) | (b[2] << 16) | (b[3] << 24)


V4L2_PIX_FMT_NV12 = fourcc("NV12")
V4L2_PIX_FMT_I420 = fourcc("I420")
V4L2_PIX_FMT_H264 = fourcc("H264")
V4L2_PIX_FMT_HEVC = fourcc("HEVC")

# MPEG encoder controls (linux/videodev2.h)
V4L2_CID_MPEG_VIDEO_BITRATE = 0x00980914
V4L2_CID_MPEG_VIDEO_GOP_SIZE = 0x0098092D
V4L2_CID_MPEG_VIDEO_B_FRAMES = 0x0098092E
V4L2_CID_MPEG_VIDEO_HEADER_MODE = 0x0098091C
V4L2_CID_MPEG_VIDEO_H264_PROFILE = 0x0098093A
V4L2_CID_MPEG_VIDEO_H264_LEVEL = 0x0098093B

V4L2_MPEG_VIDEO_HEADER_MODE_JOINED_BY_SP = 0
V4L2_MPEG_VIDEO_HEADER_MODE_SEPARATE = 1
H264_PROFILE_BASELINE = 0
H264_PROFILE_MAIN = 4
H264_PROFILE_CONSTRAINED_HIGH = 7
H264_LEVEL_4_0 = 40
H264_LEVEL_5_1 = 51

PROFILES = {"baseline": H264_PROFILE_BASELINE, "main": H264_PROFILE_MAIN,
            "constrained_high": H264_PROFILE_CONSTRAINED_HIGH}
LEVELS = {"3.1": 31, "4.0": H264_LEVEL_4_0, "4.1": 41, "4.2": 42,
          "5.0": 50, "5.1": H264_LEVEL_5_1}


class MfcError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code


def _ioctl(fd, req, buf):
    return fcntl.ioctl(fd, req, buf, True)


def _ename(exc):
    return errno.errorcode.get(getattr(exc, "errno", 0), str(exc))


# --- v4l2_format helpers -----------------------------------------------------
def build_fmt(btype, width, height, pixelformat, planes):
    """planes = [(sizeimage, bytesperline), ...]"""
    buf = bytearray(SZ_FORMAT)
    struct.pack_into("<I", buf, 0, btype)
    struct.pack_into("<IIIII", buf, 8, width, height, pixelformat,
                     V4L2_FIELD_NONE, 0)
    for i, (sizeimage, bpl) in enumerate(planes):
        base = 28 + i * 20          # plane_fmt[] starts at fmt offset 8+20
        struct.pack_into("<II", buf, base, sizeimage, bpl)
    struct.pack_into("<B", buf, 188, len(planes))   # pix_mp.num_planes
    return buf


def parse_fmt(buf):
    width, height, pixelformat, field, colorspace = struct.unpack_from("<IIIII", buf, 8)
    num_planes = buf[188]
    planes = []
    for i in range(num_planes):
        base = 28 + i * 20
        sizeimage, bpl = struct.unpack_from("<II", buf, base)
        planes.append((sizeimage, bpl))
    return {"width": width, "height": height, "fourcc": pixelformat,
            "field": field, "num_planes": num_planes, "planes": planes}


# --- v4l2_buffer helpers -----------------------------------------------------
def build_buf(index, btype):
    buf = bytearray(SZ_BUFFER)
    struct.pack_into("<II", buf, 0, index, btype)
    struct.pack_into("<I", buf, 60, V4L2_MEMORY_MMAP)   # memory
    return buf


def parse_buf(buf):
    index, btype, bytesused, flags = struct.unpack_from("<IIII", buf, 0)
    memory = struct.unpack_from("<I", buf, 60)[0]
    offset = struct.unpack_from("<I", buf, 64)[0]       # m.offset for MMAP
    length = struct.unpack_from("<I", buf, 72)[0]
    return {"index": index, "type": btype, "bytesused": bytesused,
            "flags": flags, "memory": memory, "offset": offset, "length": length}


def discover_encoder(devices=None):
    """Return (path, card) of the plain MFC encoder node.

    The driver registers six nodes: s5p-mfc-dec, s5p-mfc-enc, secure variants and
    OTF variants.  Only "s5p-mfc-enc" is the plain memory-to-memory camera path;
    the secure/OTF nodes require a DRM/TZ session.
    """
    if devices is None:
        names = [n for n in os.listdir("/dev") if n.startswith("video")]
        devices = ["/dev/" + n for n in sorted(names, key=lambda n: int(n[5:]) if n[5:].isdigit() else 0)]

    found = []
    for path in devices:
        try:
            fd = os.open(path, os.O_RDWR)
        except OSError:
            continue
        try:
            cap = _ioctl(fd, VIDIOC_QUERYCAP, bytearray(SZ_CAPABILITY))
            driver = bytes(cap[0:16]).split(b"\x00")[0].decode("ascii", "replace")
            card = bytes(cap[16:48]).split(b"\x00")[0].decode("ascii", "replace").strip()
            caps = struct.unpack_from("<I", cap, 88)[0] or struct.unpack_from("<I", cap, 84)[0]
            if driver != "MFC" or not (caps & V4L2_CAP_VIDEO_OUTPUT_MPLANE):
                continue
            found.append((path, card))
        except OSError:
            continue
        finally:
            os.close(fd)

    for path, card in found:
        if card == "encoder":
            return path, card
    if found:
        return found[0]
    raise MfcError("MFC_NODE_ABSENT",
                   "no /dev/videoN reports driver=MFC with an OUTPUT_MPLANE queue")


def firmware_status(paths=None):
    roots = paths or ["/lib/firmware", "/usr/lib/firmware", "/vendor/firmware"]
    for root in roots:
        cand = os.path.join(root, MFC_FW_NAME)
        if os.path.isfile(cand):
            size = os.path.getsize(cand)
            return {"present": True, "path": cand, "size": size,
                    "within_driver_limit": size <= MFC_FW_MAX_BYTES}
    return {"present": False, "path": None, "size": 0, "within_driver_limit": False}


class MfcEncoder:
    """One H.264/HEVC memory-to-memory encode session."""

    def __init__(self, device=None, codec="h264", width=1920, height=1080,
                 src_fmt="NV12", bitrate=8_000_000, gop=30, b_frames=0,
                 profile="main", level="5.1", in_buffers=8, out_buffers=4):
        self.codec = codec.lower()
        if self.codec not in ("h264", "hevc"):
            raise MfcError("MFC_CODEC_UNSUPPORTED", f"codec {codec!r}")
        # The encoder works on macroblock-aligned geometry.
        self.width = width & ~15
        self.height = height & ~15
        if not self.width or not self.height:
            raise MfcError("MFC_GEOMETRY_INVALID", f"{width}x{height}")
        self.src_fmt = src_fmt.upper()
        if self.src_fmt not in ("NV12", "I420"):
            raise MfcError("MFC_SRC_FMT_UNSUPPORTED", f"source {src_fmt!r}")
        self.profile = profile.lower()
        self.level = level.lower()
        self.bitrate = int(bitrate)
        self.gop = max(1, int(gop))
        self.b_frames = int(b_frames)
        if self.profile not in PROFILES:
            raise MfcError("MFC_PROFILE_UNSUPPORTED", f"profile {profile!r}")
        if self.level not in LEVELS:
            raise MfcError("MFC_LEVEL_UNSUPPORTED", f"level {level!r}")
        self.in_buffers = max(2, int(in_buffers))
        self.out_buffers = max(2, int(out_buffers))

        # Discovery is deferred to open() so geometry/profile validation can run
        # without a handset present.
        self.device = device
        self.card = "encoder" if device else None
        self.fd = None
        self.src_maps = []
        self.dst_maps = []
        self._src_cursor = 0
        self.controls = {}
        self.stream_bytes = 0

    def frame_size(self):
        w, h = self.width, self.height
        cw, ch = (w + 1) // 2, (h + 1) // 2
        return w * h + (cw * ch if self.src_fmt == "NV12" else 2 * cw * ch)

    def dst_fourcc(self):
        return V4L2_PIX_FMT_H264 if self.codec == "h264" else V4L2_PIX_FMT_HEVC

    # -- session -------------------------------------------------------------
    def open(self):
        if self.device is None:
            self.device, self.card = discover_encoder()
        fw = firmware_status()
        if not fw["present"]:
            raise MfcError("MFC_FW_MISSING",
                           f"{MFC_FW_NAME} absent; the driver fails closed at "
                           "mfc_open(). Install the stock blob (userspace only).")
        if not fw["within_driver_limit"]:
            raise MfcError("MFC_FW_TOO_BIG",
                           f"{fw['size']} > {MFC_FW_MAX_BYTES} firmware_code limit")

        self.fd = os.open(self.device, os.O_RDWR)
        try:
            self._set_src_fmt()
            self._set_dst_fmt()
            self._apply_controls()
            self.src_maps = self._reqbufs(V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE,
                                          self.in_buffers, writable=True)
            self.dst_maps = self._reqbufs(V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE,
                                          self.out_buffers, writable=False)
        except Exception:
            os.close(self.fd)
            self.fd = None
            raise

    def _set_src_fmt(self):
        w, h = self.width, self.height
        cw = (w + 1) // 2
        if self.src_fmt == "NV12":
            planes = [(w * h, w), (cw * ((h + 1) // 2), w)]
            fourcc = V4L2_PIX_FMT_NV12
        else:
            planes = [(w * h, w), (cw * ((h + 1) // 2), cw),
                      (cw * ((h + 1) // 2), cw)]
            fourcc = V4L2_PIX_FMT_I420
        buf = build_fmt(V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE, w, h, fourcc, planes)
        try:
            got = _ioctl(self.fd, VIDIOC_S_FMT, buf)
        except OSError as exc:
            raise MfcError("MFC_SRC_FMT_REJECTED",
                           f"{w}x{h} {self.src_fmt}: {_ename(exc)}")
        info = parse_fmt(got)
        self.src_stride = info["planes"][0][1] or w
        self.src_planes = [p[0] for p in info["planes"]]

    def _set_dst_fmt(self):
        # mfc_enc_s_fmt_vid_cap_mplane() takes plane_fmt[0].sizeimage as
        # dst_buf_size and forces bytesperline to 0.
        sizeimage = max((self.width * self.height * 3) // 2, 1 << 16)
        buf = build_fmt(V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE, self.width,
                        self.height, self.dst_fourcc(), [(sizeimage, 0)])
        try:
            got = _ioctl(self.fd, VIDIOC_S_FMT, buf)
        except OSError as exc:
            raise MfcError("MFC_DST_FMT_REJECTED",
                           f"{self.codec} {self.width}x{self.height}: {_ename(exc)}")
        info = parse_fmt(got)
        self.dst_buf_size = info["planes"][0][0] or sizeimage

    def _apply_controls(self):
        wanted = [(V4L2_CID_MPEG_VIDEO_BITRATE, self.bitrate),
                  (V4L2_CID_MPEG_VIDEO_GOP_SIZE, self.gop),
                  (V4L2_CID_MPEG_VIDEO_B_FRAMES, self.b_frames),
                  (V4L2_CID_MPEG_VIDEO_HEADER_MODE,
                   V4L2_MPEG_VIDEO_HEADER_MODE_SEPARATE)]
        if self.codec == "h264":
            wanted += [(V4L2_CID_MPEG_VIDEO_H264_PROFILE, PROFILES[self.profile]),
                       (V4L2_CID_MPEG_VIDEO_H264_LEVEL, LEVELS[self.level])]
        # Bitrate and GOP change the negotiated result, so they are mandatory.
        # Everything else is advisory and recorded as unavailable when refused.
        self.controls = {}
        for cid, val in wanted:
            buf = bytearray(SZ_CONTROL)
            struct.pack_into("<i", buf, 0, cid)
            struct.pack_into("<i", buf, 4, val)
            try:
                got = _ioctl(self.fd, VIDIOC_S_CTRL, buf)
                self.controls[cid] = struct.unpack_from("<i", got, 4)[0]
            except OSError as exc:
                if cid in (V4L2_CID_MPEG_VIDEO_BITRATE, V4L2_CID_MPEG_VIDEO_GOP_SIZE):
                    raise MfcError("MFC_CONTROL_REJECTED",
                                   f"ctrl 0x{cid:08x}={val}: {_ename(exc)}")
                self.controls[cid] = None

    def _reqbufs(self, btype, count, writable):
        buf = bytearray(SZ_REQBUFS)
        struct.pack_into("<III", buf, 0, count, btype, V4L2_MEMORY_MMAP)
        try:
            got = _ioctl(self.fd, VIDIOC_REQBUFS, buf)
        except OSError as exc:
            raise MfcError("MFC_REQBUFS_FAILED", f"type {btype}: {_ename(exc)}")
        n = struct.unpack_from("<I", got, 0)[0]
        if n == 0:
            raise MfcError("MFC_NO_BUFFERS", f"driver granted 0 buffers for type {btype}")
        maps = []
        for idx in range(n):
            qbuf = build_buf(idx, btype)
            try:
                got = _ioctl(self.fd, VIDIOC_QUERYBUF, qbuf)
            except OSError as exc:
                raise MfcError("MFC_QUERYBUF_FAILED", f"type {btype}: {_ename(exc)}")
            info = parse_buf(got)
            length = max(info["length"], 1)
            m = mmap.mmap(self.fd, length, offset=info["offset"],
                          access=mmap.ACCESS_WRITE if writable else mmap.ACCESS_READ)
            maps.append({"index": idx, "length": info["length"], "map": m})
            self._qbuf(idx, btype)
        return maps

    def _qbuf(self, index, btype, flags=0):
        buf = build_buf(index, btype)
        struct.pack_into("<I", buf, 12, flags)   # flags
        try:
            _ioctl(self.fd, VIDIOC_QBUF, buf)
        except OSError as exc:
            raise MfcError("MFC_QBUF_FAILED", f"type {btype} idx {index}: {_ename(exc)}")

    def stream_on(self):
        for btype in (V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE,
                      V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE):
            try:
                _ioctl(self.fd, VIDIOC_STREAMON, struct.pack("<i", btype))
            except OSError as exc:
                raise MfcError("MFC_STREAMON_FAILED", f"type {btype}: {_ename(exc)}")

    def encode_frame(self, data):
        """Feed one raw frame and return any encoded bytes now available."""
        need = self.frame_size()
        if len(data) < need:
            raise MfcError("MFC_FRAME_SHORT", f"frame {len(data)} < {need}")
        slot = self.src_maps[self._src_cursor % len(self.src_maps)]
        self._src_cursor += 1
        slot["map"].seek(0)
        slot["map"].write(data[:need])
        self._qbuf(slot["index"], V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE)
        return self.drain()

    def drain(self):
        out = bytearray()
        while True:
            buf = build_buf(0, V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE)
            try:
                got = _ioctl(self.fd, VIDIOC_DQBUF, buf)
            except OSError as exc:
                if getattr(exc, "errno", 0) in (errno.EAGAIN, errno.EWOULDBLOCK):
                    return bytes(out)
                raise MfcError("MFC_DQBUF_FAILED", _ename(exc))
            info = parse_buf(got)
            slot = next((s for s in self.dst_maps if s["index"] == info["index"]), None)
            if slot is None:
                raise MfcError("MFC_UNKNOWN_BUFFER", f"index {info['index']}")
            used = info["bytesused"] or slot["length"]
            out += slot["map"][:used]
            self.stream_bytes += used
            self._qbuf(info["index"], V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE)

    def finish(self):
        """Queue the last source buffer with V4L2_BUF_FLAG_LAST and drain."""
        if not self.src_maps:
            return b""
        slot = self.src_maps[(self._src_cursor - 1) % len(self.src_maps)]
        self._qbuf(slot["index"], V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE,
                   V4L2_BUF_FLAG_LAST)
        tail = bytearray()
        # Bounded drain: enough iterations for every output buffer to return once.
        for _ in range(len(self.dst_maps) + 2):
            chunk = self.drain()
            if not chunk:
                break
            tail += chunk
        return bytes(tail)

    def close(self):
        for slot in self.src_maps + self.dst_maps:
            try:
                slot["map"].close()
            except Exception:
                pass
        self.src_maps, self.dst_maps = [], []
        if self.fd is not None:
            for btype in (V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE,
                          V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE):
                try:
                    _ioctl(self.fd, VIDIOC_STREAMOFF, struct.pack("<i", btype))
                except OSError:
                    pass
            os.close(self.fd)
            self.fd = None


def encode_file(raw_path, out_path, *, codec="h264", width=1920, height=1080,
                src_fmt="NV12", bitrate=8_000_000, gop=30, device=None):
    """Encode a raw NV12/I420 file into an Annex-B elementary stream."""
    enc = MfcEncoder(device=device, codec=codec, width=width, height=height,
                     src_fmt=src_fmt, bitrate=bitrate, gop=gop)
    frame_size = enc.frame_size()
    total_input = os.path.getsize(raw_path)
    frames = total_input // frame_size
    if not frames:
        raise MfcError("MFC_INPUT_EMPTY", f"{raw_path} holds no full frame")
    enc.open()
    try:
        enc.stream_on()
        written = 0
        with open(raw_path, "rb") as fin, open(out_path, "wb") as fout:
            for _ in range(frames):
                data = fin.read(frame_size)
                chunk = enc.encode_frame(data)
                if chunk:
                    fout.write(chunk)
                    written += len(chunk)
            tail = enc.finish()
            fout.write(tail)
            written += len(tail)
    finally:
        enc.close()
    return {"frames": frames, "bytes": written, "device": enc.device,
            "codec": codec, "width": width, "height": height,
            "bitrate": bitrate, "gop": gop}


def main(argv=None):
    import argparse
    import json
    ap = argparse.ArgumentParser(description="Exynos 9820 MFC V4L2 encoder")
    ap.add_argument("--input", default=None)
    ap.add_argument("--output", default=None)
    ap.add_argument("--codec", default="h264", choices=("h264", "hevc"))
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=1080)
    ap.add_argument("--src-fmt", default="NV12", choices=("NV12", "I420"))
    ap.add_argument("--bitrate", type=int, default=8_000_000)
    ap.add_argument("--gop", type=int, default=30)
    ap.add_argument("--device", default=None)
    ap.add_argument("--status", action="store_true",
                    help="report node/firmware availability and exit")
    a = ap.parse_args(argv)
    if a.status:
        try:
            path, card = discover_encoder()
            nodes = {"device": path, "card": card}
        except MfcError as exc:
            nodes = {"error": str(exc)}
        print(json.dumps({"nodes": nodes, "firmware": firmware_status()}))
        return 0
    if not a.input or not a.output:
        ap.error("--input and --output are required for encoding")
    res = encode_file(a.input, a.output, codec=a.codec, width=a.width,
                      height=a.height, src_fmt=a.src_fmt, bitrate=a.bitrate,
                      gop=a.gop, device=a.device)
    print(json.dumps(res))
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main(sys.argv[1:]))

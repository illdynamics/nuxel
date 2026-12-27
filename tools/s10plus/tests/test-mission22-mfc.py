#!/usr/bin/env python3
"""Mission 22A offline tests for the native Exynos 9820 MFC encoder path.

No handset, no /dev/videoN and no firmware blob are required: the ioctl structs,
fourcc values, geometry math, firmware gate and the full queue/EOS protocol are
exercised against an emulated V4L2 MFC device that reproduces this tree's
drivers/media/platform/exynos/mfc behaviour.
"""
from __future__ import annotations

import errno
import mmap
import os
import re
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "s10plus", "mfc"))

import v4l2_mfc as m  # noqa: E402

PASS, FAIL, SKIP = [], [], []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + ((" — " + detail) if detail and not cond else ""))


# 1. Struct layout must match the pinned kernel uapi header exactly.
def test_struct_layout():
    hdr = os.path.join(ROOT, "kernel", "s10plus", ".build", "src",
                       "include", "uapi", "linux", "videodev2.h")
    if not os.path.isfile(hdr):
        SKIP.append("struct-layout")
        print("SKIP struct-layout — pinned kernel uapi header absent")
        return
    src = open(hdr, "rb").read().decode("utf-8", "replace")
    # pix_mp: width,height,pixelformat,field,colorspace then plane_fmt[8] of 20 B
    check("pix_mp_field_order",
          "struct v4l2_pix_format_mplane {" in src and src.index("__u32\t\t\t\twidth;") <
          src.index("plane_fmt[VIDEO_MAX_PLANES]"))
    check("format_union_raw_data_200", "raw_data[200]" in src)
    buf_src = src[src.index("struct v4l2_buffer {"):]
    buf_src = buf_src[:buf_src.index("};")]
    check("buffer_memory_and_offset_members",
          bool(re.search(r"__u32\s+memory;", buf_src))
          and bool(re.search(r"__u32\s+offset;", buf_src)))

    # Offsets asserted by the module must equal the compiled kernel layout.
    prelude = """#include <stdio.h>
#include <stdint.h>
typedef uint32_t __u32; typedef int32_t __s32; typedef uint64_t __u64;
typedef uint16_t __u16; typedef uint8_t __u8; typedef int64_t __s64;
typedef uint32_t __le32;
#define __user
struct timeval { long tv_sec; long tv_usec; };
struct timespec { long tv_sec; long tv_nsec; };
#define VIDEO_MAX_PLANES 8
"""
    body = src.split("#include <linux/videodev2.h>")[-1]
    body = re.sub(r"^#include\s*[<\"][^>\"]+[>\"]", "", body, flags=re.M)
    body = body.replace("#ifndef __LINUX_VIDEODEV2_H", "").replace("#define __LINUX_VIDEODEV2_H", "")
    prog = prelude + body + """
int main(void){
  size_t v[5] = { sizeof(struct v4l2_format), sizeof(struct v4l2_buffer),
                  sizeof(struct v4l2_capability), sizeof(struct v4l2_control),
                  sizeof(struct v4l2_requestbuffers) };
  for (int i = 0; i < 5; i++) printf("%zu ", v[i]);
  return 0;}
"""
    with tempfile.TemporaryDirectory() as td:
        cpath = os.path.join(td, "layout.c")
        bpath = os.path.join(td, "layout")
        open(cpath, "w").write(prog)
        try:
            cc = subprocess.run(["cc", "-o", bpath, cpath], capture_output=True, text=True)
        except FileNotFoundError:
            SKIP.append("struct-layout-compile")
            print("SKIP struct-layout-compile — no host cc")
            return
        if cc.returncode != 0:
            SKIP.append("struct-layout-compile")
            print("SKIP struct-layout-compile — host cc rejected the extracted header: "
                  + (cc.stderr or "").strip().splitlines()[:1][-1] if cc.stderr else "")
            return
        sizes = [int(x) for x in subprocess.run([bpath], capture_output=True,
                                                text=True).stdout.split()]
    check("v4l2_format_size", sizes[0] == m.SZ_FORMAT, f"{sizes[0]} != {m.SZ_FORMAT}")
    check("v4l2_buffer_size", sizes[1] == m.SZ_BUFFER, f"{sizes[1]} != {m.SZ_BUFFER}")
    check("v4l2_capability_size", sizes[2] == m.SZ_CAPABILITY)
    check("v4l2_control_size", sizes[3] == m.SZ_CONTROL)
    check("v4l2_requestbuffers_size", sizes[4] == m.SZ_REQBUFS)



# 2. Format buffer encode/decode round trip with the real plane offsets.
def test_format_buffers():
    buf = m.build_fmt(m.V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE, 3840, 2160,
                      m.V4L2_PIX_FMT_NV12, [(3840 * 2160, 3840), (1920 * 1080, 3840)])
    check("format_buffer_size", len(buf) == m.SZ_FORMAT)
    check("format_type_field", struct.unpack_from("<I", buf, 0)[0] == 9)
    info = m.parse_fmt(buf)
    check("format_geometry_roundtrip", (info["width"], info["height"]) == (3840, 2160))
    check("format_fourcc_roundtrip", info["fourcc"] == m.V4L2_PIX_FMT_NV12)
    check("format_num_planes", info["num_planes"] == 2)
    check("format_plane_strides", info["planes"] == [(3840 * 2160, 3840), (1920 * 1080, 3840)])


# 3. Buffer struct round trip; offset@64 and length@72 are the MMAP fields.
def test_buffer_struct():
    buf = m.build_buf(3, m.V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE)
    check("buffer_size", len(buf) == m.SZ_BUFFER)
    struct.pack_into("<I", buf, 64, 0x1000)   # m.offset
    struct.pack_into("<I", buf, 72, 4096)     # length
    info = m.parse_buf(buf)
    check("buffer_index_type", (info["index"], info["type"]) == (3, 10))
    check("buffer_mmap_offset", info["offset"] == 0x1000)
    check("buffer_length", info["length"] == 4096)
    check("buffer_memory_field", info["memory"] == m.V4L2_MEMORY_MMAP)


# 4. Fourcc values must equal the kernel macros in this tree.
def test_fourcc():
    drv = open(os.path.join(ROOT, "kernel", "s10plus", ".build", "src",
                            "drivers", "media", "platform", "exynos", "mfc",
                            "exynos_mfc_media.h")).read()
    check("h264_fourcc", m.V4L2_PIX_FMT_H264 == struct.unpack("<I", b"H264")[0])
    check("hevc_fourcc_matches_driver_macro",
          "'H', 'E', 'V', 'C'" in drv and m.V4L2_PIX_FMT_HEVC == struct.unpack("<I", b"HEVC")[0])
    check("nv12_fourcc", m.V4L2_PIX_FMT_NV12 == struct.unpack("<I", b"NV12")[0])


# 5. Frame geometry math for both source formats.
def test_frame_size():
    enc = m.MfcEncoder(width=3840, height=2160, src_fmt="NV12")
    check("nv12_4k_frame_size", enc.frame_size() == 3840 * 2160 + 1920 * 1080)
    enc2 = m.MfcEncoder(width=1920, height=1080, src_fmt="I420")
    # MFC works on macroblock-aligned geometry: 1080 -> 1072.
    check("i420_1080p_frame_size", enc2.frame_size() == 1920 * 1072 + 2 * 960 * 536,
          str(enc2.frame_size()))
    enc3 = m.MfcEncoder(width=4032, height=2268)
    check("mb_alignment_2l4", (enc3.width, enc3.height) == (4032, 2256))


# 6. Firmware gate: the driver fails closed without mfc_fw.bin.
def test_firmware_gate():
    with tempfile.TemporaryDirectory() as d:
        st = m.firmware_status([d])
        check("firmware_absent", not st["present"])
        blob = os.path.join(d, "mfc_fw.bin")
        with open(blob, "wb") as f:
            f.write(b"\x00" * 685784)   # exact stock SM-G975F size
        st = m.firmware_status([d])
        check("firmware_present_stock_size", st["present"] and st["size"] == 685784)
        check("firmware_within_driver_limit", st["within_driver_limit"])
        with open(blob, "wb") as f:
            f.write(b"\x00" * (m.MFC_FW_MAX_BYTES + 1))
        st = m.firmware_status([d])
        check("firmware_oversize_rejected", not st["within_driver_limit"])


# 7. Stock blob identity recorded in the repository.
def test_stock_blob():
    path = os.path.join(ROOT, "pwn", "mfc-fw-out", "mfc_fw.bin")
    if not os.path.isfile(path):
        SKIP.append("stock-blob")
        print("SKIP stock-blob — pwn/mfc-fw-out/mfc_fw.bin not committed")
        return
    import hashlib
    size = os.path.getsize(path)
    sha = hashlib.sha256(open(path, "rb").read()).hexdigest()
    check("stock_blob_size_le_driver_limit", size <= m.MFC_FW_MAX_BYTES, str(size))
    check("stock_blob_sha256",
          sha == "e4314a3000390dd8e70709d896f6c51978335b8f8a5a7b7b1cd0713fe6dd6da4", sha)


# 8. Full queue/EOS protocol against an emulated MFC device.
class FakeMfc:
    """Emulates the mfc_enc_v4l2 OUTPUT/CAPTURE_MPLANE MMAP contract."""

    def __init__(self):
        self.tmp = tempfile.NamedTemporaryFile(delete=False)
        self.src_bufs, self.dst_bufs = [], []
        self.queued_src, self.pending_out = [], bytearray()
        self.streaming = False
        self.frame_no = 0

    def ioctl(self, fd, req, buf, mutate=True):
        if req == m.VIDIOC_S_FMT:
            btype = struct.unpack_from("<I", buf, 0)[0]
            w, h = struct.unpack_from("<II", buf, 8)
            fourcc = struct.unpack_from("<I", buf, 16)[0]
            nplanes = buf[188]
            if btype == m.V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE:
                for i in range(nplanes):
                    base = 28 + i * 20
                    sizeimage, bpl = struct.unpack_from("<II", buf, base)
                    self.src_bufs.append(max(sizeimage, w * h))
            else:
                # Driver forces bytesperline to 0 and keeps sizeimage.
                struct.pack_into("<I", buf, 32, 0)
                self.dst_size = struct.unpack_from("<I", buf, 28)[0]
                for i in range(nplanes):
                    self.dst_bufs.append(self.dst_size)
            return buf

        if req == m.VIDIOC_REQBUFS:
            count, btype, memory = struct.unpack_from("<III", buf, 0)
            pool = self.src_bufs if btype == m.V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE else self.dst_bufs
            for i in range(count):
                off = (i + 1) * 0x10000
                struct.pack_into("<I", buf, 64, off)   # offset
                struct.pack_into("<I", buf, 72, pool[0])  # length
            return buf

        if req == m.VIDIOC_QUERYBUF:
            index = struct.unpack_from("<I", buf, 0)[0]
            btype = struct.unpack_from("<I", buf, 4)[0]
            pool_size = (self.src_bufs[0] if btype == m.V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE
                         else self.dst_bufs[0])
            struct.pack_into("<I", buf, 64, (index + 1) * 0x10000)
            struct.pack_into("<I", buf, 72, pool_size)
            return buf

        if req == m.VIDIOC_QBUF:
            index = struct.unpack_from("<I", buf, 0)[0]
            btype = struct.unpack_from("<I", buf, 4)[0]
            flags = struct.unpack_from("<I", buf, 12)[0]
            if btype == m.V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE:
                self.queued_src.append((index, bool(flags & m.V4L2_BUF_FLAG_LAST)))
            else:
                self.pending_out.extend(b"\xea\x00\x00\xea" * (64 + index))
            return buf

        if req == m.VIDIOC_DQBUF:
            btype = struct.unpack_from("<I", buf, 4)[0]
            if btype != m.V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE:
                raise OSError(errno.EAGAIN, "would block")
            if not self.queued_src:
                raise OSError(errno.EAGAIN, "would block")
            index, last = self.queued_src.pop(0)
            # Produce one output buffer per source frame; flush all on LAST.
            produced = len(self.pending_out) if last else min(len(self.pending_out), 256)
            chunk = bytes(self.pending_out[:produced])
            self.pending_out = self.pending_out[produced:]
            struct.pack_into("<I", buf, 8, len(chunk))    # bytesused
            return buf

        if req == m.VIDIOC_STREAMON:
            self.streaming = True
            return buf
        if req == m.VIDIOC_S_CTRL:
            cid = struct.unpack_from("<i", buf, 0)[0]
            val = struct.unpack_from("<i", buf, 4)[0]
            if cid == m.V4L2_CID_MPEG_VIDEO_GOP_SIZE and val > 512:
                raise OSError(22, "EINVAL")
            return buf
        return buf


def test_protocol():
    fake = FakeMfc()
    backing = tempfile.NamedTemporaryFile(delete=False)
    backing.write(b"\x00" * (1 << 22))
    backing.flush()

    enc = m.MfcEncoder(device="/dev/video-fake", width=640, height=480,
                       src_fmt="NV12", bitrate=2_000_000, gop=30,
                       in_buffers=4, out_buffers=3)
    enc.fd = backing.fileno()
    enc.src_maps = [{"index": i, "length": 640 * 480 + 320 * 240,
                     "map": mmap.mmap(backing.fileno(), 640 * 480 + 320 * 240,
                                      offset=(i + 1) * 0x10000, access=mmap.ACCESS_WRITE)}
                    for i in range(4)]
    enc.dst_maps = [{"index": i, "length": fake.dst_size if hasattr(fake, "dst_size") else 460800,
                     "map": mmap.mmap(backing.fileno(), 460800,
                                      offset=(i + 1) * 0x10000, access=mmap.ACCESS_READ)}
                    for i in range(3)]

    orig_ioctl = m._ioctl
    m._ioctl = fake.ioctl
    try:
        enc.stream_on()
        frame = bytes(range(256)) * (enc.frame_size() // 256 + 1)
        total = 0
        for _ in range(5):
            total += len(enc.encode_frame(frame[:enc.frame_size()]))
        tail = enc.finish()
        check("protocol_produced_stream", total + len(tail) > 0, f"{total}+{len(tail)}")
        check("protocol_eos_drained", fake.queued_src == [])
        check("protocol_streamon_confirmed", fake.streaming is True)
    finally:
        m._ioctl = orig_ioctl
        for slot in enc.src_maps + enc.dst_maps:
            slot["map"].close()

    # Geometry/profile validation must fail closed, not silently substitute.
    for kwargs, code in [({"codec": "vp9"}, "MFC_CODEC_UNSUPPORTED"),
                         ({"src_fmt": "RGB24"}, "MFC_SRC_FMT_UNSUPPORTED"),
                         ({"profile": "high10"}, "MFC_PROFILE_UNSUPPORTED"),
                         ({"level": "9.9"}, "MFC_LEVEL_UNSUPPORTED")]:
        try:
            m.MfcEncoder(device="/dev/video-fake", **kwargs)
            check(f"reject_{code}", False, "no exception raised")
        except m.MfcError as exc:
            check(f"reject_{code}", exc.code == code, exc.code)

    # A missing firmware blob must abort the session before any ioctl.
    enc2 = m.MfcEncoder(device="/dev/video-fake", width=1920, height=1080)
    orig_status = m.firmware_status
    m.firmware_status = lambda paths=None: {"present": False, "path": None,
                                            "size": 0, "within_driver_limit": False}
    try:
        enc2.open()
        check("firmware_missing_aborts_open", False, "open() succeeded")
    except m.MfcError as exc:
        check("firmware_missing_aborts_open", exc.code == "MFC_FW_MISSING", exc.code)
    finally:
        m.firmware_status = orig_status


def main():
    test_struct_layout()
    test_format_buffers()
    test_buffer_struct()
    test_fourcc()
    test_frame_size()
    test_firmware_gate()
    test_stock_blob()
    test_protocol()
    print(f"\nPASS={len(PASS)} FAIL={len(FAIL)} SKIP={len(SKIP)}")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())

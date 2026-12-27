#!/usr/bin/env python3
"""Decode a genuine GRBG10LE RAW10 frame into a JPEG via the native ISP (default calibration, not optically qualified) + orientation (optional front
mirror).  Usage:
  raw2jpeg.py RAW W H OUT.jpg [orientation] [mirror] [out_w out_h]
"""
import sys, os, json, ctypes
import gi
gi.require_version("Gst", "1.0")
from gi.repository import Gst, GLib
Gst.init(None)


def mark_pixel_orientation_top_left(path):
    """Record EXIF orientation=1 because videoflip already rotated pixels."""
    with open(path, "rb") as f:
        jpeg = f.read()
    if not jpeg.startswith(b"\xff\xd8"):
        raise ValueError("encoder did not write JPEG SOI")
    if jpeg[2:4] == b"\xff\xe1" and jpeg[6:12] == b"Exif\0\0":
        return
    # APP1/Exif, little-endian TIFF, IFD0 with one Orientation SHORT tag.
    exif = (b"Exif\0\0II*\0\x08\0\0\0\x01\0"
            b"\x12\x01\x03\0\x01\0\0\0\x01\0\0\0\0\0\0\0")
    marker = b"\xff\xe1" + (len(exif) + 2).to_bytes(2, "big") + exif
    temp = path + ".orientation.tmp"
    with open(temp, "wb") as f:
        f.write(jpeg[:2] + marker + jpeg[2:])
        f.flush()
        os.fsync(f.fileno())
    os.replace(temp, path)

def main():
    raw, w, h, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    orientation = sys.argv[5] if len(sys.argv) > 5 else "clockwise"
    mirror = (sys.argv[6].lower() == "true") if len(sys.argv) > 6 else False
    ow = int(sys.argv[7]) if len(sys.argv) > 7 else (1080 if orientation in ("clockwise","counterclockwise") else 1920)
    oh = int(sys.argv[8]) if len(sys.argv) > 8 else (1920 if orientation in ("clockwise","counterclockwise") else 1080)
    data = open(raw, "rb").read()
    assert len(data) == w*h*2, (len(data), w*h*2)
    flipmap = {"clockwise": "clockwise", "counterclockwise": "counterclockwise",
               "180": "rotate-180", "none": "none"}
    flip = flipmap.get(orientation, "clockwise")
    lib = ctypes.CDLL("/usr/lib64/libnuxelisp.so")
    lib.nuxel_isp_new.argtypes = [ctypes.c_int, ctypes.c_int] + [ctypes.c_double] * 3
    lib.nuxel_isp_new.restype = ctypes.c_void_p
    lib.nuxel_isp_free.argtypes = [ctypes.c_void_p]
    lib.nuxel_isp_demosaic.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int,
                                     ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
    calibration_path = os.environ.get("NUXEL_M12_CALIBRATION")
    calibration = json.load(open(calibration_path)) if calibration_path else {}
    if calibration_path and not isinstance(calibration, dict):
        raise ValueError("calibration must be a JSON object")
    if calibration_path and not calibration:
        raise ValueError("empty calibration profile")
    if calibration and (calibration.get("bayer") != "grbg10le" or
                        (calibration.get("width"), calibration.get("height")) != (w, h)):
        raise ValueError("calibration does not match the captured RAW frame")
    # rear_main and rear_tele share 2016x1512, and rear_wide/front_aux have
    # their own distinct sizes; a dimension check alone cannot tell the two
    # same-size sensors apart.  When the caller declares the physical role,
    # require the profile to name the same role (fail closed on a foreign
    # profile).
    want_role = os.environ.get("NUXEL_M12_ROLE")
    if want_role and not calibration_path:
        raise ValueError("physical role requires a calibration profile")
    if want_role and calibration and calibration.get("role") != want_role:
        raise ValueError("calibration role %r does not match %r" % (
            calibration.get("role"), want_role))
    black = int(calibration.get("black_level", 64))
    white = int(calibration.get("white_level", 1023))
    gains = [float(calibration.get(k, 1.0)) for k in ("red_gain", "green_gain", "blue_gain")]
    if not (0 <= black < white <= 1023 and all(0.1 <= g <= 8.0 for g in gains)):
        raise ValueError("invalid calibration range")
    isp = lib.nuxel_isp_new(black, white, *gains)
    if not isp:
        raise RuntimeError("native ISP allocation failed")
    output = ctypes.create_string_buffer(w*h*3//2)
    source = ctypes.create_string_buffer(data)
    try:
        if lib.nuxel_isp_demosaic(isp, source, w*2, output, w, h) != 0:
            raise RuntimeError("native demosaic failed")
        data = output.raw
    finally:
        lib.nuxel_isp_free(isp)
    # Aspect-preserving geometry: the RAW is 4:3 while the saved portrait is
    # 9:16 (landscape 16:9 after rotation).  ``add-borders=false`` used to
    # stretch the picture; instead centre-crop the source to the target aspect
    # ratio before scaling, so both axes share one scale factor.
    portrait = orientation in ("clockwise", "counterclockwise")
    target_w, target_h = (oh, ow) if portrait else (ow, oh)   # pre-rotation frame
    src_aspect = w / float(h)
    dst_aspect = target_w / float(target_h)
    crop = ""
    if abs(src_aspect - dst_aspect) > 1e-3:
        if src_aspect > dst_aspect:
            cw = int(round(h * dst_aspect)) & ~1
            crop = "! videocrop left=%d right=%d top=0 bottom=0 " % (
                (w - cw) // 2, w - cw - (w - cw) // 2)
        else:
            ch = int(round(w / dst_aspect)) & ~1
            crop = "! videocrop left=0 right=0 top=%d bottom=%d " % (
                (h - ch) // 2, h - ch - (h - ch) // 2)
    caps = ("video/x-raw,format=NV12,width=%d,height=%d,framerate=30/1" % (w, h))
    desc = ("appsrc name=src format=time block=false max-buffers=1 caps=%s "
            "! videoconvert %s ! videoscale add-borders=false "
            "! video/x-raw,format=I420,width=%d,height=%d "
            "! videoflip method=%s %s"
            "! jpegenc quality=92 ! filesink location=%s" % (
                caps, crop, target_w, target_h, flip, "! videoflip method=horizontal-flip " if mirror else "", out))
    pipe = Gst.parse_launch(desc)
    src = pipe.get_by_name("src")
    pipe.set_state(Gst.State.PLAYING)
    buf = Gst.Buffer.new_wrapped(data)
    buf.pts = 0
    buf.duration = Gst.SECOND // 30
    src.emit("push-buffer", buf)
    src.emit("end-of-stream")
    bus = pipe.get_bus()
    deadline = __import__("time").monotonic() + 30
    while __import__("time").monotonic() < deadline:
        msg = bus.timed_pop_filtered(100_000_000, Gst.MessageType.EOS | Gst.MessageType.ERROR)
        if msg is None:
            continue
        if msg.type == Gst.MessageType.ERROR:
            raise SystemExit("pipeline error: %s" % (msg.parse_error()[0],))
        break
    else:
        pipe.set_state(Gst.State.NULL)
        raise SystemExit("JPEG encoding timed out without EOS")
    pipe.set_state(Gst.State.NULL)
    mark_pixel_orientation_top_left(out)
    print(out, os.path.getsize(out))

if __name__ == "__main__":
    main()

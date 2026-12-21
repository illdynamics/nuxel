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
    if calibration and (calibration.get("bayer") != "grbg10le" or
                        (calibration.get("width"), calibration.get("height")) != (w, h)):
        raise ValueError("calibration does not match the captured RAW frame")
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
    caps = ("video/x-raw,format=NV12,width=%d,height=%d,framerate=30/1" % (w, h))
    desc = ("appsrc name=src format=time block=false max-buffers=1 caps=%s "
            "! videoconvert ! videoscale add-borders=false "
            "! video/x-raw,format=I420,width=%d,height=%d "
            "! videoflip method=%s %s"
            "! jpegenc quality=92 ! filesink location=%s" % (
                caps, oh if orientation in ("clockwise", "counterclockwise") else ow, ow if orientation in ("clockwise", "counterclockwise") else oh, flip, "! videoflip method=horizontal-flip " if mirror else "", out))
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
    print(out, os.path.getsize(out))

if __name__ == "__main__":
    main()

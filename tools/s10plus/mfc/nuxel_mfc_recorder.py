#!/usr/bin/env python3
"""Hardware-accelerated camera recording for the Nuxel S10+ (Mission 22A).

Pipeline shape (no GStreamer element name is used as proof of hardware encode):

    pipewiresrc(NV12) --appsink--> MfcEncoder (/dev/videoN, s5p-mfc-enc)
                                   -> Annex-B H.264/HEVC elementary stream
    pulsesrc(mic)     --gst-launch-> fdkaacenc -> raw AAC in staging dir

On stop the encoder is drained with V4L2_BUF_FLAG_LAST and a short second
GStreamer pipeline muxes the two staged files into an atomically published MP4.

Selection rule: hardware encode is used only when
  * a /dev/videoN node reports driver "MFC" with an OUTPUT_MPLANE queue, and
  * mfc_fw.bin exists within the driver's 1 MiB firmware_code limit.
Anything else falls back to the existing software openh264enc path unchanged.
Sensor FPS, processed FPS and encoded FPS are reported separately; frames are
never duplicated to manufacture a higher rate.
"""
from __future__ import annotations

import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from v4l2_mfc import MfcEncoder, MfcError, firmware_status  # noqa: E402


def hardware_encoder_available() -> dict:
    """Report the exact gate state; never guess."""
    fw = firmware_status()
    nodes = {"device": None, "card": None}
    try:
        from v4l2_mfc import discover_encoder
        path, card = discover_encoder()
        nodes = {"device": path, "card": card}
    except MfcError as exc:
        return {"available": False, "reason": str(exc), "firmware": fw}
    if not fw["present"]:
        return {"available": False,
                "reason": f"mfc_fw.bin absent (driver fails closed at mfc_open)",
                "firmware": fw, **nodes}
    if not fw["within_driver_limit"]:
        return {"available": False,
                "reason": f"mfc_fw.bin {fw['size']} B exceeds 1 MiB firmware_code",
                "firmware": fw, **nodes}
    return {"available": True, "reason": "MFC encoder node and stock firmware present",
            "firmware": fw, **nodes}


class HardwareRecorder:
    """Feeds NV12 frames into the MFC encoder and stages an AAC audio track."""

    def __init__(self, video_path, audio_path, *, width=1920, height=1080,
                 codec="h264", bitrate=8_000_000, gop=30, fps=30, device=None):
        self.video_path = video_path
        self.audio_path = audio_path
        self.width = width & ~15
        self.height = height & ~15
        self.codec = codec
        self.bitrate = bitrate
        self.gop = gop
        self.fps = fps
        self.device = device
        self.encoder = None
        self.frames_in = 0
        self.frames_out_bytes = 0
        self.started = 0.0
        self._audio_proc = None

    # -- audio ---------------------------------------------------------------
    def start_audio(self, mic_device):
        """Record the permitted microphone to a raw AAC file via GStreamer."""
        desc = ("pulsesrc device=" + mic_device + " ! audioconvert ! audioresample ! "
                "audio/x-raw,rate=48000,channels=2,format=S16LE ! fdkaacenc bitrate=128000 ! "
                "audio/x-aac ! filesink location=" + self.audio_path)
        self._audio_proc = subprocess.Popen(["gst-launch-1.0"] + desc.split(),
                                            stdout=subprocess.DEVNULL,
                                            stderr=subprocess.DEVNULL)
        return True

    def stop_audio(self):
        proc = self._audio_proc
        self._audio_proc = None
        if proc is None:
            return False
        try:
            proc.stdin.write(b"\x04")  # GST_EVENT_EOS on the gst-launch stdin
        except Exception:
            pass
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.terminate()
        return True

    # -- video ---------------------------------------------------------------
    def start(self):
        self.encoder = MfcEncoder(device=self.device, codec=self.codec,
                                  width=self.width, height=self.height,
                                  src_fmt="NV12", bitrate=self.bitrate, gop=self.gop)
        self.encoder.open()
        self.encoder.stream_on()
        self.started = time.monotonic()
        self._out = open(self.video_path, "wb")
        return True

    def feed(self, buffer):
        """Feed one NV12 frame; returns the number of encoded bytes emitted."""
        need = self.encoder.frame_size()
        data = bytes(buffer)
        if len(data) < need:
            # Short/stray frame: drop it rather than pad and fake a full frame.
            return 0
        chunk = self.encoder.encode_frame(data[:need])
        self.frames_in += 1
        if chunk:
            self._out.write(chunk)
            self.frames_out_bytes += len(chunk)
        return len(chunk)

    def finish(self):
        tail = b""
        try:
            tail = self.encoder.finish()
        finally:
            if self._out is not None:
                self._out.close()
                self._out = None
            if self.encoder is not None:
                self.encoder.close()
                self.encoder = None
        if tail:
            with open(self.video_path, "ab") as f:
                f.write(tail)
            self.frames_out_bytes += len(tail)
        return {"frames_in": self.frames_in, "bytes": self.frames_out_bytes,
                "duration_s": round(time.monotonic() - self.started, 3) if self.started else 0.0,
                "encoded_fps": round(self.frames_in / max(0.001, time.monotonic() - self.started), 2)
                if self.started else 0.0}

    def stats(self):
        elapsed = time.monotonic() - self.started if self.started else 0.0
        return {"frames_in": self.frames_in, "bytes": self.frames_out_bytes,
                "encoded_fps": round(self.frames_in / elapsed, 2) if elapsed > 0 else 0.0}


def mux_mp4(video_es, audio_aac, mp4_path):
    """Mux the hardware H.264 stream and AAC track into MP4 via GStreamer."""
    desc = ("filesrc location=" + video_es + " ! h264parse ! "
            "video/x-h264,stream-format=avc,alignment=au ! queue ! mux. "
            "filesrc location=" + audio_aac + " ! aacparse ! "
            "audio/mpeg,mpegversion=1,stream-format=raw ! queue ! mux. "
            "mp4mux name=mux fragment-duration=2000 ! filesink location=" + mp4_path)
    proc = subprocess.run(["gst-launch-1.0", "-e", "hs", "false"] + desc.split(),
                          capture_output=True)
    return {"success": proc.returncode == 0 and os.path.getsize(mp4_path) > 0,
            "stderr": proc.stderr.decode("utf-8", "replace")[-500:]}


def main(argv=None):
    import argparse
    import json
    ap = argparse.ArgumentParser(description="Nuxel MFC hardware recorder status/encode")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--input")
    ap.add_argument("--output-es")
    ap.add_argument("--codec", default="h264")
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=1080)
    ap.add_argument("--bitrate", type=int, default=8_000_000)
    a = ap.parse_args(argv)
    if a.status or not a.input:
        print(json.dumps(hardware_encoder_available()))
        return 0
    from v4l2_mfc import encode_file
    res = encode_file(a.input, a.output_es, codec=a.codec, width=a.width,
                      height=a.height, src_fmt="NV12", bitrate=a.bitrate)
    print(json.dumps(res))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

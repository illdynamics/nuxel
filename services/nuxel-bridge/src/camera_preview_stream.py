#!/usr/bin/env python3
"""Mission 14 — live camera preview stream for the Camera Web PWA.

Consumes the provider's genuine processed PipeWire source
(org.nuxel.Camera.main, NV12 portrait) with a real GStreamer pipewiresrc
client — the same consumer class the M13 portal probe and the M12 endurance
probe use — JPEG-encodes every delivered frame and writes MJPEG frames to
stdout in multipart/x-mixed-replace form.  nuxel-http-bridge spawns one
process per authenticated /api/v1/camera/live request.

Linking this consumer wakes the provider's idle-STREAMOFF gate exactly like
any real consumer: the frames written here are processed NV12 buffers off the
PipeWire graph, never V4L2 shortcuts and never synthetic frames.  The helper
exits when its stdout closes (client gone) or after --max-seconds, so a closed
app never leaks a live PipeWire client.
"""
import argparse
import os
import sys
import time

import gi
gi.require_version("Gst", "1.0")
from gi.repository import Gst, GLib

BOUNDARY = b"--nxframe"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--node", default="org.nuxel.Camera.main")
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--height", type=int, default=1920)
    ap.add_argument("--quality", type=int, default=72)
    ap.add_argument("--max-seconds", type=float, default=300.0)
    ap.add_argument("--source-props",
                    default=os.environ.get("NUXEL_GST_SOURCE_PROPS", ""))
    ap.add_argument("--flip-record", action="store_true",
                    help="reflect only the encoded video branch horizontally")
    ap.add_argument("--record-path", default="",
                    help="Mission 15: record real camera+mic to MP4 while previewing")
    ap.add_argument("--mic-device", default="",
                    help="real non-monitor PulseAudio source selected by bridge")
    ap.add_argument("--duration", type=float, default=0.0,
                    help="optional auto-stop recording duration for the UI")
    ap.add_argument("--control-fifo", default="",
                    help="Mission 15: FIFO receiving a single stop command")
    ap.add_argument("--stream-path", default="",
                    help="Mission 15: bounded MJPEG output file for the active recorder")
    ap.add_argument("--mirror-video", action="store_true",
                    help="Mission 24A R3: apply the user video mirror to the encoded branch")
    args = ap.parse_args()

    Gst.init(None)
    # Preview-only requests keep their original stdout contract.  A recording
    # helper publishes MJPEG to a root-owned bounded file polled by the HTTP
    # bridge, so the recorder has no dependency on an open browser connection.
    if args.stream_path:
        try:
            out = open(args.stream_path, "wb", buffering=0)
        except OSError as exc:
            sys.stderr.write("cannot open recording preview output: %s\n" % exc)
            sys.exit(1)
    else:
        out = sys.stdout.buffer
    # The preview branch is one tee consumer.  Video recording is the second
    # tee consumer of the SAME processed NV12 source, with a real PulseAudio
    # capture branch into the same GStreamer pipeline clock; no synthetic
    # frames or silent substitute track is ever added.
    base = ("pipewiresrc name=src target-object=%s %s ! "
            "video/x-raw,format=NV12,width=%d,height=%d ! "
            "videoconvert ! video/x-raw,format=I420 ! tee name=t "
            "t. ! queue leaky=downstream max-size-buffers=4 ! "
            "jpegenc quality=%d ! appsink name=sink max-buffers=4 "
            "drop=true sync=false emit-signals=true"
            % (args.node, args.source_props, args.width, args.height, args.quality))
    recording = bool(args.record_path and args.mic_device)
    if recording:
        # The HTTP bridge owns atomic publication: it passes an absolute
        # "<final>.part" staging path and os.replace()s it to the finalized
        # name only after this helper has exited cleanly (moov written).  The
        # helper therefore writes exactly the path it is given, but never a
        # relative one and never a path outside a directory that exists.
        if not os.path.isabs(args.record_path):
            raise SystemExit("record path must be absolute")
        if not os.path.isdir(os.path.dirname(args.record_path)):
            raise SystemExit("record directory does not exist")
        # The native handset cannot sustain OpenH264 at the 1080p source
        # cadence.  The installed realtime VP8 encoder is the measured
        # software path and the media store already accepts video/webm; keep
        # the same real camera/microphone clocks and bounded queue policy.
        # WebM accepts Opus/Vorbis, not the AAC output of fdkaacenc.
        base += " t. ! queue max-size-buffers=4 ! "
        if args.flip_record or args.mirror_video:
            base += "videoflip method=horizontal-flip ! "
        base += (
                 "vp8enc deadline=1 cpu-used=8 threads=4 target-bitrate=4000000 ! "
                 "queue ! mux.video_0 pulsesrc name=mic device=%s ! queue max-size-buffers=5 ! "
                 "audioconvert ! audioresample ! "
                 "audio/x-raw,rate=48000,channels=2,format=S16LE ! "
                 "opusenc bitrate=128000 ! queue ! mux.audio_0 "
                 "webmmux name=mux ! filesink name=clip location=%s"
                 % (args.mic_device.replace(" ", "\\ "),
                    args.record_path.replace(" ", "\\ ")))
    pipe = Gst.parse_launch(base)
    sink = pipe.get_by_name("sink")
    state = {"frames": 0, "recording": recording, "started": time.monotonic(),
             "stop_requested": False}
    ctl_fd = None
    if recording and args.control_fifo:
        import fcntl, select, stat
        try:
            ctl_fd = os.open(args.control_fifo, os.O_RDONLY | os.O_NONBLOCK)
            fcntl.fcntl(ctl_fd, fcntl.F_SETFL,
                        fcntl.fcntl(ctl_fd, fcntl.F_GETFL) | os.O_NONBLOCK)
        except OSError:
            ctl_fd = None

    STREAM_BOUND = 2 * 1024 * 1024

    def write_frame(jpeg):
        # The recording preview file is polled by the HTTP bridge only while a
        # recording is active; bound it so a 300 s recording cannot grow
        # without limit in /run (tmpfs).  The MP4 itself is untouched.
        if args.stream_path:
            try:
                if out.tell() > STREAM_BOUND:
                    out.seek(0)
                    out.truncate(0)
            except (OSError, ValueError):
                pass
        out.write(BOUNDARY + b"\r\nContent-Type: image/jpeg\r\n"
                  b"Content-Length: %d\r\n\r\n" % len(jpeg))
        out.write(jpeg)
        out.write(b"\r\n")
        out.flush()

    def on_sample(sink):
        sample = sink.emit("pull-sample")
        if sample is None:
            return Gst.FlowReturn.OK
        buf = sample.get_buffer()
        ok, mapped = buf.map(Gst.MapFlags.READ)
        if not ok:
            return Gst.FlowReturn.OK
        try:
            write_frame(bytes(mapped.data))
        except (BrokenPipeError, OSError):
            pipe.set_state(Gst.State.NULL)
            sys.stderr.write("preview stream client gone frames=%d\n"
                             % state["frames"])
            sys.exit(0)
        finally:
            buf.unmap(mapped)
        state["frames"] += 1
        return Gst.FlowReturn.OK

    sink.connect("new-sample", on_sample)
    pipe.set_state(Gst.State.PLAYING)
    start = time.monotonic()
    ctx = GLib.MainContext.default()
    bus = pipe.get_bus()
    while True:
        while ctx.pending():
            ctx.iteration(False)
        msg = bus.timed_pop_filtered(0, Gst.MessageType.ERROR | Gst.MessageType.EOS)
        if msg is not None:
            if msg.type == Gst.MessageType.ERROR:
                err, _debug = msg.parse_error()
                sys.stderr.write("preview/record error: %s\n" % err)
                state["error"] = str(err)
            break
        if ctl_fd is not None:
            try:
                if b"S" in os.read(ctl_fd, 64):
                    state["stop_requested"] = True
            except BlockingIOError:
                pass
        if (not recording) and args.max_seconds > 0 and (
                time.monotonic() - state["started"] >= args.max_seconds):
            # A viewfinder stream is bounded: a WebKitGTK multipart <img> load
            # that lost its page is not aborted, so the helper must not live
            # forever as an orphaned PipeWire consumer / JPEG encoder.
            break
        if recording and (time.monotonic() - state["started"] >= args.max_seconds or
                          state["stop_requested"]):
            pipe.send_event(Gst.Event.new_eos())
            recording = False
            state["recording"] = False
            # Keep the preview alive until the client closes, but print the
            # finalized recording marker for the HTTP bridge.  The marker is a
            # header part with Content-Length 0, never a message body.
            if not args.stream_path:
                out.write(BOUNDARY + b"\r\nX-Nuxel-Record: saved\r\nContent-Length: 0\r\n\r\n")
            try:
                out.flush()
            except (BrokenPipeError, OSError):
                break
        try:
            out.flush()
        except (BrokenPipeError, OSError):
            break
        time.sleep(0.005)
    if recording and state.get("recording"):
        pipe.send_event(Gst.Event.new_eos())
    time.sleep(0.15)
    pipe.set_state(Gst.State.NULL)
    if ctl_fd is not None:
        try:
            os.close(ctl_fd)
        except OSError:
            pass
    try:
        out.close()
    except OSError:
        pass
    sys.stderr.write("preview stream frames=%d\n" % state["frames"])


if __name__ == "__main__":
    main()

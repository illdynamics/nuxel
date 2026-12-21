#!/usr/bin/env python3
"""Genuine PipeWire consumer: count processed buffers delivered from the
Nuxel native camera provider (org.nuxel.Camera.main) at 1920x1080 NV12 30/1.

Counts actual delivered buffers (appsink), wall-clock inter-frame gaps,
PTS continuity and duplicate-PTS frames.  Used for the Mission 12 endurance
qualification.
"""
import json, os, sys, time
import gi
gi.require_version("Gst", "1.0")
from gi.repository import Gst, GLib

Gst.init(None)

def main():
    duration = float(sys.argv[1]) if len(sys.argv) > 1 else 10.0
    node = sys.argv[2] if len(sys.argv) > 2 else "org.nuxel.Camera.main"
    # Nominal delivered frame rate: 30/1 for the four 30 fps eyes, 24/1 for
    # the S5K4HA front auxiliary.  PTS gap math must use the real cadence, not
    # a hard-coded 33.333 ms period.
    nominal_fps = float(sys.argv[3]) if len(sys.argv) > 3 else 30.0
    if nominal_fps <= 0:
        nominal_fps = 30.0
    period_ms = 1000.0 / nominal_fps
    source_props = os.environ.get("NUXEL_GST_SOURCE_PROPS", "")
    desc = ("pipewiresrc name=src target-object=%s %s "
            "! video/x-raw,format=NV12,width=1920,height=1080 "
            "! appsink name=sink max-buffers=4 drop=false sync=false emit-signals=true" % (node, source_props))
    pipe = Gst.parse_launch(desc)
    src = pipe.get_by_name("src")
    sink = pipe.get_by_name("sink")
    stats = {"buffers": 0, "first_wall": None, "last_wall": None, "first_pts": None,
             "last_pts": None, "max_gap_ms": 0.0, "gap_count_45ms": 0,
             "dup_pts": 0, "invalid_pts": 0, "backward_pts": 0, "prev_pts": None,
             "nominal_fps": nominal_fps, "period_ms": period_ms, "width": None, "height": None,
             "format": None, "dur": duration, "t_s": time.monotonic(),
             "pts_missing_frames": 0, "pts_jumps": 0, "pts_max_delta_ms": 0.0,
             "pts_delta_min_ms": 1e9}

    def on_sample(sink):
        sample = sink.emit("pull-sample")
        if sample is None:
            return Gst.FlowReturn.OK
        buf = sample.get_buffer()
        now = time.monotonic()
        if stats["first_wall"] is None:
            stats["first_wall"] = now
        if stats["last_wall"] is not None:
            gap = now - stats["last_wall"]
            if gap > stats["max_gap_ms"]/1000.0:
                stats["max_gap_ms"] = gap*1000.0
            if gap > 0.045:
                stats["gap_count_45ms"] += 1
        stats["last_wall"] = now
        pts = buf.pts
        if pts is None or pts == Gst.CLOCK_TIME_NONE:
            stats["invalid_pts"] += 1
        else:
            if stats["first_pts"] is None:
                stats["first_pts"] = pts
            if stats["prev_pts"] is not None:
                if pts == stats["prev_pts"]:
                    stats["dup_pts"] += 1
                d = (pts - stats["prev_pts"]) / 1e6
                if d < 0:
                    stats["backward_pts"] += 1
                elif d > 0:
                    if d > stats["pts_max_delta_ms"]:
                        stats["pts_max_delta_ms"] = d
                    if d < stats["pts_delta_min_ms"]:
                        stats["pts_delta_min_ms"] = d
                    # a delta of k nominal periods means k-1 frames absent
                    k = int(round(d / period_ms))
                    if k > 1:
                        stats["pts_jumps"] += 1
                        stats["pts_missing_frames"] += (k - 1)
            stats["prev_pts"] = pts
            stats["last_pts"] = pts
        if stats["width"] is None:
            caps = sample.get_caps()
            st = caps.get_structure(0)
            stats["width"] = st.get_value("width")
            stats["height"] = st.get_value("height")
            stats["format"] = st.get_value("format")
        stats["buffers"] += 1
        return Gst.FlowReturn.OK

    sink.connect("new-sample", on_sample)
    pipe.set_state(Gst.State.PLAYING)
    end = time.monotonic() + duration
    ctx = GLib.MainContext.default()
    while time.monotonic() < end:
        while ctx.pending():
            ctx.iteration(False)
        time.sleep(0.005)
    pipe.set_state(Gst.State.NULL)
    stats["elapsed"] = (stats["last_wall"] - stats["first_wall"]) if stats["last_wall"] and stats["first_wall"] else 0.0
    stats["fps"] = (stats["buffers"] / stats["elapsed"]) if stats["elapsed"] > 0 else 0.0
    stats["delivered_fps_wall"] = (stats["buffers"] / duration) if duration > 0 else 0.0
    if stats["first_pts"] is not None and stats["last_pts"] is not None and stats["buffers"] > 1:
        stats["pts_span_s"] = (stats["last_pts"] - stats["first_pts"]) / 1e9
        stats["pts_fps"] = (stats["buffers"] - 1) / stats["pts_span_s"] if stats["pts_span_s"] > 0 else 0.0
    print(json.dumps(stats, sort_keys=True))

if __name__ == "__main__":
    main()

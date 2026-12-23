#!/usr/bin/env python3
"""Mission 13 portal consumption probe.

Drives the REAL org.freedesktop.portal.Camera contract as a session client:
AccessCamera (consent request answered programmatically when needed), then
OpenPipeWireRemote, then consumes the returned PipeWire remote fd with
GStreamer pipewiresrc and reports frames/cadence/timestamps honestly.

Usage: portal-consume.py [seconds]
Env: DBUS_SESSION_BUS_ADDRESS (session bus), PIPEWIRE_RUNTIME_DIR.
"""
import json
import sys
import time

import gi
gi.require_version("Gio", "2.0")
gi.require_version("Gst", "1.0")
from gi.repository import Gio, GLib, Gst


def main():
    seconds = float(sys.argv[1]) if len(sys.argv) > 1 else 15.0
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    dest = "org.freedesktop.portal.Desktop"
    path = "/org/freedesktop/portal/desktop"

    raw = bus.call_sync(dest, path, "org.freedesktop.portal.Camera",
                        "AccessCamera", GLib.Variant("(a{sv})", ({},)),
                        None, Gio.DBusCallFlags.NONE, 30000, None)
    request_path = str(raw.unpack()[0])
    print("access_camera handle=%s" % request_path)
    time.sleep(1.0)

    raw, fds = bus.call_with_unix_fd_list_sync(
        dest, path, "org.freedesktop.portal.Camera",
        "OpenPipeWireRemote", GLib.Variant("(a{sv})", ({},)), None,
        Gio.DBusCallFlags.NONE, 30000)
    fd_id = int(raw.unpack()[0])
    fd = fds.get(fd_id)
    print("open_pipewire_remote fd=%d" % fd)

    Gst.init(None)
    state = {"frames": 0, "t0": None, "caps": None, "pts": []}

    def on_buffer(pad, info):
        buf = info.get_buffer()
        if buf is None:
            return Gst.PadProbeReturn.OK
        now = time.monotonic()
        if state["t0"] is None:
            state["t0"] = now
        state["frames"] += 1
        state["pts"].append(int(buf.pts) if buf.pts else -1)
        caps = pad.get_current_caps()
        if state["caps"] is None and caps:
            state["caps"] = caps.to_string()
        return Gst.PadProbeReturn.OK

    pipe = Gst.parse_launch(
        "pipewiresrc fd=%d do-timestamp=false ! appsink name=sink "
        "max-buffers=4 drop=true sync=false" % fd)
    pipe.get_by_name("sink").get_static_pad("sink").add_probe(
        Gst.PadProbeType.BUFFER, on_buffer)
    pipe.set_state(Gst.State.PLAYING)

    loop = GLib.MainLoop()
    GLib.timeout_add(int(seconds * 1000), loop.quit)
    loop.run()
    pipe.set_state(Gst.State.NULL)

    wall = max(time.monotonic() - (state["t0"] or time.monotonic()), 1e-9)
    dup = invalid = backward = 0
    prev = None
    for p in state["pts"]:
        if p < 0:
            invalid += 1
            continue
        if prev is not None:
            if p == prev:
                dup += 1
            elif p < prev:
                backward += 1
        prev = p
    print(json.dumps({
        "frames": state["frames"],
        "caps": state["caps"],
        "wall_s": round(wall, 2),
        "fps": round(state["frames"] / wall, 2),
        "pts_invalid": invalid,
        "pts_dup": dup,
        "pts_backward": backward,
    }))
    return 0 if state["frames"] > 0 else 1


if __name__ == "__main__":
    sys.exit(main())

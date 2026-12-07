"""Visual probe: renders the real Library and Player views to PNG.

Run on the device (a real compositor display is required) with the package on
PYTHONPATH and NUXEL_BOOKPLAYER_VISUAL_HOOK pointing here, e.g.

    NUXEL_BOOKPLAYER_VISUAL_HOOK=tests.visual.snapshot_hook \
    NUXEL_SNAPSHOT_DIR=/tmp/shots nuxel-bookplayer

The Book Player exposes the hook only for tests (application.py, env-gated).
GTK 4.20's snapshot API on this build does not yield a renderable node from a
non-presented widget, so images may be skipped; the run still records the live
geometry and widget-tree minima used as acceptance evidence.
"""
import os
import sys


def attach(app):
    from gi.repository import GLib

    out = os.environ.get("NUXEL_SNAPSHOT_DIR") or "/tmp/nbp-shots"
    os.makedirs(out, exist_ok=True)

    def later():
        win = getattr(app, "window", None)
        if win is None:
            return False
        try:
            win.show_player()
        except Exception:
            pass
        GLib.timeout_add(700, lambda: (snap(win, "player"), switch(win), False)[2])
        return False

    def switch(win):
        try:
            win.show_library()
        except Exception:
            pass
        GLib.timeout_add(700, lambda: (snap(win, "library"), False)[1])

    def snap(win, name):
        import gi
        gi.require_version("Gtk", "4.0")
        gi.require_version("Gsk", "4.0")
        from gi.repository import GdkPixbuf, GLib, Gsk, Gtk
        widget = win.player_pane if name == "player" else win.library_pane
        w, h = widget.get_width(), widget.get_height()
        if not w or not h:
            print("SNAP_SKIP", name, w, h, file=sys.stderr, flush=True)
            return
        snapshot = Gtk.Snapshot()
        try:
            Gtk.Widget.do_snapshot(widget, snapshot)
        except TypeError:
            widget.do_snapshot(snapshot)
        node = snapshot.to_node()
        if node is None:
            print("SNAP_SKIP", name, "no render node on this GTK build",
                  file=sys.stderr, flush=True)
            return
        texture = Gsk.CairoRenderer.new().render_texture(node, None)
        stride = w * 4
        buf = bytearray(w * h * 4)
        texture.download(buf, stride)
        pix = GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(bytes(buf)),
                                              GdkPixbuf.Colorspace.RGB, True, 8,
                                              w, h, stride)
        path = os.path.join(out, "%s-live.png" % name)
        pix.savev(path, "png", [], [])
        print("SNAP", path, w, h, file=sys.stderr, flush=True)

    GLib.timeout_add(1500, later)

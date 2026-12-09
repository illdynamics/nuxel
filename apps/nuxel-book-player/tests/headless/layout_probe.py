"""Headless Book Player layout probe.

Runs the real player window on the *offscreen* Broadway GDK backend (never the
live wayland session), opens the real library database, allocates the window at
a chosen logical size and reports the widget geometry JSON.  It is used as a
responsiveness/overflow gate; pixels come from live device screenshots instead.

    GDK_BACKEND=broadway BROADWAY_DISPLAY=:97 \
      python3 layout_probe.py --width 360 --height 740 [--view player|library]
"""
import argparse
import json
import sys


def rect(widget, win):
    if widget is None or not widget.get_mapped():
        return None
    ok, x, y, w, h = widget.compute_bounds(win)
    if not ok:
        return None
    return [round(x, 1), round(y, 1), round(w, 1), round(h, 1)]


def min_size(widget):
    if widget is None:
        return None
    m, _n = widget.get_preferred_size() if hasattr(widget, "get_preferred_size") else (None, None)
    if m is not None:
        return [m.width if hasattr(m, "width") else m[1], m.height if hasattr(m, "height") else m[2]]


def measure(win, view):
    from gi.repository import GLib
    ctx = GLib.MainContext.default()

    def settle(n=60):
        for _ in range(n):
            while ctx.pending():
                ctx.iteration(False)
            GLib.main_context_iteration(ctx, False) if not ctx.pending() else None

    p = win.player_pane
    lp = win.library_pane
    win.present()
    if view == "library":
        win.show_library()
    else:
        win.show_player()
    settle()
    w, h = win.get_width(), win.get_height()
    essential = {
        "header_nav": win.nav_group,
        "play": p.play_button,
        "prev_chapter": p.prev_btn,
        "next_chapter": p.next_btn,
        "chapter_pick": p.chapter_button,
        "seek": p.seek,
        "speed": p.mobile_speed_btn,
        "sleep": p.mobile_sleep_btn,
        "bookmark": p.mobile_mark_btn,
        "book_bar": p.book_bar,
    }
    if view == "library":
        essential = {
            "header_nav": win.nav_group,
            "search": lp.search_entry_phone,
            "tabs": lp.tabs,
            "list": lp.view_stack,
        }
    rects = {k: rect(v, win) for k, v in essential.items()}
    overflow = {}
    for k, r in rects.items():
        overflow[k] = None if r is None else (r[0] < -0.5 or r[2] > w + 0.5)
    out = {
        "view": view,
        "width": w,
        "height": h,
        "window_min": min_size(win),
        "player_min": min_size(p),
        "library_min": min_size(lp),
        "content_min": min_size(p.content),
        "transport_min": min_size(p.transport),
        "tabs_min": min_size(lp.tabs),
        "rects": rects,
        "horizontal_overflow": overflow,
        "wide_mode": bool(win._wide_mode),
    }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--width", type=int, default=360)
    ap.add_argument("--height", type=int, default=740)
    ap.add_argument("--view", default="player")
    args = ap.parse_args()

    import gi
    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    gi.require_version("Gst", "1.0")
    from gi.repository import Gst
    Gst.init(None)
    from nuxel_bookplayer.application import BookPlayerApplication

    app = BookPlayerApplication()
    results = {}

    def go(a):
        if app.window is None:
            app._build_session()
        win = app.window
        if win is None:
            print(json.dumps({"error": "no window"}))
            a.quit()
            return
        win.set_default_size(args.width, args.height)
        win.set_size_request(args.width, args.height)
        # Keep the synthetic size authoritative for this offscreen run.
        win.set_resizable(False)
        results.update(measure(win, args.view))
        print("PROBE " + json.dumps(results))
        a.quit()

    app.connect("activate", go)
    return app.run([sys.argv[0]])


if __name__ == "__main__":
    sys.exit(main())

"""Bind only the bundled Home document to the legacy host protocol."""
import json
import time
from concurrent.futures import ThreadPoolExecutor

import services


def scheduler(window):
    from gi.repository import GLib
    # Keep controls out of the read backlog and reject overlapping writes.
    controls = ThreadPoolExecutor(max_workers=1)
    writing = False
    pool = ThreadPoolExecutor(max_workers=2)
    pending = set()
    last_action = 0.0
    active = True

    def close(*_):
        nonlocal active
        active = False
        controls.shutdown(wait=False, cancel_futures=True)
        pool.shutdown(wait=False, cancel_futures=True)
        return False

    window.connect("close-request", close)

    def submit(method, key, callback):
        nonlocal last_action, writing
        now = time.monotonic()
        write = method != "status.read"
        if not active or (not write and len(pending) >= 8) or (write and (writing or now - last_action < .3)):
            callback(False, {"error": "busy"})
            return
        if write:
            writing = True
            last_action = now
        task = (controls if write else pool).submit(services.dispatch, method, key)
        pending.add(task)

        def finish():
            nonlocal writing
            if write:
                writing = False
            pending.discard(task)
            if active and not task.cancelled():
                callback(*task.result())
            return False

        task.add_done_callback(lambda _: GLib.idle_add(finish))

    return submit


def attach(window, view, pages, origin, allowed, smoke):
    from gi.repository import GLib, Gtk, WebKit
    submit = scheduler(window)
    active = True
    epoch = 0

    def deactivate(*_):
        nonlocal active
        active = False
        return False

    window.connect("close-request", deactivate)
    def trusted():
        return active and allowed(view.get_uri() or "", origin)

    def js(code):
        view.evaluate_javascript(code, -1, None, None, None, None, None)

    def receive(_, value):
        if not trusted() or not value.is_string():
            return
        request = services.parse(value.to_string())
        if not request:
            return
        rid, method, key = request
        generation = epoch

        def reply(ok, data):
            if trusted() and generation == epoch:
                args = json.dumps([rid, ok, data], ensure_ascii=True)
                js("window.__nuxelHostReply?.(..." + args + ")")

        # Home also probes unsupported Samsung APIs during startup. Reject
        # those locally so probes never consume workers or the action quota.
        if not method:
            reply(False, {"error": "unsupported"})
            return
        submit(method, key, reply)

    manager = view.get_user_content_manager()
    manager.connect("script-message-received::nuxelHost", receive)
    if not manager.register_script_message_handler("nuxelHost", None):
        raise RuntimeError("Cannot register Home RPC")

    def changed(_, event):
        nonlocal epoch
        if event == WebKit.LoadEvent.STARTED:
            epoch += 1
        if smoke and event == WebKit.LoadEvent.FINISHED and trusted():
            js("""(async () => {
                const r = await window.NuxelHost.statusRead('runtime');
                const denied = await window.NuxelHost.call('term.open', {});
                if (r.ok && r.text === 'EXPECTED_RUNTIME' && !denied.ok && denied.error === 'unsupported')
                    document.title = r.text.slice(-2).toUpperCase() + '-PASS';
            })()""".replace("EXPECTED_RUNTIME", services.RUNTIME))

    view.connect("load-changed", changed)
    system_panel(pages, submit)


def system_panel(pages, submit):
    from gi.repository import Gtk
    panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    panel.set_margin_top(12)
    scroll = Gtk.ScrolledWindow()
    scroll.set_child(panel)
    pages.add_titled(scroll, "system", "System")
    labels = {}

    def refresh(*_):
        for key, label in labels.items():
            def done(ok, data, name=key, widget=label):
                widget.set_text(name + ": " + (data["text"] if ok else data["error"]))
            submit("status.read", key, done)

    for name in ("battery-capacity", "battery-status", "network-state", "brightness", "volume"):
        labels[name] = Gtk.Label(label=name)
        panel.append(labels[name])
    result = Gtk.Label()
    panel.append(result)

    def control(_, key):
        def done(ok, data):
            result.set_text(data["text"] if ok else data["error"])
            if ok:
                refresh()
        submit("native" if key == "notify" else "system.action", key, done)

    for items in [(("Volume −", "volume-down"), ("Mute", "volume-mute"), ("+", "volume-up")),
                  (("Brightness −", "brightness-down"), ("+", "brightness-up")),
                  (("Test notification", "notify"), ("Refresh", None))]:
        row = Gtk.Box(spacing=4, halign=Gtk.Align.CENTER)
        for title, key in items:
            button = Gtk.Button(label=title)
            if key:
                button.connect("clicked", control, key)
            else:
                button.connect("clicked", refresh)
            row.append(button)
        panel.append(row)
    pages.connect("notify::visible-child", lambda *_: refresh() if pages.get_visible_child() == scroll else None)
    if pages.get_visible_child() == scroll:
        refresh()

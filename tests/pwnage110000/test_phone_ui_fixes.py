"""Tests for the 2026-11-30 phone-app UI fixes (crashes, Send, top bar, QS)."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def test_dialer_digit_button_uses_dedicated_callback():
    src = read("shell/nuxel-shell/nuxel-dialer/main.c")
    # The bug: "clicked" connected straight to dialer_append_digit(), so the
    # button was treated as the digit string.
    assert 'G_CALLBACK(dialer_append_digit), dialer' not in src
    assert 'G_CALLBACK(on_digit_clicked), dialer' in src
    # A tap must not run the whole radio-driven repaint.
    body = src[src.index("on_digit_clicked(GtkButton"):]
    body = body[:body.index("\n}\n")]
    assert "dialer_update_ui" not in body


def test_dialer_digit_edit_cannot_call_gtk_on_non_label():
    src = read("shell/nuxel-shell/nuxel-dialer/main.c")
    marker = "\ndialer_append_digit(NuxelDialer *dialer, const gchar *digit)\n{"
    seg = src[src.index(marker):]
    seg = seg[:seg.index("\n}\n")]
    assert "dialer_ready(dialer)" in seg


def test_contacts_save_preserves_calls_and_messages():
    src = read("shell/nuxel-shell/nuxel-contacts/main.c")
    seg = src[src.index("static void\nsave_contacts("):]
    seg = seg[:seg.index("\n}\n")]
    assert "disk.n_calls" in seg and "nuxel_phone_add_call_with_id" in seg
    assert "disk.n_messages" in seg and "nuxel_phone_add_message_with_id" in seg
    assert "nuxel_phone_store_lock" in seg


def test_messages_send_gate_is_not_modem_dependent():
    src = read("shell/nuxel-shell/nuxel-messages/main.c")
    seg = src[src.index("messages_update_send_sensitive(NuxelMessages *app)"):]
    seg = seg[:seg.index("\n}\n")]
    assert "app->modem_ready &&" not in seg.replace("app->modem_ready && nuxel_radio_available", "")


def test_messages_rebuild_guard_exists():
    src = read("shell/nuxel-shell/nuxel-messages/main.c")
    assert "rebuilding" in src and "finish_rebuild" in src


def test_home_wifi_and_cellular_show_red_cross_when_disconnected():
    css = read("pwa/nuxel-home/css/status-bar.css")
    assert "#ff4d4d" in css
    assert ".wifi-icon::after" in css
    assert "#status-signal.unavailable::after" in css
    # The Wi-Fi glyph must not depend on an external icon-pack asset.
    assert "nuxel-quicksettings-icon-pack/01-wifi" not in css


def test_home_qs_mobile_uses_real_verbs():
    js = read("pwa/nuxel-home/js/qs.js")
    assert "_toggleMobileData" in js
    assert "mobile-data-status" in js and "mobile-data-set" in js


def test_no_second_top_bar_in_phone_apps():
    # There is exactly ONE top bar on the device: the desktop / Home shell bar
    # (DOM status bar + native layer-shell presentation).  Messages, Phone and
    # Contacts must NOT paint a second clock/Wi-Fi/cellular strip of their own.
    #
    # Earlier this test asserted the dialer EMBEDDED a shell bar
    # (`nuxel_shell_bar_new(dialer)`), which is exactly the duplicate the owner
    # still saw inside Phone.  It also required no libadwaita header bar.  Both
    # now hold for all three apps.
    for rel in ("shell/nuxel-shell/nuxel-dialer/main.c",
                "shell/nuxel-shell/nuxel-messages/main.c",
                "shell/nuxel-shell/nuxel-contacts/main.c"):
        src = read(rel)
        # No embedded second bar: no shell-bar builder, no strip glyphs, no
        # .shellbar styling and no per-app shell clock/wifi/cell widgets.
        for forbidden in ("nuxel_shell_bar_new", "nuxel_messages_shell_bar(",
                          "nuxel_contacts_shell_bar(", "shell_clock",
                          "shell_wifi", "shell_cell", ".shellbar",
                          '\u25E1', '\u25AF'):
            assert forbidden not in src, (rel, forbidden)
        # And no libadwaita title bar resurrecting a header strip: the window
        # is a plain toplevel (the comment mentions the rejected API by name).
        assert "gtk_application_window_new" in src, rel
        assert "= adw_application_window_new(" not in src, rel
        assert "gtk_window_set_decorated(GTK_WINDOW(" in src and "FALSE)" in src, rel


# --------------------------------------------------------------------------- #
# 2026-11-30 second pass: regression fixes for the bar/dock/sound/hotspot bugs.
# --------------------------------------------------------------------------- #
def test_topbar_wifi_is_three_arc_fan_not_quarter_circle():
    src = read("tools/s10plus/a45/nuxel-statusbar.c")
    seg = src[src.index("static void draw_wifi("):]
    seg = seg[:seg.index("static void draw_cellular(")]
    # Four nested arcs + dot (owner 2026-11-30: the number of GREEN arcs must
    # equal the signal-quality step), drawn as full fan arcs (not 1.16..1.84
    # of a single border): all four radii must be present in the loop.
    assert "radii[4]" in seg and "{ 8.0, 6.3, 4.6, 2.9 }" in seg
    # "quality N lights N green elements": the current renderer lights
    # (steps - 1) arcs outermost-first plus the always-green dot.
    assert ("steps >= (i + 2)" in seg) or ("steps >= (4 - i)" in seg)
    assert "arc_fan(" in seg
    assert "set_green(" in seg and "set_white(" in seg
    # Unconnected -> red cross; connected -> no cross (quality via green rings).
    assert "if (!up) draw_nolink_cross(cr, cx, cy);" in seg


def test_topbar_cellular_has_connected_green_bars_and_steps():
    src = read("tools/s10plus/a45/nuxel-statusbar.c")
    seg = src[src.index("static void draw_cellular("):]
    seg = seg[:seg.index("static void draw_location(")]
    assert "int lit = registered && i < level;" in seg
    assert "set_green(cr, 1.0)" in seg
    assert "set_white(cr, registered ? 0.80 : 1.0)" in seg
    assert "if (!registered) draw_nolink_cross(cr, cx, cy);" in seg


def test_home_signal_bars_are_green_only_when_registered():
    css = read("pwa/nuxel-home/css/status-bar.css")
    assert "#status-signal:not(.unavailable) .signal-bar.active" in css
    assert "#status-signal.unavailable .signal-bar" in css
    js = read("pwa/nuxel-home/js/status-bar.js")
    assert "dataset.signalBars" in js
    assert "wifiQualityBars" in js
    assert "data-wifi-bars" in js


def test_navdock_supervisor_restores_exec_bit_and_respawns_on_replace():
    src = read("tools/s10plus/a45/nuxel-shell-chrome.sh")
    seg = src[src.index("start_navdock()"):src.index("start_topbar()")]
    # rc=126 "Permission denied" was the live cause of the missing buttons.
    assert "chmod 0755" in seg
    assert "[ ! -x \"$BIN\" ]" in seg
    # A replaced binary must not be shadowed by a still-running old instance.
    assert "pgrep -x nuxel-navdock" in seg
    assert 'ran" -lt 5' in seg


def test_navdock_unlocked_start_maps_the_three_buttons():
    src = read("tools/s10plus/a45/nuxel-navdock.c")
    seg = src[src.index("static void dock_resolve_startup(void)"):]
    seg = seg[:seg.index("\n}\n")]
    assert "dock_visible = 1;" in seg and "dock_desired = 1;" in seg
    assert "strip_mode = 0;" in seg
    assert "dock_create();" in seg


def test_soundd_detects_a_stalled_pw_cat_and_recovers():
    src = read("services/nuxel-sound/nuxel-soundd.py")
    seg = src[src.index("    def _write(self"):src.index("    def _loop(self")]
    # The old blocking pipe_write wedged the only player thread forever.
    assert "select.select" in seg
    assert "STALL_GRACE" in seg
    assert "_kill_stream(" in seg
    assert "self._write_lock" in seg
    restart = src[src.index("    def _restart_stream(self)"):]
    restart = restart[:restart.index("    def _heal_route(")]
    assert "self._start_backoff = 0.0" in restart


def test_hotspot_helper_accepts_either_ap_proof():
    src = read("services/nuxel-network/nuxel-hotspot.py")
    assert '"#{ AP }" in out' in src
    # The tile must mount from _init, not only from one incidental code path.
    qs = read("pwa/nuxel-home/js/qs.js")
    assert "_mountConnectionTiles()" in qs
    assert "setTimeout(_sync, 5000)" in qs


def test_navdock_derives_buttons_from_real_foreground():
    src = read("tools/s10plus/a45/nuxel-navdock.c")
    assert "home_foreground()" in src
    assert "int want_full = home_foreground();" in src
    seg = src[src.index("int want_full = home_foreground();"):]
    seg = seg[:seg.index("cmd_read_pending();")]
    assert "NAV_DOCK_HOME_RESTORE home-foreground" in seg
    assert "NAV_DOCK_APP_STRIP app-foreground" in seg
    # A stale foreground document must not pin the dock in either state.
    assert "st_mtime > 4" in src


def test_navdock_gesture_reveal_survives_reconciliation_tick():
    # A gesture-revealed dock over an app (dock_desired=0, visible, not strip)
    # must NOT be collapsed by the 500 ms authoritative-state tick.  The old
    # `else { if (!surface || dock_visible || !strip_mode) dock_hide(); }`
    # re-hid the buttons the instant the user tapped the grabber, so the triple
    # buttons flashed and vanished before Back/Home/Recents could be tapped.
    src = read("tools/s10plus/a45/nuxel-navdock.c")
    seg = src[src.index("int want_full = home_foreground();"):]
    seg = seg[:seg.index("cmd_read_pending();")]
    assert "int revealed = dock_visible && !strip_mode && !dock_desired;" in seg
    assert "if (!revealed && (!surface || dock_desired))" in seg
    # Tap-auto-retract was intentionally removed: the deliberate reveal now
    # survives reconciliation and taps, and only a downward gesture or a new
    # foreground/lock transition retracts it over an app.
    assert "reveal_deadline" not in seg and "NAV_DOCK_REVEAL_RETRACT" not in seg
    touch = src[src.index("static void touch_up_cb("):]
    touch = touch[:touch.index("static void touch_motion_cb(")]
    assert "dy >= NAV_REVEAL_DISTANCE && dy > abs(dx)" in touch
    assert "else if (!dock_desired && !home_foreground()) dock_hide();" in touch


def test_audio_health_consumer_never_rewrites_the_route_receipt():
    src = read("services/nuxel-s10/bin/nuxel-audio-route.sh")
    # The observer must be a read-only --check run: the old --health mode ran
    # the apply path, which flipped the receipt to pending and silenced cues.
    assert "--health) CHECK_ONLY=1; HEALTH_LOOP=1" in src
    seg = src[src.index("--health) CHECK_ONLY=1; HEALTH_LOOP=1"):]
    seg = seg[:seg.index("esac")]
    assert "CHECK_ONLY=1" in seg
    # Health mode must not fall through into the apply section.
    assert "if [ \"${HEALTH_LOOP:-0}\" -eq 1 ]; then\n    :\nelse" in src

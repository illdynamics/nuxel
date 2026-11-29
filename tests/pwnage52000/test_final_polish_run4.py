"""Run-4 regressions: session-bus policy, bridge upstream reconnect, phone UI."""
from pathlib import Path

R = Path(__file__).resolve().parents[2]


def _read(rel):
    return (R / rel).read_text(encoding="utf-8")


def test_session_local_policy_has_no_message_type_denies():
    """dbus-daemon DROPS the peer connection when a <deny> matches at message
    type level, so uid-1000 apps saw 'The connection is closed' and Phone said
    'native call service unavailable' while Radio1 was registered."""
    conf = _read("services/nuxel-s10/dbus/session-local.conf")
    assert "<deny " not in conf and "<deny>" not in conf.split("-->",1)[1]
    assert '<allow user="*"/>' in conf
    assert 'send_type="method_call"' in conf


def test_dbus_profile_unit_installs_policy_before_wayland_and_radio():
    unit = _read("services/nuxel-s10/systemd/nuxel-dbus-session-profile.service")
    assert "Before=" in unit and "nuxel-wayland.service" in unit and "nuxel-radiod.service" in unit
    prof = _read("services/nuxel-s10/bin/nuxel-dbus-session-profile")
    # idempotent, no restart side effects
    assert "cmp -s" in prof and "systemctl restart" not in prof


def test_phone_hook_waits_for_confirmed_status_and_presses_real_call_button():
    d = _read("shell/nuxel-shell/nuxel-dialer/main.c")
    # The definition starts at column 0; the forward declaration is indented.
    tick = d.split("\nauto_dial_tick(gpointer user)\n{", 1)[1]
    tick = tick.split("on_suggest_selected(GtkListBox")[0]
    assert "p->last_status_ok" in tick
    assert "gtk_widget_activate(p->call_button)" in tick
    assert "auto_dial_deadline" in tick
    # it must never call start_dial directly (that bypassed the button path)
    assert "start_dial(p," not in tick


def test_radio_watchdog_tracks_bridge_owner_changes():
    c = _read("shell/nuxel-shell/nuxel-phone-data/nuxel-radio-client.c")
    wd = c.split("radio_watchdog(gpointer user)", 1)[1].split("proxy_ready(", 1)[0]
    assert "last_system_owner" in wd
    h = _read("shell/nuxel-shell/nuxel-phone-data/nuxel-radio-client.h")
    assert "last_system_owner" in h


def test_radio_bridge_reconnects_upstream_and_survives_bus_restart():
    b = _read("services/nuxel-radio-bridge/nuxel-radio-bridge.c")
    assert "reconnect_upstream" in b
    assert "release_upstream" in b
    assert "g_dbus_connection_is_closed" in b
    assert "register_local" in b and '"closed"' in b


def test_statusbar_keepalive_reserves_layout_for_native_apps():
    sb = _read("tools/s10plus/a45/nuxel-statusbar.c")
    assert "bar_keepalive_sync" in sb
    assert "set_exclusive_zone(bar_keepalive_layer" in sb
    # maintained before the configured early-return
    render = sb.split("static void render(void) {", 1)[1]
    head = render.split("create_shm(", 1)[0]
    assert "bar_keepalive_sync(" in head


def test_status_bar_keeps_last_cellular_state_on_bridge_outage():
    sb = _read("pwa/nuxel-home/js/status-bar.js")
    apply = sb.split("_applyCellular(status) {", 1)[1].split("_renderWifi()", 1)[0]
    assert "if (c.unavailable)" in apply
    assert "provider reconnecting" in apply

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


def test_phone_hook_waits_for_confirmed_status_and_uses_call_button_path():
    d = _read("shell/nuxel-shell/nuxel-dialer/main.c")
    # The definition starts at column 0; the forward declaration is indented.
    tick = d.split("\ndialer_autodial_tick(gpointer user)\n{", 1)[1]
    tick = tick.split("\nstatic void\ndialer_set_in_call_layout", 1)[0]
    assert "dialer->modem_ready" in tick
    assert "nuxel_radio_available(&dialer->radio)" in tick
    assert "++waits > 30" in tick
    # The acceptance hook invokes the same function as the real call button,
    # never issuing a direct D-Bus command of its own.
    assert "dialer_initiate_call(dialer);" in tick
    assert "native_command(" not in tick
    button = d.split("on_call_button(GtkWidget *button, gpointer user)", 1)[1]
    button = button.split("dialer_initiate_call(NuxelDialer *dialer)", 1)[0]
    assert "dialer_initiate_call(dialer);" in button


def test_radio_client_tracks_bridge_owner_changes():
    c = _read("shell/nuxel-shell/nuxel-phone-data/nuxel-radio-client.c")
    changed = c.split("static void changed(", 1)[1].split("/* SmsReceived", 1)[0]
    assert 'notify::g-name-owner' in c
    assert "c->changed(NULL,c->user)" in changed
    assert "nl.nuxel.Radio1Bridge" in c and "nl.nuxel.Radio1Control" in c
    h = _read("shell/nuxel-shell/nuxel-phone-data/nuxel-radio-client.h")
    assert "GDBusProxy *proxy;" in h
    assert "GDBusProxy *fallback;" in h
    assert "GDBusProxy *control;" in h


def test_radio_bridge_reconnects_upstream_and_survives_bus_restart():
    b = _read("services/nuxel-radio-bridge/nuxel-radio-bridge.c")
    upstream = b.split("static GDBusConnection *upstream_connection(Bridge *b)", 1)[1]
    upstream = upstream.split("system_bus_owns_radio(Bridge *b)", 1)[0]
    assert "g_dbus_connection_is_closed(b->upstream)" in upstream
    assert "connect_upstream(b)" in upstream
    assert "system_bus_owns_radio" in b and "system_radio_owner_changed" in b
    assert "g_dbus_connection_set_exit_on_close(b->local, FALSE)" in b
    assert "g_dbus_connection_set_exit_on_close(b->upstream, FALSE)" in b


def test_statusbar_exclusive_zone_matches_bar_level():
    sb = _read("tools/s10plus/a45/nuxel-statusbar.c")
    create = sb.split("static void bar_create(void)", 1)[1]
    create = create.split("static void bar_show(void)", 1)[0]
    assert "invalidate_render_cache();" in create
    zone = create.split("zwlr_layer_surface_v1_set_exclusive_zone", 1)[1].split(";", 1)[0]
    assert "bar_level == 1 ? BAR_HEIGHT : 0" in zone
    level = sb.split("static void bar_set_level(int level)", 1)[1]
    level = level.split("static void send_host_action", 1)[0]
    assert "if (layer_surface) bar_hide();" in level
    assert "bar_create();" in level
    assert "invalidate_render_cache();" in sb.split("static void bar_hide(void)", 1)[1].split("static void bar_create", 1)[0]


def test_status_bar_keeps_last_cellular_state_on_bridge_outage():
    sb = _read("pwa/nuxel-home/js/status-bar.js")
    poll = sb.split("async _pollPhoneStatus()", 1)[1]
    poll = poll.split("\n    _onStatusUpdate(status) {", 1)[0]
    assert "const status = await bridge.getPhoneStatus();" in poll
    assert "this._onStatusUpdate(status);" in poll
    catch = poll.split("} catch (e) {", 1)[1].split("} finally", 1)[0]
    # A failed provider call must preserve the last rendered cellular state
    # rather than clearing the icon or replacing it with a fabricated one.
    assert "cellularState" not in catch
    assert "_onStatusUpdate" not in catch
    assert "_renderSignal" not in catch
    assert "this._cellLevel = this.state.signalLevel;" in sb

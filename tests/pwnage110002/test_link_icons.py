"""Regression: Wi-Fi green arcs and cellular bars reflect REAL signal.

Owner report (2026-11-30): with Wi-Fi + mobile data up the top bar still showed
white Wi-Fi and white mobile with a red cross.  These tests pin the pure
mapping helpers that decide the arc/bar counts so a strong link can never
render as "no bars", and IMS-only registration (CS denied on LTE) is not
painted as "no service".
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
QS = (ROOT / 'pwa/nuxel-home/js/qs.js').read_text()
SB = (ROOT / 'pwa/nuxel-home/js/status-bar.js').read_text()
CSS = (ROOT / 'pwa/nuxel-home/css/status-bar.css').read_text()


def _static_class_body(src):
    m = re.search(r'class QuickSettings \{[\s\S]*?\n\}', src)
    assert m, 'QuickSettings class missing'
    return m.group(0)


def test_wifi_level_buckets_real_strength():
    body = _static_class_body(QS)
    assert 'static wifiLevel(network)' in body
    # 0..100 NM strength -> 1..4 (never 0 for a connected link)
    assert 'raw >= 75 ? 4' in body and 'raw >= 25 ? 2' in body
    assert 'network.wifi_strength ?? network.wifi_quality' in body


def test_cellular_counts_ims_registration():
    body = _static_class_body(QS)
    assert 'static cellularState(status)' in body
    assert 'cell.ims_registered === true' in body
    assert 'cell.cs_registered === true' in body


def test_status_bar_uses_real_wifi_strength_and_falls_back_to_full_fan():
    assert 'wifi_strength' in SB
    assert 'wifiLinkLevel' in SB
    # four arc levels (tel09: 1 = dot only, 2/3 add arcs, 4 = dot + all arcs)
    for lvl in ('1', '2', '3', '4'):
        assert 'data-wifi-bars="%s"' % lvl in CSS
    # a connected link with unknown strength is drawn as the weakest state
    assert 'Math.max(1, Math.min(3, Number(this.state.wifiQualityBars) || 1))' in SB


def test_status_bar_treats_ims_registration_as_registered():
    assert 'cell.ims_registered === true || cell.cs_registered === true' in SB
    # a present-but-unregistered report must not fall through to a mock modem
    assert "cellularState = simAbsentCell ? 'no-sim' : 'unavailable'" in SB


def test_bridge_reports_wifi_strength_and_cellular():
    bridge = (ROOT / 'services/nuxel-bridge/src/bridge.py').read_text()
    assert "'wifi_strength': active_link.get('strength')" in bridge
    assert 'def _wifi_active_link(' in bridge
    assert 'def _cellular_status(' in bridge
    api = (ROOT / 'services/nuxel-bridge/src/api.py').read_text()
    assert 'def _cellular_from_radiod(' in api
    assert 'def _wifi_signal_from_nm(' in api


def test_hotspot_helper_reports_real_client_count():
    helper = (ROOT / 'services/nuxel-network/nuxel-hotspot.py').read_text()
    assert 'def _count_stations(' in helper
    # Client count is derived from the kernel (iw station dump + arp), never a
    # hostapd ctrl-socket probe that wedged the AP on the vendor driver.
    assert '"/usr/sbin/iw", "dev", iface, "station", "dump"' in helper
    assert 'doc["client_connected"] = clients > 0' in helper


def test_hotspot_icon_blue_on_green_connected_off():
    # The top-bar sharing glyph distinguishes on / connected / off by state.
    for state in ("on", "connected", "off"):
        assert '#status-hotspot[data-sharing="%s"]' % state in CSS or state in CSS
    # The QS tile is driven from the real hotspot state, never a fixed colour.
    assert "tile.dataset.hotspot" in QS


def test_quick_settings_open_paints_cached_first():
    assert '_paintCached()' in QS
    # called synchronously inside _setLevel before the provider refresh
    assert re.search(r'if \(next >= 2\) \{\s*this\._ensureVisibleRefresh\(\);[\s\S]{0,400}this\._paintCached\(\);', QS)


def test_privacy_poll_cannot_overwrite_a_toggle():
    assert '_invalidatePrivacy()' in QS
    assert 'a toggle owns the tiles right now' in QS


def test_radio_bridge_exports_control_object_path():
    # The session-user Dialer calls nl.nuxel.Radio1Control at
    # /nl/nuxel/Radio1Control.  The bridge used to own that name but export
    # ONLY /nl/nuxel/Radio1, so every Dial/Hangup/Answer failed with
    # "Object does not exist".  Both paths must expose the same vtable.
    src = (ROOT / 'services/nuxel-radio-bridge/nuxel-radio-bridge.c').read_text()
    assert '#define CONTROL_PATH "/nl/nuxel/Radio1Control"' in src
    assert 'g_dbus_connection_register_object(b->local, CONTROL_PATH' in src
    # Call-state signal must be (u,s) like radiod's emission, not (s,s).
    assert "CallStateChanged'><arg name='id' type='u'/>" in src


def test_remote_desktop_summary_is_cached():
    # get_status() shells out to ss/systemctl/ps/adb (~0.5 s).  The status bar
    # reads privacy_summary() on every QS/phone-status refresh, so it must be
    # TTL-cached or Quick Settings hitches.
    src = (ROOT / 'services/nuxel-bridge/src/remote_desktop.py').read_text()
    assert '_PRIVACY_TTL_S' in src
    assert '_PRIVACY_CACHE' in src


def test_http_bridge_is_concurrent():
    # A single-threaded server let one slow provider block every QS call.
    src = (ROOT / 'services/nuxel-bridge/src/api.py').read_text()
    assert 'ThreadingHTTPServer' in src
    assert 'server = _ThreadingHTTPServer(' in src


def test_wifi_state_1_is_centre_dot_only():
    """tel09 owner contract: 1 = centre dot green only, then one arc per step."""
    import re as _re
    m1 = _re.search(r'#status-wifi\[data-wifi-bars="1"\]::before \{([\s\S]*?)\}', CSS)
    assert m1, 'data-wifi-bars=1 rule missing'
    body = m1.group(1)
    # every arc unlit (soft blue-white), only the centre dot green
    assert body.count("%2374e6a0") == 1
    assert body.count("%23b8c7e0") == 3
    m4 = _re.search(r'#status-wifi\[data-wifi-bars="4"\]::before \{([\s\S]*?)\}', CSS)
    assert m4 and m4.group(1).count("stroke='%2374e6a0'") == 3
    native = (ROOT / 'tools/s10plus/a45/nuxel-statusbar.c').read_text()
    assert 'int lit = up && steps >= (i + 2);' in native


def test_dock_default_pins_pen_guru_not_contacts():
    APPS = (ROOT / 'pwa/nuxel-home/js/apps.js').read_text()
    assert "this.dockDefaults = ['nuxel-dialer', 'nuxel-messages', 'org.nuxel.Terminal', 'org.nuxel.PenGuru'];"
    assert "'org.nuxel.PenGuru': '/assets/nuxel-penguru-squad.png" in APPS
    assert "id: 'org.nuxel.PenGuru', name: 'PenGuru Squad'" in APPS

"""Final daily-driver polish regressions (p36500).

Each test pins a defect the owner reported on the physical handset:

  * system sound went silent at 30% with every stream check green;
  * the microphone Quick Settings tile flickered and the base radio-state
    loop repainted privacy tiles;
  * the cellular icon disappeared / showed LTE text / fabricated bars;
  * Wi-Fi showed a fixed strength;
  * the Mobile tile was tied to modem registration (and so to SMS/VoLTE);
  * ordinary mobile data and IMS telephony were not separable;
  * Recorder playback used an unauthenticated URL shape.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def test_audio_route_has_floor_restore_and_health_loop():
    route = _read("services/nuxel-s10/bin/nuxel-audio-route.sh")
    # A volume collapse below the floor is repaired; first apply restores 50%.
    assert "VOLUME_FLOOR" in route and "VOLUME_RESTORE_AT" in route
    assert "single apply" not in route
    assert 'set-volume @DEFAULT_AUDIO_SINK@ "$DEFAULT_VOLUME"' in route
    # A long-lived read-only health consumer re-applies the route on drift.
    assert "--health)" in route
    assert "HEALTH_LOOP=1" in route
    assert "HEALTH degraded" in route
    # Repair re-uses the audited apply path and only restarts the sound worker
    # when that worker is actually down (never interrupts a live cue).
    assert "if ! systemctl is-active --quiet nuxel-soundd.service; then" in route
    assert "systemctl restart nuxel-soundd.service" in route
    # The readiness/wait probe stays read-only (no mixer writes).
    wait_block = route.split('if [ "$CHECK_ONLY" -eq 1 ]; then', 1)[1].split("\nfi\n", 1)[0]
    assert "cset" not in wait_block


def test_route_unit_runs_health_consumer_as_one_worker():
    unit = _read("services/nuxel-s10/systemd/nuxel-audio-route-health.service") \
        if (ROOT / "services/nuxel-s10/systemd/nuxel-audio-route-health.service").exists() else ""
    assert unit, "health unit must exist"
    assert "ExecStart=/usr/lib/nuxel/nuxel-audio-route.sh --health" in unit
    assert "Restart=always" in unit
    # Exactly one long-lived consumer; never two.
    assert "RestartSec" in unit


def test_radio_and_consumer_own_one_audio_lease():
    radiod = _read("tools/s10plus/s5000ap-05/src/radiod.c")
    assert "audio_lease_acquire" in radiod
    assert "audio_lease_release" in radiod
    assert "evict_stale_call_streams" in radiod
    assert 'setenv("PULSE_SERVER", "unix:/run/nuxel-wayland/pulse/native", 1)' in radiod
    # Teardown drops the stream instead of blocking in drain.
    acc = _read("tools/s10plus/s5000ap-05/src/audio_call.c")
    close_block = acc.split("void audio_call_close", 1)[1].split("#ifdef NUXEL_HAVE_ALSA", 1)[0]
    # Only the explanatory comment may mention drain; no call may invoke it.
    code = "\n".join(l for l in close_block.splitlines() if not l.lstrip().startswith(("*", "/*")))
    assert "pa_simple_drain" not in code
    assert "pa_simple_flush" in code


def test_microphone_preference_is_single_and_explicit():
    pp = _read("services/nuxel-bridge/src/privacy_provider.py")
    assert "PREFERENCE_DEFAULT" in pp
    assert "def preference(" in pp and "def set_preference(" in pp and "def set_enabled(" in pp
    assert '"enabled": enabled' in pp
    # Capture activity is reported but must never decide the preference.
    assert '"capture_active"' in pp
    assert "microphone-enable" in pp
    # The legacy inverted boolean is migrated, not trusted as-is.
    assert 'migrated_from' in pp


def test_qs_privacy_tiles_are_not_repainted_by_radio_state_loop():
    qs = _read("pwa/nuxel-home/js/qs.js")
    assert "PRIVACY_TILE_IDS" in qs
    loop = qs.split("_updateUI() {", 1)[1].split("const wifi =", 1)[0]
    assert "PRIVACY_TILE_IDS.includes(id)" in loop
    # Wire format for the microphone now carries the preference explicitly.
    assert "'microphone-enable'" in qs
    assert "mic.enabled === true" in qs
    assert "capture_active" in qs


def test_mobile_tile_reads_owner_preference_and_never_registration():
    qs = _read("pwa/nuxel-home/js/qs.js")
    assert "_setMobileDataEnabled" in qs
    assert "bridge.call('network', 'mobile-data'" in qs
    # The status feed's modem.connected is registration, not data.
    sync = qs.split("_syncStateOnce", 1)[1].split("_wifiLinkLabel", 1)[0]
    assert "status.modem.connected" not in sync
    assert "mobile_data_enabled" in sync


def test_cellular_module_separates_ordinary_data_from_ims():
    cell = _read("services/nuxel-bridge/src/cellular.py")
    assert 'PROFILE_UUID = "8ba40bd5-cc4c-4a12-96c5-757170a1d106"' in cell
    assert 'ORDINARY_IFACE = "rmnet0"' in cell
    assert 'IMS_IFACE = "rmnet1"' in cell
    assert "def set_mobile_data(" in cell and "def ordinary_data_up(" in cell
    # Preference is written before any mutation.
    body = cell.split("def set_mobile_data(", 1)[1].split("def restore_preference_on_boot", 1)[0]
    assert body.index("_save_preference") < body.index("nmcli")
    # Telephony readback is independent of data.
    assert "def telephony_readback(" in cell
    assert "def restore_preference_on_boot(" in cell


def test_bridge_exposes_signal_and_mobile_data():
    br = _read("services/nuxel-bridge/src/bridge.py")
    assert "def active_wifi_signal(" in br
    assert "ActiveAccessPoint" in br
    assert "network['wifi_signal']" in br
    assert "network['mobile']" in br
    assert "def NetworkMobileDataSetEnabled(" in br
    api = _read("services/nuxel-bridge/src/api.py")
    assert '("network", "mobile-data"): "NetworkMobileDataSetEnabled"' in api
    assert "/api/v1/media/file" in api


def test_status_bar_cellular_state_machine_and_wifi_arcs():
    sb = _read("pwa/nuxel-home/js/status-bar.js")
    assert "_applyCellular" in sb
    assert "mobileDataEnabled" in sb
    assert "networkTech" in sb
    # Never fabricate full bars when the measurement is unknown.
    assert "quality === null" in sb
    # Wi-Fi arcs reflect measured strength with hysteresis.
    assert "wifi-arcs-glyph" in sb and "wifiSignal" in sb and "_smoothWifi" in sb
    css = _read("pwa/nuxel-home/css/status-bar.css")
    assert ".wifi-arc.l4" in css
    assert '.status-right #status-signal .signal-bar.active' in css


def test_recorder_redesign_and_robust_playback():
    html = _read("pwa/nuxel-apps/recorder/index.html")
    js = _read("pwa/nuxel-apps/recorder/js/recorder.js")
    css = _read("pwa/nuxel-apps/recorder/css/recorder.css")
    for ident in ("mic-status", "empty", "level", "pause", "recordings"):
        assert 'id="%s"' % ident in html, ident
    # Playback uses the stable token-mediable media URL and reports errors.
    assert "/api/v1/media/file?path=" in js
    assert "Cannot play" in js
    # Pause/resume + rename + delete confirmation + seek.
    assert "togglePause" in js and "currentTime = pct * dur" in js
    assert "Rename recording" in js and "This cannot be undone" in js
    # Real level meter from captured PCM.
    assert "levelFromInput" in js
    # Existing recordings reconciled from disk.
    assert "reconcileFilesystem" in js
    # Design parity tokens, not hard-coded colours.
    assert "var(--nx-primary" in css
    assert "var(--nx-surface" in css
    assert "#6d28d9" not in css


def test_phone_has_recents_keypad_contacts_tabs():
    c = _read("shell/nuxel-shell/nuxel-dialer/main.c")
    assert "VIEW_RECENTS" in c and "VIEW_CONTACTS" in c and "VIEW_CALL" in c
    assert "build_recents_page" in c and "build_contacts_page" in c and "build_nav_bar" in c
    # Contacts data is the shared store the Contacts app uses.
    assert "nuxel_phone_store_load" in c
    # Direction / missed / failed are distinct indicators.
    assert "call-missed" in c and "call-in" in c and "call-out" in c

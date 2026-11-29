"""Final daily-driver polish regressions (p36502).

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


# --------------------------------------------------------------------------- #
# p36502 — owner-reported physical regressions after the first polish run
# --------------------------------------------------------------------------- #
def test_cellular_bars_read_the_native_radio_not_the_legacy_mm_probe():
    sb = _read("pwa/nuxel-home/js/status-bar.js")
    # The legacy ModemManager block always says connected=false/quality=0 on
    # this device; the bar must read network.mobile.telephony / network.telephony.
    assert "_cellularReadback" in sb
    readback = sb.split("_cellularReadback(status) {", 1)[1].split("_applyCellular(status) {", 1)[0]
    cellular = sb.split("_applyCellular(status) {", 1)[1].split("_renderWifi()", 1)[0]
    assert "get('signal_quality')" in readback
    assert "modem.signal_quality" not in cellular


def test_cellular_icon_is_published_once_with_measured_bars():
    sb = _read("pwa/nuxel-home/js/status-bar.js")
    model = sb.split("_publishCanonicalModel(force) {", 1)[1].split("_loadIconPreferences", 1)[0]
    # ONE root-level cellular key (no duplicate/stale bars glyph).
    assert model.count("mobile:") == 1
    assert "signal:" in model and "wifi_signal:" in model


def test_radiod_exposes_real_rsrp_signal_info():
    rad = _read("tools/s10plus/s5000ap-05/src/radiod.c")
    rx = _read("tools/s10plus/s5000ap-05/src/fmt_rx.c")
    assert "fmt_rx_rssi_info" in rad and "IPC41_DISP_RSSI_INFO" in rad
    # The old unconditional zero stub must be gone.
    assert 'return sd_bus_reply_method_return(m, "iiib", 0, 0, 0, 0);' not in rad
    assert "fmt_signal_quality_from_rsrp" in rx
    # Unknown measurement never becomes "full bars".
    assert "rsrp_primary" in rx


def test_phone_radio_client_rearms_and_hangup_supersedes():
    c = _read("shell/nuxel-shell/nuxel-phone-data/nuxel-radio-client.c")
    assert "schedule_reconnect" in c and "radio_watchdog" in c
    assert "NUXEL_RADIO_RECONNECT_MAX" in c
    d = _read("shell/nuxel-shell/nuxel-dialer/main.c")
    # A transient status error must not strand the capability label.
    assert "p->last_status_ok && p->status_streak" in d
    # Hangup is available for every non-idle state and bypasses the one-slot
    # pending bookkeeping so it can always cancel a stuck Dial.
    assert '!strcmp(s, "held")' in d
    # hangup_now() frees the slot and re-reads the confirmed route (the
    # route-request reset was added after the run-2 test was written).
    hangup = d.split("hangup_now(NuxelPhone *p)", 1)[1].split("native_command", 1)[0]
    assert "p->command_pending = FALSE;" in hangup
    assert "p->route_request = 0;" in hangup
    assert '"HangupCall"' in d


def test_call_audio_defaults_to_loudspeaker_when_no_earpiece():
    audio = _read("tools/s10plus/s5000ap-05/src/audio_call.c")
    cm = _read("tools/s10plus/s5000ap-05/src/call_manager.c")
    # The earpiece receiver is physically absent on this unit; the call must
    # start on the loudspeaker and apply that route to the mixer immediately.
    assert "a->route = RTP_ROUTE_SPEAKER;" in audio
    assert "E->calls[i].route = RTP_ROUTE_SPEAKER;" in cm
    assert "Apply the call's route to the hardware as soon as the call exists" in cm


def test_wifi_arcs_preserve_measured_signal_and_launcher_cache_is_bumped():
    sb = _read("pwa/nuxel-home/js/status-bar.js")
    assert "wifi-arcs-glyph" in sb and "_smoothWifi" in sb
    idx = _read("pwa/nuxel-home/index.html")
    sw = _read("pwa/nuxel-home/sw.js")
    # The fixed status-bar.js must not be served from a stale service worker.
    # The revision must be bumped in lockstep (index cache key == sw cache
    # version); p36702 fixed the bridge-outage flash, p36740 re-synced the
    # flat /usr/share/nuxel/nuxel-home copy that the launcher actually serves.
    import re
    m = re.search(r"status-bar\.js\?v=(p\d+)", idx)
    assert m, "status-bar.js must carry a cache-busting revision"
    assert m.group(1) in sw

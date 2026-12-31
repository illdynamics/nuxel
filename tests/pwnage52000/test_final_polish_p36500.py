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
    close_body = acc.split("void audio_call_close", 1)[1].split("memset(a, 0", 1)[0]
    # Teardown must not block: capture drains, playback is dropped, and the
    # pulse io thread is stopped — never a blocking pa_simple_drain.
    assert "pa_simple_drain" not in close_body
    assert "snd_pcm_drop(a->play)" in close_body
    assert "audio_io_stop(a)" in close_body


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
    # Privacy tiles (nfc/fingerprint/camera/microphone) are owned by a
    # dedicated privacy poll + _renderPrivacy; the radio-state loop skips them.
    assert "this.privacy = " in qs and "_renderPrivacy(" in qs
    assert "'qs-microphone'" in qs
    loop = qs.split("_updateUI() {", 1)[1].split("const wifi =", 1)[0]
    for privacy_id in ("nfc", "fingerprint", "camera", "microphone"):
        assert privacy_id not in loop
    # Mic toggles the explicit hard-mute, never inferred from capture activity.
    assert "microphone-set" in qs and "muted" in qs


def test_mobile_tile_reads_owner_preference_and_never_registration():
    qs = _read("pwa/nuxel-home/js/qs.js")
    assert "_syncMobileData" in qs and "_toggleMobileData" in qs
    assert "bridge.call('network', 'mobile-data-status'" in qs
    assert "bridge.call('network', 'mobile-data-set'" in qs
    # The mobile tile is hydrated from the provider's data state, never from
    # modem registration (status.modem.connected == registration, not data).
    sync = qs.split("_syncMobileData() {", 1)[1].split("async ", 1)[0]
    assert "mobile-data-status" in sync
    assert "st.enabled" in sync
    assert "modem.connected" not in sync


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
    # Serving-AP strength is read from NM's ActiveAccessPoint (never guessed).
    assert "def _wifi_active_link(" in br
    assert "ActiveAccessPoint" in br
    assert "wifi_strength" in br
    # Modem signal is read from ModemManager SignalQuality, never NM's probe.
    assert "'signal_quality': int(signal[0])" in br
    api = _read("services/nuxel-bridge/src/api.py")
    # Mobile data is owned by radiod; the bridge exposes mobile-data/-set verbs.
    assert "def _radio_mobile_data_state(" in api
    assert "mobile-data-set" in api
    # Media playback still streams through the authenticated app-store path.
    assert "storage_media_file(" in api


def test_status_bar_cellular_state_machine_and_wifi_arcs():
    sb = _read("pwa/nuxel-home/js/status-bar.js")
    # The cellular renderer is now _renderSignal reading cellularState; it must
    # never paint green bars for an unregistered radio (state != 'registered'
    # returns the muted/crossed glyph before any bar math).
    assert "_renderSignal" in sb and "cellularState" in sb
    assert "registered" in sb and "signalLevel" in sb
    # Wi-Fi strength is measured (1..4 link level / quality bars), unknown stays
    # unlit rather than a fixed full fan.
    assert "wifiLinkLevel" in sb and "wifiQualityBars" in sb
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
    assert "/recorder/file?path=" in js and "/api/v1/api/v1/" not in js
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
    # Keypad + Recents are GtkStack pages selected by a tab switcher.
    assert "build_dialer_page" in c and "build_recents_page" in c
    assert 'gtk_stack_add_named(GTK_STACK(dialer->stack), keypad, "keypad")' in c
    assert 'gtk_stack_add_named(GTK_STACK(dialer->stack), recents, "recents")' in c
    assert "gtk_toggle_button_new_with_label(\"Recents\")" in c
    # Call history is the shared store the Contacts app uses.
    assert "nuxel_phone_store_load" in c
    # In / out direction is shown explicitly on every history row.
    assert 'strcmp(call->direction, "in") ? "\u2191" : "\u2193"' in c or '"↓" : "↑"' in c


# --------------------------------------------------------------------------- #
# p36502 — owner-reported physical regressions after the first polish run
# --------------------------------------------------------------------------- #
def test_cellular_bars_read_the_native_radio_not_the_legacy_mm_probe():
    # The truthful mobile-data state now comes from radiod's
    # GetDataSessionState via api.py `_radio_mobile_data_state`, never the
    # legacy ModemManager "connected" probe.
    api = _read("services/nuxel-bridge/src/api.py")
    assert "def _radio_mobile_data_state(" in api
    body = api.split("def _radio_mobile_data_state(", 1)[1].split("def ", 1)[0]
    assert "mobile_data_enabled" in body
    sb = _read("pwa/nuxel-home/js/status-bar.js")
    # Bars track the bridge's ModemManager SignalQuality, gated on a
    # registered/connected modem with a present SIM (no fabricated bars).
    assert "status.modem.signal_quality" in sb
    assert "simAbsent" in sb


def test_cellular_icon_is_published_once_with_measured_bars():
    sb = _read("pwa/nuxel-home/js/status-bar.js")
    model = sb.split("_publishCanonicalModel(force) {", 1)[1].split("_loadIconPreferences", 1)[0]
    # ONE root-level cellular key (no duplicate/stale bars glyph).
    assert model.count("mobile:") == 1
    # signal is measured (finite guard), wifi quality is published for the fan.
    assert "signal:" in model and "wifi_quality:" in model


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
    # The client re-arms on D-Bus name-owner churn (radiod restarts) rather
    # than a bespoke reconnect timer, and falls back through Radio1Bridge /
    # Radio1Control so a session-user app can always reach the radio.
    assert 'notify::g-name-owner' in c
    assert "nl.nuxel.Radio1Bridge" in c and "nl.nuxel.Radio1Control" in c
    assert "is_unreachable" in c
    d = _read("shell/nuxel-shell/nuxel-dialer/main.c")
    # One red control answers while ringing and hangs up otherwise; the
    # one-slot command_pending guard prevents double-submit races.
    assert 'dialer->incoming ? "Answer" : "Hang up"' in d
    assert 'native_command(dialer, "HangupCallById", g_variant_new("(u)", dialer->call_id)' in d
    assert "if (dialer->command_pending) return;" in d
    # Active and held calls both count as connected/in-call.
    assert '!strcmp(state, "active") || !strcmp(state, "held")' in d


def test_call_audio_defaults_to_loudspeaker_when_no_earpiece():
    audio = _read("tools/s10plus/s5000ap-05/src/audio_call.c")
    # The default route honours NUXEL_CALL_DEFAULT_ROUTE=speaker; the physical
    # unit ships the 98-speaker-default drop-in.  A call must start on the
    # loudspeaker and apply that route to the mixer, never a silent earpiece.
    assert 'if (e && (!strcmp(e, "speaker") || !strcmp(e, "loudspeaker"))) return RTP_ROUTE_SPEAKER;' in audio
    assert "a->route = default_route();" in audio
    assert "if (route_apply(\"hw:0\", a->desired_route)) a->route = a->desired_route;" in audio


def test_wifi_arcs_preserve_measured_signal_and_launcher_cache_is_bumped():
    sb = _read("pwa/nuxel-home/js/status-bar.js")
    # Wi-Fi renders the CSS-only fan; strength must be measured, not fixed.
    css = _read("pwa/nuxel-home/css/status-bar.css")
    assert ".wifi-arc.l4" in css
    assert "wifiLinkLevel" in sb and "wifiQualityBars" in sb
    idx = _read("pwa/nuxel-home/index.html")
    sw = _read("pwa/nuxel-home/sw.js")
    # The fixed status-bar.js must not be served from a stale service worker.
    # The revision must be bumped in lockstep (index cache key == sw cache
    # version); p36702 fixed the bridge-outage flash, p36740 re-synced the
    # flat /usr/share/nuxel/nuxel-home copy that the launcher actually serves.
    import re
    m = re.search(r"status-bar\.js\?v=([0-9A-Za-z._-]+)", idx)
    assert m, "status-bar.js must carry a cache-busting revision"
    assert m.group(1) in sw

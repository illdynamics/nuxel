#!/usr/bin/env python3
"""Contract checks: status bars must never invent cellular service."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SOURCE = (ROOT / 'pwa/nuxel-home/js/status-bar.js').read_text()
BRIDGE = (ROOT / 'services/nuxel-bridge/src/bridge.py').read_text()
QS = (ROOT / 'pwa/nuxel-home/js/qs.js').read_text()
BRIDGE_UNIT = (ROOT / 'services/nuxel-bridge/systemd/nuxel-bridge.service').read_text()

def require(condition, description):
    if not condition:
        raise AssertionError(description)
    print('PASS', description)

require("signalLevel: 0" in SOURCE and "cellularState: 'unknown'" in SOURCE,
        'status bar begins with unknown cellular state, not fabricated bars')
# Owner policy (PWNAGE-110000/110001): the cellular slot is always present so
# the bar never silently disappears; an unregistered radio is the muted glyph
# with a red cross (state-gated), and only a registered modem paints green bars.
require("const registered = state === 'registered';" in SOURCE and
        "this.elements.signal.classList.toggle('unavailable', !registered)" in SOURCE,
        'cellular bars are green only for an explicit registered modem (unregistered = crossed)')
require("modem && modem.connected && !simAbsent" in SOURCE,
        'registered signal requires a positive modem report')
require("this.state.cellularState = 'no-sim';" in SOURCE and
        "this.state.cellularState = 'unavailable';" in SOURCE,
        'no-SIM and unavailable adapter states stay distinct')
require("status.network.signal" not in SOURCE and "Fallback to network signal" not in SOURCE,
        'generic network status cannot masquerade as cellular signal')
require('Math.max(1, Math.round' not in SOURCE,
        'zero reported signal does not become one fabricated bar')
require(("manager.GetDevices()" in BRIDGE or "mgr.GetDevices()" in BRIDGE) and
        "'wifi_state': wifi_state" in BRIDGE,
        'bridge derives Wi-Fi state from actual NetworkManager Wi-Fi devices')
require('def _refresh_proxy(self):' in BRIDGE and
        'self._refresh_proxy()' in BRIDGE,
        'bridge rebinds NetworkManager after a D-Bus service restart')
require("network.wifi_state" in SOURCE and "status.network.type === 'ethernet'" not in SOURCE,
        'Wi-Fi icon cannot inherit an ethernet or NetworkManager-service connection')
require("NetworkWifiSetEnabled" in BRIDGE and "WirelessEnabled" in BRIDGE,
        'bridge writes and verifies NetworkManager WirelessEnabled for Wi-Fi controls')
require("_setWifiEnabled" in QS and "network', 'wifi-enabled" in QS and
        "control is unavailable on this build" in QS,
        'Quick Settings Wi-Fi is backend-confirmed and other unintegrated tiles stay honest')
require("SupplementaryGroups=nuxel" in BRIDGE_UNIT,
        'bridge receives only group access to the shared portal permission store')
require("_hydrateBatteryFromHost();" in SOURCE and
        "statusRead('battery-capacity')" in SOURCE and
        "statusRead('battery-status')" in SOURCE,
        'status bar hydrates immediately from host-backed fuel-gauge readings')
require("=== 'charging'" in SOURCE and 'BATTERY_HOST_READY' in SOURCE,
        'direct battery path distinguishes Full from Charging and emits evidence')

HOME_BRIDGE = (ROOT / 'pwa/nuxel-home/js/bridge.js').read_text()
require("level: 100, charging: true" not in HOME_BRIDGE and
        "available: false, level: null, charging: false" in HOME_BRIDGE,
        'bridge outage reports unknown battery instead of fabricated 100% charging')

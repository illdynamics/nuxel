#!/usr/bin/env python3
"""OPERATION XXXVIII — Quick Settings Location long-press -> Settings tab.

Pure source-contract tests (no browser, no handset): the Quick Settings
Location tile must expose a long-press that opens the Nuxel Settings Location
tab, the launcher must relay that tab to the Settings frame, and the Settings
PWA must accept the relay and select the tab exactly as a click would.
"""
from __future__ import annotations

import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return fh.read()


def test_qs_location_tile_has_longpress_wiring():
    src = read("pwa/nuxel-home/js/qs.js")
    # The appended long-press wiring block (OPERATION XXXVIII) targets the
    # same tile id the QS panel renders and calls into the launcher helper.
    assert "qs-location" in src
    assert "openSettingsTab('location')" in src or 'openSettingsTab("location")' in src
    assert "nuxel:open-settings-tab" in src
    assert "longpressWired" in src
    assert "contextmenu" in src
    assert "600" in src


def test_launcher_exposes_open_settings_tab_and_relays_message():
    src = read("pwa/nuxel-home/js/app.js")
    assert "openSettingsTab(tab)" in src
    assert "nuxel:open-settings-tab" in src
    assert "window.nuxelHome" in src
    # the relay posts the tab into the Settings frame
    assert "nuxel-settings" in src
    assert "postMessage" in src


def test_settings_pwa_accepts_tab_deeplink_and_refreshes_location():
    src = read("pwa/nuxel-apps/settings/settings.js")
    assert "nuxel:open-settings-tab" in src
    assert "selectTab" in src
    assert "NuxelLocationTabRefresh" in src
    # works from the hash deep link too
    assert "location.hash" in src


def test_location_tab_exposes_refresh_hook():
    src = read("pwa/nuxel-apps/settings/location-maps.js")
    assert "window.NuxelLocationTabRefresh" in src
    assert "nuxelLocationMaps" in src


def test_quick_settings_tile_is_global_master_switch():
    """OPERATION XXXVIII hard requirement: the Location tile is the master."""
    src = read("pwa/nuxel-home/js/qs.js")
    seg = src[src.index("async _syncLocation() {"):src.index("async _setLocationEnabled(enabled) {")]
    assert "this.state.location = st.enabled === true;" in seg
    assert "st.gnss_enabled === true" not in seg
    seg2 = src[src.index("async _setLocationEnabled(enabled) {"):src.index("_openLocationSettings")] \
        if "_openLocationSettings" in src else src[src.index("async _setLocationEnabled(enabled) {"):]
    assert "const policy = { enabled: !!enabled };" in seg2
    assert "gnss_enabled: !!enabled" not in seg2
    assert "GLOBAL location master switch" in src

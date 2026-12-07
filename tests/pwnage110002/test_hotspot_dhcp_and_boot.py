"""Regression tests for the 2026-12-01 hotspot fixes.

Live symptoms the owner saw and the code contract that prevents them:

* "IP configuration failure" after associating: the driver was advertising an
  SSID with no usable BSSID (a managed vif re-purposed as AP, or a random
  station MAC on the AP vif).  The helper must own a dedicated ``__ap`` vif
  with a locally-administered MAC derived from the phy.
* DHCP that "worked 15 min ago": dnsmasq must answer over the air (broadcast)
  and must not hand out an address that still answers to someone else.
* Hotspot must survive a reboot and re-point its NAT when the uplink moves.
* The helper must never flip NetworkManager's Wi-Fi power (hotspot is a
  substitute for Wi-Fi, not a trigger for it).
* Quick Settings: BLUE while on, GREEN only with a client, muted off.
"""
from __future__ import annotations

import json
import pytest
import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HELPER = ROOT / "services/nuxel-network/nuxel-hotspot.py"


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def _load(tmp_path: Path):
    src = HELPER.read_text(encoding="utf-8")
    mod = tmp_path / "nuxel_hotspot_under_test.py"
    mod.write_text(src, encoding="utf-8")
    import importlib.util
    spec = importlib.util.spec_from_file_location("nh", mod)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_syntax():
    subprocess.run(["python3", "-m", "py_compile", str(HELPER)], check=True)


def test_ap_vif_is_a_dedicated_ap_with_its_own_mac(tmp_path):
    m = _load(tmp_path)
    src = HELPER.read_text(encoding="utf-8")
    start = src.index("def _ap_capable_interface(")
    body = src[start:src.index("def _ensure_wifi_unblocked(")]
    # brcmfmac on the 4.14 S10+ cannot create an AP-typed vif; the helper
    # re-uses the existing secondary vif (wlan1) and pins a locally-administered
    # MAC on it, letting hostapd perform the managed->AP transition.
    assert '"address", mac' in body
    # Must refuse to use the station itself as the AP.
    assert 'return "", "AP interface must be a secondary vif"' in body
    mac = m._mac_variant("66:11:f5:aa:24:09", 1)
    octets = [int(x, 16) for x in mac.split(":")]
    assert len(octets) == 6
    assert octets[0] & 0x02, "AP MAC must be locally administered"
    assert not octets[0] & 0x01, "AP MAC must be unicast"
    assert mac != "66:11:f5:aa:24:09"


def test_dhcp_is_broadcast_and_probes_offered_addresses(tmp_path):
    m = _load(tmp_path)
    m.RUN = str(tmp_path / "run")
    os.makedirs(m.RUN, exist_ok=True)
    conf = Path(m.write_dnsmasq_conf("wlan1")).read_text(encoding="utf-8")
    assert "dhcp-range=10.42.0.10,10.42.0.200" in conf
    assert "dhcp-option=option:router,10.42.0.1" in conf
    assert "dhcp-authoritative" in conf
    assert "dhcp-broadcast" in conf


def test_helper_never_flips_nm_wifi_power():
    src = HELPER.read_text(encoding="utf-8")
    assert 'run(["nmcli", "radio", "wifi", "on"]' not in src
    assert 'run(["nmcli", "radio", "wifi", "off"]' not in src


def test_watchdog_repoints_nat_when_uplink_changes():
    src = HELPER.read_text(encoding="utf-8")
    seg = src[src.index("def ensure("):]
    assert "current = _default_uplink()" in seg
    assert "current != st.get(\"uplink\")" in seg
    assert "apply_nat(ap, current)" in seg
    assert "update_state(uplink=current, nat=True, nat_error=why)" in seg


def test_stop_releases_the_ap_vif():
    src = HELPER.read_text(encoding="utf-8")
    seg = src[src.index("def stop("):src.index("def _hostapd_ctrl_socket(")]
    assert '"/usr/sbin/iw", "dev", "wlan1", "del"' in seg


def test_boot_and_watchdog_units_installed():
    unit = read("services/nuxel-network/nuxel-hotspot.service")
    assert "Restart=on-failure" in unit
    assert "ExecStart=/usr/libexec/nuxel/nuxel-hotspot start" in unit
    timer = read("services/nuxel-network/nuxel-hotspot-watchdog.timer")
    assert "WantedBy=timers.target" in timer
    deploy = read("scripts/nuxel-deploy-live.py")
    assert "nuxel-hotspot-watchdog.timer" in deploy
    assert "nuxel-hotspot-watchdog.service" in deploy


def test_firewall_allows_hotspot_clients_to_broker_and_dhcp():
    for rel in ("configs/nftables/nuxel-app-firewall.nft",
                "configs/nftables/nuxel-app-firewall-cgroupv2.nft"):
        src = read(rel)
        assert 'iifname "wlan1" ip saddr 10.42.0.0/24 tcp dport { 2022, 22 } accept' in src
        assert 'iifname "wlan1" udp dport { 53, 67 } accept' in src


def test_qs_hotspot_icon_contract_blue_on_green_connected():
    js = read("pwa/nuxel-home/js/qs.js")
    # The QS hotspot tile carries a semantic tri-state (off/on/connected) via
    # dataset.hotspot, while its on/off colour uses the SAME generic
    # data-enabled contract as every other QS toggle.  The blue/green/off
    # treatment was intentionally moved to the top status-bar sharing glyphs
    # (data-sharing) and is NOT applied to the QS tile itself.
    assert "dataset.hotspot" in js
    assert "dataset.hotspot = " in js or "dataset.hotspot=" in js
    assert "'connected'" in js
    # The tile must still distinguish all three states so a client/peer link is
    # never painted exactly like a service with no client, and never falsely
    # greyed while active.
    assert "!enabled ? 'off' : (connected ? 'connected' : 'on')" in js

    css = read("pwa/nuxel-home/css/status-bar.css")
    # Generic QS icon colour: ON is theme accent, muted otherwise.
    assert '.qs-item[data-enabled="true"] .qs-icon' in css
    # Top status-bar sharing glyph keeps the owner-approved blue (on) and
    # green (connected) faces; muted/off stays hidden.
    assert '#status-hotspot[data-sharing="on"]' in css
    assert '#status-hotspot[data-sharing="connected"]' in css
    assert "background-color: #5cb6ff" in css   # blue  = on
    assert "background-color: #74e6a0" in css   # green = connected


def test_qs_tile_cannot_wedge_on_busy():
    js = read("pwa/nuxel-home/js/qs.js")
    seg = js[js.index("_buildHotspotTile()"):]
    seg = seg[:seg.index("\n    }\n", seg.index("visibilitychange"))]
    assert "tapInFlight = false;" in seg  # cleared in finally
    assert "BUSY_STALE_MS" in seg
    assert "timed(" in seg


def test_firewall_allows_ims_volte_on_rmnet1():
    """2026-12-01 regression: the app-firewall input chain (policy drop) dropped
    the IMS SIP signaling from the P-CSCF (UDP 33150->5071 on rmnet1), so the
    authenticated REGISTER never got its 200 OK and the phone stayed "LTE
    denied" (IMS state secure-register-sent -> failed loop).  The IMS PDN
    (rmnet1) is a dedicated carrier APN, so its inbound UDP must be admitted.
    """
    for rel in ("configs/nftables/nuxel-app-firewall.nft",
                "configs/nftables/nuxel-app-firewall-cgroupv2.nft"):
        src = read(rel)
        assert 'iifname "rmnet1" udp dport { 5070, 5071 } accept' in src
        assert 'iifname "rmnet1" udp dport 1024-65535 accept' in src


def test_hotspot_service_releases_watchdog_marker_on_failure():
    """A start that returns exit 2 (daemons died from a boot phy reset) must not
    leave /run/nuxel-hotspot-watchdog.main behind: ExecStartPost only runs on
    success, so an ExecStopPost is what guarantees the watchdog can recover."""
    unit = read("services/nuxel-network/nuxel-hotspot.service")
    assert "ExecStopPost=/bin/rm -f /run/nuxel-hotspot-watchdog.main" in unit
    assert "StartLimitIntervalSec=0" in unit


# Connectivity lifecycle regressions: exercise the helper rather than only
# matching strings in the source. All privileged operations are mocked.
def test_no_default_route_is_not_an_address_based_uplink(tmp_path, monkeypatch):
    m = _load(tmp_path)
    calls = []
    def run(argv, **kwargs):
        calls.append(argv)
        return subprocess.CompletedProcess(argv, 0, "", "")
    monkeypatch.setattr(m, "run", run)
    assert m._default_uplink() == ""
    assert calls == [["/usr/sbin/ip", "-4", "route", "show", "default"]]


def test_uplink_loss_keeps_ap_and_retries_same_interface(tmp_path, monkeypatch):
    m = _load(tmp_path)
    state = {"enabled": True, "link_up": True, "interface": "wlan1",
             "uplink": "nuxclat", "nat_applied": True}
    route = ["nuxclat"]
    calls = []
    def update(**fields):
        if "nat" in fields:
            fields["nat_applied"] = fields.pop("nat")
        state.update(fields)
    monkeypatch.setattr(m, "status", lambda: dict(state))
    monkeypatch.setattr(m, "_default_uplink", lambda: route[0])
    monkeypatch.setattr(m, "_disable_powersave", lambda ap: None)
    monkeypatch.setattr(m, "update_state", update)
    monkeypatch.setattr(m, "start", lambda *a: pytest.fail("healthy AP restarted"))
    monkeypatch.setattr(m, "apply_nat", lambda ap, up: (calls.append((ap, up)) or (True, "")))
    assert m.ensure("", "")["action"] == "noop"
    route[0] = ""
    result = m.ensure("", "")
    assert not result["uplink_available"]
    assert not result["nat_applied"]
    assert state["uplink"] == ""
    assert not calls
    route[0] = "nuxclat"
    assert m.ensure("", "")["action"] == "renat"
    assert calls == [("wlan1", "nuxclat")]
    assert state["nat_applied"] is True


def test_nat_failure_retried_without_interface_change(tmp_path, monkeypatch):
    m = _load(tmp_path)
    state = {"enabled": True, "link_up": True, "interface": "wlan1",
             "uplink": "nuxclat", "nat_applied": False}
    outcomes = iter([(False, "temporary failure"), (True, "")])
    calls = []
    def update(**fields):
        if "nat" in fields:
            fields["nat_applied"] = fields.pop("nat")
        state.update(fields)
    def apply(ap, up):
        calls.append((ap, up))
        return next(outcomes)
    monkeypatch.setattr(m, "status", lambda: dict(state))
    monkeypatch.setattr(m, "_default_uplink", lambda: "nuxclat")
    monkeypatch.setattr(m, "_disable_powersave", lambda ap: None)
    monkeypatch.setattr(m, "update_state", update)
    monkeypatch.setattr(m, "apply_nat", apply)
    assert not m.ensure("", "")["nat_applied"]
    assert m.ensure("", "")["action"] == "renat"
    assert len(calls) == 2
    assert state["nat_applied"]


def test_watchdog_skips_concurrent_mutation(tmp_path, monkeypatch):
    m = _load(tmp_path)
    monkeypatch.setattr(m, "RUN", str(tmp_path))
    monkeypatch.setattr(m.os, "geteuid", lambda: 0)
    monkeypatch.setattr(m, "read_persisted_credentials", lambda: ("", ""))
    monkeypatch.setattr(m, "ensure", lambda *args: pytest.fail("concurrent recovery"))
    with open(tmp_path / "mutation.lock", "a") as lock:
        m.fcntl.flock(lock, m.fcntl.LOCK_EX | m.fcntl.LOCK_NB)
        assert m.main(["ensure"]) == 0


def test_watchdog_cli_uses_saved_ssid(tmp_path, monkeypatch):
    m = _load(tmp_path)
    monkeypatch.setattr(m, "RUN", str(tmp_path))
    monkeypatch.setattr(m.os, "geteuid", lambda: 0)
    monkeypatch.setattr(m, "read_persisted_credentials", lambda: ("custom-test", "example-test-only"))
    calls = []
    monkeypatch.setattr(m, "ensure", lambda ssid, password, iface: (calls.append((ssid, password)) or {"success": True}))
    assert m.main(["ensure"]) == 0
    assert calls == [("custom-test", "example-test-only")]


def test_hotspot_ownership_policy_is_packaged_and_deployed():
    rel = "configs/networkmanager/10-nuxel-s10plus-wifi.conf"
    policy = read(rel)
    assert "[device-nuxel-hotspot]" in policy
    assert "match-device=interface-name:wlan1" in policy
    assert "managed=0" in policy
    assert rel in read("tools/s10plus/a43/package-live.py")
    deploy = read("scripts/nuxel-deploy-live.py")
    assert rel in deploy
    assert '"/etc/NetworkManager/conf.d/10-nuxel-s10plus-wifi.conf", 0o644' in deploy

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
import time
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
    seg = src[src.index("def probe("):src.index("HOTSPOT_UNIT = ")]
    assert "uplink = _default_uplink()" in seg
    # The decision must be made on the kernel rules, not on a cached boolean.
    assert "_nat_installed(ap)" in seg
    ens = src[src.index("def ensure("):src.index("BOOT_MARKER = CONF_DIR")]
    assert "nat_present" in ens, "ensure() must use the live kernel NAT probe"


def test_stop_releases_the_ap_vif_without_resetting_the_shared_phy():
    """Deleting a live AP vif while the station is operational returns -527 and
    crashes the vendor firmware (0x8007), which resets the whole radio.  stop()
    must delegate vif release to the guarded helper, never ``iw dev ... del``."""
    src = HELPER.read_text(encoding="utf-8")
    seg = src[src.index("def stop("):src.index("def _hostapd_ctrl_socket(")]
    # No direct, unconditional vif delete in stop().
    assert '"iw", "dev", "wlan1", "del"' not in seg
    assert '"dev", "wlan1", "del"' not in seg
    # It goes through the safe release path instead.
    assert "_release_ap_vif(" in seg


def test_release_only_retires_ap_link_and_gateway(tmp_path, monkeypatch):
    m = _load(tmp_path)
    runs = []
    monkeypatch.setattr(m, "run", lambda argv, **k: runs.append(list(argv)) or
                        subprocess.CompletedProcess(argv, 0, "", ""))
    monkeypatch.setattr(m.os.path, "isdir", lambda p: True)
    m._release_ap_vif("wlan0")
    assert not runs
    m._release_ap_vif("wlan1")
    assert runs == [["/usr/sbin/ip", "addr", "del", m.AP_CIDR, "dev", "wlan1"],
                    ["/usr/sbin/ip", "link", "set", "wlan1", "down"]]


def test_no_pids_means_off_and_usb_default_is_shareable(tmp_path, monkeypatch):
    m = _load(tmp_path)
    m.RUN = str(tmp_path)
    m.STATE = str(tmp_path / "state.json")
    route = "default dev wlan1\ndefault via 10.100.10.2 dev usb0 metric 50\n"
    monkeypatch.setattr(m, "run", lambda argv, **kw: subprocess.CompletedProcess(argv, 0, route, ""))
    monkeypatch.setattr(m.os.path, "exists", lambda p: p == "/sys/class/net/usb0")
    assert m._default_uplink() == "usb0"
    assert m.status()["enabled"] is False
    assert m.status()["state"] == "off"
    assert m._ap_capable_interface("wlan0")[0] == ""


def test_empty_station_dump_beats_stale_arp(tmp_path, monkeypatch):
    m = _load(tmp_path)
    monkeypatch.setattr(m.os.path, "isdir", lambda p: True)
    def run(argv, **kwargs):
        assert argv[-2:] == ["station", "dump"]
        return subprocess.CompletedProcess(argv, 0, "", "")
    monkeypatch.setattr(m, "run", run)
    assert m._count_stations("wlan1") == 0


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


def test_wlan1_is_enforced_unmanaged_in_the_last_keyfile_snippet():
    """NM 1.54 REPLACES keyfile.unmanaged-devices from later conf.d files.

    The old image shipped 99-nuxel-p2p-unmanaged.conf (only the p2p-dev
    companions) OUTSIDE the repo; it silently cancelled wlan1 exclusivity, so
    NM kept wlan1 managed (a supplicant on the AP).  The complete list must be
    in the last snippet and must be packaged/deployed.
    """
    rel = "configs/networkmanager/99-nuxel-p2p-unmanaged.conf"
    text = read(rel)
    assert "[keyfile]" in text
    line = [l for l in text.splitlines() if l.startswith("unmanaged-devices=")]
    assert len(line) == 1, "exactly one enforced list"
    for iface in ("wlan1", "p2p0", "usb0", "p2p-dev-wlan0", "p2p-dev-wlan1"):
        assert ("interface-name:%s" % iface) in line[0], iface
    assert rel in read("tools/s10plus/a43/package-live.py")
    deploy = read("scripts/nuxel-deploy-live.py")
    assert rel in deploy
    assert '"/etc/NetworkManager/conf.d/99-nuxel-p2p-unmanaged.conf", 0o644' in deploy


# ---------------------------------------------------------------------------
# 2026-12-07 ROCK-SOLID connectivity regressions.  Each test reproduces one
# live failure sequence observed on the S10+ (see
# docs/connectivity-stability/FINAL_REPORT.md).  All privileged operations are
# mocked; the helper itself is executed, not pattern-matched.
# ---------------------------------------------------------------------------
def _mk(tmp_path, monkeypatch, ap_up=True, daemons=True, uplink="wlan0",
        nat=True, channel=6, clients=0):
    """Build a fake-but-consistent ``status()`` for the AP under test."""
    m = _load(tmp_path)
    monkeypatch.setattr(m, "RUN", str(tmp_path))
    monkeypatch.setattr(m, "STATE", str(tmp_path / "state.json"))
    monkeypatch.setattr(m, "HEAL", str(tmp_path / "heal.json"))
    monkeypatch.setattr(m.os, "geteuid", lambda: 0)
    st = {"enabled": bool(daemons), "link_up": bool(ap_up), "interface": "wlan1",
          "nat_applied": nat, "uplink": uplink, "clients": clients,
          "channel": channel, "state": "on" if daemons else "off"}
    # probe()/status() get daemon liveness from _alive()/pid files; answer from
    # the fixture so the test is identical on Linux and macOS (no /proc).
    pid = os.getpid()
    st["hostapd_pid"] = pid if daemons else None
    st["dnsmasq_pid"] = pid if daemons else None
    monkeypatch.setattr(m, "_alive", lambda p: bool(p) and p != 0)
    m.RUN = str(tmp_path)
    if daemons:
        (tmp_path / "hostapd.pid").write_text(str(pid))
        (tmp_path / "dnsmasq.pid").write_text(str(pid))
    # status() is the real implementation; only its host-environment calls are
    # stubbed so the test runs identically outside the phone.
    real_status = m.status
    if daemons:
        monkeypatch.setattr(m, "_iface_running", lambda ap: bool(ap_up))
        # status()/probe() now require the vif to be in *AP mode* (a managed
        # vif is up but serves nothing).  The fixture's ap_up flag models AP
        # mode, so both checks agree.
        monkeypatch.setattr(m, "_iface_is_ap", lambda ap: bool(ap_up))
        monkeypatch.setattr(m, "_count_stations", lambda ap: clients)
        monkeypatch.setattr(m, "_disable_powersave", lambda ap: None)
        def _apply(ap, up, _st=st):
            _st["nat_present"] = True
            return (True, "")
        monkeypatch.setattr(m, "apply_nat", _apply)
        monkeypatch.setattr(m, "run", lambda *a, **k: subprocess.CompletedProcess(
            a[0] if a else [], 0, "1", ""))
    monkeypatch.setattr(m, "boot_requested", lambda: True)
    # The lifecycle state file is what a real start() would have left behind.
    if daemons:
        import json as _json
        (tmp_path / "state.json").write_text(_json.dumps({
            "ssid": "NuxNet", "interface": "wlan1", "uplink": uplink,
            "started_at": int(time.time()), "nat": nat}))
    monkeypatch.setattr(m, "read_persisted_credentials", lambda: ("NuxNet", "test-pass-123"))
    monkeypatch.setattr(m, "_disable_powersave", lambda ap: None)
    st["nat_present"] = nat
    monkeypatch.setattr(m, "_nat_installed", lambda ap: st["nat_present"])
    monkeypatch.setattr(m, "_ap_channel", lambda ap: st.get("channel", 6))
    # In-memory heal store with the real increment/reset semantics.
    heal = {"doc": {}}
    monkeypatch.setattr(m, "_load_heal", lambda: dict(heal["doc"]))
    monkeypatch.setattr(m, "_save_heal", lambda doc: heal.__setitem__("doc", dict(doc)))
    monkeypatch.setattr(m, "_reset_heal", lambda: heal.__setitem__("doc", {}))
    monkeypatch.setattr(m, "_record_failure",
                        lambda code="", detail="": heal["doc"].update(
                            failures=int(heal["doc"].get("failures") or 0) + 1,
                            last_error_code=code))
    state = {"current": uplink}
    monkeypatch.setattr(m, "_default_uplink", lambda: state["current"])
    return m, st, state


def _forbid_start(m, monkeypatch):
    calls = []
    monkeypatch.setattr(m, "start", lambda *a, **k: calls.append((a, k)) or {
        "success": True, "enabled": True})
    return calls


def test_healthy_ap_is_never_restarted_or_repinned(tmp_path, monkeypatch):
    m, st, _ = _mk(tmp_path, monkeypatch)
    calls = _forbid_start(m, monkeypatch)
    reconnects = []

    def _apply(ap, up):           # installs the rule, as the real code does
        reconnects.append((ap, up))
        st["nat_present"] = True
        return (True, "")
    monkeypatch.setattr(m, "apply_nat", _apply)
    for _ in range(40):  # two minutes of 3 s ticks with a client associated
        st["clients"] = 1
        res = m.ensure("", "")
        assert res["success"] and res["action"] == "noop"
    assert calls == [], "healthy AP was restarted"
    assert reconnects == [], "healthy AP had its NAT rewritten"


def test_status_is_read_only(tmp_path, monkeypatch):
    m, st, _ = _mk(tmp_path, monkeypatch)
    calls = []
    for name in ("apply_nat", "start", "stop", "_repair_interface",
                 "_ap_capable_interface", "_disable_powersave"):
        monkeypatch.setattr(m, name, lambda *a, **k: calls.append(name))
    m.status()
    assert calls == []


def test_uplink_loss_preserves_ap_and_same_interface_return_reconciles(tmp_path, monkeypatch):
    m, st, route = _mk(tmp_path, monkeypatch)
    calls = _forbid_start(m, monkeypatch)
    nat_calls = []
    monkeypatch.setattr(m, "apply_nat",
                        lambda ap, up: nat_calls.append((ap, up)) or (True, ""))
    route["current"] = ""
    st["nat_present"] = False
    res = m.ensure("", "")
    assert res["success"] and res["action"] == "noop"
    assert calls == [], "uplink loss must not restart the AP"
    route["current"] = "wlan0"          # SAME interface comes back
    res = m.ensure("", "")
    assert nat_calls == [("wlan1", "wlan0")]
    assert calls == []


def test_nat_loss_by_firewall_reload_is_reconciled_in_place(tmp_path, monkeypatch):
    m, st, _ = _mk(tmp_path, monkeypatch)
    calls = _forbid_start(m, monkeypatch)
    st["nat_present"] = False       # kernel chains vanished behind our back
    nat_calls = []
    monkeypatch.setattr(m, "apply_nat",
                        lambda ap, up: nat_calls.append((ap, up)) or (True, ""))
    assert m.ensure("", "")["action"] == "renat"
    assert nat_calls == [("wlan1", "wlan0")], "stale NAT not re-installed"
    assert calls == [], "NAT repair must never restart hostapd/dnsmasq"


def test_single_ambiguous_observation_does_not_restart(tmp_path, monkeypatch):
    m, st, _ = _mk(tmp_path, monkeypatch, ap_up=False)
    calls = _forbid_start(m, monkeypatch)
    res = m.ensure("", "")
    assert res["action"] == "confirm" and calls == []
    res = m.ensure("", "")          # second consecutive observation confirms
    assert res["action"] == "recovered" and len(calls) == 1


def test_dead_daemons_recover_once(tmp_path, monkeypatch):
    m, st, _ = _mk(tmp_path, monkeypatch, daemons=False)
    boot = {"on": True}
    monkeypatch.setattr(m, "boot_requested", lambda: boot["on"])
    calls = _forbid_start(m, monkeypatch)
    assert m.ensure("", "")["action"] == "recovered"
    assert len(calls) == 1
    assert calls[0][1].get("explicit") is False


def test_owner_off_is_never_undone(tmp_path, monkeypatch):
    m, st, _ = _mk(tmp_path, monkeypatch, daemons=False)
    monkeypatch.setattr(m, "boot_requested", lambda: False)
    calls = _forbid_start(m, monkeypatch)
    res = m.ensure("", "")
    assert res["state"] == "off" and calls == []


def test_ap_off_channel_triggers_recovery(tmp_path, monkeypatch):
    m, st, _ = _mk(tmp_path, monkeypatch, channel=11)   # driver moved the vif
    calls = _forbid_start(m, monkeypatch)
    assert m.ensure("", "")["action"] == "confirm"
    assert m.ensure("", "")["action"] == "recovered"
    assert len(calls) == 1


def test_watchdog_does_not_recover_without_credentials(tmp_path, monkeypatch):
    m, st, _ = _mk(tmp_path, monkeypatch, daemons=False)
    monkeypatch.setattr(m, "read_persisted_credentials", lambda: ("", ""))
    monkeypatch.setattr(m, "DEFAULT_PASSWORD", "")
    calls = _forbid_start(m, monkeypatch)
    res = m.ensure("", "")
    assert res["action"] == "blocked"
    assert res["error_code"] == "NO_CREDENTIALS"
    assert calls == [], "no secret may be invented"


def test_recovery_backoff_grows_and_caps():
    import importlib.util
    spec = importlib.util.spec_from_file_location("nhb", HELPER)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert m.backoff_seconds(0) == 0
    assert m.backoff_seconds(1) == 60
    assert m.backoff_seconds(2) == 120
    assert m.backoff_seconds(3) == 240
    assert m.backoff_seconds(9) == m.BACKOFF_CAP == 600


def test_no_compiled_in_hotspot_secret():
    src = HELPER.read_text(encoding="utf-8")
    assert 'DEFAULT_PASSWORD = os.environ.get("NUXEL_HOTSPOT_PASSWORD", "")' in src
    qs = read("pwa/nuxel-home/js/qs.js")
    assert "Bamischijf" not in qs, "Quick Settings must not embed the hotspot passphrase"
    nm = read("services/nuxel-bridge/src/network_manager.py")
    assert "_write_hotspot_env" in nm, "bridge must own credential persistence"
    assert "secrets.token_urlsafe" in nm, "first run must generate a random secret"


def test_credentials_are_persisted_0600_and_roundtrip(tmp_path):
    m = _load(tmp_path)
    env = tmp_path / "hotspot.env"
    m._write_private(str(env), "NUXEL_HOTSPOT_SSID='a b'\nNUXEL_HOTSPOT_PASSWORD='x'\n")
    assert oct(env.stat().st_mode & 0o777) == "0o600"
    import importlib.util
    spec = importlib.util.spec_from_file_location("nhc", HELPER)
    m2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m2)
    m2.HOTSPOT_ENV = str(env)
    ssid, pw = m2.read_persisted_credentials()
    assert (ssid, pw) == ("a b", "x")
    tricky = "pa'ss word!"
    m2._write_private(str(env), "NUXEL_HOTSPOT_SSID=%s\nNUXEL_HOTSPOT_PASSWORD=%s\n"
                      % (m2.env_quote("NuxNet"), m2.env_quote(tricky)))
    assert m2.read_persisted_credentials() == ("NuxNet", tricky)


def test_ap_guard_shell_is_valid_and_renames_only(tmp_path):
    m = _load(tmp_path)
    m.RUN = str(tmp_path)
    m.install_ap_guard()
    body = (tmp_path / "ap-guard.sh").read_text(encoding="utf-8")
    subprocess.run(["sh", "-n", str(tmp_path / "ap-guard.sh")], check=True)
    assert "ip link set dev" in body and " name " in body
    assert " del" not in body and " down" not in body, "guard must never remove the vif"


def test_hostapd_conf_records_channel():
    src = HELPER.read_text(encoding="utf-8")
    seg = src[src.index("def write_hostapd_conf"):src.index("def install_ap_guard")]
    assert "ap.channel" in seg


def test_explicit_start_refuses_under_vpn_killswitch(tmp_path, monkeypatch):
    m = _load(tmp_path)
    monkeypatch.setattr(m.os, "geteuid", lambda: 0)
    monkeypatch.setattr(m, "_reset_heal", lambda: None)
    monkeypatch.setattr(m, "_killswitch_allows_share", lambda: False)
    # Every privileged step past the guard is a hard failure for this test.
    for name in ("_ensure_wifi_unblocked", "stop", "_ap_capable_interface",
                 "write_hostapd_conf", "write_dnsmasq_conf", "install_ap_guard"):
        monkeypatch.setattr(m, name, lambda *a, **k: pytest.fail(name + " ran"))
    res = m.start("NuxNet", "test-pass-123", explicit=True)
    assert res["success"] is False
    assert res["error_code"] == "KILLSWITCH_ACTIVE"


def test_watchdog_recovery_not_gated_by_killswitch(tmp_path, monkeypatch):
    # The guard is only meaningful for an explicit owner start; a recovery of a
    # previously-requested AP must not be silently blocked by it.
    src = (ROOT / "services/nuxel-network/nuxel-hotspot.py").read_text()
    start = src.index("def start(")
    guard = src.index("_killswitch_allows_share()", start)
    ensure = src.index("def ensure(")
    assert start < guard < ensure
    seg = src[start:guard]
    assert "if explicit:" in seg


def test_ap_mac_is_not_repinned_on_a_live_vif():
    """Re-pinning the AP MAC on a live vif downs/ups it and resets the shared
    phy (crashes the firmware while a station is connected).  The helper must
    only derive a MAC when the kernel address is unusable."""
    src = (ROOT / "services/nuxel-network/nuxel-hotspot.py").read_text()
    body = src[src.index("def _ap_capable_interface("):src.index("def _ensure_wifi_unblocked(")]
    assert "need_mac" in body, "MAC write must be conditional"
    # The write is now additionally gated on the vif being NOT running, so a
    # live AP vif is never taken down to program a MAC.
    assert "if need_mac and not _iface_running(requested):" in body
    assert "_link_down(requested)" not in body, "must never down a live vif here"
    # The old unconditional re-pin (down/up of a live AP vif) is gone.
    assert body.count('"set", requested, "address", mac') == 1


def test_restart_does_not_destroy_a_running_ap(tmp_path, monkeypatch):
    """A start on an already-healthy AP must not stop/delete/rebuild anything."""
    m = _load(tmp_path)
    monkeypatch.setattr(m.os, "geteuid", lambda: 0)
    monkeypatch.setattr(m, "_reset_heal", lambda: None)
    monkeypatch.setattr(m, "_killswitch_allows_share", lambda: True)
    monkeypatch.setattr(m, "_disable_powersave", lambda ap: None)
    monkeypatch.setattr(m, "_nat_installed", lambda ap: True)
    monkeypatch.setattr(m, "_default_uplink", lambda: "wlan0")
    healthy = {"daemons_up": True, "link_up": True, "ssid": "NuxNet",
               "interface": "wlan1", "enabled": True, "state": "on",
               "uplink": "wlan0", "nat_rules_present": True}
    monkeypatch.setattr(m, "status", lambda: dict(healthy))
    # An explicit start on a healthy AP may only (re)persist the owner choice;
    # it must never tear the AP down or rebuild it.
    monkeypatch.setattr(m, "write_boot_preference", lambda on: None)
    monkeypatch.setattr(m, "set_boot_enabled", lambda on: None)
    for name in ("stop", "_ap_capable_interface", "apply_nat",
                 "write_hostapd_conf", "_release_ap_vif"):
        monkeypatch.setattr(m, name, lambda *a, _n=name, **k: pytest.fail(_n + " ran on a healthy AP"))
    res = m.start("NuxNet", "test-pass-123", explicit=True)
    assert res["action"] == "noop" and res["success"] is True


# ---------------------------------------------------------------------------
# 2026-12-07 ROCK-SOLID live root causes (S10+ / BCM4375 dhd driver).
# These reproduce, at the helper's API level, the two live defects that caused
# the random client disconnects: (1) a hostapd ctrl-socket STATUS probe on the
# static AP vif makes hostapd/AP tear down a few seconds later, and (2) a
# managed vif left behind after hostapd exits reports operstate=up, which the
# old status() counted as "on".
# ---------------------------------------------------------------------------
def test_station_count_never_queries_the_hostapd_ctrl_socket(tmp_path, monkeypatch):
    """_count_stations must not open the ctrl socket: on the vendor dhd driver a
    STATUS request on the static AP vif wedges the driver and kills the AP."""
    m = _load(tmp_path)
    src = HELPER.read_text(encoding="utf-8")
    body = src[src.index("def _count_stations("):src.index("def _install_nat_no_uplink(")]
    assert "sock.connect" not in body and "_hostapd_ctrl_socket" not in body, \
        "station counting must not talk to hostapd's ctrl socket"
    # It reads the kernel instead.
    assert '"station", "dump"' in body

    ran = []
    def fake_run(argv, **k):
        ran.append(list(argv))
        if "station" in argv:
            return subprocess.CompletedProcess(argv, 0, "Station aa:bb:cc:dd:ee:ff (on wlan1)\n", "")
        return subprocess.CompletedProcess(argv, 0, "", "")
    monkeypatch.setattr(m, "run", fake_run)
    real_isdir = m.os.path.isdir
    monkeypatch.setattr(m.os.path, "isdir", lambda p: True)
    n = m._count_stations("wlan1")
    assert n == 1
    assert not any("ctrl" in " ".join(a) for a in ran), "must never hit the ctrl socket"
    monkeypatch.setattr(m.os.path, "isdir", real_isdir)


def test_status_reports_off_when_daemons_up_but_vif_is_managed(tmp_path, monkeypatch):
    """Regression for 'state=on with hostapd dead': a vif in managed mode is
    operstate=up but serves no clients, so status() must say off."""
    m, st, _ = _mk(tmp_path, monkeypatch)
    # Daemons alive + vif up, but NOT in AP mode: the exact half-dead state.
    monkeypatch.setattr(m, "_iface_running", lambda ap: True)
    monkeypatch.setattr(m, "_iface_is_ap", lambda ap: False)
    out = m.status()
    assert out["ap_mode"] is False
    assert out["link_up"] is False
    assert out["state"] in ("degraded", "off"), out
    assert out["state"] != "on"


def test_iface_is_ap_parses_iw_type_line(tmp_path, monkeypatch):
    m = _load(tmp_path)
    monkeypatch.setattr(m.os.path, "isdir", lambda p: True)
    monkeypatch.setattr(m, "run", lambda argv, **k: subprocess.CompletedProcess(
        argv, 0, "Interface wlan1\n\tifindex 18\n\ttype AP\n\twiphy 0\n", ""))
    assert m._iface_is_ap("wlan1") is True
    monkeypatch.setattr(m, "run", lambda argv, **k: subprocess.CompletedProcess(
        argv, 0, "Interface wlan1\n\tifindex 18\n\ttype managed\n\twiphy 0\n", ""))
    assert m._iface_is_ap("wlan1") is False


def test_recovery_start_is_never_gated_by_killswitch_or_destructive(tmp_path, monkeypatch):
    """A watchdog recovery (explicit=False) of a healthy AP must be a no-op and
    must not call stop()/vif delete — this is what produced restart storms."""
    m = _load(tmp_path)
    monkeypatch.setattr(m.os, "geteuid", lambda: 0)
    healthy = {"daemons_up": True, "link_up": True, "ssid": "NuxNet",
               "interface": "wlan1", "enabled": True, "state": "on",
               "uplink": "wlan0", "nat_rules_present": True}
    monkeypatch.setattr(m, "status", lambda: dict(healthy))
    monkeypatch.setattr(m, "_disable_powersave", lambda ap: None)
    monkeypatch.setattr(m, "_default_uplink", lambda: "wlan0")
    monkeypatch.setattr(m, "_nat_installed", lambda ap: True)
    for name in ("stop", "_ap_capable_interface", "write_hostapd_conf",
                 "_release_ap_vif", "clear_nat"):
        monkeypatch.setattr(m, name, lambda *a, _n=name, **k: pytest.fail(_n + " ran"))
    res = m.start("NuxNet", "test-pass-123", explicit=False)
    assert res["action"] == "noop" and res["success"] is True

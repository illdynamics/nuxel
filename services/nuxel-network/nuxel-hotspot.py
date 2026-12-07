#!/usr/bin/python3
"""Nuxel Wi-Fi hotspot (hostapd + dnsmasq + scoped nftables NAT).

Why this exists
---------------
The NetworkManager/nmcli hotpot path cannot work on this image: there is no
udev daemon, so NetworkManager never enumerates the Broadcom phy as a managed
Wi-Fi device, and `nmcli device wifi hotspot` therefore always fails.  The
vendor driver *does* advertise AP mode (it permits up to two AP interfaces on
two channels), so the phone can host an AP directly.

Design
------
* A SECOND vif of the same phy (`wlan1`) is dedicated to the AP.  The uplink
  stays on `wlan0`, so the AP does not disturb the owner's Wi-Fi connection.
* hostapd owns the 802.11 side.  dnsmasq serves DHCP + DNS on the AP interface
  only (bind-interfaces, interface=<ap>).  Neither daemon is left running when
  the hotspot is off.
* NAT is a DEDICATED nftables table `inet nuxel_hotspot`, forward hook at
  priority -50 (after the app firewall's -100 drop), masquerade scoped to the
  AP subnet and the chosen uplink.  It never flushes the global ruleset and
  never touches `nuxel_app_firewall`, `nuxel_console_guard`, `nuxel_tether` or
  the VPN kill switch.
* Everything is idempotent; `stop` always removes hostapd, dnsmasq, the table
  and the AP address, even if a previous start was interrupted.
* IPv6 is not shared and no RA is advertised.

Control surface (root only):
    nuxel-hotspot start --ssid NAME --password PASS [--interface wlan1]
    nuxel-hotspot status
    nuxel-hotspot stop
The same logic is callable from the bridge through network_manager.hotspot_*.
"""
from __future__ import annotations

import argparse
import fcntl
import glob
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time

AP_SUBNET = "10.42.0.0/24"
AP_ADDRESS = "10.42.0.1"
AP_CIDR = AP_ADDRESS + "/24"
AP_CHANNEL = os.environ.get("NUXEL_HOTSPOT_CHANNEL", "6")
AP_COUNTRY = os.environ.get("NUXEL_HOTSPOT_COUNTRY", "NL")
TABLE = "nuxel_hotspot"
RUN = "/run/nuxel-hotspot"
# The directory the AP vif lives in is normally provided by the kernel.  On
# this image the hotspot is started directly (no udev), so recreate a missing
# /run/net right away: a disappeared vif otherwise makes the helper try to
# re-add it to the station phy and hostapd ends up with no AP at all.
NET_RUN = "/run/net"
CONF_DIR = "/etc/nuxel/hotspot"
STATE = RUN + "/state.json"
SSID_RE = re.compile(r"^[ -~]{1,32}$")
PSK_RE = re.compile(r"^[ -~]{8,63}$")
IFACE_RE = re.compile(r"^[A-Za-z0-9_.-]{1,15}$")
# Owner defaults.  Needed because this image has no udev, so nothing
# else unblocks the Wi-Fi radio at boot and the AP never comes up.
DEFAULT_SSID = os.environ.get("NUXEL_HOTSPOT_SSID", "NuxNet")
DEFAULT_PASSWORD = os.environ.get("NUXEL_HOTSPOT_PASSWORD", "Bamischijf666!")


def log(msg: str) -> None:
    print("nuxel-hotspot: %s" % msg, file=sys.stderr, flush=True)


def run(argv, timeout=25.0):
    try:
        return subprocess.run(list(argv), capture_output=True, text=True,
                              timeout=timeout)
    except (OSError, subprocess.SubprocessError) as exc:
        return subprocess.CompletedProcess(list(argv), 127, "", str(exc))


def _default_uplink() -> str:
    """The interface carrying the real IPv4 default route.

    This must never be the AP vif (wlan1) nor a tether gadget: masquerading AP
    traffic onto the AP itself is a no-op loop.  A secondary Wi-Fi vif on the
    same phy has no default route, so the first non-gadget device wins.
    """
    out = run(["/usr/sbin/ip", "-4", "route", "show", "default"]).stdout
    for line in out.splitlines():
        parts = line.split()
        if "dev" not in parts or "linkdown" in parts or "dead" in parts:
            continue
        dev = parts[parts.index("dev") + 1]
        if not IFACE_RE.fullmatch(dev) or dev in ("lo", "wlan1", "p2p0"):
            continue
        if dev.startswith(("usb", "ncm", "rndis")):
            continue
        if os.path.exists("/sys/class/net/" + dev):
            return dev
    # An address is not proof of a default route (IMS, VPN, and stale
    # station addresses can all exist without an Internet uplink).
    return ""


def _wait_default_uplink(timeout: float = 30.0, interval: float = 1.0) -> str:
    """Block (bounded) until a shareable IPv4 default route exists.

    At cold boot this unit can run before the cellular CLAT route
    (``nuxclat``) is installed, which made a one-shot start fail with
    NO_UPLINK and the service stay dead for the rest of the session.  Poll
    instead of guessing, then give up cleanly so systemd can report the real
    reason if the uplink is still genuinely absent after the window.
    """
    try:
        timeout = float(os.environ.get("NUXEL_HOTSPOT_UPLINK_WAIT", timeout))
    except (TypeError, ValueError):
        pass
    deadline = time.monotonic() + max(0.0, timeout)
    while True:
        uplink = _default_uplink()
        if uplink:
            return uplink
        if time.monotonic() >= deadline:
            return ""
        time.sleep(interval)


def _station_mac(phy: str) -> str:
    """The phy's real hardware address (the one the driver owns).

    The station vif can carry a *randomised* address (wherever NM applied
    mac-address-randomization), so the AP vif is derived from the phy itself,
    not from wlan0's current MAC.
    """
    return pathlib_read("/sys/class/net/%s/phy80211/address" % phy) if phy else ""


def _mac_variant(base: str, n: int) -> str:
    """A locally-administered AP address derived from ``base``.

    Locally-administered (bit 1 of the first octet) so it can never collide
    with a real device; unicast (bit 0 clear) because 802.11 forbids a
    multicast BSSID.  wlan0 keeps its own (possibly random) address, so the
    AP MAC is always distinct from the station MAC seen on the air.
    """
    try:
        octets = [int(x, 16) for x in base.split(":")]
    except ValueError:
        octets = []
    if len(octets) != 6:
        # No usable phy MAC: use the standard softAP OUI with a fixed tail.
        return "02:00:00:42:00:01"
    octets[0] = (octets[0] & 0xFC) | 0x02
    octets[-1] = (octets[-1] + n) & 0xFF
    return ":".join("%02x" % o for o in octets)


def _phy_name(iface: str) -> str:
    """The nl80211 phy name (e.g. ``phy0``) owning ``iface``, or ``""``."""
    try:
        link = os.path.realpath("/sys/class/net/%s/phy80211" % iface)
        if link and link != "/":
            return os.path.basename(link)
    except OSError:
        pass
    return ""


def _ap_capable_interface(requested: str | None) -> tuple[str, str]:
    """Return (interface, reason).

    brcmfmac on this kernel (Samsung 4.14.253 / beyond2lte) does not support
    creating an AP-typed virtual interface via ``iw ... interface add type ap``
    (the device ``iw`` lists only managed/ibss/monitor/mesh/wds as creatable
    types).  AP mode is instead entered by running hostapd on an existing,
    otherwise-plain vif: the driver reconfigures that vif into AP mode when
    hostapd starts.  Deleting and re-creating the vif first (as a ``__ap``)
    is therefore impossible here and made every start fail with "could not
    create AP vif" even though the AP had worked previously.

    The correct contract: use a dedicated *secondary* vif (wlan1) so the owner's
    station link (wlan0) stays untouched and the hotspot is independent of the
    Wi-Fi toggle.  Use the vif as it exists; only create it (as a plain managed
    vif, the one type brcmfmac can create) when it is genuinely absent, and let
    hostapd perform the managed->AP transition.  The BSSID is pinned to a
    locally-administered derivation of the phy MAC so it is stable and distinct
    from wlan0 regardless of NM's MAC randomisation.
    """
    if requested and not IFACE_RE.match(requested):
        return "", "invalid interface name"

    # Find a real station vif to derive the phy from, preferring wlan0.
    station = ""
    for candidate in ("wlan0", "wlan1"):
        if candidate != requested and os.path.isdir("/sys/class/net/" + candidate):
            if _phy_name(candidate):
                station = candidate
                break
    if not station:
        # Fall back to any interface with a phy (including the requested one).
        for candidate in sorted(os.listdir("/sys/class/net")):
            if _phy_name(candidate):
                station = candidate
                break
    if not station:
        return "", "no Wi-Fi phy present"

    phy = _phy_name(station)
    base = _station_mac(phy) or pathlib_read("/sys/class/net/%s/address" % station)

    if not requested:
        requested = "wlan1" if station != "wlan1" else "wlan0"
    if requested == station:
        return "", "AP interface must be a secondary vif"

    # Use the existing vif as-is; never delete it (hostapd switches managed->AP).
    if not os.path.isdir("/sys/class/net/" + requested):
        created = run(["/usr/sbin/iw", "phy", phy, "interface", "add",
                       requested, "type", "managed"]).returncode
        if created != 0 or not os.path.isdir("/sys/class/net/" + requested):
            return "", "could not create AP vif %s on %s" % (requested, phy)

    # Pin the AP MAC so BSSID is stable across boots and distinct from wlan0.
    mac = _mac_variant(base, 1)
    run(["/usr/sbin/ip", "link", "set", requested, "address", mac])
    return requested, ""


def _ensure_wifi_unblocked() -> tuple[bool, str]:
    """Clear the WLAN rfkill soft blocks.

    This image has no udev, so the persisted rfkill state survives boot: the
    Broadcom phy can be soft-blocked while the USB/link uplink is fine, which
    makes hostapd "start" but never bring the AP vif up.  Only WLAN switches
    are touched (Bluetooth/NFC are left exactly as they were).
    """
    rfkill = shutil.which("rfkill") or "/usr/sbin/rfkill"
    unblocked_any = False
    # Belt-and-suspenders: `rfkill unblock wifi` can be silently re-armed by
    # NetworkManager's own radio policy a moment later (its station state is
    # "disabled by state file" while the hotspot must still own the shared
    # phy).  Write each WLAN soft-block directly through sysfs so the radio is
    # unblocked at the exact kernel switch that decides whether hostapd can
    # bring the AP vif up; only touch type=wlan (Bluetooth/NFC are untouched).
    for dev in glob.glob("/sys/class/rfkill/rfkill*"):
        try:
            with open(dev + "/type") as f:
                typ = f.read().strip()
            if typ != "wlan":
                continue
            with open(dev + "/soft", "w") as f:
                f.write("0\n")
            unblocked_any = True
        except OSError:
            pass
    if os.path.exists(rfkill):
        out = run([rfkill, "list"]).stdout
        wlan_blocked = any(
            "Wireless LAN" in line and "Soft blocked: yes" in line
            for line in out.splitlines())
        if wlan_blocked:
            run([rfkill, "unblock", "wifi"])
            log("unblocked WLAN rfkill soft block")
    if unblocked_any:
        log("cleared WLAN rfkill soft block via sysfs")
    # Confirm against the kernel, not the previous listing.
    still = [line.strip() for line in run([rfkill, "list"]).stdout.splitlines()
             if "Wireless LAN" in line and "Soft blocked: yes" in line]
    if still:
        return False, "WLAN still soft-blocked: %s" % "; ".join(still)
    return True, ""


def _disable_powersave(iface: str) -> None:
    """Disable Wi-Fi power-save on the AP vif.

    brcmfmac keeps the vif in power-save mode by default.  When the screen
    locks the interface is told to sleep, the AP stops beaconing and clients
    silently drop.  Disabling power-save (and re-asserting it every time the
    vif is (re)configured) keeps the hotspot alive during lock.  Best effort:
    a driver that does not expose the power_save sysfs knob cannot fail the
    hotspot start.
    """
    for cmd in (
        ["/usr/sbin/iw", "dev", iface, "set", "power_save", "off"],
    ):
        try:
            subprocess.run(cmd, capture_output=True, text=True, timeout=5)
        except (OSError, subprocess.SubprocessError):
            pass
    # Also write the direct sysfs switch when present (the same knob `iw` uses).
    psmode = "/sys/class/net/%s/power/control" % iface
    try:
        with open(psmode, "w") as f:
            f.write("on\n")
    except OSError:
        pass


def _phy_supports_ap(iface: str) -> tuple[bool, str]:
    phy = os.path.realpath("/sys/class/net/%s/phy80211" % iface)
    try:
        out = run(["/usr/sbin/iw", "list"]).stdout
    except Exception:
        out = ""
    if not out:
        info = pathlib_read(phy + "/index")
        return False, "iw list unavailable (phy index %s)" % info
    # Accept either the per-phy mode list ("* AP") or the combination line
    # ("#{ AP } ...").  Some vendor builds print one but not the other; the
    # old BOTH-required test made a working AP report unsupported.
    if ("* AP" in out and "valid interface combinations" in out) or "#{ AP }" in out:
        return True, ""
    return False, "nl80211 does not advertise AP mode"


def pathlib_read(path: str) -> str:
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return "?"


def write_hostapd_conf(iface: str, ssid: str, password: str) -> str:
    os.makedirs(RUN, mode=0o755, exist_ok=True)
    conf = RUN + "/hostapd.conf"
    body = (
        "# Generated by nuxel-hotspot - do not edit.\n"
        "driver=nl80211\n"
        "interface=%s\n"
        "ctrl_interface=%s/ctrl\n"
        "ssid=%s\n"
        "hw_mode=g\n"
        "channel=%s\n"
        "country_code=%s\n"
        "ieee80211d=1\n"
        "wmm_enabled=1\n"
        "auth_algs=1\n"
        "wpa=2\n"
        "wpa_key_mgmt=WPA-PSK\n"
        "rsn_pairwise=CCMP\n"
        "wpa_passphrase=%s\n"
        "macaddr_acl=0\n"
        "ignore_broadcast_ssid=0\n"
    ) % (iface, RUN, ssid, AP_CHANNEL, AP_COUNTRY, password)
    with open(conf, "w") as f:
        f.write(body)
    os.chmod(conf, 0o600)
    return conf


# Public resolvers advertised to hotspot clients.  dnsmasq forwards to the
# system stub resolver (127.0.0.53); if that stub is not answering (the
# cellular/CLAT path has no usable resolver yet) clients still get working
# DNS through these, which the AP masquerade reaches like any other traffic.
FALLBACK_DNS = ("1.1.1.1", "8.8.8.8")
UPLINK_DNS_TEST = "connectivitycheck.gstatic.com"


def _uplink_dns_ok() -> bool:
    """True when the configured upstream resolver actually answers."""
    try:
        out = subprocess.run(["/usr/bin/dig", "+time=2", "+tries=1", "+short",
                              UPLINK_DNS_TEST, "@127.0.0.53"],
                             capture_output=True, text=True, timeout=5).stdout.strip()
        return bool(out)
    except (OSError, subprocess.SubprocessError):
        # No dig: fall back to getent, which uses the same NSS resolver.
        try:
            return subprocess.run(["/usr/bin/getent", "ahosts", UPLINK_DNS_TEST],
                                  capture_output=True, text=True, timeout=5).returncode == 0
        except (OSError, subprocess.SubprocessError):
            return True


def write_dnsmasq_conf(iface: str) -> str:
    conf = RUN + "/dnsmasq.conf"
    body = (
        "# Generated by nuxel-hotspot - do not edit.\n"
        "interface=%s\n"
        "bind-interfaces\n"
        "except-interface=lo\n"
        "listen-address=%s\n"
        "dhcp-range=%s.10,%s.200,255.255.255.0,12h\n"
        "dhcp-option=option:router,%s\n"
        "dhcp-option=option:dns-server,%s%s\n"
        # Lease-only clients that ask for a renewal after losing the AP must
        # still be able to come back (12h leases, no NAK storms).
        "dhcp-authoritative\n"
        # dhcp-broadcast: reply over the air instead of unicasting to the
        # client's source address.  Some clients report "IP configuration
        # failed" when the OFFER arrives unicast to an address the driver had
        # not finished programming yet; broadcast removes that dependency.
        # (dhcp-ping=4 was removed: this device's dnsmasq 2.92 build does not
        # compile that option and rejected the whole config as "bad option",
        # so the AP could never start.  dhcp-authoritative already prevents
        # stale-lease NAK storms on the 12h lease.)
        "dhcp-broadcast\n"
        "dhcp-leasefile=%s/leases\n"
        "pid-file=%s/dnsmasq.pid\n"
        "no-hosts\n"
        "log-facility=%s/dnsmasq.log\n"
    ) % (iface, AP_ADDRESS, AP_ADDRESS.rsplit(".", 1)[0], AP_ADDRESS.rsplit(".", 1)[0],
         AP_ADDRESS, AP_ADDRESS,
         "".join("," + d for d in FALLBACK_DNS), RUN, RUN, RUN)
    with open(conf, "w") as f:
        f.write(body)
    return conf


# nftables NAT is only the fast path; the kernel has no loadable modules on
# this image, so the dedicated iptables chains below are what really runs.
# Masquerade is scoped to the AP subnet on ANY non-AP uplink (the route can
# change between cellular/ZeroTier/USB without a hotspot restart) and the
# established return path is scoped to the AP vif.
NAT_RULES = """table inet {table} {{
    chain forward {{
        type filter hook forward priority -50; policy accept;
        iifname "{ap}" accept
        oifname "{ap}" ct state established,related accept
    }}
    chain postrouting {{
        type nat hook postrouting priority srcnat; policy accept;
        ip saddr {subnet} oifname != "{ap}" masquerade
    }}
}}
"""

# This kernel is built WITHOUT loadable modules (/lib/modules is absent) and
# only the legacy iptables NAT path is available: nftables' `masquerade`
# statement needs the nf_nat module to be resolvable at chain-create time and
# fails with ENOENT, while iptables-legacy reaches the built-in NAT directly.
# The hotspot therefore uses its own dedicated iptables chains - never the
# global-flush `iptables` sharing backend and never the tether chain.
#
# WHY THE RULES ARE FLUSHED, NOT APPENDED: re-applying NAT after an uplink
# change used to APPEND a second MASQUERADE (one per old uplink) and a second
# ACCEPT pair to the jump chain.  A stale `-o <old-uplink>` rule sitting in
# front of the live one silently sends AP traffic out of an interface that no
# longer routes it, so a client could associate and get DHCP but never reach
# the Internet.  This function is the single owner of both chains: it makes
# the jump present exactly once, flushes, then installs the current rules.
IPT_CHAIN_FWD = "NUXEL_HOTSPOT_FWD"
IPT_CHAIN_NAT = "NUXEL_HOTSPOT_NAT"


IPTABLES = shutil.which("iptables") or "/usr/sbin/iptables"
DNSMASQ = shutil.which("dnsmasq") or "/usr/sbin/dnsmasq"


def _ipt(*args):
    return run([IPTABLES] + list(args))


def _apply_nat_nft(ap: str, uplink: str) -> tuple[bool, str]:
    run(["/usr/sbin/nft", "delete", "table", "inet", TABLE])
    rules = NAT_RULES.format(table=TABLE, ap=ap, up=uplink, subnet=AP_SUBNET)
    proc = subprocess.run(["/usr/sbin/nft", "-f", "-"], input=rules, text=True,
                          capture_output=True)
    if proc.returncode != 0:
        return False, (proc.stderr or "").strip()[:300]
    return True, ""


def _ipt_chain_present(table: str | None, chain: str) -> bool:
    args = ["-t", table] if table else []
    return _ipt(*(args + ["-n", "-L", chain])).returncode == 0


def _ipt_jump_present(parent: str, parent_table: str | None, chain: str) -> bool:
    args = ["-t", parent_table] if parent_table else []
    return _ipt(*(args + ["-C", parent, "-j", chain])).returncode == 0


def _ipt_insert_once(parent: str, parent_table: str | None, chain: str) -> bool:
    """Idempotent jump: never add a second copy of the same jump."""
    if _ipt_jump_present(parent, parent_table, chain):
        return True
    args = ["-t", parent_table] if parent_table else []
    return _ipt(*(args + ["-I", parent, "1", "-j", chain])).returncode == 0


def _ipt_rule_exact(table: str | None, chain: str, spec: list[str], op: str = "-A") -> bool:
    """Add a rule exactly once (checked with -C first; -A/-I is not idempotent)."""
    args = ["-t", table] if table else []
    if _ipt(*(args + ["-C", chain] + spec)).returncode == 0:
        return True
    return _ipt(*(args + [op, chain] + spec)).returncode == 0


def _apply_nat_ipt(ap: str, uplink: str) -> tuple[bool, str]:
    errs: list[str] = []
    _ipt("-t", "nat", "-N", IPT_CHAIN_NAT)
    if not _ipt_chain_present("nat", IPT_CHAIN_NAT):
        return False, "nat chain"
    # One jump to the dedicated chain, before any other POSTROUTING rule.
    if not _ipt_insert_once("POSTROUTING", "nat", IPT_CHAIN_NAT):
        errs.append("postrouting jump")
    if _ipt("-t", "nat", "-F", IPT_CHAIN_NAT).returncode != 0:
        errs.append("nat flush")
    # Out of ANY uplink except the AP vif itself: the default route can move
    # (cellular <-> ZeroTier <-> USB) while the AP stays up.
    nat_spec = ["-s", AP_SUBNET, "-o", ap, "-j", "RETURN"]
    if not _ipt_rule_exact("nat", IPT_CHAIN_NAT, nat_spec, "-I"):
        errs.append("nat keep-local")
    if not _ipt_rule_exact("nat", IPT_CHAIN_NAT, ["-s", AP_SUBNET, "-j", "MASQUERADE"]):
        errs.append("nat rule")
    # Forwarding is scoped to this LAN: the AP vif is accepted, and replies to
    # it are allowed back in (the global FORWARD policy belongs to the firewall).
    _ipt("-N", IPT_CHAIN_FWD)
    if not _ipt_chain_present(None, IPT_CHAIN_FWD):
        errs.append("forward chain")
    else:
        if not _ipt_insert_once("FORWARD", None, IPT_CHAIN_FWD):
            errs.append("forward jump")
        if _ipt("-F", IPT_CHAIN_FWD).returncode != 0:
            errs.append("forward flush")
        if not _ipt_rule_exact(None, IPT_CHAIN_FWD,
                               ["-i", ap, "-o", uplink, "-j", "ACCEPT"], "-I"):
            errs.append("fwd out")
        if not _ipt_rule_exact(None, IPT_CHAIN_FWD,
                               ["-i", uplink, "-o", ap, "-m", "conntrack",
                                "--ctstate", "RELATED,ESTABLISHED", "-j", "ACCEPT"], "-I"):
            errs.append("fwd return")
        if not _ipt_rule_exact(None, IPT_CHAIN_FWD, ["-i", ap, "-j", "ACCEPT"]):
            errs.append("fwd ap")
        if not _ipt_rule_exact(None, IPT_CHAIN_FWD,
                               ["-o", ap, "-m", "conntrack",
                                "--ctstate", "RELATED,ESTABLISHED", "-j", "ACCEPT"]):
            errs.append("fwd replies")
    return (False, "; ".join(errs)) if errs else (True, "")


def apply_nat(ap: str, uplink: str) -> tuple[bool, str]:
    if not uplink:
        return False, "no IPv4 default-route uplink to share"
    ok, why = _apply_nat_nft(ap, uplink)
    if ok:
        # Never leave a stale iptables path behind from an earlier start.
        cleanup_ipt_nat()
        return True, ""
    ik, iwhy = _apply_nat_ipt(ap, uplink)
    if ik:
        return True, "nftables NAT unavailable (%s); used dedicated iptables chains" % why
    return False, "nft: %s; iptables: %s" % (why, iwhy)


def cleanup_ipt_nat() -> None:
    """Remove the dedicated jumps + chains (all copies, never the global ruleset)."""
    while _ipt_jump_present("POSTROUTING", "nat", IPT_CHAIN_NAT):
        if _ipt("-t", "nat", "-D", "POSTROUTING", "-j", IPT_CHAIN_NAT).returncode != 0:
            break
    _ipt("-t", "nat", "-F", IPT_CHAIN_NAT)
    _ipt("-t", "nat", "-X", IPT_CHAIN_NAT)
    while _ipt_jump_present("FORWARD", None, IPT_CHAIN_FWD):
        if _ipt("-D", "FORWARD", "-j", IPT_CHAIN_FWD).returncode != 0:
            break
    _ipt("-F", IPT_CHAIN_FWD)
    _ipt("-X", IPT_CHAIN_FWD)


def clear_nat() -> None:
    run(["/usr/sbin/nft", "delete", "table", "inet", TABLE])
    cleanup_ipt_nat()


def _read_pid(path: str) -> int:
    try:
        with open(path) as f:
            return int(f.read().strip() or 0)
    except (OSError, ValueError):
        return 0


def _alive(pid: int) -> bool:
    return pid > 0 and os.path.exists("/proc/%d" % pid)


def _kill_pid(path: str) -> None:
    pid = _read_pid(path)
    if _alive(pid):
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
        for _ in range(40):
            if not _alive(pid):
                break
            time.sleep(0.1)
        if _alive(pid):
            # A daemon stuck in D state (phy reset) must not keep the watchdog
            # unit in "stop-sigterm" until systemd's stop timeout.
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
            for _ in range(20):
                if not _alive(pid):
                    break
                time.sleep(0.1)


def _kill_strays(marker: str, exe: str) -> None:
    """SIGTERM processes whose argv contains ``marker`` and whose exe is ``exe``.

    Covers daemons started without a pid file (or whose pid file was replaced
    by a concurrent start).  Scoped by argv marker so the USB-tether dnsmasq
    (``/run/nuxel-sharing-usb``) is never touched.
    """
    try:
        pids = [p for p in os.listdir("/proc") if p.isdigit()]
    except OSError:
        return
    victims = []
    for p in pids:
        try:
            with open("/proc/%s/cmdline" % p, "rb") as f:
                argv = f.read().replace(b"\0", b" ").decode("utf-8", "replace")
        except OSError:
            continue
        if marker not in argv:
            continue
        try:
            if os.path.realpath("/proc/%s/exe" % p) != os.path.realpath(exe):
                continue
        except OSError:
            continue
        if int(p) != os.getpid():
            victims.append(int(p))
    for pid in victims:
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            continue
    for _ in range(20):
        alive = [pid for pid in victims if _alive(pid)]
        if not alive:
            return
        time.sleep(0.1)
    for pid in victims:
        if _alive(pid):
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass


def stop(quiet: bool = False, persist: bool = True) -> dict:
    _kill_pid(RUN + "/hostapd.pid")
    _kill_pid(RUN + "/dnsmasq.pid")
    _kill_strays(RUN + "/dnsmasq.conf", DNSMASQ)
    clear_nat()
    # Release the AP vif so a later start (or NM joining Wi-Fi) is never
    # blocked by a stale AP-type interface on the shared phy.
    run(["/usr/sbin/iw", "dev", "wlan1", "del"], timeout=5)
    # find the AP interface from state and drop its address
    iface = ""
    try:
        with open(STATE) as f:
            iface = (json.load(f) or {}).get("interface") or ""
    except (OSError, ValueError):
        pass
    if iface and IFACE_RE.match(iface) and os.path.exists("/sys/class/net/" + iface):
        run(["/usr/sbin/ip", "addr", "flush", "dev", iface])
    try:
        os.replace(STATE, STATE + ".off")
    except OSError:
        pass
    if not quiet:
        log("stopped")
    # Operator stop is a persisted choice: do not bring it back at boot.  The
    # idempotency stop inside start() passes persist=False so it never calls
    # systemctl enable/disable on the unit that is currently starting (that
    # self-referential systemctl call deadlocked the unit in "activating").
    if persist:
        write_boot_preference(False)
        set_boot_enabled(False)
    return {"success": True, "enabled": not persist, "state": "off"}


def _hostapd_ctrl_socket(iface: str) -> str:
    # hostapd (ctrl_interface=<RUN>/ctrl, no ctrl_interface_group) exposes one
    # unix datagram socket per interface at <ctrl_interface>/<iface>.
    return RUN + "/ctrl/" + (iface or "ap")


def _count_stations(iface: str) -> int:
    """Number of Wi-Fi clients currently associated to the AP.

    Authoritative source is hostapd's control socket (``STATUS`` reports
    ``num_sta``).  When that is unavailable, fall back to ARP neighbours that
    resolve inside the AP subnet.  Returns 0 when the hotspot is off or no
    client is associated; never a guess.
    """
    if not iface:
        return 0
    ctrl = _hostapd_ctrl_socket(iface)
    try:
        import socket as _socket
        sock = _socket.socket(_socket.AF_UNIX, _socket.SOCK_DGRAM)
        try:
            sock.settimeout(2.0)
            sock.connect(ctrl)
            sock.send(b"STATUS")
            data = sock.recv(8192).decode("utf-8", "replace")
            for line in data.splitlines():
                if line.startswith("num_sta="):
                    return max(0, int(line.split("=", 1)[1]))
        finally:
            sock.close()
    except (OSError, ValueError):
        pass
    # Fallback: ARP-reachable hosts other than the AP itself.  Only a
    # validated neighbour counts (REACHABLE/STALE/DELAY/PROBE); FAILED/INCOMPLETE
    # lines are an attempted lookup, not a client.  Any traffic on the AP
    # subnet proves an association, which is what the green icon means.
    prefix = AP_ADDRESS.rsplit(".", 1)[0] + "."
    seen = set()
    for args in (["-4", "neigh", "show", "dev", iface],
                 ["-4", "neigh", "show"]):
        res = run(["/usr/sbin/ip"] + args, timeout=3)
        for line in (res.stdout or "").splitlines():
            parts = line.split()
            if not parts:
                continue
            ip = parts[0]
            if not ip.startswith(prefix) or ip == AP_ADDRESS:
                continue
            if "FAILED" in line or "INCOMPLETE" in line:
                continue
            seen.add(ip)
    if not seen:
        # A connected/route lookup still proves a client on the AP subnet:
        # only a real next-hop ("via 10.42.0.x", not the "src 10.42.0.1"
        # source address this host owns) counts.
        res = run(["/usr/sbin/ip", "-4", "route", "get", "10.42.0.10", "dev", iface],
                  timeout=3)
        parts = (res.stdout or "").split()
        if "via" in parts:
            hop = parts[parts.index("via") + 1]
            if hop.startswith(prefix) and hop != AP_ADDRESS:
                seen.add(hop)
    return len(seen)


def _iface_running(iface: str) -> bool:
    """True when the kernel reports the AP vif operational (IFF_UP + RUNNING)."""
    if not iface or not IFACE_RE.match(iface):
        return False
    try:
        with open("/sys/class/net/%s/operstate" % iface) as f:
            state = f.read().strip()
        with open("/sys/class/net/%s/flags" % iface) as f:
            flags = int(f.read().strip(), 16)
    except (OSError, ValueError):
        return False
    return state in ("up", "unknown") and bool(flags & 1)


HOTSPOT_UNIT = "nuxel-hotspot.service"
WATCHDOG_TIMER = "nuxel-hotspot-watchdog.timer"


def set_boot_enabled(enabled: bool) -> None:
    """Persist the owner's on/off choice across reboots.

    Enabling the hotspot from Quick Settings must survive a reboot; stopping
    it must survive one too.  The unit is the single boot owner, so its
    enable/disable state is exactly the owner's last choice.  A no-op when
    systemd is not reachable (e.g. running in a test root).
    """
    if os.path.exists("/run/systemd/system"):
        systemctl = "/usr/bin/systemctl"
    else:
        systemctl = shutil.which("systemctl")
    if not systemctl:
        return
    if enabled:
        run([systemctl, "enable", HOTSPOT_UNIT], timeout=20)
        run([systemctl, "enable", WATCHDOG_TIMER], timeout=20)
    else:
        run([systemctl, "disable", HOTSPOT_UNIT], timeout=20)


def status() -> dict:
    ap_pid = _read_pid(RUN + "/hostapd.pid")
    dhcp_pid = _read_pid(RUN + "/dnsmasq.pid")
    doc = {"schema_version": 1, "supported": shutil.which("hostapd") is not None,
           "enabled": bool(_alive(ap_pid) and _alive(dhcp_pid)),
           "hostapd_pid": ap_pid if _alive(ap_pid) else None,
           "dnsmasq_pid": dhcp_pid if _alive(dhcp_pid) else None,
           "ssid": "", "interface": "", "address": AP_ADDRESS, "subnet": AP_SUBNET,
           "dhcp": "dnsmasq", "nat": "nftables nuxel_hotspot"}
    try:
        with open(STATE) as f:
            st = json.load(f) or {}
        doc["ssid"] = st.get("ssid", "")
        doc["interface"] = st.get("interface", "")
        doc["uplink"] = st.get("uplink", "")
        doc["nat_applied"] = st.get("nat", False)
        doc["nat_error"] = st.get("nat_error", "")
    except (OSError, ValueError):
        pass
    # Self-heal a stopped hotspot, but never call a half-up AP "on": hostapd
    # alive with the vif DOWN is exactly the state that served no DHCP.
    doc["link_up"] = doc["enabled"] and _iface_running(doc.get("interface", ""))
    doc["state"] = "on" if doc["enabled"] else "off"
    doc["ip_forward"] = (run(["/usr/sbin/sysctl", "-n",
                              "net.ipv4.ip_forward"]).stdout.strip() == "1")
    # Real associated-client count (hostapd control socket, ARP fallback).
    clients = _count_stations(doc.get("interface", "")) if doc["enabled"] else 0
    doc["clients"] = clients
    doc["client_connected"] = clients > 0
    return doc


def start(ssid: str, password: str, interface: str | None = None) -> dict:
    ssid = (ssid or "").strip()
    password = password or ""
    if not SSID_RE.match(ssid):
        return {"success": False, "error": "SSID must be 1-32 printable characters",
                "error_code": "INVALID_SSID"}
    if not PSK_RE.match(password):
        return {"success": False, "error": "passphrase must be 8-63 printable characters",
                "error_code": "INVALID_PASSWORD"}
    if not shutil.which("hostapd"):
        return {"success": False, "error": "hostapd is not installed",
                "error_code": "HOSTAPD_MISSING"}
    if not shutil.which("dnsmasq"):
        return {"success": False, "error": "dnsmasq is not installed",
                "error_code": "DNSMASQ_MISSING"}
    # Local AP/DHCP must survive an upstream outage. The watchdog installs
    # NAT as soon as a real default route becomes available.
    uplink = _default_uplink()
    # Lift the WLAN rfkill soft block FIRST: the AP vif cannot be brought up
    # (and on some boots cannot even be resolved) while the radio is persisted
    # soft-blocked (the Wi-Fi quick toggle may be OFF while the hotspot is ON -
    # the two are independent by requirement).  This only touches Wireless LAN
    # and never NetworkManager's station policy.
    rf_ok, rf_why = _ensure_wifi_unblocked()
    if not rf_ok:
        return {"success": False, "error": rf_why, "error_code": "RFKILL_BLOCKED"}
    # Idempotency cleanup (kills stray daemons, clears NAT, deletes a stale AP
    # vif) BEFORE we resolve/create the AP vif: stop() runs `iw dev wlan1 del`,
    # and doing that AFTER _ap_capable_interface() would delete the very vif
    # hostapd is about to bring up, leaving the AP with no interface (the
    # non-deterministic "did not become operational" failure).
    stop(quiet=True, persist=False)
    # Never take the owner's connected station interface away.
    ap, reason = _ap_capable_interface(interface)
    if not ap:
        return {"success": False, "error": reason or "no AP interface",
                "error_code": "NO_AP_INTERFACE"}
    if ap == uplink:
        return {"success": False, "error": "AP interface is the uplink",
                "error_code": "AP_IS_UPLINK"}
    ok, why = _phy_supports_ap(ap)
    if not ok:
        return {"success": False, "error": why, "error_code": "AP_UNSUPPORTED"}
    # Without forwarding+dnsmasq there is no "sharing", only an AP island.
    run(["/usr/sbin/sysctl", "-qw", "net.ipv4.ip_forward=1"])
    os.makedirs(RUN, mode=0o755, exist_ok=True)
    os.makedirs(RUN + "/ctrl", mode=0o755, exist_ok=True)
    os.makedirs(NET_RUN, mode=0o755, exist_ok=True)
    ssid_val = ssid
    if not SSID_RE.match(ssid_val):
        ssid_val = DEFAULT_SSID
    conf = write_hostapd_conf(ap, ssid_val, password)
    dconf = write_dnsmasq_conf(ap)
    run(["/usr/sbin/ip", "link", "set", ap, "down"])
    run(["/usr/sbin/ip", "addr", "replace", AP_CIDR, "dev", ap])
    # hostapd only creates the runtime app dir for this vif when it exists; it
    # will not mkdir /run/net itself, and without it brcmfmac registers the AP
    # vif but the AP never becomes operational (served no DHCP).
    run(["/usr/sbin/ip", "link", "set", ap, "up"])
    # Keep the AP radio out of power-save so screen-lock never drops clients.
    _disable_powersave(ap)
    proc = subprocess.run(["/usr/sbin/hostapd", "-B", "-P", RUN + "/hostapd.pid", conf],
                          capture_output=True, text=True, timeout=25)
    if proc.returncode != 0:
        clear_nat()
        return {"success": False, "error": "hostapd failed to start",
                "error_code": "HOSTAPD_FAILED",
                "detail": (proc.stderr or proc.stdout or "").strip()[:400]}
    # Wait (bounded) for the AP vif to become operational before bringing up
    # DHCP/NAT: a client can associate and send DHCPDISCOVER during this window.
    for _ in range(50):
        if _iface_running(ap):
            break
        time.sleep(0.1)
    else:
        log("warning: %s did not become operational after hostapd start" % ap)
    dpid = subprocess.run([DNSMASQ, "--conf-file=" + dconf],
                          capture_output=True, text=True, timeout=15)
    if dpid.returncode != 0:
        _kill_pid(RUN + "/hostapd.pid")
        clear_nat()
        return {"success": False, "error": "dnsmasq failed to start",
                "error_code": "DNSMASQ_FAILED",
                "detail": (dpid.stderr or dpid.stdout or "").strip()[:400]}
    ok, why = apply_nat(ap, uplink)
    doc = {"schema_version": 1, "ssid": ssid_val, "interface": ap,
           "uplink": uplink, "address": AP_ADDRESS, "subnet": AP_SUBNET,
           "started_at": int(time.time()), "nat": ok, "nat_error": why}
    if not ok:
        log("warning: NAT not applied: " + why)
    log("started ssid=%s iface=%s uplink=%s nat=%s" % (ssid_val, ap, uplink, ok))
    # The "requested on" marker is written LAST: if anything above failed, the
    # watchdog must not see a half-started AP as something to recover.
    tmp = STATE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(doc, f)
    os.replace(tmp, STATE)
    out = status()
    if out.get("enabled"):
        # Persist the owner's "on" choice in two places: the durable marker
        # the watchdog/unit use to re-arm after a reboot or phy reset, and the
        # systemd unit's enabled state so the AP is started at boot (the
        # watchdog then recovers it if NM's late phy reset kills it).
        write_boot_preference(True)
        set_boot_enabled(True)
        # IMPORTANT (owner 2026-12-01): the hotspot is a *substitute* for
        # Wi-Fi, not a trigger for it.  The helper never flips NetworkManager's
        # Wi-Fi power/WirelessEnabled state - neither ON (a Wi-Fi toggle tap
        # used to leave Wi-Fi silently enabled) nor OFF (that would tear down
        # wlan0 and the AP).  rfkill's WLAN soft block is lifted because the
        # AP radio is shared; NM's station policy is not touched.
    out["success"] = bool(out.get("enabled"))
    if ok and not _uplink_dns_ok():
        out["dhcp_dns_warning"] = ("upstream DNS does not resolve; clients will "
                                   "get an address but no Internet DNS")
    out["nat_applied"] = ok
    if why:
        out["nat_error"] = why
    return out


def update_state(**fields) -> None:
    """Patch fields of /run/nuxel-hotspot/state.json in place (best effort)."""
    try:
        with open(STATE) as f:
            doc = json.load(f) or {}
    except (OSError, ValueError):
        return
    doc.update(fields)
    try:
        tmp = STATE + ".tmp"
        with open(tmp, "w") as f:
            json.dump(doc, f)
        os.replace(tmp, STATE)
    except OSError:
        pass


def ensure(ssid: str, password: str, interface: str | None = None) -> dict:
    """Idempotent self-heal: keep a *running* hotspot running.

    The Broadcom driver resets the shared phy during late boot (while NM
    brings up wlan0), which tears down hostapd/dnsmasq started moments
    earlier.  A watchdog calls this periodically: if the hotspot was on and
    its daemons are still alive, this is a no-op; if they vanished, it
    restarts them with the persisted settings.  If the operator deliberately
    stopped the hotspot (state.json renamed to state.json.off) or it has no
    "requested on" marker yet, nothing is brought up.
    """
    st = status()
    # A hostapd/dnsmasq pair with the AP vif DOWN served no DHCP (and no client
    # could ever join).  Treat that as needing recovery, not as healthy.
    if st.get("enabled") and st.get("link_up", True):
        # The AP is healthy but the shareable uplink may have moved (USB
        # tether plugged/unplugged, cellular CLAT re-established, ZeroTier
        # up/down).  The forward rules name the uplink, so a stale one silently
        # black-holes clients: they keep their lease but the Internet dies
        # while the AP still looks "on".  Re-point only the NAT (no daemon
        # restart, no DHCP outage) when the route changed.
        current = _default_uplink()
        if not current:
            # Keep the AP and leases alive. Invalidate the cached NAT result so
            # even a return on the SAME interface triggers reconciliation.
            if st.get("nat_applied") or st.get("uplink"):
                log("uplink unavailable; preserving local AP and DHCP")
                update_state(uplink="", nat=False, nat_error="no IPv4 default route")
        elif current != st.get("uplink") or not st.get("nat_applied", False):
            ap = st.get("interface", "")
            ok, why = apply_nat(ap, current) if ap else (False, "no AP vif")
            if ok:
                log("uplink changed %s -> %s; NAT re-pointed"
                    % (st.get("uplink") or "?", current))
                update_state(uplink=current, nat=True, nat_error=why)
                out = status()
                out["action"] = "renat"
                return out
            log("uplink changed %s -> %s; NAT re-point failed: %s"
                % (st.get("uplink") or "?", current, why))
            update_state(nat=False, nat_error=why)
            st["nat_applied"] = False
        # Re-assert power-save=off on the AP vif every watchdog tick so the radio
        # never drifts back to power-save after a screen lock / phy reset.
        ap = st.get("interface", "")
        if ap:
            _disable_powersave(ap)
        return {"success": True, "state": "on", "action": "noop",
                "uplink_available": bool(current),
                "nat_applied": bool(current and st.get("nat_applied") and current == st.get("uplink"))}
    # Never invent an AP the owner did not ask for (and never undo a stop).
    if not boot_requested():
        return {"success": True, "state": "off", "action": "noop"}
    # The persisted owner choice is the authority for a recovery, even when the
    # caller (systemd, the bridge) passed no credentials at all.
    p_ssid, p_pass = read_persisted_credentials()
    if not password or not PSK_RE.match(password):
        password = p_pass or DEFAULT_PASSWORD
    if not ssid or not SSID_RE.match(ssid):
        ssid = p_ssid or DEFAULT_SSID
    if st.get("enabled") and not st.get("link_up", True):
        log("AP daemons alive but %s is not operational; re-arming"
            % st.get("interface", "ap"))
    # The owner asked for this AP: re-arm it.  A stale state.json (daemons
    # killed by a phy reset) is replaced by start(); start() rewrites it only
    # after every daemon is up, so a half-started AP is never reported "on".
    res = start(ssid, password, interface)
    res["action"] = "recovered"
    return res


BOOT_MARKER = CONF_DIR + "/enabled"


def boot_requested() -> bool:
    """True when the owner's last choice was hotspot ON.

    This marker is written only by an explicit start and removed only by
    an explicit stop.  It is not in /run, so it survives a reboot; the
    watchdog uses it to tell "meant to be on, needs re-arming" apart from
    "operator turned it off" without relying on transient daemon state.
    """
    return os.path.exists(BOOT_MARKER)


def write_boot_preference(enabled: bool) -> None:
    try:
        os.makedirs(CONF_DIR, mode=0o700, exist_ok=True)
        if enabled:
            with open(BOOT_MARKER, "w") as f:
                f.write("1\n")
        elif os.path.exists(BOOT_MARKER):
            os.unlink(BOOT_MARKER)
    except OSError as e:
        log("warning: could not persist hotspot preference: %s" % e)


def read_persisted_credentials() -> tuple[str, str]:
    """(ssid, password) from /etc/nuxel/hotspot/hotspot.env, or ("", "").

    The systemd unit passes EnvironmentFile values through, but the boot
    EnvironmentFile is the one authority: a unit started without them (or a
    bridge restart) must still boot the AP with the owner's last settings,
    never fall back to a different default.
    """
    ssid = password = ""
    try:
        with open(CONF_DIR + "/hotspot.env") as f:
            for line in f:
                line = line.strip()
                if line.startswith("NUXEL_HOTSPOT_SSID="):
                    ssid = line.split("=", 1)[1].strip().strip('"').strip("'")
                elif line.startswith("NUXEL_HOTSPOT_PASSWORD="):
                    password = line.split("=", 1)[1].strip().strip('"').strip("'")
    except OSError:
        pass
    return ssid, password


def main(argv) -> int:
    ap = argparse.ArgumentParser(prog="nuxel-hotspot")
    ap.add_argument("verb", choices=("start", "stop", "status", "ensure"))
    ap.add_argument("--ssid", default="")
    # --transient makes `stop` release the AP without persisting "off" for
    # boot.  systemd's ExecStop uses it so a shutdown/reboot never disables
    # the unit that reflects the owner's last ON choice (the reported
    # "hotspot does not survive reboot" defect).
    ap.add_argument("--transient", action="store_true")
    # No argparse default: an empty/absent passphrase must be filled from the
    # persisted owner choice first (see ensure()), never from a launcher value.
    ap.add_argument("--password", default="")
    ap.add_argument("--interface", default=None)
    ns = ap.parse_args(argv)
    if os.geteuid() != 0:
        print(json.dumps({"success": False, "error": "root required"}))
        return 1
    if ns.verb in ("start", "ensure") and (not ns.password or not ns.ssid):
        p_ssid, p_pass = read_persisted_credentials()
        ns.ssid = ns.ssid or p_ssid or DEFAULT_SSID
        ns.password = ns.password or p_pass or DEFAULT_PASSWORD
    if ns.verb == "status":
        res = status()
    else:
        # All mutating CLI entry points (bridge, systemd, watchdog) share
        # one kernel lock. A watchdog tick never interrupts an owner action.
        os.makedirs(RUN, mode=0o755, exist_ok=True)
        with open(RUN + "/mutation.lock", "a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | (fcntl.LOCK_NB if ns.verb == "ensure" else 0))
            except BlockingIOError:
                res = {"success": True, "action": "busy", "state": "unknown"}
            else:
                if ns.verb == "start":
                    res = start(ns.ssid, ns.password, ns.interface)
                elif ns.verb == "stop":
                    res = stop(persist=not ns.transient)
                else:
                    res = ensure(ns.ssid, ns.password, ns.interface)
    print(json.dumps(res, indent=1))
    return 0 if res.get("success", True) else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

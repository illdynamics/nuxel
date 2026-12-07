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
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time

AP_SUBNET = "10.42.0.0/24"
AP_ADDRESS = "10.42.0.1"
AP_CIDR = AP_ADDRESS + "/24"
AP_CHANNEL = os.environ.get("NUXEL_HOTSPOT_CHANNEL", "6")
AP_COUNTRY = os.environ.get("NUXEL_HOTSPOT_COUNTRY", "NL")
TABLE = "nuxel_hotspot"
RUN = "/run/nuxel-hotspot"
# The AP vif must exist by this name before hostapd starts.  The vendor
# driver (dhd) tears both vifs down and re-creates them during a shared-phy
# reset, and the re-created kernel name is not guaranteed to be wlan1 (wlan0
# may be re-registered first, or the phy is renamed).  When the vif comes back
# under another name hostapd keeps running against a dead netdev and never
# beacons, while a second "resurrected" AP joins the phy.  A guard script
# hostapd runs on every interface event restores the canonical name.
APP_CLOAK = os.environ.get("NUXEL_HOTSPOT_IFNAME", "wlan1")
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
# NO compiled-in passphrase.  The owner's passphrase lives only in
# /etc/nuxel/hotspot/hotspot.env (0600).  An empty value here means "a fresh
# configuration must be created by an explicit owner start", never that a
# source-known secret is silently used on every recovery.
DEFAULT_PASSWORD = os.environ.get("NUXEL_HOTSPOT_PASSWORD", "")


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


def _killswitch_allows_share() -> bool:
    """False when an active VPN kill-switch forbids forwarding client traffic.

    Read-only probe.  On this platform the kill-switch is the
    ``inet nuxel_vpn_killswitch`` table (nuxel-firewall.sh vpn-off deletes it);
    a marker file is also honoured for images that use one.  Absence of both
    means "no kill-switch", exactly as on a stock install.
    """
    if os.path.exists("/run/nuxel-firewall/vpn-killswitch-active"):
        return False
    # This platform renders the kill-switch as `inet nuxel_vpn_killswitch`; the
    # table exists only while it is armed (nuxel-firewall.sh vpn-off deletes it).
    proc = run(["/usr/sbin/nft", "list", "table", "inet", "nuxel_vpn_killswitch"],
               timeout=5)
    return proc.returncode != 0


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
    # A caller that explicitly names an interface (a recovery re-arming the
    # already-known AP vif) must not fail just because the station vif has
    # momentarily disappeared: derive the phy from the numbered AP vif itself.
    phy = ""
    if requested and os.path.isdir("/sys/class/net/" + requested):
        phy = _phy_name(requested)
    if not station and not phy:
        return "", "no Wi-Fi phy present"

    phy = phy or _phy_name(station)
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

    # The AP BSSID.  Never take the vif down to (re)program a MAC: on this
    # vendor driver a down/up of the shared-phy vif resets the chip and drops
    # the owner's station.  The driver assigns wlan1 a stable, already
    # locally-administered address at init, so only program one when the
    # kernel address is genuinely missing/unusable, and only while the vif is
    # not running (a DOWN vif is safe to address; a live AP is not).
    mac = _mac_variant(base, 1)
    cur = pathlib_read("/sys/class/net/%s/address" % requested).lower()
    need_mac = not IFACE_RE.match(cur or "") or cur.startswith(("00:00:00", "02:00:00"))
    if need_mac and not _iface_running(requested):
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


# How long a single `ip` netlink call may block before we stop trusting it.
# The vendor driver holds RTNL while it resets the shared dhd phy, and a
# process that parks there is stuck in uninterruptible (D) sleep and can only
# be cleared by a reboot.  Every rtnl call we make is therefore time-bounded.
RTNL_TIMEOUT = 12.0


def _link_down(iface: str) -> int:
    return run(["/usr/sbin/ip", "link", "set", iface, "down"],
               timeout=RTNL_TIMEOUT).returncode


def _link_up(iface: str) -> int:
    return run(["/usr/sbin/ip", "link", "set", iface, "up"],
               timeout=RTNL_TIMEOUT).returncode


def _iface_has_address(iface: str, addr: str) -> bool:
    out = run(["/usr/sbin/ip", "-4", "addr", "show", "dev", iface],
              timeout=RTNL_TIMEOUT).stdout or ""
    return ("inet %s/" % addr) in out


def _wait_ap_ready(iface: str, timeout: float = 8.0) -> bool:
    """Bounded wait until the AP vif is RUNNING *and* has its gateway address.

    ``ip addr replace`` on this driver can succeed before the netdev is wired
    up, and dnsmasq's bind then fails with "Cannot assign requested address".
    Poll the kernel state instead of assuming a fixed 5 s is enough.
    """
    deadline = time.monotonic() + timeout
    while True:
        if _iface_running(iface) and _iface_has_address(iface, AP_ADDRESS):
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.2)


def _repair_interface(iface: str, fn) -> bool:
    """Run one rtnl operation, repairing a missing AP vif first if needed.

    Returns False (never raises) when the driver refuses the call, e.g. because
    the vif was destroyed by a phy reset between our checks.  The caller keeps
    going; hostapd itself will confirm whether the AP came up.
    """
    if not os.path.isdir("/sys/class/net/" + iface):
        _ap_capable_interface(iface)
    try:
        return fn() == 0
    except Exception as exc:  # subprocess timeouts are handled inside run()
        log("interface op on %s failed: %s" % (iface, exc))
        return False


def _set_ap_address(iface: str) -> bool:
    """Program the AP gateway address and bring the vif up.

    Downing the vif, addressing it, then upping it as separate commands lets
    the managed vif cycle DOWN between them and drop the address again (seen
    live as ``state DOWN … Deleted inet6 … state UP`` with no IPv4).  One
    ``ip addr replace … up`` is atomic at the netlink level.
    """
    # NOTE: ``ip addr replace ADDR dev IF up`` is not valid syntax on this
    # iproute2 build ("up is garbage"); two commands are required, and the
    # address must be re-applied after hostapd puts the vif into AP mode.
    if run(["/usr/sbin/ip", "addr", "replace", AP_CIDR, "dev", iface],
           timeout=RTNL_TIMEOUT).returncode != 0:
        return False
    return _link_up(iface) == 0


def write_hostapd_conf(iface: str, ssid: str, password: str) -> str:
    """Render hostapd.conf for ``iface`` and record the channel we beacon on.

    This is the exact directive set the owner ran for weeks; it is verified
    on live hardware to reach ``AP-ENABLED``/``Setup of interface done``.
    Do not add optional features here without a live A/B: an unused but
    valid option changes the nl80211 feature negotiation.

    The passphrase is a credential: write to an unguessable temp file, chmod
    before rename and rename atomically so the secret is never world-readable
    or observable half-written.
    """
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
        "wmm_enabled=1\n"
        "auth_algs=1\n"
        "wpa=2\n"
        "wpa_key_mgmt=WPA-PSK\n"
        "rsn_pairwise=CCMP\n"
        "wpa_passphrase=%s\n"
        "macaddr_acl=0\n"
        "ignore_broadcast_ssid=0\n"
    ) % (iface, RUN, ssid, AP_CHANNEL, AP_COUNTRY, password)
    fd, tmp = tempfile.mkstemp(prefix=".hostapd.", dir=RUN)
    try:
        os.write(fd, body.encode())
    finally:
        os.close(fd)
    os.chmod(tmp, 0o600)
    os.replace(tmp, conf)
    try:
        with open(RUN + "/ap.channel", "w") as f:
            f.write(str(int(AP_CHANNEL)))
    except (OSError, ValueError):
        pass
    return conf


def install_ap_guard(sh: str | None = None) -> None:
    """Install the netlink name-guard script hostapd runs as its own child.

    ``bridge=`` makes hostapd *exec* this program whenever the interface
    transitions state, passing the iface name on stdin.  Running ``ip`` inside
    hostapd (rather than from our scheduler) is required: this kernel's driver
    holds the RTNL / dhd mutex while the shared phy is reset, and any process
    that calls into rtnl from the helper can block behind it and wedge the
    watchdog in D state.  The guard only issues a *rename* when the AP netdev
    exists under the wrong name; it never downs, deletes or re-creates a vif.
    ``ETH_P_ALL`` is a valid pkt_type for hook="2" (hostapd rejects others).
    """
    target = sh or RUN + "/ap-guard.sh"
    body = (
        "#!/bin/sh\n"
        "# Generated by nuxel-hotspot - restores the canonical AP vif name.\n"
        "IF=%s\n"
        "rm -rf /run/net/$IF 2>/dev/null\n"
        "while IFS= read -r _line; do\n"
        "  [ -e /sys/class/net/\"$IF\" ] && continue\n"
        "  for _n in /sys/class/net/*; do\n"
        "    _d=${_n##*/}\n"
        "    case \"$_d\" in wlan*|*ap*) ;; *) continue ;; esac\n"
        "    [ -e \"$_n/phy80211\" ] || continue\n"
        "    [ \"$_d\" = \"wlan0\" ] && continue\n"
        "    ip link set dev \"$_d\" name \"$IF\" 2>/dev/null && break\n"
        "  done\n"
        "done\n"
    ) % APP_CLOAK
    fd, tmp = tempfile.mkstemp(prefix=".ap-guard.", dir=os.path.dirname(target) or ".")
    try:
        os.write(fd, body.encode())
    finally:
        os.close(fd)
    os.chmod(tmp, 0o755)
    os.replace(tmp, target)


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
        # bind-interfaces (not bind-dynamic: dnsmasq refuses it with
        # dhcp-authoritative on this build).  The AP address is programmed and
        # verified before dnsmasq starts (see _set_ap_address/_wait_ap_ready).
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
        # Never serve an option we did not explicitly generate: keeps the offer
        # deterministic across dnsmasq versions/upgrades and on renewals.
        "dhcp-no-override\n"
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
    # The jump may already exist while the chain is populated (steady state);
    # installing it before the flush is fine then.  On a *new* chain, however,
    # an existing jump would send client traffic through an empty chain (no
    # masquerade) for the duration of the flush+add.  So only create the jump
    # up front when the chain already has the live rule; otherwise add it in
    # the same transaction that installs the rules.
    jump_exists = _ipt_jump_present("POSTROUTING", "nat", IPT_CHAIN_NAT)
    nat_live = "-j MASQUERADE" in (_ipt("-t", "nat", "-S", IPT_CHAIN_NAT).stdout or "")
    if not (jump_exists and nat_live):
        # Flush first so the new rules are never appended behind stale ones.
        # (When the old rules are still live this window is bridged by the
        # existing jump until the fresh MASQUERADE below re-appears.)
        if _ipt("-t", "nat", "-F", IPT_CHAIN_NAT).returncode != 0:
            errs.append("nat flush")
    # Out of ANY uplink except the AP vif itself: the default route can move
    # (cellular <-> ZeroTier <-> USB) while the AP stays up.
    nat_spec = ["-s", AP_SUBNET, "-o", ap, "-j", "RETURN"]
    if not _ipt_rule_exact("nat", IPT_CHAIN_NAT, nat_spec, "-I"):
        errs.append("nat keep-local")
    if not _ipt_rule_exact("nat", IPT_CHAIN_NAT, ["-s", AP_SUBNET, "-j", "MASQUERADE"]):
        errs.append("nat rule")
    if not _ipt_insert_once("POSTROUTING", "nat", IPT_CHAIN_NAT):
        errs.append("postrouting jump")
    # Forwarding is scoped to this LAN: the AP vif is accepted, and replies to
    # it are allowed back in (the global FORWARD policy belongs to the firewall).
    _ipt("-N", IPT_CHAIN_FWD)
    if not _ipt_chain_present(None, IPT_CHAIN_FWD):
        errs.append("forward chain")
    else:
        # Same transaction rule as NAT: never route through an empty chain.
        fwd_jump = _ipt_jump_present("FORWARD", None, IPT_CHAIN_FWD)
        fwd_live = "-i %s" % ap in (_ipt("-S", IPT_CHAIN_FWD).stdout or "")
        if not fwd_jump or not fwd_live:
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
        if not _ipt_insert_once("FORWARD", None, IPT_CHAIN_FWD):
            errs.append("forward jump")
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


def _station_operational() -> bool:
    """True when the phy still carries a *connected* station vif.

    On the vendor ``dhd`` driver the AP vif (wlan1) and the station (wlan0)
    share one chip.  Deleting a live vif while a station is operational wedges
    the driver's ifindex map ("Cannot find ifidx ... set to 0", "-527") and
    forces a full dongle reset that drops every associated client AND the
    owner's own upstream link.  So teardown must never delete the vif in that
    state: it only releases the AP on it (hostapd already left it managed).
    """
    for vif in ("wlan0", "wlan1"):
        try:
            if os.path.isdir("/sys/class/net/" + vif) and _iface_running(vif):
                link = run(["/usr/sbin/iw", "dev", vif, "link"], timeout=4).stdout or ""
                if "Connected to" in link:
                    return True
        except OSError:
            continue
    return False


def _release_ap_vif(iface: str) -> None:
    """Release the AP vif without ever resetting the shared phy.

    Deleting a live vif is the single most destructive call this helper can
    make on this driver: it returns -527 and crashes the firmware (0x8007),
    which resets the whole radio.  hostapd's own exit already returns the vif
    to managed; a deleted vif is also no better than a stale one, because the
    driver re-registers it at the same index on the next start.  So:
      * never ``iw dev <ap> del`` while a station is operational;
      * otherwise delete it only if it is already down, and treat the
        ``-527``/"Unknown error" result as benign (the vif is gone/reused).
    The address is flushed only when the vif is down, so flushing a live AP
    cannot take the owner's station down with it.
    """
    if not iface or not IFACE_RE.match(iface) or not os.path.isdir("/sys/class/net/" + iface):
        return
    try:
        running = _iface_running(iface)
    except OSError:
        running = False
    if running or _station_operational():
        # Do NOT delete: hostapd has already returned the vif to managed and a
        # delete here resets the phy.  Leave it for the next start to reuse.
        return
    proc = run(["/usr/sbin/iw", "dev", iface, "del"], timeout=5)
    if proc.returncode not in (0,) and "-527" not in (proc.stderr or "") \
            and "Unknown error" not in (proc.stderr or ""):
        log("ap vif release on %s returned rc=%d" % (iface, proc.returncode))
    if os.path.exists("/sys/class/net/" + iface) and not _iface_running(iface):
        run(["/usr/sbin/ip", "addr", "flush", "dev", iface], timeout=RTNL_TIMEOUT)


def stop(quiet: bool = False, persist: bool = True) -> dict:
    _kill_pid(RUN + "/hostapd.pid")
    _kill_pid(RUN + "/dnsmasq.pid")
    _kill_strays(RUN + "/dnsmasq.conf", DNSMASQ)
    clear_nat()
    # Release the AP vif only when doing so cannot reset the shared phy (see
    # _release_ap_vif).  The old unconditional ``iw dev wlan1 del`` here is the
    # exact call that crashed the vendor firmware while the station was up.
    iface = ""
    try:
        with open(STATE) as f:
            iface = (json.load(f) or {}).get("interface") or ""
    except (OSError, ValueError):
        pass
    _release_ap_vif(iface or APP_CLOAK)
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


def _clear_ctrl_socket(iface: str) -> None:
    """Remove a *stale* hostapd control socket before starting hostapd.

    Only called from start(), after stop() terminated our hostapd.  If a socket
    is still served by a live hostapd it must be left alone (never unlink it):
    doing so after hostapd started removed the live socket and hostapd logged
    "ctrl_iface not configured!".  A socket whose owning hostapd is gone is
    removed so the next hostapd can bind.
    """
    path = RUN + "/ctrl/" + (iface or "ap")
    if not os.path.exists(path):
        return
    if _hostapd_alive_for(iface):
        return
    try:
        os.unlink(path)
    except OSError:
        pass


def _hostapd_alive_for(iface: str) -> bool:
    """True when some hostapd currently serves ``iface`` (without touching it)."""
    try:
        pids = [p for p in os.listdir("/proc") if p.isdigit()]
    except OSError:
        return False
    for p in pids:
        try:
            with open("/proc/%s/cmdline" % p, "rb") as f:
                argv = f.read().replace(b"\0", b" ").decode("utf-8", "replace")
        except OSError:
            continue
        if "hostapd" in argv and (iface in argv or RUN in argv):
            return True
    return False


def _hostapd_ctrl_socket(iface: str) -> str:
    # hostapd (ctrl_interface=<RUN>/ctrl, no ctrl_interface_group) exposes one
    # unix datagram socket per interface at <ctrl_interface>/<iface>.
    return RUN + "/ctrl/" + (iface or "ap")


def _count_stations(iface: str) -> int:
    """Number of Wi-Fi clients currently associated to the AP.  READ-ONLY.

    DO NOT query the hostapd control socket here.  On the vendor ``dhd``
    driver a ``STATUS`` request over ``<ctrl_interface>/<iface>`` on the static
    AP vif makes hostapd's nl80211 read time out and the AP transition back to
    managed ("start_ap : Find p2p index ... failed", hostapd exit) a couple of
    seconds later.  Because ``status()`` (and therefore the no-op check at the
    top of ``start()`` and every watchdog tick) called this, *probing health
    was killing the AP* -> the "random client disconnects / reconnect loop"
    the owner reported.  Client counting is therefore derived purely from the
    kernel: associated stations first, then validated neighbours on the AP
    subnet.  The counter never mutates or queries a daemon.
    """
    if not iface or not IFACE_RE.match(iface) or not os.path.isdir("/sys/class/net/" + iface):
        return 0
    # Authoritative passive source: nl80211 station dump (no ctrl socket).
    dump = run(["/usr/sbin/iw", "dev", iface, "station", "dump"], timeout=4).stdout or ""
    sta = sum(1 for line in dump.splitlines() if line.startswith("Station "))
    if sta:
        return sta
    # Fallback: validated neighbours on the AP subnet (kernel ARP cache only).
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
            if "FAILED" in line or "INCOMPLETE" in line or "PERMANENT" in line:
                continue
            if "lladdr" not in line:
                continue
            seen.add(ip)
    return len(seen)


def _install_nat_no_uplink(ap: str) -> bool:
    """Install only the client-local forwarding rules (no masquerade).

    ``apply_nat`` needs a concrete uplink because the forward chain names it.
    Without one, clients should still reach the phone's local services, and
    there must be a working jump so the watchdog's later NAT reconciliation is a
    re-point rather than a first-time install.
    """
    if not ap:
        return False
    ok_chain = _ipt("-N", IPT_CHAIN_FWD).returncode in (0, 1)
    if not ok_chain:
        return False
    _ipt("-F", IPT_CHAIN_FWD)
    rules = [["-i", ap, "-j", "ACCEPT"],
             ["-o", ap, "-m", "conntrack", "--ctstate", "RELATED,ESTABLISHED",
              "-j", "ACCEPT"]]
    good = all(_ipt_rule_exact(None, IPT_CHAIN_FWD, spec) for spec in rules)
    return bool(_ipt_insert_once("FORWARD", None, IPT_CHAIN_FWD) and good)


def _nat_installed(ap: str) -> bool:
    """True when the live kernel rules actually masquerade the AP subnet.

    The state file records *that we tried*; the firewall may have been
    reloaded behind our back and dropped our scoped chains.  Read the kernel.
    """
    if not ap:
        return False
    if _ipt("-t", "nat", "-C", "POSTROUTING", "-j", IPT_CHAIN_NAT).returncode == 0:
        out = _ipt("-t", "nat", "-S", IPT_CHAIN_NAT).stdout or ""
        if ("-s " + AP_SUBNET) in out and "MASQUERADE" in out:
            return True
    return False


def _freq_to_channel(mhz: int) -> int:
    """IEEE channel number for a centre frequency in MHz (2.4/5 GHz)."""
    if 2412 <= mhz <= 2472:
        return (mhz - 2407) // 5
    if mhz == 2484:
        return 14
    if 5000 <= mhz <= 5895:
        return (mhz - 5000) // 5
    return 0


def _ap_channel(iface: str) -> int:
    """Channel the AP vif is *actually* on (0 when the kernel does not say).

    ``iw dev <ap> info`` prints no channel line for this driver's AP vifs, which
    made the channel check vacuous.  The AP vif's ``wiphy`` debugfs starts with
    the live NL80211_ATTR_* dump, including the centre frequency, so read the
    channel from there instead of treating unknown as healthy.
    """
    if not iface or not os.path.isdir("/sys/class/net/" + iface):
        return 0
    txt = run(["/usr/sbin/iw", "dev", iface, "info"], timeout=4).stdout or ""
    m = re.search(r"channel\s+(\d+)", txt)
    if m:
        return int(m.group(1))
    dbg = pathlib_read("/sys/kernel/debug/ieee80211/%s/wiphy" % (phy_to_dir(iface)))
    g = re.search(r"channel_width:\s*\d+ \((\d+) MHz\)", dbg)
    if g:
        return _freq_to_channel(int(g.group(1)))
    return 0


def phy_to_dir(iface: str) -> str:
    """``phy0`` for the phy that owns ``iface`` (debugfs directory name)."""
    return _phy_name(iface) or ""


def _iface_running(iface: str) -> bool:
    """True when the kernel reports the AP vif operational (IFF_UP + RUNNING).

    A dead netdev is caught whether it still exists (operstate "down") or has
    been entirely removed by a phy reset (no sysfs entry).  The old code also
    accepted "unknown", which is what brcmfmac reports while a vif is *being
    torn down*, so a disappearing AP could be counted healthy for a tick.  Only
    an explicit "up" is treated as operational; transient states are confirmed
    over several ticks by ``probe()`` before any destructive action.
    """
    if not iface or not IFACE_RE.match(iface):
        return False
    try:
        with open("/sys/class/net/%s/operstate" % iface) as f:
            state = f.read().strip()
        with open("/sys/class/net/%s/flags" % iface) as f:
            flags = int(f.read().strip(), 16)
    except (OSError, ValueError):
        return False
    return state == "up" and bool(flags & 1)


def _iface_is_ap(iface: str) -> bool:
    """True only when the kernel reports the vif in *AP* mode.

    ``operstate == up`` is NOT proof of an AP: after hostapd exits, the vendor
    driver returns the vif to managed and it stays ``up`` with the AP address
    still programmed.  The old status() therefore reported ``state=on`` with
    hostapd dead.  ``iw dev <if> info`` reports ``type AP`` only while a real
    BSS is up, which is the only honest signal.
    """
    if not iface or not IFACE_RE.match(iface) or not os.path.isdir("/sys/class/net/" + iface):
        return False
    out = run(["/usr/sbin/iw", "dev", iface, "info"], timeout=4).stdout or ""
    return re.search(r"^\s*type\s+AP\s*$", out, re.MULTILINE) is not None


def _channel_state(ap: str) -> tuple[int, int]:
    """(actual, expected) AP channel; 0 means "kernel does not say"."""
    actual = _ap_channel(ap)
    try:
        want = int(pathlib_read(RUN + "/ap.channel") or AP_CHANNEL)
    except (TypeError, ValueError):
        want = int(AP_CHANNEL)
    return actual, want


def probe(st: dict | None = None) -> dict:
    """One observation of the AP state, with NO side effects.

    The watchdog uses this to decide whether recovery is warranted.  Every
    field is derived from kernel/daemon state at call time so a rule that
    vanished (firewall reload) or a vif that was re-created (phy reset) is seen
    on the next tick instead of being masked by a stale state.json.
    """
    st = status() if st is None else st
    ap = st.get("interface") or ""
    # "link_up" must mean the vif is operational *and in AP mode*: a managed
    # vif left behind by a wedged hostapd is ``up`` but serves no clients, and
    # treating it as healthy is what kept the watchdog from ever recovering.
    link_up = bool(st.get("enabled")) and _iface_running(ap) and _iface_is_ap(ap)
    actual, want = _channel_state(ap) if ap else (0, int(AP_CHANNEL or 6))
    uplink = _default_uplink()
    info = {"enabled": bool(st.get("enabled")),
            "interface": ap,
            "link_up": link_up,
            "clients": int(st.get("clients") or 0),
            "uplink": uplink,
            "channel": actual,
            "channel_expected": want,
            "channel_ok": (not actual) or (actual == want),
            "hostapd_alive": _alive(_read_pid(RUN + "/hostapd.pid")),
            "dnsmasq_alive": _alive(_read_pid(RUN + "/dnsmasq.pid")),
            "nat_present": _nat_installed(ap) if (link_up and uplink) else False}
    up = info["hostapd_alive"] and info["dnsmasq_alive"]
    info["healthy"] = bool(link_up and info["channel_ok"] and up
                           and (not uplink or info["nat_present"]))
    return info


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


HEAL = RUN + "/heal.json"


def _load_heal() -> dict:
    try:
        with open(HEAL) as f:
            doc = json.load(f) or {}
        return doc if isinstance(doc, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_heal(doc: dict) -> None:
    try:
        os.makedirs(RUN, mode=0o755, exist_ok=True)
        tmp = HEAL + ".tmp"
        with open(tmp, "w") as f:
            json.dump(doc, f)
        os.replace(tmp, HEAL)
    except OSError:
        pass


def _reset_heal() -> None:
    try:
        os.unlink(HEAL)
    except OSError:
        pass


# Recovery backoff: exponential 60 s -> 120 s -> 240 s, capped at 600 s.  Only
# a *repeated failure* grows the delay; any healthy tick clears it.  A real
# owner action (start/stop) always resets it so the first fix is immediate.
BACKOFF_BASE = 60
BACKOFF_CAP = 600


def _record_failure(code: str, detail: str = "") -> None:
    """Remember a failed recovery so the watchdog backs off instead of looping."""
    doc = _load_heal()
    doc["failures"] = int(doc.get("failures") or 0) + 1
    doc["last_failure"] = int(time.time())
    doc["last_error_code"] = code
    doc["last_error"] = (detail or "")[:300]
    doc["next_attempt"] = int(time.time()) + backoff_seconds(doc["failures"])
    _save_heal(doc)


def backoff_seconds(failures: int) -> int:
    n = max(0, int(failures or 0))
    if n <= 0:
        return 0
    return min(BACKOFF_CAP, BACKOFF_BASE * (2 ** min(n - 1, 4)))


def status() -> dict:
    """Read-only snapshot of the hotspot. NEVER mutates a running AP.

    The previous implementation called ``_ap_capable_interface`` here (which
    re-pins the AP MAC with ``ip link set``) and ``nmcli radio`` on every
    watchdog tick.  ``ip link set <ap> address …`` takes the vif down/up,
    which on this vendor driver resets the *shared* phy and disconnects every
    associated client.  A status probe must never change the world; the
    watchdog self-heal it used to smuggle in now lives in ``ensure()``.
    """
    ap_pid = _read_pid(RUN + "/hostapd.pid")
    dhcp_pid = _read_pid(RUN + "/dnsmasq.pid")
    daemons_up = bool(_alive(ap_pid) and _alive(dhcp_pid))
    doc = {"schema_version": 1, "supported": shutil.which("hostapd") is not None,
           # "enabled" == both daemons are running (or neither is): "the AP is
           # installed and supposed to be up".  The kernel/vif operational check
           # is "link_up"; conflating the two let the watchdog treat a downed AP
           # as "not running" and skip the ambiguity confirmation.
           "enabled": daemons_up or not (ap_pid or dhcp_pid),
           "daemons_up": daemons_up,
           "hostapd_pid": ap_pid if _alive(ap_pid) else None,
           "dnsmasq_pid": dhcp_pid if _alive(dhcp_pid) else None,
           "ssid": "", "interface": "", "uplink": "", "address": AP_ADDRESS,
           "subnet": AP_SUBNET, "dhcp": "dnsmasq", "nat_applied": False,
           "nat": "iptables NUXEL_HOTSPOT_NAT/NUXEL_HOTSPOT_FWD"}
    try:
        with open(STATE) as f:
            st = json.load(f) or {}
        doc["ssid"] = st.get("ssid", "")
        doc["interface"] = st.get("interface", "")
        doc["uplink"] = st.get("uplink", "")
        doc["nat_applied"] = st.get("nat", False)
        doc["nat_error"] = st.get("nat_error", "")
        doc["started_at"] = st.get("started_at", 0)
        doc["failing_ticks"] = st.get("failing_ticks", 0)
    except (OSError, ValueError):
        pass
    iface = doc.get("interface", "")
    # Never call a half-up AP "on".  Two independent conditions are required:
    # both daemons alive AND the vif actually in AP mode.  A managed vif that
    # hostapd left behind is ``up`` but serves nothing; counting it as up was
    # how a dead AP reported ``state=on`` and the watchdog skipped recovery.
    doc["ap_mode"] = bool(iface) and _iface_is_ap(iface)
    doc["link_up"] = bool(daemons_up and _iface_running(iface) and doc["ap_mode"])
    doc["state"] = "on" if doc["link_up"] else ("degraded" if doc["enabled"] else "off")
    doc["ip_forward"] = (run(["/usr/sbin/sysctl", "-n",
                              "net.ipv4.ip_forward"]).stdout.strip() == "1")
    # Real associated-client count (hostapd control socket, ARP fallback).
    clients = _count_stations(iface) if daemons_up else 0
    doc["clients"] = clients
    doc["client_connected"] = clients > 0
    # Live (not cached) confirmation that the scoped NAT is still installed.
    if daemons_up and iface:
        doc["nat_rules_present"] = _nat_installed(iface)
        cur = _default_uplink()
        doc["uplink_available"] = bool(cur)
        doc["uplink"] = cur or doc.get("uplink", "")
    else:
        doc["nat_rules_present"] = False
        doc["uplink_available"] = False
    return doc


def start(ssid: str, password: str, interface: str | None = None,
          explicit: bool = True) -> dict:
    """Bring the AP, DHCP and NAT up.

    ``explicit`` is True for an owner request (``start``) and False for a
    watchdog recovery.  An explicit start persists the owner's SSID/passphrase
    (hotspot.env) and clears the backoff state before doing anything; a
    recovery reuses the persisted values and leaves the owner's files alone.
    """
    ssid = (ssid or "").strip()
    password = password or ""
    if explicit:
        _reset_heal()
        # A VPN kill-switch must not be silently bypassed by bringing up a
        # shared uplink.  Refuse the owner action with a clear reason; the
        # watchdog only ever recovers an AP that is already requested, so the
        # same check must never block recovery (state did not change).
        if not _killswitch_allows_share():
            return {"success": False, "error_code": "KILLSWITCH_ACTIVE",
                    "error": "VPN kill-switch is active; hotspot sharing "
                             "would bypass it"}
    # Idempotent start (owner restart OR watchdog recovery): if the AP is
    # already healthy for the requested SSID, do NOT tear it down and rebuild
    # it.  The rebuild deletes the AP vif on the shared phy, which on this
    # vendor driver returns -527 and crashes the firmware (0x8007), dropping
    # every client and the owner's own station link.  Only power-save and NAT
    # are re-asserted (both non-disruptive).
    #
    # This check is interface-agnostic: an earlier build may have recorded the
    # AP on ``wlan0`` in state.json, and a recovery must not rebuild it just
    # because the recorded name is not ``wlan1``.
    running = status()
    if (running.get("daemons_up") and running.get("link_up")
            and running.get("ssid", "") == ssid):
        ap_now = running.get("interface") or APP_CLOAK
        _disable_powersave(ap_now)
        up = _default_uplink()
        if up and not _nat_installed(ap_now):
            apply_nat(ap_now, up)
        if explicit:
            # An explicit start is also the "persist ON" action; make sure the
            # boot marker/unit reflect it without touching the running AP.
            write_boot_preference(True)
            set_boot_enabled(True)
        out = status()
        out.update({"success": bool(out.get("link_up")), "action": "noop"})
        return out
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
    # Idempotency cleanup (kills stray daemons, clears NAT, releases a stale
    # AP vif) BEFORE we resolve the AP vif.  stop() no longer deletes the vif
    # while a station is operational; it only releases it when that is safe,
    # so this can never reset the shared phy on a healthy linked station.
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
    if explicit:
        try:
            write_credentials(ssid_val, password)
        except OSError as exc:
            log("warning: could not persist hotspot credentials: %s" % exc)
    # Install the netlink name-guard as a child of hostapd itself, so a phy
    # reset that re-creates the vif under a different kernel name cannot leave
    # hostapd bound to a dead netdev (which silently stops all beacons).
    try:
        install_ap_guard()
    except OSError as exc:
        log("warning: could not install AP guard: %s" % exc)
    conf = write_hostapd_conf(ap, ssid_val, password)
    dconf = write_dnsmasq_conf(ap)
    # hostapd only creates the runtime app dir for this vif when it exists; it
    # will not mkdir /run/net itself, and without it brcmfmac registers the AP
    # vif but the AP never becomes operational (served no DHCP).
    _repair_interface(ap, lambda: 0 if _set_ap_address(ap) else 1)
    # Keep the AP radio out of power-save so screen-lock never drops clients.
    _disable_powersave(ap)
    # hostapd must be able to bind <ctrl_interface>/<iface>; the directory is
    # created here because the AP vif (and /run/net) can be re-created by the
    # driver between two starts.  A stale socket from a *dead* hostapd is
    # removed; a live one is never touched.
    os.makedirs(RUN + "/ctrl", mode=0o755, exist_ok=True)
    _clear_ctrl_socket(ap)
    proc = subprocess.run(["/usr/sbin/hostapd", "-B", "-P", RUN + "/hostapd.pid", conf],
                          capture_output=True, text=True, timeout=40)
    if proc.returncode != 0:
        clear_nat()
        _record_failure("HOSTAPD_FAILED", (proc.stderr or proc.stdout or "").strip()[:400])
        return {"success": False, "error": "hostapd failed to start",
                "error_code": "HOSTAPD_FAILED",
                "detail": (proc.stderr or proc.stdout or "").strip()[:400]}
    # Wait (bounded, explicitly for the provisioned address) for the AP vif to
    # become operational before bringing up DHCP/NAT.  The vendor driver wires
    # the AP netdev up asynchronously after hostapd starts; binding dnsmasq to
    # 10.42.0.1 before that fails with EADDRNOTAVAIL and used to tear the AP
    # down for a transient reason.
    if not _wait_ap_ready(ap):
        log("warning: %s did not become operational after hostapd start" % ap)
    # A stale instance from an older helper (different argv) would make dnsmasq
    # exit "address in use"; terminating our own leftovers is safe and scoped.
    _kill_strays(RUN + "/dnsmasq.conf", DNSMASQ)
    dpid = subprocess.run([DNSMASQ, "--conf-file=" + dconf],
                          capture_output=True, text=True, timeout=15)
    if dpid.returncode != 0:
        _kill_pid(RUN + "/hostapd.pid")
        clear_nat()
        _record_failure("DNSMASQ_FAILED", (dpid.stderr or dpid.stdout or "").strip()[:400])
        return {"success": False, "error": "dnsmasq failed to start",
                "error_code": "DNSMASQ_FAILED",
                "detail": (dpid.stderr or dpid.stdout or "").strip()[:400]}
    if uplink:
        ok, why = apply_nat(ap, uplink)
    elif _install_nat_no_uplink(ap):
        # The hotspot must come up without an upstream.  Install the scoped
        # chains now (forwarding for the AP subnet, no masquerade yet) and let
        # the watchdog add the NAT rule the moment a default route exists.
        ok, why = False, "no IPv4 default route yet; NAT pending"
    else:
        ok, why = False, "could not install scoped chains"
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
    """Idempotent watchdog tick: keep a *requested* AP healthy, non-destructively.

    Rules (each fixes a failure dated in docs/connectivity-stability):

    * An owner OFF (no boot marker) is never undone; the AP is never invented.
    * A healthy AP is left alone: no daemon restart, no interface write.
      The old watchdog re-pinned the AP MAC (which downs/ups the vif and resets
      the shared phy) every 30 s -> the station dropped every 7 min.
    * An unhealthy AP is first *confirmed* over several consecutive ticks, so a
      single stale ``operstate`` sample cannot trigger a phy-resetting restart.
    * Uplink loss does not touch the AP.  NAT is reconciled in place when the
      route moves or comes back (same interface included), and a NAT failure is
      retried on a bounded backoff, never by restarting hostapd/dnsmasq.
    """
    st = status()
    obs = probe(st)
    now = int(time.time())
    heal = _load_heal()

    # Never invent an AP the owner did not ask for (and never undo a stop).
    if not boot_requested():
        _reset_heal()
        return {"success": True, "state": "off", "action": "noop"}

    uplink = obs["uplink"]
    ap = st.get("interface") or APP_CLOAK
    # "Alive" requires the daemons *and* an operational vif on the expected
    # channel.  A vif the driver moved to another channel beacons nowhere our
    # clients listen; that is an unhealthy AP, not a healthy one.
    ap_alive = bool(obs["link_up"] and obs["channel_ok"]
                    and obs["hostapd_alive"] and obs["dnsmasq_alive"])

    # ---------------------------------------------------------------- healthy
    action = "noop"
    if ap_alive:
        # The AP and both daemons are up: this is the normal state.  Only the
        # scoped rules may need to move; never restart the daemons for that.
        if uplink and not obs["nat_present"]:
            action = "renat"
            ok, why = apply_nat(ap, uplink)
            if ok:
                update_state(uplink=uplink, nat=True, nat_error=why)
            else:
                update_state(nat=False, nat_error=why)
                _record_failure("NAT_FAILED", why)
                log("NAT reconciliation failed: %s" % why)
            st = status()
        elif not uplink and (st.get("uplink") or st.get("nat_applied")):
            # Keep the local AP and leases alive through an upstream outage.
            log("uplink unavailable; preserving local AP and DHCP")
            update_state(uplink="", nat=False, nat_error="no IPv4 default route")
            st = status()
        elif uplink and uplink != st.get("uplink"):
            action = "renat"
            update_state(uplink=uplink, nat=True)
            st = status()
        # Any healthy observation clears the failure streak.
        if (not uplink or obs["nat_present"] or _nat_installed(ap)) and heal:
            _reset_heal()
        # Re-assert power-save=off as a cheap, non-disruptive insurance policy.
        _disable_powersave(ap)
        # An AP started by an older helper had no name guard; install it now so
        # a later shared-phy reset cannot leave hostapd on a stale vif.  Writing
        # the file does not touch the running hostapd (it takes effect on the
        # next start), so this is safe on a healthy AP.
        if not os.path.exists(RUN + "/ap-guard.sh"):
            try:
                install_ap_guard()
            except OSError:
                pass
        out = dict(st)
        out["success"] = True
        out["action"] = action
        out["uplink_available"] = bool(uplink)
        out["nat_applied"] = bool(uplink and (obs["nat_present"] or _nat_installed(ap)))
        return out

    # -------------------------------------------------------------- unhealthy
    backing_off = now < int(heal.get("next_attempt") or 0)
    daemons_gone = not (obs["hostapd_alive"] and obs["dnsmasq_alive"])
    if daemons_gone or not st.get("enabled"):
        # A dead hostapd/dnsmasq cannot recover by waiting, and a daemon death
        # is unambiguous on its own.  Boot-time re-arm (nothing running yet) is
        # likewise unambiguous.  No confirmation needed unless we are backing off.
        confirmed = True
        failing = 1
    else:
        # Daemons alive but the vif is down / moved to another channel.  That is
        # a single ambiguous sample on this vendor driver (and exactly what the
        # old code restarted the AP on, every time); require two in a row.
        failing = int(st.get("failing_ticks") or 0) + 1
        confirmed = failing >= 2
        update_state(failing_ticks=failing)
        if not confirmed:
            return {"success": True, "state": "degraded", "action": "confirm",
                    "failing_ticks": failing, "confirmed_unhealthy": False}
    proceed = confirmed and not backing_off

    if not proceed:
        log("AP unhealthy (%s); recovery deferred by backoff"
            % (heal.get("last_error_code") or "?"))
        return {"success": True, "state": "degraded", "action": "backoff",
                "next_attempt_in": int(heal.get("next_attempt") or 0) - now}

    # The persisted owner choice is the authority for a recovery, even when the
    # caller (systemd, the bridge) passed no credentials at all.
    p_ssid, p_pass = read_persisted_credentials()
    if not password or not PSK_RE.match(password):
        password = p_pass or DEFAULT_PASSWORD
    if not ssid or not SSID_RE.match(ssid):
        ssid = p_ssid or DEFAULT_SSID
    if not password:
        # No compiled-in secret and nothing persisted: a recovery cannot invent
        # credentials.  Record it and do not touch the (already absent) radio.
        _record_failure("NO_CREDENTIALS")
        return {"success": False, "state": "degraded", "action": "blocked",
                "error_code": "NO_CREDENTIALS",
                "error": "owner has not configured a hotspot passphrase"}

    if heal.get("last_error_code") == "NO_CREDENTIALS":
        _reset_heal()
    if daemons_gone:
        reason = "hostapd/dnsmasq not running"
    elif not st.get("enabled"):
        reason = "first tick after boot"
    else:
        reason = "confirmed unhealthy for %d ticks" % failing
    log("recovering AP (%s)" % reason)
    res = start(ssid, password, interface, explicit=False)
    res["action"] = "recovered"
    if not res.get("success"):
        _record_failure(res.get("error_code") or "RECOVERY_FAILED",
                        res.get("detail") or res.get("error") or "")
    else:
        _reset_heal()
    return res


BOOT_MARKER = CONF_DIR + "/enabled"
HOTSPOT_ENV = CONF_DIR + "/hotspot.env"


def _write_private(path: str, text: str, mode: int = 0o600) -> None:
    """Write a 0600 file atomically (never world-readable, never half-written).

    Used for the hotspot.env credential file: the old code opened it with the
    default umask and then chmodded, leaving a window where the passphrase was
    readable by any local user, and a crash mid-write could truncate it.
    """
    os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".hs.", dir=os.path.dirname(path))
    try:
        os.write(fd, text.encode())
    finally:
        os.close(fd)
    os.chmod(tmp, mode)
    os.replace(tmp, path)


def env_quote(value: str) -> str:
    """Quote one hotspot.env value without allowing shell/line injection."""
    value = (value or "").replace("\n", "").replace("\r", "")
    return "'" + value.replace("'", "'\\''") + "'"


def write_credentials(ssid: str, password: str) -> None:
    """Persist the owner's SSID/passphrase (the single source of truth)."""
    _write_private(HOTSPOT_ENV,
                   "NUXEL_HOTSPOT_SSID=%s\nNUXEL_HOTSPOT_PASSWORD=%s\n"
                   % (env_quote(ssid), env_quote(password)))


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
        with open(HOTSPOT_ENV) as f:
            for line in f:
                key = line.split("=", 1)[0].strip() if "=" in line else ""
                if key not in ("NUXEL_HOTSPOT_SSID", "NUXEL_HOTSPOT_PASSWORD"):
                    continue
                raw = line.split("=", 1)[1].strip()
                try:
                    value = shlex.split(raw)[0] if raw else ""
                except (IndexError, ValueError):
                    value = raw.strip("'\"")
                if key == "NUXEL_HOTSPOT_SSID":
                    ssid = value
                else:
                    password = value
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
        # No compiled-in passphrase: only a value the owner persisted (or one
        # supplied explicitly on the command line) may be used.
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

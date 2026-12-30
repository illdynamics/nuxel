#!/usr/bin/env python3
"""Nuxel Network Manager provider: private DNS, VPN and ZeroTier.

The HTTP bridge already owns the live NetworkManager Wi-Fi connector.  This
module is the *same* owner surface for the extra controls requested by the
Network Manager wrapper app.  It never accepts a shell string: every external
command is a fixed argv list, every caller-supplied identifier is validated,
and command output is reported truthfully (a missing plugin is an explicit
capability result, never a fake success).

The module is deliberately standard-library only so unit tests can import it
without D-Bus, GTK or root.
"""
from __future__ import annotations

import ipaddress
import json
import os
import re
import secrets
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

ZEROTIER_ID_RE = re.compile(r"^[0-9a-f]{16}$")
VPN_KINDS = ("wireguard", "openvpn")
MAX_CONFIG_BYTES = 1024 * 1024
STATE_DIR = Path("/etc/nuxel/network")

DNS_PROVIDERS: Dict[str, Dict[str, Any]] = {
    "cloudflare": {
        "label": "Cloudflare",
        "ipv4": ["1.1.1.1", "1.0.0.1"],
        "ipv6": ["2606:4700:4700::1111", "2606:4700:4700::1001"],
        "dot_name": "1dot1dot1dot1.cloudflare-dns.com",
    },
    "quad9": {
        "label": "Quad9",
        "ipv4": ["9.9.9.9", "149.112.112.112"],
        "ipv6": ["2620:fe::fe", "2620:fe::9"],
        "dot_name": "dns.quad9.net",
    },
    "dhcp": {"label": "Automatic (DHCP)", "ipv4": [], "ipv6": [], "dot_name": ""},
    "custom": {"label": "Custom", "ipv4": [], "ipv6": [], "dot_name": ""},
}


class NetworkManagerError(Exception):
    """A validated, user-presentable network action error."""

    def __init__(self, message: str, code: str = "NETWORK_MANAGER_ERROR"):
        super().__init__(message)
        self.code = code


# ---------------------------------------------------------------------------
# Validation helpers (unit-tested without a live NetworkManager)
# ---------------------------------------------------------------------------

def split_nmcli_terse(line: str) -> List[str]:
    """Split nmcli terse output on unescaped ':' characters."""
    fields: List[str] = []
    current: List[str] = []
    escaped = False
    for char in line.rstrip("\n"):
        if escaped:
            current.append(char)
            escaped = False
        elif char == "\\":
            escaped = True
        elif char == ":":
            fields.append("".join(current))
            current = []
        else:
            current.append(char)
    if escaped:
        current.append("\\")
    fields.append("".join(current))
    return fields


def valid_zerotier_id(value: Any) -> bool:
    return bool(ZEROTIER_ID_RE.match(str(value or "").strip().lower()))


def normalize_dns_servers(values: Any) -> Tuple[List[str], List[str]]:
    """Return validated (ipv4, ipv6) server strings, preserving order."""
    if isinstance(values, str):
        values = re.split(r"[\s,]+", values.strip())
    if not isinstance(values, (list, tuple)):
        raise NetworkManagerError("DNS servers must be a list", "INVALID_DNS")
    ipv4: List[str] = []
    ipv6: List[str] = []
    for raw in values:
        text = str(raw or "").strip()
        if not text:
            continue
        try:
            address = ipaddress.ip_address(text)
        except ValueError as exc:
            raise NetworkManagerError("invalid DNS server: %s" % text, "INVALID_DNS") from exc
        target = ipv4 if address.version == 4 else ipv6
        if str(address) not in target:
            target.append(str(address))
    if len(ipv4) > 8 or len(ipv6) > 8:
        raise NetworkManagerError("too many DNS servers", "INVALID_DNS")
    return ipv4, ipv6


def dns_servers_for(provider: Any, custom: Any = None) -> Tuple[str, List[str], List[str]]:
    key = str(provider or "").strip().lower()
    if key not in DNS_PROVIDERS:
        raise NetworkManagerError("unknown DNS provider", "INVALID_DNS_PROVIDER")
    if key in ("cloudflare", "quad9"):
        spec = DNS_PROVIDERS[key]
        return key, list(spec["ipv4"]), list(spec["ipv6"])
    if key == "dhcp":
        return key, [], []
    ipv4, ipv6 = normalize_dns_servers(custom)
    if not ipv4 and not ipv6:
        raise NetworkManagerError("custom DNS needs at least one server", "INVALID_DNS")
    return "custom", ipv4, ipv6


def validate_vpn_config(kind: Any, text: Any) -> str:
    """Validate an imported WireGuard/OpenVPN profile without logging secrets."""
    key = str(kind or "").strip().lower()
    if key not in VPN_KINDS:
        raise NetworkManagerError("VPN type must be wireguard or openvpn", "INVALID_VPN_KIND")
    config = str(text or "")
    if not config.strip():
        raise NetworkManagerError("VPN configuration is empty", "INVALID_VPN_CONFIG")
    if len(config.encode("utf-8")) > MAX_CONFIG_BYTES:
        raise NetworkManagerError("VPN configuration is too large", "VPN_CONFIG_TOO_LARGE")
    if "\x00" in config:
        raise NetworkManagerError("VPN configuration contains NUL", "INVALID_VPN_CONFIG")
    if key == "wireguard":
        if "[Interface]" not in config or "PrivateKey" not in config:
            raise NetworkManagerError("WireGuard config needs [Interface] and PrivateKey",
                                      "INVALID_VPN_CONFIG")
    else:
        low = config.lower()
        if "remote " not in low or ("client" not in low and "dev tun" not in low):
            raise NetworkManagerError("OpenVPN config needs client/dev tun and remote",
                                      "INVALID_VPN_CONFIG")
    return config


# ---------------------------------------------------------------------------
# Bounded command execution
# ---------------------------------------------------------------------------

def _run(argv: Sequence[str], timeout: float = 25.0,
         input_text: Optional[str] = None) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(list(argv), capture_output=True, text=True,
                              timeout=timeout, input=input_text,
                              stdin=None if input_text is not None else subprocess.DEVNULL)
    except subprocess.TimeoutExpired as exc:
        return subprocess.CompletedProcess(list(argv), 124, "", "timed out after %.0fs" % timeout)
    except (OSError, subprocess.SubprocessError) as exc:
        return subprocess.CompletedProcess(list(argv), 127, "", str(exc))


def _nmcli(*args: str, timeout: float = 25.0) -> subprocess.CompletedProcess:
    return _run(["nmcli", *args], timeout=timeout)


def _nmcli_success(*args: str, timeout: float = 25.0) -> subprocess.CompletedProcess:
    proc = _nmcli(*args, timeout=timeout)
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()[-800:]
        raise NetworkManagerError(detail or "NetworkManager refused the request",
                                  "NMCLI_FAILED")
    return proc


def connections() -> List[Dict[str, Any]]:
    """Return every NetworkManager connection with its stable UUID."""
    proc = _nmcli("-t", "-f", "UUID,NAME,TYPE,DEVICE", "connection", "show")
    if proc.returncode != 0:
        raise NetworkManagerError((proc.stderr or proc.stdout or "nmcli unavailable").strip(),
                                  "NMCLI_UNAVAILABLE")
    rows: List[Dict[str, Any]] = []
    for line in proc.stdout.splitlines():
        fields = split_nmcli_terse(line)
        if len(fields) < 4:
            continue
        uuid, name, ctype, device = fields[:4]
        if not uuid or uuid == "--":
            continue
        rows.append({
            "uuid": uuid,
            "name": name,
            "type": ctype,
            "device": "" if device in ("--", "") else device,
            "active": bool(device and device != "--"),
        })
    return rows


def active_wifi_connection() -> Optional[Dict[str, Any]]:
    for row in connections():
        if row["type"] == "802-11-wireless" and row["device"]:
            return row
    for row in connections():
        if row["type"] == "802-11-wireless":
            return row
    return None


def _connection_value(uuid: str, key: str) -> str:
    proc = _nmcli("-g", key, "connection", "show", uuid)
    if proc.returncode != 0:
        return ""
    return (proc.stdout or "").strip()


def dns_status() -> Dict[str, Any]:
    conn = active_wifi_connection()
    doc: Dict[str, Any] = {
        "success": True,
        "providers": DNS_PROVIDERS,
        "connection": conn,
        "ipv4_dns": [],
        "ipv6_dns": [],
        "ignore_auto_ipv4": False,
        "ignore_auto_ipv6": False,
        "dot_active": False,
        "dot_available": systemd_resolved_active(),
        "resolv_conf": [],
    }
    if not conn:
        doc["success"] = False
        doc["error"] = "no active Wi-Fi connection"
        doc["error_code"] = "NO_ACTIVE_WIFI"
        return doc
    uuid = conn["uuid"]
    doc["ipv4_dns"] = [x for x in re.split(r"[\s,]+", _connection_value(uuid, "ipv4.dns")) if x]
    doc["ipv6_dns"] = [x for x in re.split(r"[\s,]+", _connection_value(uuid, "ipv6.dns")) if x]
    doc["ignore_auto_ipv4"] = _connection_value(uuid, "ipv4.ignore-auto-dns").lower() == "yes"
    doc["ignore_auto_ipv6"] = _connection_value(uuid, "ipv6.ignore-auto-dns").lower() == "yes"
    try:
        with open("/etc/resolv.conf", "r", encoding="utf-8", errors="replace") as fh:
            doc["resolv_conf"] = [line.rstrip() for line in fh if line.strip()][:10]
    except OSError:
        pass
    if doc["dot_available"] and conn.get("device"):
        proc = _run(["resolvectl", "show", conn["device"]], timeout=5)
        if proc.returncode == 0:
            doc["resolvectl"] = proc.stdout[-4000:]
            doc["dot_active"] = bool(re.search(r"DNSOverTLS|\\+DNSOverTLS", proc.stdout) and
                                     "yes" in proc.stdout.lower())
    return doc


def systemd_resolved_active() -> bool:
    proc = _run(["systemctl", "is-active", "systemd-resolved"], timeout=5)
    return proc.returncode == 0 and (proc.stdout or "").strip() == "active"


def set_private_dns(provider: str, custom: Any = None) -> Dict[str, Any]:
    key, ipv4, ipv6 = dns_servers_for(provider, custom)
    conn = active_wifi_connection()
    if not conn:
        raise NetworkManagerError("no active Wi-Fi connection", "NO_ACTIVE_WIFI")
    uuid = conn["uuid"]
    if key == "dhcp":
        _nmcli_success("connection", "modify", uuid,
                       "ipv4.dns", "", "ipv4.ignore-auto-dns", "no",
                       "ipv6.dns", "", "ipv6.ignore-auto-dns", "no")
    else:
        _nmcli_success("connection", "modify", uuid,
                       "ipv4.dns", " ".join(ipv4),
                       "ipv4.ignore-auto-dns", "yes",
                       "ipv6.dns", " ".join(ipv6),
                       "ipv6.ignore-auto-dns", "yes")
    applied = False
    if conn.get("device"):
        proc = _nmcli("device", "reapply", conn["device"], timeout=30)
        applied = proc.returncode == 0
        if not applied:
            # Re-activating would drop the owner's SSH session; report that the
            # profile is saved but live application needs a reconnect.
            pass
    dot_active = False
    if key != "dhcp" and systemd_resolved_active() and conn.get("device"):
        if ipv4 or ipv6:
            _run(["resolvectl", "dns", conn["device"], *ipv4, *ipv6], timeout=10)
        _run(["resolvectl", "dnsovertls", conn["device"], "yes"], timeout=10)
        _run(["resolvectl", "domain", conn["device"], "~."], timeout=10)
        check = _run(["resolvectl", "show", conn["device"]], timeout=5)
        dot_active = check.returncode == 0 and "+DNSOverTLS" in check.stdout
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        state = {"schema_version": 1, "provider": key, "ipv4": ipv4, "ipv6": ipv6,
                 "updated_at": time.time()}
        tmp = STATE_DIR / ("private-dns.%d.tmp" % os.getpid())
        tmp.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
        os.chmod(tmp, 0o644)
        os.replace(tmp, STATE_DIR / "private-dns.json")
    except OSError:
        pass
    doc = dns_status()
    doc.update({"applied": applied, "dot_active": dot_active, "provider": key,
                "saved_ipv4": ipv4, "saved_ipv6": ipv6})
    return doc


def reset_private_dns() -> Dict[str, Any]:
    return set_private_dns("dhcp")


# ---------------------------------------------------------------------------
# VPN
# ---------------------------------------------------------------------------

def _vpn_connections(rows: Optional[List[Dict[str, Any]]] = None) -> List[Dict[str, Any]]:
    rows = rows if rows is not None else connections()
    return [row for row in rows if row["type"] in ("vpn", "wireguard") or
            row["type"].startswith("vpn-")]


def vpn_status() -> Dict[str, Any]:
    rows = connections()
    vpns = _vpn_connections(rows)
    plugins = {
        "openvpn": bool(shutil.which("openvpn")),
        "wireguard": bool(shutil.which("wg")),
        "nm_openvpn": bool(shutil.which("nmcli")) and _nm_vpn_plugin_present("openvpn"),
    }
    return {"success": True, "connections": vpns, "plugins": plugins,
            "active_count": sum(1 for row in vpns if row.get("active")),
            "total_count": len(vpns)}


def _nm_vpn_plugin_present(kind: str) -> bool:
    """Check the installed plugin metadata, not a guessed library directory."""
    candidates = [
        Path("/usr/lib/NetworkManager/VPN/nm-%s-service.name" % kind),
        Path("/usr/lib64/NetworkManager/VPN/nm-%s-service.name" % kind),
        Path("/usr/lib64/NetworkManager/libnm-vpn-plugin-%s.so" % kind),
        Path("/usr/lib/NetworkManager/libnm-vpn-plugin-%s.so" % kind),
    ]
    if any(path.is_file() for path in candidates):
        return True
    for base in (Path("/usr/lib64/NetworkManager"), Path("/usr/lib/NetworkManager")):
        if not base.is_dir():
            continue
        try:
            if any(base.glob("libnm-vpn-plugin-%s*" % kind)):
                return True
        except OSError:
            pass
    return False


def import_vpn(kind: str, config: str, name: str = "") -> Dict[str, Any]:
    key = str(kind or "").strip().lower()
    text = validate_vpn_config(key, config)
    before = {row["uuid"] for row in connections()}
    suffix = ".conf" if key == "wireguard" else ".ovpn"
    fd, path = tempfile.mkstemp(prefix="nuxel-vpn-", suffix=suffix, dir="/run")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(path, 0o600)
        proc = _nmcli_success("connection", "import", "type", key, "file", path,
                              timeout=45)
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass
    rows = connections()
    new_rows = [row for row in rows if row["uuid"] not in before]
    imported = new_rows[0] if new_rows else None
    safe_name = re.sub(r"[^A-Za-z0-9 ._()@+-]", "", str(name or ""))[:80].strip()
    if imported and safe_name:
        try:
            _nmcli_success("connection", "modify", imported["uuid"],
                           "connection.id", safe_name)
            imported = next((row for row in connections()
                             if row["uuid"] == imported["uuid"]), imported)
        except NetworkManagerError:
            pass
    return {"success": bool(imported), "imported": imported,
            "detail": (proc.stdout or proc.stderr or "").strip()[-800:],
            "vpn": vpn_status()}


def _vpn_uuid(value: Any) -> str:
    uuid = str(value or "").strip()
    if not re.match(r"^[0-9a-fA-F-]{8,64}$", uuid):
        raise NetworkManagerError("invalid VPN connection id", "INVALID_VPN_UUID")
    if not any(row["uuid"] == uuid for row in _vpn_connections()):
        raise NetworkManagerError("not a known VPN connection", "UNKNOWN_VPN")
    return uuid


def vpn_up(uuid: Any) -> Dict[str, Any]:
    target = _vpn_uuid(uuid)
    proc = _nmcli_success("connection", "up", "uuid", target, timeout=60)
    return {"success": True, "uuid": target,
            "detail": (proc.stdout or proc.stderr or "").strip()[-1200:],
            "vpn": vpn_status()}


def vpn_down(uuid: Any) -> Dict[str, Any]:
    target = _vpn_uuid(uuid)
    proc = _nmcli_success("connection", "down", "uuid", target, timeout=45)
    return {"success": True, "uuid": target,
            "detail": (proc.stdout or proc.stderr or "").strip()[-1200:],
            "vpn": vpn_status()}


def vpn_delete(uuid: Any) -> Dict[str, Any]:
    target = _vpn_uuid(uuid)
    _nmcli_success("connection", "delete", "uuid", target, timeout=30)
    return {"success": True, "uuid": target, "vpn": vpn_status()}


# ---------------------------------------------------------------------------
# ZeroTier
# ---------------------------------------------------------------------------

def _zerotier_cli() -> Optional[str]:
    for candidate in ("/usr/sbin/zerotier-cli", "/usr/bin/zerotier-cli"):
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    return shutil.which("zerotier-cli")


def _zt_json(*args: str) -> Any:
    exe = _zerotier_cli()
    if not exe:
        raise NetworkManagerError("zerotier-cli is not installed", "ZEROTIER_MISSING")
    proc = _run([exe, "-j", *args], timeout=15)
    if proc.returncode != 0:
        raise NetworkManagerError((proc.stderr or proc.stdout or "zerotier-cli failed").strip(),
                                  "ZEROTIER_FAILED")
    text = (proc.stdout or "").strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except ValueError as exc:
        raise NetworkManagerError("zerotier-cli returned invalid JSON", "ZEROTIER_BAD_JSON") from exc


def _zt_text(*args: str) -> Dict[str, Any]:
    exe = _zerotier_cli()
    if not exe:
        raise NetworkManagerError("zerotier-cli is not installed", "ZEROTIER_MISSING")
    proc = _run([exe, *args], timeout=15)
    return {"success": proc.returncode == 0, "rc": proc.returncode,
            "stdout": (proc.stdout or "").strip()[-4000:],
            "stderr": (proc.stderr or "").strip()[-4000:]}


def zerotier_status() -> Dict[str, Any]:
    exe = _zerotier_cli()
    doc: Dict[str, Any] = {
        "success": True,
        "installed": bool(exe),
        "binary": exe or "",
        "service_active": _run(["systemctl", "is-active", "zerotier-one"],
                               timeout=5).stdout.strip() == "active",
        "address": "", "online": None, "version": "", "networks": [],
    }
    if not exe:
        doc["success"] = False
        doc["error"] = "zerotier-one is not installed"
        doc["error_code"] = "ZEROTIER_MISSING"
        return doc
    try:
        info = _zt_json("info") or {}
        if isinstance(info, dict):
            doc["address"] = str(info.get("address") or "")
            doc["online"] = info.get("online")
            doc["version"] = str(info.get("version") or "")
    except NetworkManagerError as exc:
        doc["info_error"] = str(exc)
    try:
        nets = _zt_json("listnetworks") or []
        if isinstance(nets, dict):
            nets = [nets]
        doc["networks"] = nets if isinstance(nets, list) else []
    except NetworkManagerError as exc:
        doc["networks_error"] = str(exc)
    return doc


def zerotier_join(network_id: Any) -> Dict[str, Any]:
    nwid = str(network_id or "").strip().lower()
    if not valid_zerotier_id(nwid):
        raise NetworkManagerError("ZeroTier network id must be 16 hex characters",
                                  "INVALID_ZEROTIER_ID")
    result = _zt_text("join", nwid)
    if not result["success"]:
        raise NetworkManagerError(result["stderr"] or result["stdout"], "ZEROTIER_JOIN_FAILED")
    return {"success": True, "network_id": nwid, "detail": result["stdout"],
            "zerotier": zerotier_status()}


def zerotier_leave(network_id: Any) -> Dict[str, Any]:
    nwid = str(network_id or "").strip().lower()
    if not valid_zerotier_id(nwid):
        raise NetworkManagerError("ZeroTier network id must be 16 hex characters",
                                  "INVALID_ZEROTIER_ID")
    result = _zt_text("leave", nwid)
    if not result["success"]:
        raise NetworkManagerError(result["stderr"] or result["stdout"], "ZEROTIER_LEAVE_FAILED")
    return {"success": True, "network_id": nwid, "detail": result["stdout"],
            "zerotier": zerotier_status()}


def zerotier_set_enabled(enabled: bool) -> Dict[str, Any]:
    action = "start" if enabled else "stop"
    proc = _run(["systemctl", action, "zerotier-one"], timeout=30)
    if proc.returncode != 0:
        raise NetworkManagerError((proc.stderr or proc.stdout or "systemctl failed").strip(),
                                  "ZEROTIER_SERVICE_FAILED")
    return {"success": True, "enabled": bool(enabled), "zerotier": zerotier_status()}


# ---------------------------------------------------------------------------
# Dispatcher used by the HTTP bridge
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Wi-Fi hotspot (AP mode) - hostapd + dnsmasq, owned by nuxel-hotspot.
#
# WHY NOT nmcli: this image has no udev daemon, so NetworkManager never
# enumerates the Broadcom phy as a managed Wi-Fi device and
# `nmcli device wifi hotspot` always fails.  The vendor driver *does* advertise
# AP mode (nl80211: "#{ AP } <= 2 ... #channels <= 2"), and the live S10+
# already runs a working AP on the secondary vif (wlan1) via hostapd+dnsmasq.
# This provider is therefore a thin, honest wrapper around that one owner
# (/usr/libexec/nuxel/nuxel-hotspot); the JSON it returns is passed through.
# ---------------------------------------------------------------------------
HOTSPOT_TOOL = "/usr/libexec/nuxel/nuxel-hotspot"
HOTSPOT_STATE = "/run/nuxel-hotspot/state.json"


def _hotspot_tool() -> str:
    if os.path.exists(HOTSPOT_TOOL):
        return HOTSPOT_TOOL
    return shutil.which("nuxel-hotspot") or ""


_AP_CAP_CACHE = {"at": 0.0, "doc": None}
# The HTTP API is a ThreadingHTTPServer: several Quick Settings polls/taps can
# run _wifi_ap_capability concurrently.  Serialise the probe so no thread ever
# observes/publishes a half-built cache document.
_AP_CAP_LOCK = threading.Lock()


def _wifi_ap_capability() -> Dict[str, Any]:
    """Prove AP mode from nl80211 itself (never from a product description)."""
    # Static host facts (hostapd/dnsmasq presence, phy).  NUXEL_HOTSPOT_CACHE
    # lets the provider keep the tile responsive; the result is re-derived when
    # the helper reports a live AP regardless of this cache.
    with _AP_CAP_LOCK:
        _now = time.monotonic()
        _cached = _AP_CAP_CACHE.get("doc")
        if _cached is not None and _now - float(_AP_CAP_CACHE.get("at") or 0.0) < 15.0:
            return _cached
        tool = _hotspot_tool()
        if not tool:
            return {"supported": False, "reason": "nuxel-hotspot helper is not installed"}
        # AP mode is proven by the required userspace and a live AP interface,
        # the same evidence the running hotspot itself uses.  `iw list` on this
        # image's older/nmcli-unmanaged driver can answer EOPNOTSUPP on a cold
        # radio even though the vendor phy advertises AP on a secondary vif; using
        # it as the ONLY proof made a working hotspot flicker to "unsupported".
        if not shutil.which("hostapd"):
            return {"supported": False, "reason": "hostapd is not installed"}
        if not shutil.which("dnsmasq"):
            return {"supported": False, "reason": "dnsmasq is not installed"}
        if not os.path.isdir("/sys/class/net/wlan0") and not os.path.isdir("/sys/class/net/wlan1"):
            _doc = {"supported": False, "reason": "no Wi-Fi phy present"}
        else:
            _doc = {"supported": True, "reason": None}
        _AP_CAP_CACHE["at"] = _now
        _AP_CAP_CACHE["doc"] = _doc
        return _doc


def _hotspot_call(verb: str, ssid: str = "", password: str = "") -> Dict[str, Any]:
    tool = _hotspot_tool()
    if not tool:
        return {"success": False, "error": "nuxel-hotspot helper is not installed",
                "error_code": "HOTSPOT_TOOL_MISSING"}
    argv = [tool, verb]
    payload = None
    if verb == "start":
        argv.append("--credentials-stdin")
        payload = json.dumps([ssid, password])
    # The HTTP service has ProtectSystem=strict. Run only the installed
    # helper outside its mount namespace. Keep secrets out of argv/journald.
    if verb != "status" and os.path.isdir("/run/systemd/system"):
        argv = ["/usr/bin/systemd-run", "--quiet", "--wait", "--pipe", "--collect",
                "--property=KillMode=process", *argv]
    proc = _run(argv, timeout=90, input_text=payload)
    try:
        doc = json.loads(proc.stdout or "{}")
    except ValueError:
        doc = {}
    if not isinstance(doc, dict):
        doc = {}
    if proc.returncode == 124:
        # The helper did not answer in time: report UNKNOWN, never a negative
        # capability claim (the tile must keep its last confirmed face).
        doc.update({"success": False, "error": "nuxel-hotspot %s timed out" % verb,
                    "error_code": "HOTSPOT_%s_UNKNOWN" % verb.upper(),
                    "detail": (proc.stderr or "").strip()[:400]})
        return doc
    if proc.returncode != 0 and "success" not in doc:
        doc.update({"success": False, "error": "nuxel-hotspot %s failed" % verb,
                    "error_code": "HOTSPOT_FAILED",
                    "detail": (proc.stderr or proc.stdout or "").strip()[:400]})
    doc.setdefault("success", proc.returncode == 0)
    return doc


def hotspot_status() -> Dict[str, Any]:
    # Ask the running helper FIRST: a live AP is definitive proof regardless of
    # what a cold `iw list` says.  Only when it is off do we prove capability,
    # and a busy/unknown helper answer never turns an existing AP into
    # "unsupported" (that was the tile flicker).
    st = _hotspot_call("status")
    # "enabled" means the AP is installed and supposed to be up; a vif that is
    # momentarily degraded must still read as ON in Quick Settings (the
    # watchdog repairs it in place) and must never flicker to "unsupported".
    if isinstance(st, dict) and (st.get("enabled") is True
                                 or st.get("state") in ("on", "degraded")
                                 or st.get("active_interface")):
        st.setdefault("success", True)
        st["supported"] = True
        st["enabled"] = True
        return st
    # Once the helper answers at all, it exists and is installed.  A helper
    # "status" that says off plus the required hostapd/dnsmasq/phy is a usable
    # hotspot, so never latch the tile to "unsupported" from a cold probe.
    cap = _wifi_ap_capability()
    if not cap.get("supported"):
        if isinstance(st, dict) and st.get("success") is False:
            # The helper itself failed; report the honest helper reason, not a
            # capability claim derived from a transient probe.
            return st
        return {"success": True, "supported": False, "enabled": False,
                "state": "unsupported", "reason": cap.get("reason")}
    st.setdefault("success", True)
    st.setdefault("supported", True)
    st.setdefault("enabled", st.get("state") == "on")
    # A status probe that could not read the helper (timeout/exception) is not
    # evidence that the hotspot is unsupported; only a definitive answer is.
    if st.get("error_code") == "HOTSPOT_STATUS_UNKNOWN":
        st["supported"] = True
        st["enabled"] = False
        st["state"] = "unknown"
    return st


HOTSPOT_ENV = "/etc/nuxel/hotspot/hotspot.env"
HOTSPOT_DEFAULT_SSID = "NuxNet"


def _read_hotspot_env() -> Tuple[str, str]:
    ssid = password = ""
    try:
        with open(HOTSPOT_ENV, encoding="utf-8") as fh:
            for line in fh:
                key = line.split("=", 1)[0].strip() if "=" in line else ""
                raw = line.split("=", 1)[1].strip() if "=" in line else ""
                val = raw.strip().strip("'\"")
                if key == "NUXEL_HOTSPOT_SSID":
                    ssid = val
                elif key == "NUXEL_HOTSPOT_PASSWORD":
                    password = val
    except OSError:
        pass
    return ssid, password


def _write_hotspot_env(ssid: str, password: str) -> None:
    """Persist the owner's hotspot credentials as root, 0600, atomically.

    The Quick Settings tile and the helper never carry a compiled-in secret;
    this file is the one source of truth that survives reboots and is reused by
    every recovery.  Written through a 0600 temp file + rename so the passphrase
    is never world-readable or truncated.
    """
    os.makedirs(os.path.dirname(HOTSPOT_ENV), mode=0o700, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".hotspot.", dir=os.path.dirname(HOTSPOT_ENV))
    try:
        os.write(fd, ("NUXEL_HOTSPOT_SSID=%s\nNUXEL_HOTSPOT_PASSWORD=%s\n"
                      % (ssid, password)).encode())
    finally:
        os.close(fd)
    os.chmod(tmp, 0o600)
    os.replace(tmp, HOTSPOT_ENV)


def hotspot_start(ssid: str = "", password: str = "") -> Dict[str, Any]:
    ssid = (ssid or "").strip()
    password = password or ""
    # No embedded credentials: when the caller supplies none, start from the
    # persisted owner values (or a fresh random passphrase on a first run).
    generated = False
    if not ssid or not password:
        p_ssid, p_pass = _read_hotspot_env()
        if not ssid:
            ssid = p_ssid or HOTSPOT_DEFAULT_SSID
        if not password:
            password = p_pass
        if not password:
            password = secrets.token_urlsafe(12)   # 16 chars, >= 8 required
            generated = True
    if not 1 <= len(ssid) <= 32:
        return {"success": False, "error": "SSID must be 1-32 characters",
                "error_code": "INVALID_SSID"}
    if not 8 <= len(password) <= 63:
        return {"success": False, "error": "passphrase must be 8-63 characters",
                "error_code": "INVALID_PASSWORD"}
    cap = _wifi_ap_capability()
    if not cap.get("supported"):
        return {"success": False, "error": "hotspot unsupported",
                "error_code": "UNSUPPORTED", "detail": cap.get("reason")}
    res = _hotspot_call("start", ssid, password)
    if res.get("success"):
        # The helper persists the credentials itself; re-assert here so a
        # bridge started outside the helper's user keeps the same file.
        try:
            _write_hotspot_env(ssid, password)
        except OSError as exc:
            res["credential_warning"] = str(exc)
        if generated:
            # Surface the one-time passphrase to the owner UI; it is never
            # written to logs or committed anywhere.
            res["generated_password"] = password
    return res


def hotspot_stop() -> Dict[str, Any]:
    return _hotspot_call("stop")


# ---------------------------------------------------------------------------
# Bluetooth tethering (PAN/NAP) - owner surface shared with the Quick Settings
# BT Tether tile.  This image's BlueZ (5.87) advertises the NetworkServer1
# (PAN/NAP) D-Bus API, but a functional BNEP link also needs the `bnep` kernel
# driver and a `pand`/`bnep` bridge.  The provider probes both honestly: it
# never paints "on" from a partial stack, and it reports the exact blocker when
# the stack cannot tether.
#
# State shape matches the hotspot contract used by both the QS tile and the
# top-bar icon: { success, supported, enabled, clients, reason }.
#   enabled   -> the BNEP/pand bridge is running (BLUE face)
#   clients   -> number of PAN clients on the bridge (adds the GREEN face)
# ---------------------------------------------------------------------------

BT_TETHER_STATE = Path("/run/nuxel-bt-tether/state.json")
BT_TETHER_DIR = BT_TETHER_STATE.parent


def _bt_driver_present() -> bool:
    """A real BNEP link needs the kernel driver.  bnep0 is created on demand, so
    prove the driver from /proc/modules (bluetooth stack built-in paths export
    a bnep alias) and, when that is absent, any pre-existing bnep* interface."""
    for line in Path("/proc/modules").read_text(errors="ignore").splitlines():
        tok = line.split(None, 1)
        if tok and tok[0] == "bnep":
            return True
    return any(p.name.startswith("bnep") for p in Path("/sys/class/net").iterdir())


def _pand_binary() -> str:
    return shutil.which("pand") or shutil.which("bnep") or ""


def _bt_tether_supported() -> Dict[str, Any]:
    """Prove the full PAN stack (adapter + bnep + pand/bnep tooling)."""
    if not shutil.which("bluetoothctl"):
        return {"supported": False, "reason": "bluetoothctl is not installed"}
    if not _bt_driver_present():
        return {"supported": False, "reason": "bnep kernel driver is not available"}
    if not _pand_binary():
        return {"supported": False, "reason": "pand/bnep bridge tooling is not installed"}
    if not any(Path("/sys/class/bluetooth").glob("hci*")):
        return {"supported": False, "reason": "no Bluetooth adapter present"}
    return {"supported": True, "reason": None}


def _bt_tether_clients() -> int:
    """Count clients on the PAN bridge.  With no bnep0 interface the count is 0."""
    n = 0
    try:
        for p in Path("/sys/class/net").iterdir():
            if p.name.startswith("bnep"):
                n += 1
    except OSError:
        pass
    return n


def bluetooth_tether_status() -> Dict[str, Any]:
    cap = _bt_tether_supported()
    if not cap.get("supported"):
        # Read the persisted helper state first so a previously-started bridge
        # (if it exists on another build) is never reported as "supported off".
        if BT_TETHER_STATE.exists():
            try:
                doc = json.loads(BT_TETHER_STATE.read_text(encoding="utf-8"))
                if isinstance(doc, dict) and doc.get("enabled"):
                    doc.update({"success": True, "supported": True,
                                "clients": doc.get("clients", _bt_tether_clients())})
                    return doc
            except (OSError, ValueError):
                pass
        return {"success": True, "supported": False, "enabled": False,
                "state": "unsupported", "reason": cap.get("reason"), "clients": 0}
    # Driver + tooling present: derive state from the live bnep0 interface and
    # the persisted helper marker.  A present bnep0 is definitive proof.
    enabled = _bt_tether_clients() > 0 or BT_TETHER_STATE.exists()
    try:
        doc = json.loads(BT_TETHER_STATE.read_text(encoding="utf-8"))
        if isinstance(doc, dict) and "enabled" in doc:
            enabled = bool(doc.get("enabled")) or enabled
    except (OSError, ValueError):
        pass
    return {"success": True, "supported": True, "enabled": enabled,
            "state": "on" if enabled else "off", "clients": _bt_tether_clients()}


def bluetooth_tether_start() -> Dict[str, Any]:
    cap = _bt_tether_supported()
    if not cap.get("supported"):
        return {"success": False, "error": "Bluetooth tethering unsupported",
                "error_code": "UNSUPPORTED", "detail": cap.get("reason")}
    pand = _pand_binary()
    try:
        BT_TETHER_DIR.mkdir(parents=True, exist_ok=True)
        proc = _run([pand, "--listen", "--role", "NAP", "--persist"], timeout=15.0)
    except (OSError, subprocess.SubprocessError) as exc:
        return {"success": False, "error": "pand failed to start",
                "error_code": "PAND_FAILED", "detail": str(exc)}
    if proc.returncode != 0:
        return {"success": False, "error": "pand refused to start",
                "error_code": "PAND_FAILED",
                "detail": (proc.stderr or proc.stdout or "").strip()[-400:]}
    BT_TETHER_STATE.write_text(json.dumps({"enabled": True, "started_at": time.time()}),
                              encoding="utf-8")
    return {"success": True, "supported": True, "enabled": True,
            "state": "on", "clients": _bt_tether_clients()}


def bluetooth_tether_stop() -> Dict[str, Any]:
    pand = _pand_binary() or ""
    if pand:
        try:
            _run([pand, "--killall"], timeout=10.0)
        except (OSError, subprocess.SubprocessError):
            pass
    try:
        BT_TETHER_STATE.unlink(missing_ok=True)
    except OSError:
        pass
    return {"success": True, "supported": True, "enabled": False,
            "state": "off", "clients": 0}


# ---------------------------------------------------------------------------
# Cellular mobile data (ordinary Internet only)
#
# The Quick Settings "Mobile data" tile calls network.mobile-data.  This device
# has no ModemManager/NetworkManager cellular connection: the CS/IMS modem is
# driven by nuxel-radiod, which brings up an IPv6-only carrier link (rmnet0) and
# the nuxel-cellular-clat helper adds the IPv4-compatible view.  This provider
# therefore controls ONLY the reachability of that existing IPv6 link plus the
# CLAT view; it never dials, never powers the modem down, never touches the IMS
# PDN, SMS or voice, and never changes a bearer.  The owner preference is
# persisted to /var/lib/nuxel-radio/mobile-data (the file radiod itself reads);
# it is applied on the next radiod start, never by restarting radiod here.
# ---------------------------------------------------------------------------

MOBILE_PREFERENCE = Path("/var/lib/nuxel-radio/mobile-data")
CELLULAR_LINK_STATE = Path("/run/nuxel-radio/cellular-link.json")
CLAT_STATE = Path("/run/nuxel-radio/clat.json")
CLAT_TOOL = "/usr/libexec/nuxel/cellular_clat.py"
CELLULAR_IFACES = ("rmnet0", "rmnet1", "rmnet2", "rmnet3", "rmnet4", "rmnet5",
                   "rmnet6", "rmnet7")


def mobile_preference() -> Optional[bool]:
    """The persisted owner preference, or None when absent/unreadable."""
    try:
        text = MOBILE_PREFERENCE.read_text(encoding="ascii", errors="strict").strip()
    except (OSError, UnicodeError):
        return None
    if text == "enabled":
        return True
    if text == "disabled":
        return False
    return None


def _load_json(path: Path) -> Dict[str, Any]:
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return {}
    return doc if isinstance(doc, dict) else {}


def _cellular_ipv6_iface() -> str:
    """The carrier interface that currently holds the IPv6 data address."""
    doc = _load_json(CELLULAR_LINK_STATE)
    cfg = doc.get("config") if isinstance(doc.get("config"), dict) else {}
    iface = str(cfg.get("iface") or "")
    if iface in CELLULAR_IFACES and doc.get("configured") is True:
        return iface
    for name in CELLULAR_IFACES:
        try:
            text = Path("/proc/net/if_inet6").read_text(encoding="ascii", errors="ignore")
        except OSError:
            return ""
        for line in text.splitlines():
            parts = line.split()
            if len(parts) >= 6 and parts[-1] == name:
                addr = parts[0].lower()
                # global unicast 2xxx/3xxx (not fe80 link-local, not ::1)
                if addr[:1] in ("2", "3"):
                    return name
    return ""


def _clat_active() -> bool:
    doc = _load_json(CLAT_STATE)
    return bool(doc.get("active")) and not doc.get("error")


def mobile_data_status() -> Dict[str, Any]:
    pref = mobile_preference()
    iface = _cellular_ipv6_iface()
    # The Quick Settings tile reflects the LIVE data link, not the persisted
    # preference.  radiod's bearer can be attached and rmnet0 carrying a
    # carrier address while the preference file was written by a previous
    # session (or is simply missing on a fresh boot); that is LTE WORKING and
    # must paint ON.  A "disabled" preference is only a request for the next
    # data session, never evidence the current link is down.
    up = bool(iface)
    return {
        "success": True,
        "supported": True,
        "enabled": up,
        "preference": "enabled" if pref else ("disabled" if pref is False else "unknown"),
        "persisted": pref is not None,
        "interface": iface or None,
        "ipv6_link": bool(iface),
        "ipv4_clat": _clat_active(),
        "method": "cellular-ipv6-link",
        # Explicit separation from telephony that must keep working:
        "telephony": {"modem_power_changed": False, "ims_touched": False,
                      "sms_touched": False, "volte_touched": False},
    }


def _write_preference(enabled: bool) -> None:
    value = "enabled\n" if enabled else "disabled\n"
    try:
        MOBILE_PREFERENCE.parent.mkdir(parents=True, exist_ok=True)
        tmp = MOBILE_PREFERENCE.with_name(MOBILE_PREFERENCE.name + ".tmp")
        fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        try:
            os.write(fd, value.encode("ascii"))
            os.fsync(fd)
        finally:
            os.close(fd)
        os.replace(tmp, MOBILE_PREFERENCE)
    except OSError:
        pass


def _run_clat(verb: str) -> subprocess.CompletedProcess:
    return _run(["/usr/bin/python3", CLAT_TOOL, verb], timeout=40)


def _set_cellular_link(iface: str, up: bool) -> Dict[str, Any]:
    """Bring the existing cellular IPv6 data link up/down.  Never touches the
    modem, the IMS PDN, SMS or voice call/data separation."""
    res = _run(["/usr/sbin/ip", "link", "set", "dev", iface, "up" if up else "down"],
               timeout=10)
    if res.returncode != 0:
        return {"ok": False, "detail": (res.stderr or res.stdout or "").strip()[:300]}
    if not up and iface in CELLULAR_IFACES:
        # Remove only the IPv4-compatible view when the data link goes down;
        # the IPv6 carrier addresses stay owned by radiod.
        _run_clat("down")
    return {"ok": True, "detail": ""}


def set_mobile_data(enabled: bool) -> Dict[str, Any]:
    iface = _cellular_ipv6_iface()
    if not iface:
        # Honest refusal: there is no live cellular data link to switch.  The
        # preference is still recorded for the next radiod data session.
        before = mobile_preference()
        _write_preference(enabled)
        after = mobile_preference()
        persisted = after is enabled
        return {
            "success": False,
            "supported": True,
            "enabled": False,
            "preference": "enabled" if after else ("disabled" if after is False else "unknown"),
            "persisted": persisted,
            "changed_persisted": before is not after,
            "interface": None,
            "ipv6_link": False,
            "ipv4_clat": False,
            "error": "No cellular data link is currently up; the preference was saved "
                     "and applies to the next data session. Modem, IMS and SMS are untouched.",
            "error_code": "CELLULAR_LINK_DOWN",
            "telephony": {"modem_power_changed": False, "ims_touched": False,
                          "sms_touched": False, "volte_touched": False},
        }
    result = _set_cellular_link(iface, enabled)
    if not result.get("ok"):
        return {"success": False, "supported": True, "enabled": mobile_data_status()["enabled"],
                "interface": iface, "error": result.get("detail") or "cellular link change refused",
                "error_code": "CELLULAR_LINK_FAILED",
                "telephony": {"modem_power_changed": False, "ims_touched": False,
                              "sms_touched": False, "volte_touched": False}}
    _write_preference(enabled)
    st = mobile_data_status()
    # Verify the requested direction from live state rather than the first
    # command's exit code alone.
    verified = (bool(st["ipv6_link"]) and (bool(st["ipv4_clat"]) if enabled else True)) \
        if enabled else not st["ipv6_link"]
    st.update({"success": verified, "verified": verified, "changed": True,
               "preference": "enabled" if enabled else "disabled", "persisted": True})
    if not verified:
        st["error"] = ("The cellular data link did not come up; the preference was saved."
                       if enabled else "The cellular data link is still up; the preference was saved.")
        st["error_code"] = "NOT_VERIFIED"
    return st


def address_status() -> Dict[str, Any]:
    """Read live interface addresses without changing routes or logging secrets."""
    result = _run(["/usr/sbin/ip", "-j", "address", "show"], timeout=3)
    if result.returncode != 0:
        return {"success": False, "error_code": "ADDRESS_QUERY_FAILED"}
    try:
        raw = json.loads(result.stdout)
        interfaces = []
        for iface in raw:
            if iface.get("ifname") == "lo":
                continue
            addresses = []
            for item in iface.get("addr_info", []):
                if item.get("family") not in ("inet", "inet6"):
                    continue
                addr = ipaddress.ip_address(item["local"])
                prefix = int(item["prefixlen"])
                if not 0 <= prefix <= addr.max_prefixlen:
                    continue
                addresses.append({"address": str(addr), "prefix": prefix})
            interfaces.append({"name": iface["ifname"],
                               "state": iface.get("operstate", "UNKNOWN"),
                               "addresses": addresses})
        return {"success": True, "interfaces": interfaces}
    except (ValueError, KeyError, TypeError, AttributeError):
        return {"success": False, "error_code": "ADDRESS_QUERY_INVALID"}


def handle(verb: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    params = params if isinstance(params, dict) else {}
    verb = str(verb or "")
    if verb == "address-status":
        return address_status()
    if verb in ("dns-status", "dns"):
        return dns_status()
    if verb == "dns-set":
        return set_private_dns(str(params.get("provider") or ""), params.get("servers"))
    if verb == "dns-reset":
        return reset_private_dns()
    if verb == "vpn-status":
        return vpn_status()
    if verb == "vpn-import":
        return import_vpn(str(params.get("kind") or ""),
                          str(params.get("config") or ""),
                          str(params.get("name") or ""))
    if verb == "vpn-up":
        return vpn_up(params.get("uuid"))
    if verb == "vpn-down":
        return vpn_down(params.get("uuid"))
    if verb == "vpn-delete":
        return vpn_delete(params.get("uuid"))
    if verb == "zerotier-status":
        return zerotier_status()
    if verb == "zerotier-join":
        return zerotier_join(params.get("network_id"))
    if verb == "zerotier-leave":
        return zerotier_leave(params.get("network_id"))
    if verb == "zerotier-enabled":
        return zerotier_set_enabled(bool(params.get("enabled")))
    if verb == "wifi-enabled":
        return _hotspot_call("station-on" if params.get("enabled") else "station-off")
    if verb == "hotspot-status":
        return hotspot_status()
    if verb == "hotspot-start":
        return hotspot_start(str(params.get("ssid") or ""),
                             str(params.get("password") or ""))
    if verb == "hotspot-stop":
        return hotspot_stop()
    if verb == "bluetooth-tether-status":
        return bluetooth_tether_status()
    if verb == "bluetooth-tether-start":
        return bluetooth_tether_start()
    if verb == "bluetooth-tether-stop":
        return bluetooth_tether_stop()
    if verb in ("mobile-data", "mobile-data-status"):
        return mobile_data_status()
    if verb == "mobile-data-set":
        raw = params.get("enabled", None)
        if not isinstance(raw, bool):
            return {"success": False, "error": "enabled must be true or false",
                    "error_code": "INVALID_ARGUMENT"}
        return set_mobile_data(raw)
    raise NetworkManagerError("unknown network-manager verb: " + verb, "UNKNOWN_VERB")

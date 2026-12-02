#!/usr/bin/env python3
"""Nuxel GUI remote-access provider (PWNAGE-47000).

This module is the single status/control layer for the three *graphical*
remote-access apps.  It is deliberately separate from tri_link_status.py, which
remains the read-only Serial/WLAN/USB SSH (console) truth provider.

Security boundary:
  * service, transport, port and config paths are fixed allow-lists;
  * JavaScript can never provide a command, executable, bind address or path;
  * start/stop is delegated to one fixed privileged helper with an argument
    array (no shell);
  * no password, private key or ADB secret is ever returned or logged;
  * the VNC and XRDP listeners are bound for direct owner-LAN/ZeroTier access;
    RDP uses TLS + PAM; VNC is wayvnc mirroring the actual Phoc/Wayland screen
    with PAM (the local ``nuxel`` account, TLS/VeNCrypt + RSA-AES + Apple DH for
    Jump Desktop).  USB network remains BLOCKED_KERNEL_PANIC on the recorded
    4.14.253 kernel and this module never mutates configfs.
"""

from __future__ import annotations

import base64
import fcntl
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

VERSION = "47000"
SCHEMA = "nuxel.remote-desktop-status/1"

SERVICES = ("vnc", "xrdp", "scrcpy")
TRANSPORTS = {
    "vnc": ("wlan", "usb"),
    "xrdp": ("wlan", "usb"),
    "scrcpy": ("android-adb-usb", "android-adb-tcpip"),
}
DEFAULT_TRANSPORT = {
    "vnc": "wlan",
    "xrdp": "wlan",
    "scrcpy": "android-adb-usb",
}
FIXED_PORTS = {"vnc": 5900, "xrdp": 3389}
BIND_ADDRESS = "trusted-lan-ipv4"
VNC_PASS_FILE = Path(os.environ.get("NUXEL_VNC_PASS_FILE", "/etc/nuxel/remote-desktop/vnc/vnc.passwd"))

KNOWN_BAD_USB_KERNELS = {"4.14.253"}
USB_PANIC_EVIDENCE = "docs/beta-finalization/live/evidence/n26000-usb-ncm-panic/"
HELPER = os.environ.get("NUXEL_REMOTE_CTL", "/usr/local/libexec/nuxel/nuxel-remote-desktop-ctl")
STATE_DIR = Path(os.environ.get("NUXEL_REMOTE_STATE_DIR", "/run/nuxel/remote-desktop"))
PREF_FILE = Path(os.environ.get("NUXEL_REMOTE_PREF_FILE", "/var/lib/nuxel/remote-desktop/preferences.json"))
# A88: the ctl owns wayvnc (PAM).  The Xvnc path is kept only as a read-only
# compatibility fallback for an image still carrying the old VncAuth wrapper.
VNC_WAYVNC_CONFIG = Path(os.environ.get(
    "NUXEL_WAYVNC_CONFIG", "/etc/nuxel/remote-desktop/vnc/wayvnc.conf"))
VNC_CONFIG = Path(os.environ.get("NUXEL_VNC_CONFIG", "/etc/nuxel/remote-desktop/vnc/xvnc.conf"))
VNC_CTL = os.environ.get("NUXEL_VNC_CTL", "/usr/bin/Xvnc")
VNC_PAM = Path(os.environ.get("NUXEL_VNC_PAM", "/etc/pam.d/wayvnc"))
WAYVNC_BIN = "/opt/nuxel-wayvnc/bin/wayvnc"
VNC_LOOPBACK_PORT = 5901
VNC_SOCKET = os.environ.get("NUXEL_VNC_SOCKET", "")
VNC_SERVICE = "nuxel-remote-vnc.service"
XRDP_SERVICES = ("xrdp.service", "xrdp-sesman.service")
XRDP_CERT = Path(os.environ.get("NUXEL_XRDP_CERT", "/etc/xrdp/nuxel-cert.pem"))
XRDP_LOG = Path(os.environ.get("NUXEL_XRDP_LOG", "/var/log/xrdp.log"))
WAYLAND_RUNTIME = os.environ.get("NUXEL_WAYLAND_RUNTIME", "/run/nuxel-wayland")
WAYLAND_DISPLAY = os.environ.get("NUXEL_WAYLAND_DISPLAY", "wayland-0")


def _read(path: Path | str) -> Optional[str]:
    try:
        return Path(path).read_text(errors="replace").strip()
    except OSError:
        return None


def _run(args: Sequence[str], timeout: float = 5.0,
         env: Optional[Dict[str, str]] = None) -> Tuple[int, str, str]:
    """Run one fixed argument vector.  Never a shell, never client input."""
    try:
        proc = subprocess.run(list(args), capture_output=True, text=True,
                              timeout=timeout, stdin=subprocess.DEVNULL,
                              env=env)
        return proc.returncode, (proc.stdout or ""), (proc.stderr or "")
    except (OSError, subprocess.SubprocessError) as exc:
        return 127, "", str(exc)


def _which(name: str) -> Optional[str]:
    return shutil.which(name)


def _wayland_env() -> Dict[str, str]:
    env = dict(os.environ)
    env["XDG_RUNTIME_DIR"] = WAYLAND_RUNTIME
    env["WAYLAND_DISPLAY"] = WAYLAND_DISPLAY
    env["XDG_SESSION_TYPE"] = "wayland"
    return env


def _kernel_release() -> str:
    return _read("/proc/sys/kernel/osrelease") or ""


def _base_release(release: str) -> str:
    """Strip vendor suffixes such as -gf7194c1d15ed-dirty from a release."""
    m = re.match(r"^(\d+\.\d+\.\d+)", release or "")
    return m.group(1) if m else (release or "")


def _kernel_config_text(release: str = "") -> str:
    path = Path("/proc/config.gz")
    if path.is_file():
        try:
            import gzip
            with gzip.open(path, "rt", errors="replace") as fh:
                return fh.read()
        except OSError:
            pass
    release = release or _kernel_release()
    try:
        return Path("/boot/config-" + release).read_text(errors="replace")
    except OSError:
        return ""


def _parse_kernel_config(text: str) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for line in (text or "").splitlines():
        if line.startswith("CONFIG_") and "=" in line:
            k, v = line.split("=", 1)
            out[k] = v.strip()
    return out


def _private_ipv4(addr: str) -> bool:
    try:
        a, b, *_ = [int(part) for part in addr.split(".")]
    except (ValueError, IndexError):
        return False
    return a == 10 or (a == 172 and 16 <= b <= 31) or (a == 192 and b == 168)


def _ipv4_from_ip_tool() -> List[Dict[str, Any]]:
    rc, out, _ = _run(["ip", "-4", "-o", "addr", "show"], timeout=3)
    if rc != 0:
        return []
    found: List[Dict[str, Any]] = []
    for line in out.splitlines():
        m = re.match(r"^\d+:\s+([^:\s@]+)(?:@\S+)?\s+inet\s+(\d+\.\d+\.\d+\.\d+)/(\d+)", line)
        if m:
            found.append({"interface": m.group(1), "address": m.group(2),
                          "prefix": m.group(3)})
    return found


def _ipv4_from_ioctl() -> List[Dict[str, Any]]:
    """Fallback for images without ip(8); AF_INET ioctl, no netlink."""
    found: List[Dict[str, Any]] = []
    try:
        names = sorted(os.listdir("/sys/class/net"))
    except OSError:
        return found
    for name in names:
        if name == "lo":
            continue
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                packed = struct.pack("256s", name.encode()[:15])
                addr = socket.inet_ntoa(fcntl.ioctl(sock.fileno(), 0x8915, packed)[20:24])
                try:
                    mask = socket.inet_ntoa(fcntl.ioctl(sock.fileno(), 0x891B, packed)[20:24])
                    prefix = str(sum(bin(int(p)).count("1") for p in mask.split(".")))
                except OSError:
                    prefix = ""
            finally:
                sock.close()
            found.append({"interface": name, "address": addr, "prefix": prefix})
        except OSError:
            continue
    return found


def network_state() -> Dict[str, Any]:
    """Live IPv4 facts.  Never returns a historical hard-coded address."""
    addrs = _ipv4_from_ip_tool() or _ipv4_from_ioctl()
    usable: List[Dict[str, Any]] = []
    for item in addrs:
        name = item["interface"]
        if name.startswith(("rmnet", "lo", "docker", "veth", "br-", "p2p", "usb", "ncm", "rndis")):
            continue
        item = dict(item)
        item["private"] = _private_ipv4(item["address"])
        item["trusted_lan"] = bool(item["private"] and name.startswith("wlan"))
        usable.append(item)
    wlan = next((a for a in usable if a["interface"].startswith("wlan") and a.get("trusted_lan")), None)
    if wlan is None:
        wlan = next((a for a in usable if a.get("trusted_lan")), None)
    return {
        "interfaces": usable,
        "wlan": wlan,
        "interface": wlan["interface"] if wlan else None,
        "address": wlan["address"] if wlan else None,
        "trusted_lan": bool(wlan),
        "source": "ip -4 -o addr show" if _ipv4_from_ip_tool() else "SIOCGIFADDR",
    }


def usb_network_status(release: Optional[str] = None,
                       kernel_config: Optional[str] = None) -> Dict[str, Any]:
    """Read-only per-mode USB gadget truth.  Never mutates configfs.

    Compile-time options are not runtime safety proof.  NCM is blocked on the
    recorded 4.14.253 kernel; RNDIS is compiled but UNVERIFIED; ECM is absent.
    """
    release = release if release is not None else _kernel_release()
    base = _base_release(release)
    cfg = _parse_kernel_config(kernel_config if kernel_config is not None
                               else _kernel_config_text(release))
    gadget_root = Path("/sys/kernel/config/usb_gadget")
    functions: List[str] = []
    try:
        for gadget in gadget_root.iterdir():
            froot = gadget / "functions"
            if froot.is_dir():
                functions.extend(sorted(p.name for p in froot.iterdir()))
    except OSError:
        pass
    try:
        net_interfaces = sorted(p.name for p in Path("/sys/class/net").iterdir())
    except OSError:
        net_interfaces = []
    net_ifaces = [i for i in net_interfaces if i.startswith(("usb", "ncm", "rndis"))]
    compiled = {
        "ncm": cfg.get("CONFIG_USB_F_NCM") == "y" and cfg.get("CONFIG_USB_CONFIGFS_NCM") == "y",
        "rndis": cfg.get("CONFIG_USB_F_RNDIS") == "y" and cfg.get("CONFIG_USB_CONFIGFS_RNDIS") == "y",
        "ecm": cfg.get("CONFIG_USB_CONFIGFS_ECM") == "y",
        "ecm_subset": cfg.get("CONFIG_USB_CONFIGFS_ECM_SUBSET") == "y",
        "eem": cfg.get("CONFIG_USB_CONFIGFS_EEM") == "y",
        "configfs": cfg.get("CONFIG_USB_CONFIGFS") == "y",
        "dwc3": cfg.get("CONFIG_USB_DWC3") == "y" or "CONFIG_USB_DWC3_DUAL_ROLE" in cfg,
    }
    acm = any(name.startswith("acm.") for name in functions)
    modes: Dict[str, Dict[str, Any]] = {
        "ncm": {
            "compiled": compiled["ncm"],
            "safe_on_current_kernel": False if base in KNOWN_BAD_USB_KERNELS else "UNVERIFIED",
            "status": "BLOCKED_KNOWN_PANIC" if base in KNOWN_BAD_USB_KERNELS else "NEEDS_VALIDATION",
            "evidence": USB_PANIC_EVIDENCE,
        },
        "rndis": {
            "compiled": compiled["rndis"],
            "safe_on_current_kernel": "UNVERIFIED",
            "status": "NEEDS_VALIDATION" if compiled["rndis"] else "BLOCKED_KERNEL",
            "host_driver": "Linux rndis_host; macOS requires a reviewed userspace driver",
        },
        "ecm": {
            "compiled": compiled["ecm"],
            "safe_on_current_kernel": "UNVERIFIED" if compiled["ecm"] else False,
            "status": "NEEDS_VALIDATION" if compiled["ecm"] else "BLOCKED_KERNEL",
        },
        "ecm_subset": {
            "compiled": compiled["ecm_subset"],
            "safe_on_current_kernel": "UNVERIFIED" if compiled["ecm_subset"] else False,
            "status": "NEEDS_VALIDATION" if compiled["ecm_subset"] else "BLOCKED_KERNEL",
        },
        "eem": {
            "compiled": compiled["eem"],
            "safe_on_current_kernel": "UNVERIFIED" if compiled["eem"] else False,
            "status": "NEEDS_VALIDATION" if compiled["eem"] else "BLOCKED_KERNEL",
        },
    }
    if not compiled["configfs"] or not compiled["dwc3"]:
        status = "BLOCKED_KERNEL"
        reason = "kernel lacks configfs or DWC3 gadget support"
    elif not any(compiled[k] for k in ("ncm", "rndis", "ecm")):
        status = "BLOCKED_KERNEL"
        reason = "no USB network gadget function is compiled in"
    elif base in KNOWN_BAD_USB_KERNELS:
        status = "BLOCKED_KERNEL_PANIC"
        reason = ("NCM teardown panicked this vendor kernel (ncm_free_inst -> "
                  "misc_deregister). RNDIS/ECM are compiled but remain UNVERIFIED; "
                  "USB remote desktop is not offered.")
    else:
        status = "NEEDS_VALIDATION"
        reason = "USB network modes exist but no mode is physically verified on this host"
    return {
        "available": False,
        "status": status,
        "reason": reason,
        "evidence": USB_PANIC_EVIDENCE,
        "kernel_release": release,
        "kernel_base_release": base,
        "compiled": compiled,
        "modes": modes,
        "selected_mode": None,
        "gadget_functions": functions,
        "net_functions": [f for f in functions if f.startswith(("ncm", "ecm", "rndis", "eem"))],
        "device_interfaces": net_ifaces,
        "acm_preserved": acm,
        "ssh_listener": _port_listening_local(22),
        "ssh_authenticated_probe": "unknown",
        "mutated": False,
    }


def _port_listening_local(port: int) -> bool:
    rc, out, _ = _run(["ss", "-ltnH"], timeout=3)
    if rc != 0:
        try:
            out = Path("/proc/net/tcp").read_text()
        except OSError:
            return False
    for line in out.splitlines():
        if line.strip().startswith("State"):
            continue
        parts = line.split()
        if len(parts) >= 4 and parts[3].endswith(":%d" % port):
            return True
    return False

def _listener_addresses(port: int) -> List[str]:
    """Local listen addresses for ``port`` (empty when ss/proc has none)."""
    found: List[str] = []
    rc, out, _ = _run(["ss", "-ltnH"], timeout=3)
    if rc == 0 and out.strip():
        for line in out.splitlines():
            parts = line.split()
            if len(parts) >= 4:
                host, _, got = parts[3].rpartition(":")
                if got == str(port):
                    found.append(host.strip("[]"))
        return found
    for name in ("/proc/net/tcp", "/proc/net/tcp6"):
        try:
            lines = Path(name).read_text().splitlines()[1:]
        except OSError:
            continue
        for line in lines:
            parts = line.split()
            if len(parts) < 4 or parts[3] != "0A":
                continue
            host_hex, _, port_hex = parts[1].rpartition(":")
            if int(port_hex, 16) != port:
                continue
            if len(host_hex) == 8:
                octets = [int(host_hex[i:i + 2], 16) for i in (6, 4, 2, 0)]
                found.append(".".join(str(o) for o in octets))
            else:
                found.append("::")
    return found


def _listener(port: int, address: Optional[str] = None) -> bool:
    addrs = _listener_addresses(port)
    return address in addrs if address is not None else bool(addrs)


def _cert_fingerprint(path: Optional[str]) -> Optional[str]:
    if not path or not Path(path).is_file():
        return None
    rc, out, _ = _run(["openssl", "x509", "-in", str(path), "-noout",
                       "-fingerprint", "-sha256"], timeout=3)
    if rc != 0:
        return None
    m = re.search(r"=([0-9A-Fa-f:]+)", out)
    return m.group(1) if m else None


def _parse_kv_config(path: Path) -> Dict[str, str]:
    try:
        text = path.read_text()
    except OSError:
        return {}
    values: Dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            values[k.strip()] = v.strip()
    return values


def _pam_policy_mentions_user(path: Path, user: str = "nuxel") -> bool:
    """True when the PAM service restricts authentication to exactly *user*."""
    try:
        text = path.read_text()
    except OSError:
        return False
    return ("pam_succeed_if.so user = " + user) in text


def _wayvnc_config() -> Dict[str, Any]:
    """Parse the effective VNC configuration.

    A88: the shipped and live path is wayvnc (``wayvnc.conf``, PAM, TLS /
    VeNCrypt).  The older TigerVNC Xvnc file (``xvnc.conf``, VncAuth password)
    is still parsed when wayvnc.conf is absent, so an unconverted image reports
    its real state instead of an invented one.
    """
    if VNC_WAYVNC_CONFIG.is_file():
        values = _parse_kv_config(VNC_WAYVNC_CONFIG)
        cert = values.get("certificate_file") or ""
        key = values.get("private_key_file") or ""
        cert_ok = (Path(cert).is_file() and Path(key).is_file()) if cert and key else False
        return {
            "backend": "wayvnc",
            "configured": bool(values),
            "address": values.get("address"),
            "port": int(values["port"]) if values.get("port", "").isdigit() else None,
            "enable_auth": values.get("enable_auth") == "true",
            "enable_pam": values.get("enable_pam") == "true",
            "pam_policy_ok": _pam_policy_mentions_user(VNC_PAM),
            "certificate_file": cert or None,
            "private_key_file": key or None,
            "rsa_private_key_file": values.get("rsa_private_key_file") or None,
            "relax_encryption": values.get("relax_encryption") == "true",
            "certificate_ok": bool(cert_ok),
            "password_file": None,
            "password_file_ok": True,   # PAM: no shared VNC password exists
        }
    values = _parse_kv_config(VNC_CONFIG)
    if not values:
        return {"backend": None, "configured": False}
    password_file = values.get("password_file") or ""
    password_ok = False
    try:
        password_ok = Path(password_file).is_file() and Path(password_file).stat().st_size >= 8
    except OSError:
        pass
    return {
        "backend": "xvnc",
        "configured": True,
        "address": values.get("address"),
        "port": int(values["port"]) if values.get("port", "").isdigit() else None,
        "security_types": values.get("security_types", ""),
        "password_file": password_file,
        "password_file_ok": password_ok,
        "enable_auth": values.get("security_types") == "VncAuth" and password_ok,
        "enable_pam": False,
        "pam_policy_ok": False,
        "certificate_file": None,
        "private_key_file": None,
        "rsa_private_key_file": None,
        "relax_encryption": False,
        "certificate_ok": False,
    }


def _systemctl_active(unit: str) -> bool:
    rc, out, _ = _run(["systemctl", "is-active", unit], timeout=3)
    return rc == 0 and out.strip() == "active"


def _proc_lines() -> List[str]:
    rc, out, _ = _run(["ps", "-eo", "pid,user:32,args"], timeout=3)
    return out.splitlines() if rc == 0 else []


def wayland_protocols() -> Dict[str, Any]:
    info = _which("wayland-info")
    if not info:
        return {"available": False, "protocols": [], "source": "wayland-info missing"}
    rc, out, err = _run([info], timeout=8, env=_wayland_env())
    if rc != 0:
        return {"available": False, "protocols": [], "error": (err or out).strip()[:400],
                "source": "wayland-info"}
    protocols = sorted(set(re.findall(r"interface:\s+'([^']+)'", out)))
    return {"available": True, "protocols": protocols, "source": "wayland-info"}


VNC_REQUIRED_PROTOCOLS = (
    "zwlr_screencopy_manager_v1",
    "zwlr_virtual_pointer_manager_v1",
    "zwp_virtual_keyboard_manager_v1",
)


def _vnc_clients() -> Dict[str, Any]:
    """Count established TCP peers on the VNC port from /proc/ss."""
    rc, out, _ = _run(["ss", "-tnH", "state", "established"], timeout=3)
    if rc != 0:
        return {"count": 0, "available": False, "error": "ss unavailable"}
    clients = []
    for line in out.splitlines():
        fields = line.split()
        if len(fields) < 4:
            continue
        if not fields[3].endswith(":5900"):
            continue
        peer = fields[4].rsplit(":", 1)[0].strip("[]") if len(fields) > 4 else None
        clients.append({"address": peer, "id": None, "username": "nuxel"})
    return {"count": len(clients), "available": True, "clients": clients}


def _vnc_version() -> Optional[str]:
    for exe in (WAYVNC_BIN, "wayvnc"):
        path = exe if exe.startswith("/") and Path(exe).is_file() else _which(exe)
        if not path:
            continue
        rc, out, err = _run([path, "--version"], timeout=3)
        text = (out or err).strip()
        return text.splitlines()[0] if text else "wayvnc installed"
    exe = _which("Xvnc")
    if not exe:
        return None
    rc, out, err = _run([exe, "-version"], timeout=3)
    text = (out or err).strip()
    return text.splitlines()[0] if text else "TigerVNC Xvnc installed"


def _xrdp_fingerprint() -> Optional[str]:
    if not XRDP_CERT.exists():
        return None
    rc, out, _ = _run(["openssl", "x509", "-in", str(XRDP_CERT), "-noout",
                       "-fingerprint", "-sha256"], timeout=3)
    if rc != 0:
        return None
    m = re.search(r"=([0-9A-Fa-f:]+)", out)
    return m.group(1) if m else None


def _xrdp_sessions() -> Dict[str, Any]:
    lines = [line for line in _proc_lines()
             if "Xorg :" in line and "xorg-nuxel.conf" in line]
    users = sorted({line.split()[1] for line in lines if len(line.split()) > 1})
    return {"count": len(lines), "users": users, "processes": lines}


def _xrdp_last_error() -> Optional[str]:
    text = _read(XRDP_LOG)
    if not text:
        return None
    errors = [line for line in text.splitlines() if "[ERROR]" in line]
    return errors[-1][-500:] if errors else None


def _preferences() -> Dict[str, Any]:
    try:
        doc = json.loads(PREF_FILE.read_text())
        return doc if isinstance(doc, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _preferred(service: str) -> str:
    val = _preferences().get(service)
    return val if val in TRANSPORTS.get(service, ()) else DEFAULT_TRANSPORT[service]


def _state_doc() -> Dict[str, Any]:
    try:
        doc = json.loads((STATE_DIR / "state.json").read_text())
        return doc if isinstance(doc, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _vnc_status() -> Dict[str, Any]:
    """Truthful wayvnc status (A88).

    The live server is wayvnc on the actual Phoc/Wayland screen with PAM
    authentication for the local ``nuxel`` account and TLS/VeNCrypt.  The
    status is READY only when the managed unit is active, the LAN listener is
    verified, PAM/authorised address is in effect, and the TLS certificate
    exists.  An old Xvnc/VncAuth image is reported in its own terms.
    """
    version = _vnc_version()
    active = _systemctl_active(VNC_SERVICE)
    addrs = _listener_addresses(FIXED_PORTS["vnc"])
    listening = bool(addrs)
    cfg = _wayvnc_config()
    backend = cfg.get("backend")
    configured_address = cfg.get("address")
    listener_address = addrs[0] if len(addrs) == 1 else None
    address_ok = bool(configured_address and configured_address in addrs)
    listener_verified = bool(active and listening and address_ok)
    clients = _vnc_clients() if listening else {"count": None, "available": False}
    if backend == "wayvnc":
        auth_enabled = bool(cfg.get("enable_auth") and cfg.get("enable_pam"))
        pam_ok = bool(cfg.get("pam_policy_ok"))
        cert_ok = bool(cfg.get("certificate_ok"))
        security_verified = bool(auth_enabled and pam_ok and cert_ok and listener_verified)
        auth_mode = "PAM (local nuxel username/password)"
        encryption = bool(cert_ok)
        enc_mode = "VeNCrypt TLS / RSA-AES / Apple DH"
        enc_detail = ("TLS (VeNCrypt) for compliant clients; RSA-AES/Apple DH for clients "
                      "that require it, authenticated through PAM as nuxel")
    else:
        auth_enabled = bool(cfg.get("enable_auth"))
        pam_ok = False
        cert_ok = False
        security_verified = bool(auth_enabled and cfg.get("password_file_ok") and listener_verified)
        auth_mode = "VNC password (VncAuth)"
        encryption = False
        enc_mode = "RFB VncAuth (challenge-response; no TLS)"
        enc_detail = "VNC password challenge-response (legacy Xvnc config)"
    unit_text = _read("/etc/systemd/system/nuxel-remote-vnc.service") or ""
    input_enabled = "--disable-input" not in unit_text
    if not version:
        state, reason = "UNSUPPORTED", "wayvnc/Xvnc is not installed"
    elif listening and not active:
        state = "ERROR"
        reason = ("A VNC listener is open but the managed unit is not active; "
                  "stop the unmanaged process and use the Bridge start action")
    elif active and listening and not (auth_enabled and pam_ok if backend == "wayvnc" else auth_enabled):
        state = "ERROR"
        reason = ("The effective VNC config is not PAM-authenticated; refusing to report READY"
                  if backend == "wayvnc" else
                  "The effective VNC config does not have VncAuth enabled; refusing to report READY")
    elif active and listening and not listener_verified:
        state = "ERROR"
        reason = "The VNC listener is not on the configured trusted LAN address"
    elif clients.get("count"):
        state = "CONNECTED"
        reason = "A PAM-authenticated VNC client is connected to the actual Phoc screen"
    elif not active or not listening:
        state = "OFF"
        reason = "Service is stopped by default"
    else:
        state = "WAITING_FOR_CLIENT"
        reason = ("VNC is listening for the local nuxel username/password on the actual Phoc screen"
                  if backend == "wayvnc" else
                  "VNC password auth is listening on the separate X11/Openbox session")
    st = _state_doc().get("vnc", {})
    wayland_mode = backend == "wayvnc"
    return {
        "service": "vnc",
        "title": "VNC Remote Desktop",
        "state": state,
        "reason": reason,
        "backend": backend,
        "session_mode": ("current-phoc-wayland-session" if wayland_mode
                         else "separate-x11-session"),
        "session_mode_label": ("Mirrors the live Phoc/Wayland screen"
                               if wayland_mode else
                               "Separate X11/Openbox session (does not mirror the physical Phoc display)"),
        "preferred_transport": _preferred("vnc"),
        "active_transport": "wlan" if active else None,
        "interface": (network_state().get("interface") if active else None),
        "bind_address": configured_address or (network_state().get("address") if active else None),
        "configured_bind_address": configured_address,
        "listener_address": listener_address,
        "listener_addresses": addrs,
        "port": FIXED_PORTS["vnc"],
        "protocol": "tcp",
        "listener_verified": listener_verified,
        "authenticated_clients": clients.get("count"),
        "clients": clients.get("clients", []),
        "client_status_available": bool(clients.get("available")),
        "authentication": auth_mode if auth_enabled else "UNAUTHENTICATED",
        "authentication_mode": ("PAM" if auth_mode.startswith("PAM") else "VNC password")
                               if auth_enabled else "none",
        "vnc_password_configured": bool(backend != "wayvnc" and auth_enabled),
        "encrypted": encryption,
        "encryption_mode": enc_mode,
        "encrypted_detail": enc_detail,
        "tls_fingerprint": _cert_fingerprint(cfg.get("certificate_file")),
        "certificate_fingerprint": _cert_fingerprint(cfg.get("certificate_file")),
        "security_verified": security_verified,
        "input_enabled": input_enabled,
        "wayland_protocols_ok": True,
        "privacy_gate_ok": security_verified,
        "pam_policy_ok": pam_ok,
        "installed": bool(version),
        "version": version,
        "protocols": {"available": True, "protocols": [], "source": "not required for wayvnc"},
        "missing_protocols": [],
        "started_at": st.get("started_at"),
        "last_error": None if version and security_verified else reason,
        "usb": usb_network_status(),
    }


def _xrdp_status() -> Dict[str, Any]:
    xrdp = _which("xrdp")
    xorg = _which("Xorg")
    active = _systemctl_active("xrdp.service") and _systemctl_active("xrdp-sesman.service")
    addrs = _listener_addresses(FIXED_PORTS["xrdp"])
    listening = bool(addrs)
    sessions = _xrdp_sessions()
    fp = _xrdp_fingerprint()
    xrdp_ini = _read("/etc/xrdp/xrdp.ini") or ""
    tls_required = "security_layer=tls" in xrdp_ini
    configured_address = None
    m = re.search(r"^port=tcp://([^:]+):%d$" % FIXED_PORTS["xrdp"], xrdp_ini, re.M)
    if m:
        configured_address = m.group(1) or None
    listener_address = addrs[0] if len(addrs) == 1 else None
    listener_verified = bool(active and listening and (configured_address is None
                                                       or configured_address in addrs))
    security_verified = bool(active and listener_verified and tls_required and fp)
    if not xrdp or not xorg:
        state, reason = "UNSUPPORTED", "xrdp or Xorg is not installed"
    elif listening and not active:
        state, reason = "ERROR", "An xrdp listener is open but sesman/xrdp units are not both active"
    elif active and listening and not tls_required:
        state, reason = "ERROR", "The effective xrdp config is not TLS-only; refusing to report READY"
    elif not active or not listening:
        state, reason = "OFF", "Service is stopped by default"
    elif sessions.get("count", 0) > 0:
        state = "CONNECTED"
        reason = "An authenticated RDP client is connected to the actual Phoc screen"
    else:
        state = "WAITING_FOR_CLIENT"
        reason = "TLS xrdp is listening; libvnc mirrors the actual Phoc screen"
    st = _state_doc().get("xrdp", {})
    return {
        "service": "xrdp",
        "title": "XRDP Remote Desktop",
        "state": state,
        "reason": reason,
        "session_mode": "current-phoc-wayland-session",
        "session_mode_label": "Mirrors the live Phoc/Wayland screen via the loopback VNC mirror",
        "preferred_transport": _preferred("xrdp"),
        "active_transport": "wlan" if active else None,
        "interface": (network_state().get("interface") if active else None),
        "bind_address": configured_address or (network_state().get("address") if active else None),
        "configured_bind_address": configured_address,
        "listener_address": listener_address,
        "listener_addresses": addrs,
        "port": FIXED_PORTS["xrdp"],
        "protocol": "tcp",
        "listener_verified": listener_verified,
        "authenticated_clients": int(sessions.get("count", 0)),
        "active_users": sessions.get("users", []),
        "authentication": "PAM + TLS 1.2/1.3",
        "authentication_mode": "PAM",
        "encrypted": bool(tls_required and fp),
        "encryption_mode": "TLS 1.2/1.3" if tls_required else "none",
        "encrypted_detail": "TLS 1.2/1.3 with PAM authentication for the local nuxel account",
        "tls_fingerprint": fp,
        "certificate_fingerprint": fp,
        "security_verified": security_verified,
        "tls_required": tls_required,
        "installed": bool(xrdp and xorg),
        "version": "xrdp 0.10.6.1 / xorgxrdp 0.10.5" if xrdp else None,
        "started_at": st.get("started_at"),
        "last_error": _xrdp_last_error() if not active else None,
        "usb": usb_network_status(),
    }


def _adb_targets() -> Dict[str, Any]:
    adb = _which("adb")
    if not adb:
        return {"available": False, "targets": [], "error": "adb is not installed"}
    rc, out, err = _run([adb, "devices", "-l"], timeout=6)
    if rc != 0:
        return {"available": False, "targets": [], "error": (err or out).strip()[:300]}
    targets: List[Dict[str, Any]] = []
    for line in out.splitlines()[1:]:
        line = line.strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        serial, state = parts[0], parts[1]
        meta: Dict[str, str] = {}
        for token in parts[2:]:
            if ":" in token:
                k, v = token.split(":", 1)
                meta[k] = v
        targets.append({"serial": serial, "state": state,
                        "model": meta.get("model", ""),
                        "device": meta.get("device", ""),
                        "transport": "usb" if ":" not in serial else "tcpip"})
    return {"available": True, "targets": targets, "adb_version": _adb_version()}


def _adb_version() -> Optional[str]:
    adb = _which("adb")
    if not adb:
        return None
    rc, out, err = _run([adb, "version"], timeout=3)
    return (out or err).splitlines()[0].strip() if (out or err) else None


def _scrcpy_version() -> Optional[str]:
    exe = _which("scrcpy")
    if not exe:
        return None
    rc, out, err = _run([exe, "--version"], timeout=3)
    return (out or err).splitlines()[0].strip() if (out or err) else "installed"


def _scrcpy_status() -> Dict[str, Any]:
    adb = _adb_targets()
    scrcpy = _scrcpy_version()
    targets = adb.get("targets", [])
    native_nuxel = os.path.isdir("/usr/lib/nuxel") and not os.path.exists("/system/build.prop")
    if not adb.get("available"):
        state, reason = "UNSUPPORTED", "adb is not installed"
    elif not targets and native_nuxel:
        state = "NOT_APPLICABLE_NATIVE_NUXEL"
        reason = ("scrcpy supports Android ADB targets. This handset runs native "
                  "Nuxel Linux, not Android; use the authenticated native VNC "
                  "screen mirror on TCP 5900.")
    elif not targets:
        state, reason = "NO_ANDROID_TARGET", "No Android ADB target is attached"
    elif not scrcpy:
        state = "UNSUPPORTED_NO_SCRCPY_BINARY"
        reason = ("Fedora 43 aarch64 does not ship an official scrcpy package; "
                  "the target is present but no official scrcpy client is installed.")
    else:
        state, reason = "READY", "Android target(s) detected"
    return {
        "service": "scrcpy",
        "title": "scrcpy (Android)",
        "state": state,
        "reason": reason,
        "session_mode": "android-adb-target",
        "session_mode_label": "Android ADB screen mirroring only; never native Nuxel",
        "preferred_transport": _preferred("scrcpy"),
        "active_transport": targets[0]["transport"] if targets else None,
        "interface": None,
        "bind_address": None,
        "port": None,
        "listener_verified": False,
        "authenticated_clients": 0,
        "authentication": "ADB_AUTHORIZATION",
        "encrypted": False,
        "encrypted_detail": "ADB USB/TCP-IP authorization; no VNC/RDP encryption involved",
        "targets": targets,
        "target_count": len(targets),
        "adb_available": bool(adb.get("available")),
        "adb_version": adb.get("adb_version"),
        "scrcpy_available": bool(scrcpy),
        "scrcpy_version": scrcpy,
        "native_nuxel": native_nuxel,
        "native_nuxel_note": ("scrcpy is not a native Nuxel screen-sharing protocol. "
                              "Use the PAM-authenticated VNC remote desktop on TCP 5900."),
        "native_mirror": {
            "service": "vnc", "host": network_state().get("address"),
            "port": FIXED_PORTS["vnc"], "protocol": "tcp",
            "direct_lan": True, "session_mode": "current-phoc-wayland-session",
        },
        "usb": usb_network_status(),
    }


def get_status(service: Optional[str] = None) -> Dict[str, Any]:
    services = {"vnc": _vnc_status, "xrdp": _xrdp_status, "scrcpy": _scrcpy_status}
    if service is not None and service not in services:
        return {"success": False, "error": "unknown service", "error_code": "INVALID_SERVICE"}
    selected = {service: services[service]()} if service else {k: fn() for k, fn in services.items()}
    net = network_state()
    active = any(s.get("listener_verified") for s in selected.values()) or any(
        (s.get("authenticated_clients") or 0) > 0 for s in selected.values())
    return {
        "success": True,
        "schema": SCHEMA,
        "version": VERSION,
        "services": selected,
        "service": service,
        "network": net,
        "privacy": {
            "active": active,
            "indicator": "REMOTE DESKTOP ACTIVE" if active else "off",
            "kill_switch_available": True,
        },
        "defaults": dict(DEFAULT_TRANSPORT),
        "policy": {
            "off_by_default": True,
            "lan_scoped": True,
            "listener_scope": "trusted-wlan-ipv4",
            "wildcard_listener": False,
            "direct_lan_listener": True,
            "requires_ssh_tunnel": False,
            "vnc_unauthenticated": False,
            "vnc_authenticated": True,
            "usb_status": usb_network_status().get("status"),
        },
        "timestamp": time.time(),
    }


_PRIVACY_CACHE = {"at": 0.0, "doc": None}
_PRIVACY_TTL_S = 3.0


def privacy_summary() -> Dict[str, Any]:
    """Small, cheap status-indicator projection of the remote-desktop services.

    ``get_status()`` shells out to several tools (ss, systemctl, ps, adb) and
    takes ~0.5 s.  The status bar reads this on every phone-status/QS refresh,
    so an uncached call made the whole top bar (and Quick Settings) hitch.  The
    indicator state changes only on an explicit user action, so a short TTL
    cache is truthful and keeps the hot path fast.
    """
    now = time.monotonic()
    cached = _PRIVACY_CACHE.get("doc")
    if cached is not None and now - float(_PRIVACY_CACHE.get("at") or 0.0) < _PRIVACY_TTL_S:
        return cached
    doc = get_status()
    summary = {"active": bool(doc.get("privacy", {}).get("active")),
               "services": {k: {"state": v.get("state"),
                                "active": bool(v.get("listener_verified")),
                                "clients": v.get("authenticated_clients", 0)}
                            for k, v in doc.get("services", {}).items()},
               "indicator": doc.get("privacy", {}).get("indicator", "off")}
    _PRIVACY_CACHE["at"] = now
    _PRIVACY_CACHE["doc"] = summary
    return summary


def _helper(action: str, service: Optional[str] = None) -> Dict[str, Any]:
    args = [HELPER, action]
    if service:
        args.append(service)
    rc, out, err = _run(args, timeout=25)
    try:
        doc = json.loads(out) if out.strip().startswith("{") else None
    except json.JSONDecodeError:
        doc = None
    if doc is None:
        doc = {"success": rc == 0, "output": out.strip()[-1000:], "error": err.strip()[-1000:]}
    doc["helper_rc"] = rc
    return doc


def _write_preferences(service: str, transport: str) -> None:
    prefs = _preferences()
    prefs[service] = transport
    PREF_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = PREF_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(prefs, sort_keys=True) + "\n")
    os.chmod(tmp, 0o644)
    os.replace(tmp, PREF_FILE)


def connection_info(service: str) -> Dict[str, Any]:
    if service not in SERVICES:
        return {"success": False, "error": "unknown service", "error_code": "INVALID_SERVICE"}
    net = network_state()
    host = net.get("address")
    if service == "scrcpy":
        return {
            "success": True, "service": "scrcpy", "native": True,
            "host": host, "port": FIXED_PORTS["vnc"], "protocol": "tcp",
            "session": "current-phoc-wayland-session",
            "detail": ("Native Nuxel is not an Android ADB target. Use the PAM-"
                       "authenticated VNC remote desktop on TCP 5900."),
            "targets": _scrcpy_status().get("targets", []),
            "ssh_tunnel_command": None, "password_included": False,
        }
    port = FIXED_PORTS.get(service)
    fp = _xrdp_fingerprint() if service == "xrdp" else None
    jump_url = f"{'rdp' if service == 'xrdp' else 'vnc'}://{host}:{port}" if host else None
    return {
        "success": True,
        "service": service,
        "transport": "wlan",
        "host": host,
        "interface": net.get("interface"),
        "trusted_lan": net.get("trusted_lan"),
        "port": port,
        "protocol": "tcp",
        "bind_address": host,
        "bind_mode": "trusted-lan-ipv4",
        "direct_lan": True,
        "ssh_tunnel_command": None,
        "jump_url": jump_url,
        "username": "nuxel",
        "password_included": False,
        "tls_fingerprint": fp,
        "session_mode": "current-phoc-wayland-session",
        "note": ("Direct owner-LAN listener on the current trusted WLAN IPv4 address. "
                 "RDP uses TLS + PAM; VNC uses wayvnc with PAM (nuxel) and TLS/VeNCrypt. No SSH "
                 "tunnel is required on the trusted LAN. Never port-forward 3389/5900 "
                 "to the Internet."),
    }

def handle(action: str, params: Optional[Dict[str, Any]] = None,
           app_id: Optional[str] = None) -> Dict[str, Any]:
    params = params or {}
    service = params.get("service")
    transport = params.get("transport")
    if service is not None and service not in SERVICES:
        return {"success": False, "error": "unknown service", "error_code": "INVALID_SERVICE"}
    if action == "status":
        return get_status(service)
    if action == "diagnose":
        return {"success": True, "service": service,
                "diagnostic": get_status(service),
                "bounded": True, "mutated": False}
    if action == "connection-info":
        if not service:
            return {"success": False, "error": "service is required", "error_code": "INVALID_SERVICE"}
        return connection_info(service)
    if action == "scrcpy-targets":
        return {"success": True, "targets": _scrcpy_status().get("targets", []),
                "state": _scrcpy_status().get("state")}
    if action == "set-transport":
        if not service or not transport:
            return {"success": False, "error": "service and transport are required",
                    "error_code": "INVALID_TRANSPORT"}
        if transport not in TRANSPORTS.get(service, ()):
            return {"success": False, "error": "transport not allowed for this service",
                    "error_code": "INVALID_TRANSPORT"}
        if transport == "usb":
            usb = usb_network_status()
            return {"success": False,
                    "error": "USB network is not validated on this kernel/host",
                    "error_code": usb.get("status", "USB_MODE_UNVERIFIED"),
                    "usb": usb}
        _write_preferences(service, transport)
        return {"success": True, "service": service, "preferred_transport": transport}
    if action in ("start", "stop"):
        if not service:
            return {"success": False, "error": "service is required", "error_code": "INVALID_SERVICE"}
        if service == "scrcpy":
            st = _scrcpy_status()
            return {"success": False, "error": st.get("reason"),
                    "error_code": st.get("state"), "status": st}
        if action == "start":
            if transport and transport not in TRANSPORTS.get(service, ()):
                return {"success": False, "error": "transport not allowed for this service",
                        "error_code": "INVALID_TRANSPORT"}
            if transport == "usb":
                usb = usb_network_status()
                return {"success": False,
                        "error": "USB network is not validated on this kernel/host",
                        "error_code": usb.get("status", "USB_MODE_UNVERIFIED"),
                        "usb": usb}
        result = _helper(action, service)
        result.setdefault("success", False)
        result["status"] = get_status(service).get("services", {}).get(service)
        return result
    if action in ("stop-all", "kill-switch"):
        result = _helper("stop-all")
        result.setdefault("success", False)
        result["status"] = get_status()
        return result
    return {"success": False, "error": "unknown action", "error_code": "INVALID_ACTION"}


if __name__ == "__main__":  # pragma: no cover - operator smoke helper
    import sys
    print(json.dumps(get_status(sys.argv[1] if len(sys.argv) > 1 else None),
                     indent=2, sort_keys=True))

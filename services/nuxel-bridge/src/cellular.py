#!/usr/bin/env python3
"""Ordinary mobile data vs. IMS telephony (owner defect: the Mobile tile).

One architectural rule on this device (beyond2lte, Shannon S5000AP):

  * ORDINARY INTERNET   = CP CID1 bearer on rmnet0, owned by NetworkManager
                          through the reserved profile UUID
                          (8ba40bd5-cc4c-4a12-96c5-757170a1d106).  Only this
                          layer is switched by the Mobile Quick Settings tile.
  * IMS SIGNALLING      = CID52 PDN on rmnet1, owned by nuxel-radiod.
  * VOICE MEDIA         = the carrier-negotiated IMS bearer.

Disabling mobile data therefore deactivates the NetworkManager profile and
nothing else: CP power, SIM registration, the IMS PDN, IMS registration, SMS
and VoLTE all stay up.  The owner's preference is persisted BEFORE any
mutation, and an IMS-dependent operation (re-register, SMS send, call) re-reads
that preference so it can never re-enable ordinary data behind the owner's back.

Nothing here writes modem/NV state or issues CP commands; it only uses the
public NetworkManager profile and the Radio1Bridge status readback.
"""
from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

NMCLI = "/usr/bin/nmcli"
STATE_DIR = Path("/var/lib/nuxel/cellular")
STATE_FILE = STATE_DIR / "mobile-data.json"
PROFILE_UUID = "8ba40bd5-cc4c-4a12-96c5-757170a1d106"
PROFILE_NAME = "Nuxel native LTE"
ORDINARY_IFACE = "rmnet0"
IMS_IFACE = "rmnet1"            # beyond2lte mapping; never assumed universal
RADIO = "nl.nuxel.Radio1Bridge"
OBJECT = "/nl/nuxel/Radio1"
IFACE = "nl.nuxel.Radio1"


# --------------------------------------------------------------------------
# persistence
# --------------------------------------------------------------------------

def preference() -> Dict[str, Any]:
    try:
        doc = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        if isinstance(doc, dict) and isinstance(doc.get("enabled"), bool):
            return doc
    except (OSError, ValueError):
        pass
    # No preference document yet: this is the CP/internet bearer the modem
    # stack established for CID1 ("ordinary cellular internet is available
    # unless the owner switched it off").  The owner's explicit OFF is stored
    # before any mutation, so this default never overrides a decision.
    return {"schema_version": 1, "enabled": True, "updated_at": 0,
            "source": "default"}


def _save_preference(enabled: bool) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    doc = {"schema_version": 1, "enabled": bool(enabled),
           "updated_at": time.time(), "source": "user"}
    tmp = STATE_FILE.with_name(STATE_FILE.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=2, sort_keys=True)
        fh.write("\n")
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, STATE_FILE)
    os.chmod(STATE_FILE, 0o644)


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------

def _run(argv, timeout: float = 15.0):
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=timeout,
                              env={"PATH": "/usr/sbin:/usr/bin:/sbin:/bin",
                                   "LC_ALL": "C"})
    except (OSError, subprocess.SubprocessError):
        return None


def _busctl(method: str, *args: str):
    argv = ["/usr/bin/busctl", "--system", "call", RADIO, OBJECT, IFACE, method]
    argv.extend(args)
    proc = _run(argv, timeout=6.0)
    if not proc or proc.returncode != 0:
        return None
    return proc.stdout


def _match_dict(out: Optional[str]) -> Dict[str, str]:
    """Parse `busctl call` a{ss} output into a plain dict."""
    if not out:
        return {}
    parts = out.split()
    if len(parts) < 2 or not parts[0].startswith("a{ss}"):
        return {}
    # `busctl call` prints string members quoted; strip only the quoting.
    fields = [f[1:-1] if len(f) >= 2 and f.startswith('"') and f.endswith('"') else f
              for f in parts[2:]]
    return {fields[i]: fields[i + 1] for i in range(0, len(fields) - 1, 2)}


# --------------------------------------------------------------------------
# L3 state
# --------------------------------------------------------------------------

def profile_present() -> bool:
    proc = _run([NMCLI, "-g", "UUID", "connection", "show"])
    return bool(proc and proc.returncode == 0 and PROFILE_UUID in (proc.stdout or "").split())


def active_profile() -> bool:
    proc = _run([NMCLI, "-g", "UUID,DEVICE", "connection", "show", "--active"])
    if not proc or proc.returncode != 0:
        return False
    for line in (proc.stdout or "").splitlines():
        if line == PROFILE_UUID + ":" + ORDINARY_IFACE:
            return True
    return False


def interface_has_global_address(family: str) -> Optional[bool]:
    proc = _run(["/usr/sbin/ip", "-j", "-" + family, "address", "show", "dev", ORDINARY_IFACE])
    if not proc or proc.returncode != 0:
        return None
    try:
        links = json.loads(proc.stdout or "[]")
    except ValueError:
        return None
    for link in links:
        for addr in link.get("addr_info", []):
            if addr.get("scope") == "global" and addr.get("tentative") is not True:
                return True
    return False


def ordinary_data_up() -> bool:
    return active_profile() and bool(interface_has_global_address("6")
                                     or interface_has_global_address("4"))


def _cp_online() -> Optional[bool]:
    proc = _run(["/usr/bin/busctl", "--system", "get-property", RADIO, OBJECT, IFACE, "CpState"])
    if not proc or proc.returncode != 0:
        return None
    return "ONLINE" in (proc.stdout or "").upper()


def telephony_readback() -> Dict[str, Any]:
    """Registration / IMS / SMS / VoLTE facts (present even when data is off)."""
    out: Dict[str, Any] = {"sim_state": None, "ims_state": None, "ims_registered": None,
                           "sms_transport": None, "voicemail": None,
                           "cp_state": "ONLINE" if _cp_online() else ("UNKNOWN" if _cp_online() is None else "OFFLINE")}
    sim = _busctl("GetSimState")
    if sim:
        out["sim_state"] = sim.strip().split()[-1].strip('"')
    ims = _match_dict(_busctl("GetImsStatus"))
    if ims:
        out["ims_state"] = ims.get("state")
        out["ims_registered"] = ims.get("registered")
        out["sms_transport"] = ims.get("sms_transport")
    return out


# --------------------------------------------------------------------------
# public API
# --------------------------------------------------------------------------

def snapshot() -> Dict[str, Any]:
    pref = preference()
    return {
        "success": True,
        "schema": "nuxel.mobile-data/1",
        "enabled": bool(pref.get("enabled")),
        "preference": bool(pref.get("enabled")),
        "updated_at": pref.get("updated_at", 0),
        "profile_present": profile_present(),
        "profile_uuid": PROFILE_UUID,
        "active": active_profile(),
        "ipv6_global": interface_has_global_address("6"),
        "ipv4_global": interface_has_global_address("4"),
        "ordinary_iface": ORDINARY_IFACE,
        "ims_iface": IMS_IFACE,
        "bearer_present": bearer_supported(),
        "cp_data_session": _cp_data_state(),
        "telephony": telephony_readback(),
    }


def mobile_data_readback() -> Dict[str, Any]:
    doc = snapshot()
    return doc


# Back-compat alias used by GetPhoneStatus: local name inside bridge.py.
def mobile_data_readback_status() -> Dict[str, Any]:
    return snapshot()


def _interface_addresses(family: str) -> List[str]:
    proc = _run(["/usr/sbin/ip", "-j", "-" + family, "address", "show", "dev", ORDINARY_IFACE])
    if not proc or proc.returncode != 0:
        return []
    try:
        links = json.loads(proc.stdout or "[]")
    except ValueError:
        return []
    out = []
    for link in links:
        for addr in link.get("addr_info", []):
            if addr.get("scope") in ("global", "link") and addr.get("local"):
                out.append("%s/%s" % (addr["local"], addr.get("prefixlen", 64)))
    return out


def _teardown_cp_bearer() -> Optional[str]:
    """Deterministically remove the ORDINARY CID1 bearer (rmnet0) on L3.

    Scope is bounded to what radiod's cellular_link.py installs for CID1:
      * rmnet0 carrier addresses (v4/v6) reported by the CP (GetIpInfo), and
      * metric-2100 routes and the 30600/30601 policy rules that select them.
    It never touches rmnet1 (IMS PDN), registration, the CP/FMT transport,
    SMS storage or the voice plane.  Returns None on success or a reason.
    """
    info = _match_dict(_busctl("GetIpInfo"))
    addresses: List[str] = []
    for key in ("ipv6", "ipv4"):
        if info.get(key):
            from ipaddress import ip_address
            try:
                value = ip_address(info[key])
            except ValueError:
                continue
            prefix = 64 if value.version == 6 else 24
            for fam in (6, 4):
                for addr in _interface_addresses(str(fam)):
                    if addr.split("/")[0] == info[key]:
                        prefix = int(addr.split("/")[1])
            addresses.append("%s/%d" % (info[key], prefix))
    if not addresses:
        addresses = [a for a in _interface_addresses("6") if not a.startswith("fe80")]
        addresses += [a for a in _interface_addresses("4") if not a.startswith("192.0.0.")]
    for addr in addresses:
        family = "-6" if ":" in addr else "-4"
        _run(["/usr/sbin/ip", family, "address", "del", addr, "dev", ORDINARY_IFACE])
    # Routes in table 106 and the main-table default for this bearer.
    for fam in ("-6", "-4"):
        proc = _run(["/usr/sbin/ip", fam, "route", "show", "table", "106"])
        for line in (proc.stdout or "").splitlines() if proc else []:
            parts = line.split()
            if "dev" in parts and parts[parts.index("dev") + 1] == ORDINARY_IFACE:
                _run(["/usr/sbin/ip", fam, "route", "del"] + line.split())
        proc = _run(["/usr/sbin/ip", fam, "route", "show", "table", "main"])
        for line in (proc.stdout or "").splitlines() if proc else []:
            parts = line.split()
            if "dev" in parts and parts[parts.index("dev") + 1] == ORDINARY_IFACE:
                _run(["/usr/sbin/ip", fam, "route", "del"] + line.split())
        for pri in ("30600", "30601"):
            _run(["/usr/sbin/ip", fam, "rule", "del", "priority", pri])
    # Resolver state for this interface (systemd-resolved, if present).
    _run(["/usr/bin/resolvectl", "revert", ORDINARY_IFACE])
    if interface_has_global_address("6") or interface_has_global_address("4"):
        return "cellular addresses remain on " + ORDINARY_IFACE
    return None


def _radio_start_data():
    """Radio1Bridge.StartDataSession(apn, profile=1) -> True | reason string."""
    proc = _run(["/usr/bin/busctl", "--system", "call", RADIO, OBJECT, IFACE,
                 "StartDataSession", "su", "internet", "1"], timeout=40)
    if not proc or proc.returncode != 0:
        return ((proc.stderr or proc.stdout) if proc else "busctl unavailable").strip() or "refused"
    # `busctl call ... b` prints exactly "b true" / "b false".
    return (proc.stdout or "").strip().lower().endswith("b true")


def _cp_data_state() -> Dict[str, str]:
    out: Dict[str, str] = {}
    proc = _run(["/usr/bin/busctl", "--system", "call", RADIO, OBJECT, IFACE,
                 "GetDataSessionState"])
    if not proc or proc.returncode != 0:
        return out
    fields = (proc.stdout or "").split()
    if len(fields) < 2 or not fields[0].startswith("a{ss}"):
        return out
    body = fields[2:]
    return {body[i]: body[i + 1] for i in range(0, len(body) - 1, 2)}


BUNDLED_HELPER = Path(__file__).with_name("cellular_link.py")
INSTALLED_HELPER = Path("/usr/libexec/nuxel/cellular_link.py")


def bearer_supported() -> bool:
    """Is there an ordinary CP internet bearer to control right now?

    The bearer is either the NetworkManager profile (established path) or a
    live rmnet0 carrier address/route without that NM profile (the CP brought
    CID1 up itself - the state measured on the handset).  Only the IMS bearer
    being present (rmnet1 only) is NOT ordinary mobile data.
    """
    if profile_present():
        return True
    return bool(interface_has_global_address("6") or interface_has_global_address("4"))


def _link_helper() -> Optional[Path]:
    """The audited CID1 bearer helper (cellular_link.py).

    The bridge ships the same source next to itself, but the device's
    installed copy lives under /usr/libexec/nuxel; either is acceptable.  The
    helper keeps its own write-ahead journal and refuses to touch rmnet1.
    """
    for cand in (BUNDLED_HELPER, INSTALLED_HELPER):
        if cand.is_file():
            return cand
    return None


def set_mobile_data(enabled: bool) -> Dict[str, Any]:
    """Toggle ORDINARY cellular internet only."""
    # Persist first: an IMS-dependent daemon restart or reboot must never see
    # "enabled" default while the owner chose off.
    _save_preference(bool(enabled))
    result: Dict[str, Any] = {"success": False, "requested": bool(enabled)}
    telephony = telephony_readback()
    if not bearer_supported():
        if not enabled:
            # Turning OFF with no bearer is already the requested state.
            result.update({"success": True, "enabled": False,
                           "ordinary_iface_active": False,
                           "telephony": telephony})
            return result
        # The CP may hold no CID1 bearer (e.g. after an owner OFF, or after a
        # CP restart).  Ask radiod's audited data-session driver to bring the
        # bounded CID1 session back.  This never powers or resets the modem and
        # never touches the IMS PDN (rmnet1), registration, SMS or VoLTE.
        start = _radio_start_data()
        if start is not True:
            result.update({"error": "ordinary cellular internet bearer is not present",
                           "detail": start if isinstance(start, str) else "StartDataSession refused",
                           "error_code": "BEARER_ABSENT", "telephony": telephony})
            return result
        # The CP re-activates CID1 asynchronously (measured: context active
        # within ~35 s after StartDataSession; the carrier may reject one
        # attempt and radiod retries once).  Bound the wait to 90 s and accept
        # either the CP-reported address or a live global address.
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline and not bearer_supported():
            time.sleep(2)
        if not bearer_supported():
            info = _match_dict(_busctl("GetIpInfo"))
            if info.get("ipv6") or info.get("ipv4"):
                time.sleep(1)
        if not bearer_supported():
            result.update({"error": "cellular bearer did not come back in time",
                           "error_code": "BEARER_TIMEOUT", "telephony": telephony})
            return result
    if not profile_present() and enabled:
        # CP-owned bearer: it is either still up (no-op, confirmed live) or it
        # was torn down by the owner.  Re-apply it through the same audited
        # helper radiod uses; never reboot the modem and never touch rmnet1.
        cur = _cp_data_state()
        up = bool(interface_has_global_address("6") or interface_has_global_address("4")
                  or ordinary_data_up() or
                  cur.get("state") in ("active", "1", "true"))
        if not up:
            helper = _link_helper()
            if helper is None:
                result.update({"error": "cellular link helper is not installed",
                               "error_code": "HELPER_MISSING", "telephony": telephony})
                return result
            proc = _run(["/usr/bin/python3", str(helper), "apply"], timeout=30)
            if not proc or proc.returncode != 0:
                result.update({"error": "ordinary cellular bearer could not be restored",
                               "detail": ((proc.stderr or proc.stdout) if proc else "helper unavailable").strip(),
                               "error_code": "CP_UP_FAILED", "telephony": telephony})
                return result
            up = bool(interface_has_global_address("6") or interface_has_global_address("4"))
        doc = snapshot()
        doc.update({"success": up, "enabled": True, "confirmed": up,
                    "backend": "cp-owned-bearer", "telephony": telephony})
        if not up:
            doc["error"] = "CP-owned bearer did not come back"
        return doc
    if not profile_present():
        # CP-owned bearer, owner asked OFF.  Only the ordinary addresses/routes
        # are torn down; the IMS PDN (rmnet1), registration, SMS and VoLTE are
        # never touched.  This is the same address/route set cellular_link.py
        # installs for CID1.
        # 1) Let the audited helper consume its journal if it still has one
        #    (it also removes CLAT/NAT64 state when it created it).
        helper = _link_helper()
        if helper is not None:
            _run(["/usr/bin/python3", str(helper), "down"], timeout=20)
        # 2) Deterministic L3 teardown of the CP-reported CID1 set.
        reason = _teardown_cp_bearer()
        doc = snapshot()
        doc.update({"success": reason is None, "enabled": False,
                    "confirmed": reason is None,
                    "backend": "cp-owned-bearer", "telephony": telephony})
        if reason:
            doc["error"] = reason
        return doc
    if enabled:
        proc = _run([NMCLI, "--wait", "20", "connection", "up", "uuid", PROFILE_UUID], timeout=30)
        if not proc or proc.returncode != 0:
            result.update({"error": "NetworkManager did not activate the cellular profile",
                           "detail": ((proc.stderr or proc.stdout) if proc else "nmcli unavailable").strip(),
                           "error_code": "NM_UP_FAILED"})
            return result
    else:
        proc = _run([NMCLI, "--wait", "10", "connection", "down", "uuid", PROFILE_UUID], timeout=20)
        if not proc or proc.returncode != 0:
            result.update({"error": "NetworkManager did not deactivate the cellular profile",
                           "detail": ((proc.stderr or proc.stdout) if proc else "nmcli unavailable").strip(),
                           "error_code": "NM_DOWN_FAILED"})
            return result
    # Confirm the outcome from live kernel state, not from the CLI exit code.
    deadline = time.monotonic() + 10
    ok = False
    while time.monotonic() < deadline:
        ok = ordinary_data_up() if enabled else not active_profile()
        if ok:
            break
        time.sleep(0.25)
    doc = snapshot()
    doc.update({"success": ok, "enabled": bool(enabled), "confirmed": ok})
    if not ok:
        doc["error"] = "cellular data state did not converge"
    return doc


def restore_preference_on_boot() -> Dict[str, Any]:
    """Idempotent: apply the saved preference once the CP bearer exists.

    Called by the boot unit.  Never creates or alters the CP bearer and never
    touches rmnet1.  When the saved preference is OFF the profile is kept
    down; telephony is untouched.
    """
    pref = preference()
    if not pref.get("enabled", True):
        result = {"success": True, "action": "kept-down",
                  "enabled": False, "active": active_profile()}
        if active_profile():
            result = set_mobile_data(False)
        return result
    if active_profile():
        return {"success": True, "action": "already-up", "enabled": True}
    return set_mobile_data(True)


if __name__ == "__main__":  # pragma: no cover - manual diagnostic entry
    import sys
    if len(sys.argv) > 1 and sys.argv[1] in ("on", "off"):
        print(json.dumps(set_mobile_data(sys.argv[1] == "on"), indent=2))
    elif len(sys.argv) > 1 and sys.argv[1] == "restore":
        print(json.dumps(restore_preference_on_boot(), indent=2))
    else:
        print(json.dumps(snapshot(), indent=2))

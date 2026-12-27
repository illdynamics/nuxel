#!/usr/bin/env python3
"""Shared BCM47752 MCU lifecycle ownership (power rail + consumer references).

The Samsung Galaxy S10+ sensor hub (BCM47752KUB1G) is a single RAM-firmware
MCU shared by the SSP sensor path (accelerometer/gyroscope) and the GNSS
path.  Its ``GPS_PWR_EN`` rail must be powered while *any* consumer needs the
MCU and must not be switched off by one consumer (e.g. the GPS quick-setting)
while another one (the motion sensors) still requires it.

This module is the single cooperative ownership protocol:

* runtime state lives in ``/run/nuxel-mcu`` (tmpfs; resets on boot):
  - ``lock``            flock serialising every decision,
  - ``owners/<name>.json`` one file per active consumer (pid + boot_id),
  - ``state.json``      firmware/bring-up bookkeeping (``firmware_loaded``),
* the rail is ``/sys/devices/virtual/sec/gps/GPS_PWR_EN/value``,
* the durable "GPS desired" flag is ``nuxel-interface-state``'s
  ``/var/lib/nuxel/interfaces.json``.

Every writer of the rail goes through :func:`acquire`, :func:`release` or
:func:`request_power_off` so no competing owner can power the shared MCU off
underneath another.

The protocol is intentionally file-based so it works across processes and
services (the sensor supervisor, ``nuxel-bridge``'s GNSS provider and
``nuxel-interface-state``) with no daemon dependency.
"""
from __future__ import annotations

import contextlib
import errno
import fcntl
import json
import os
import time

DEFAULT_RUNTIME_DIR = "/run/nuxel-mcu"
DEFAULT_RAIL = "/sys/devices/virtual/sec/gps/GPS_PWR_EN/value"
DEFAULT_INTERFACE_STATE = "/var/lib/nuxel/interfaces.json"
BOOT_ID_PATH = "/proc/sys/kernel/random/boot_id"

#: consumers that never block a GPS power-off (they are the GPS path itself)
GNSS_CONSUMERS = ("gnss",)


def runtime_dir():
    return os.environ.get("NUXEL_MCU_RUNTIME_DIR", DEFAULT_RUNTIME_DIR)


def rail_path():
    return os.environ.get("NUXEL_MCU_RAIL", DEFAULT_RAIL)


def interface_state_path():
    return os.environ.get("NUXEL_INTERFACE_STATE", DEFAULT_INTERFACE_STATE)


def _boot_id():
    try:
        with open(BOOT_ID_PATH) as f:
            return f.read().strip()
    except OSError:
        return ""


def _pid_alive(pid):
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    proc_stat = "/proc/%d/stat" % pid
    try:
        with open(proc_stat) as f:
            state = f.read().split(") ", 1)[-1].split(" ", 1)[0]
        return state != "Z"
    except FileNotFoundError:
        pass  # no /proc entry: fall back to the POSIX probe below
    except OSError:
        return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False


def read_rail():
    """Return "0"/"1", or None when the rail is unreadable."""
    try:
        with open(rail_path()) as f:
            return f.read().strip()
    except OSError:
        return None


def write_rail(value):
    """Write the rail and require an exact readback; return True on success."""
    value = "1" if str(value).strip() == "1" else "0"
    try:
        with open(rail_path(), "w") as f:
            f.write(value)
            f.flush()
            try:
                os.fsync(f.fileno())
            except OSError:
                pass
    except OSError:
        return False
    for _ in range(10):
        if read_rail() == value:
            return True
        time.sleep(0.01)
    return False


def gps_desired():
    """The durable GPS quick-setting intent (``interfaces.json``)."""
    try:
        with open(interface_state_path()) as f:
            doc = json.load(f)
        entry = (doc.get("interfaces") or {}).get("gps") or {}
        return bool(entry.get("enabled"))
    except (OSError, ValueError, AttributeError, TypeError):
        return False


def _owner_dir():
    return os.path.join(runtime_dir(), "owners")


def _state_path():
    return os.path.join(runtime_dir(), "state.json")


def _ensure_dirs():
    os.makedirs(_owner_dir(), exist_ok=True)


@contextlib.contextmanager
def _locked():
    _ensure_dirs()
    lock_path = os.path.join(runtime_dir(), "lock")
    fd = os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)


def _read_owners_unlocked():
    """Return {name: entry}; drop stale entries (dead pid / other boot)."""
    owners = {}
    boot = _boot_id()
    try:
        names = os.listdir(_owner_dir())
    except OSError:
        names = []
    for fn in names:
        if not fn.endswith(".json"):
            continue
        path = os.path.join(_owner_dir(), fn)
        try:
            with open(path) as f:
                entry = json.load(f)
        except (OSError, ValueError):
            entry = None
        name = fn[:-5]
        entry = entry if isinstance(entry, dict) else {}
        entry_boot = entry.get("boot_id") or ""
        pid = entry.get("pid")
        alive = _pid_alive(pid) or entry.get("pid") is None
        if entry_boot and boot and entry_boot != boot:
            alive = False
        if not alive:
            try:
                os.unlink(path)
            except OSError:
                pass
            continue
        owners[name] = entry
    return owners


def owners():
    """Active consumer entries (pruned)."""
    with _locked():
        return _read_owners_unlocked()


def active_consumers(exclude=None):
    """Names of active consumers other than ``exclude``."""
    return sorted(n for n in owners() if n != exclude)


def acquire(name, pid=None, kind=None, extra=None):
    """Register a consumer and power the MCU rail when it is the first owner.

    Returns a status dict: ``acquired``, ``rail_before``, ``rail``, ``owners``.
    """
    if not name:
        raise ValueError("consumer name required")
    pid = int(pid if pid is not None else os.getpid())
    with _locked():
        current = _read_owners_unlocked()
        rail_before = read_rail()
        entry = {
            "name": name,
            "pid": pid,
            "kind": kind or name,
            "boot_id": _boot_id(),
            "since": time.time(),
        }
        if isinstance(extra, dict):
            entry.update(extra)
        tmp = os.path.join(_owner_dir(), ".%s.json.tmp" % name)
        with open(tmp, "w") as f:
            json.dump(entry, f)
        os.replace(tmp, os.path.join(_owner_dir(), name + ".json"))
        current[name] = entry
        rail = rail_before
        if rail != "1":
            write_rail("1")
            rail = read_rail()
        return {
            "acquired": True,
            "name": name,
            "rail_before": rail_before,
            "rail": rail,
            "owners": sorted(current),
        }


def release(name, power_off_if_unused=True):
    """Drop one consumer; power the rail off only when nothing else needs it.

    When the durable GPS desire is ON the rail is left powered (the GNSS
    consumer owns that decision), otherwise it is switched off.
    """
    with _locked():
        current = _read_owners_unlocked()
        current.pop(name, None)
        try:
            os.unlink(os.path.join(_owner_dir(), name + ".json"))
        except OSError:
            pass
        rail = read_rail()
        if current:
            return {"released": True, "name": name, "rail": rail,
                    "owners": sorted(current), "powered_off": False}
        if not power_off_if_unused:
            return {"released": True, "name": name, "rail": rail,
                    "owners": [], "powered_off": False}
        if gps_desired():
            # the GNSS path wants the MCU powered; do not drop it
            return {"released": True, "name": name, "rail": rail,
                    "owners": [], "powered_off": False,
                    "kept_for_gps_desire": True}
        rails_off = rail != "0"
        if rails_off:
            write_rail("0")
            rail = read_rail()
            # the BCM47752 firmware is RAM-resident: dropping the rail loses it
            # (already holding the lock here - write without re-locking)
            _write_firmware_state({
                "boot_id": _boot_id(),
                "firmware_loaded": False,
                "updated_at": time.time(),
                "detail": "rail powered off by release",
            })
        return {"released": True, "name": name, "rail": rail, "owners": [],
                "powered_off": bool(rails_off and rail == "0")}


def request_power_off(requester="gnss"):
    """Honour a GPS power-off request unless another consumer needs the MCU.

    Returns ``{"allowed": bool, "owners": [...]}``.  When ``allowed`` is False
    the rail must be left powered.
    """
    others = [n for n in active_consumers(exclude=requester)
              if n not in GNSS_CONSUMERS]
    return {"allowed": not others, "owners": others,
            "requester": requester}


def _write_firmware_state(info):
    tmp = _state_path() + ".tmp"
    with open(tmp, "w") as f:
        json.dump(info, f)
    os.replace(tmp, _state_path())


def mark_firmware_loaded(loaded=True, detail=None):
    """Record the RAM firmware state for the current boot (state.json)."""
    info = {
        "boot_id": _boot_id(),
        "firmware_loaded": bool(loaded),
        "updated_at": time.time(),
    }
    if detail:
        info["detail"] = detail
    with _locked():
        _write_firmware_state(info)
    return info


def firmware_state():
    """Read the firmware state record, or {} when absent/stale."""
    try:
        with open(_state_path()) as f:
            info = json.load(f)
    except (OSError, ValueError):
        return {}
    if not isinstance(info, dict):
        return {}
    boot = _boot_id()
    if boot and info.get("boot_id") and info.get("boot_id") != boot:
        return {}
    return info


def firmware_loaded():
    """True when the RAM firmware is loaded for this boot *and* rail is on."""
    info = firmware_state()
    return bool(info.get("firmware_loaded")) and read_rail() == "1"


def clear_firmware_state():
    try:
        os.unlink(_state_path())
    except OSError:
        pass

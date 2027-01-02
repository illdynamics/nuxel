"""Bounded Home RPC. No user-provided executable, path, bus name or shell."""
import json
import re
import subprocess
from pathlib import Path

RUNTIME = "legacy-r6" if Path(__file__).with_name("session.py").is_file() else "legacy-r5"
SYS = Path("/sys/class")
SINK = "@DEFAULT_AUDIO_SINK@"
VOLUME = {"volume-up": "5%+", "volume-down": "5%-"}
READS = {"battery-capacity": "capacity", "battery-status": "status"}


def read(path):
    try:
        return path.read_text().strip()
    except (OSError, UnicodeError):
        return None


def battery(field):
    for node in sorted((SYS / "power_supply").glob("*")):
        if read(node / "type") == "Battery" and read(node / "scope") != "Device":
            value = read(node / field)
            if field == "capacity":
                if value and value.isdecimal() and 0 <= int(value) <= 100:
                    return value
            elif value in {"Charging", "Discharging", "Full", "Not charging", "Unknown"}:
                return value
    return None


def bus(session, name, path, interface, method, args, reply):
    from gi.repository import Gio, GLib
    connection = Gio.bus_get_sync(Gio.BusType.SESSION if session else Gio.BusType.SYSTEM, None)
    return connection.call_sync(name, path, interface, method, GLib.Variant(*args),
                                GLib.VariantType.new(reply), Gio.DBusCallFlags.NO_AUTO_START,
                                1200, None).unpack()


def network():
    name = "org.freedesktop.NetworkManager"
    state, = bus(False, name, "/org/freedesktop/NetworkManager",
                 "org.freedesktop.DBus.Properties", "Get", ("(ss)", (name, "State")), "(v)")
    return {10: "asleep", 20: "disconnected", 30: "disconnecting",
            40: "connecting", 50: "local", 60: "site", 70: "online"}.get(state)


def light(step=0):
    for node in sorted((SYS / "backlight").glob("*")):
        try:
            maximum = int(read(node / "max_brightness"))
            current = int(read(node / "brightness"))
        except (TypeError, ValueError):
            continue
        if maximum <= 0 or not 0 <= current <= maximum:
            continue
        if step:
            value = max(1, min(maximum, current + step * max(1, maximum // 10)))
            bus(False, "org.freedesktop.login1", "/org/freedesktop/login1/session/auto",
                "org.freedesktop.login1.Session", "SetBrightness",
                ("(ssu)", ("backlight", node.name, value)), "()")
            current = value
        return str(round(100 * current / maximum)) + "%"
    return None


def audio(action):
    if action == "volume-mute":
        args = ["set-mute", SINK, "toggle"]
    elif action in VOLUME:
        args = ["set-volume", "--limit", "1.0", SINK, VOLUME[action]]
    else:
        args = ["get-volume", SINK]
    result = subprocess.run(["/usr/bin/wpctl", *args], check=True, timeout=1.5,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True)
    return result.stdout.strip()[:80] if action == "volume" else "updated"


def notify():
    bus(True, "org.freedesktop.Notifications", "/org/freedesktop/Notifications",
        "org.freedesktop.Notifications", "Notify",
        ("(susssasa{sv}i)", ("Nuxel Home", 0, "", "Nuxel Home", "Notifications active",
                             [], {}, 3000)), "(u)")
    return "sent"


def parse(raw):
    if not isinstance(raw, str) or len(raw) > 1024:
        return None
    try:
        obj = json.loads(raw)
    except (ValueError, RecursionError):
        return None
    if not isinstance(obj, dict) or not re.fullmatch(r"[0-9]{1,12}", str(obj.get("id", ""))):
        return None
    rid = str(obj["id"])
    method = obj.get("method")
    key = {"status.read": "name", "system.action": "action"}.get(method) if isinstance(method, str) else None
    if key and set(obj) == {"id", "method", key} and isinstance(obj[key], str):
        allowed = {
            "status.read": (*READS, "network-state", "brightness", "volume", "runtime", "capabilities"),
            "system.action": (*VOLUME, "volume-mute", "brightness-up", "brightness-down"),
        }
        if obj[key] in allowed[method]:
            return rid, method, obj[key]
    return rid, "", ""


def capabilities():
    # Report readable sources only. A successful read does not confer write access.
    return ",".join(key for key in (*READS, "brightness", "network-state", "volume")
                    if dispatch("status.read", key)[0])


def dispatch(method, key):
    try:
        if method == "status.read":
            if key in READS:
                value = battery(READS[key])
            elif key == "network-state":
                value = network()
            elif key == "brightness":
                value = light()
            elif key == "volume":
                value = audio(key)
            elif key == "capabilities":
                value = capabilities()
            elif key == "runtime":
                value = RUNTIME
            else:
                return False, {"error": "unsupported"}
        elif method == "system.action" and key in (*VOLUME, "volume-mute"):
            value = audio(key)
        elif method == "system.action" and key in ("brightness-up", "brightness-down"):
            value = light(1 if key == "brightness-up" else -1)
        elif method == "native" and key == "notify":
            value = notify()
        else:
            return False, {"error": "unsupported"}
        if value is not None:
            return True, {"text": value}
    except Exception as exc:
        # D-Bus errors may include private device details. Never expose them to JS.
        return False, {"error": "unavailable", "reason": type(exc).__name__}
    return False, {"error": "unavailable"}

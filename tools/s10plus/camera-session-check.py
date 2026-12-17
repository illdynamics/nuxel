#!/usr/bin/env python3
"""Run inside the unlocked graphical user session. No camera opens, permission changes or tokens."""
import json
from pathlib import Path
import subprocess
import sys

NODE = "org.nuxel.Camera.main"
SNAPSHOT = "org.gnome.Snapshot"


def sources(graph):
    result = []
    for item in graph:
        if item.get("type") != "PipeWire:Interface:Node":
            continue
        props = (item.get("info") or {}).get("props") or {}
        if (props.get("media.class") == "Video/Source" and props.get("media.role") == "Camera"
                and props.get("node.name") == NODE):
            result.append(item["id"])
    return result


def main():
    report = {}
    errors = []

    def query(label, *cmd):
        try:
            return subprocess.check_output(cmd, timeout=10, text=True, stderr=subprocess.DEVNULL).strip()
        except (OSError, subprocess.SubprocessError):
            errors.append(label)
            return ""

    report["snapshot_commit"] = query("system Snapshot", "flatpak", "info", "--system",
                                      "--show-commit", SNAPSHOT)
    report["desktop_export"] = Path(
        "/var/lib/flatpak/exports/share/applications/" + SNAPSHOT + ".desktop").is_file()
    report["portal_camera"] = query(
        "camera portal", "gdbus", "call", "--session", "--dest", "org.freedesktop.portal.Desktop",
        "--object-path", "/org/freedesktop/portal/desktop", "--method",
        "org.freedesktop.DBus.Properties.Get", "org.freedesktop.portal.Camera",
        "IsCameraPresent") == "(<true>,)"
    try:
        report["camera_nodes"] = sources(json.loads(query("PipeWire", "pw-dump") or "[]"))
    except (ValueError, KeyError, TypeError):
        report["camera_nodes"] = []
        errors.append("invalid PipeWire dump")
    report["legacy_service"] = Path(
        "/usr/share/dbus-1/services/org.freedesktop.impl.portal.desktop.nuxel-camera.service").exists()
    report["errors"] = errors
    report["capture_verified"] = False
    print(json.dumps(report, indent=2))
    return int(bool(errors or not report["snapshot_commit"] or not report["desktop_export"]
                    or not report["portal_camera"] or len(report["camera_nodes"]) != 1
                    or report["legacy_service"]))


if __name__ == "__main__":
    sys.exit(main())

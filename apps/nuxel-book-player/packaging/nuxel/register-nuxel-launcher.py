#!/usr/bin/env python3
"""Opt-in registration in the Nuxel launcher registry.

Dry-run by default; --apply writes atomically after a backup and only when the
registry schema is the known Nuxel schema.  It only adds/removes its own entry.
"""
import argparse
import json
import os
import stat
import tempfile
import shutil
from pathlib import Path

ENTRY = {
    "id": "org.nuxel.BookPlayer",
    "name": "Nuxel Book Player",
    "icon": "\U0001F4DA",
    "iconAsset": "/assets/app-icons/nuxel-bookplayer-applogo.png",
    "color": "#00DFF7",
    "category": "media",
    "type": "native",
    "url": "org.nuxel.BookPlayer://",
    "native_binary": "/usr/bin/nuxel-bookplayer",
    "desktop_entry": "org.nuxel.BookPlayer.desktop",
    "description": "Native offline audiobook player with per-book resume",
    "capabilities": ["audio:playback"],
    "bridge_version": "1",
    "docked": False,
    "status": "installed",
    "runtime_state": "Native GTK4; MPRIS2 org.mpris.MediaPlayer2.NuxelBookPlayer",
    "install_source": "/usr/bin/nuxel-bookplayer",
    "package": "nuxel-bookplayer",
    "icon_origin": "gtk",
}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--registry", type=Path,
                   default=Path("/etc/nuxel/app-registry/app_registry.json"))
    p.add_argument("--remove", action="store_true")
    p.add_argument("--apply", action="store_true")
    a = p.parse_args()
    reg = a.registry
    if not reg.is_file():
        raise SystemExit(f"registry not found: {reg}")
    if reg.is_symlink():
        raise SystemExit("refusing to modify a symlinked registry")
    doc = json.loads(reg.read_text())
    if doc.get("schema") != "nuxel.app-registry/1" or not isinstance(doc.get("apps"), list):
        raise SystemExit("not the expected Nuxel launcher registry; no change")
    if a.apply and not a.remove and not Path("/usr/bin/nuxel-bookplayer").is_file():
        raise SystemExit("install the nuxel-bookplayer package first")
    apps = [x for x in doc["apps"] if x.get("id") != ENTRY["id"]]
    if not a.remove:
        apps.append(ENTRY)
    print(("remove " if a.remove else "add ") + ENTRY["id"])
    if not a.apply:
        print("dry run; pass --apply to write")
        return
    doc["apps"] = apps
    info = reg.stat()
    backup = reg.with_name(reg.name + ".pre-nuxel-bookplayer")
    if not backup.exists():
        shutil.copy2(reg, backup)
    fd, tmp = tempfile.mkstemp(prefix=".bookplayer-registry-", dir=str(reg.parent))
    try:
        os.fchmod(fd, stat.S_IMODE(info.st_mode))
        with os.fdopen(fd, "w") as fh:
            json.dump(doc, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, reg)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    print("registry updated; backup at", backup)


if __name__ == "__main__":
    main()

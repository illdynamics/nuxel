#!/usr/bin/env python3
"""Register Nuxel Book Player in the Nuxel launcher registry.

Dry-run by default; ``--apply`` writes atomically after a backup and only when
the registry schema is the known Nuxel schema.  Only this application's entry is
added or removed; no other app is touched.

``--apply`` also publishes the original application logo into the Home asset
tree (``<assets>/app-icons/``) and, when the writable runtime registry exists,
mirrors the entry there so the HTTP bridge (which prefers the runtime copy)
serves the app immediately.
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
    "iconAsset": "/assets/app-icons/nuxel-bookplayer-applogo.png?v=appicons01",
    "color": "#00DFF7",
    "category": "media",
    "type": "native",
    "url": "org.nuxel.BookPlayer://",
    "native_binary": "/usr/libexec/nuxel/nuxel-bookplayer-supervise",
    "desktop_entry": "org.nuxel.BookPlayer.desktop",
    "description": "Native offline audiobook player with per-book resume",
    "capabilities": ["audio:playback"],
    "bridge_version": "1",
    "docked": False,
    "status": "installed",
    "runtime_state": "Native GTK4 (supervised); MPRIS2 org.mpris.MediaPlayer2.NuxelBookPlayer",
    "install_source": "/usr/libexec/nuxel/nuxel-bookplayer-supervise",
    "package": "nuxel-bookplayer",
    "icon_origin": "gtk",
}

# Original application logo candidates (owner-provided PNG, never synthetic).
ICON_SOURCES = (
    "/usr/share/icons/hicolor/512x512/apps/org.nuxel.BookPlayer.png",
)
HOME_ASSET_DIRS = (
    "/usr/share/nuxel/assets/app-icons",
    "/usr/share/nuxel/nuxel-home/assets/app-icons",
)
ASSET_NAME = "nuxel-bookplayer-applogo.png"


def _write_atomic(path: Path, payload: str, mode: int):
    fd, tmp = tempfile.mkstemp(prefix=".bookplayer-registry-", dir=str(path.parent))
    try:
        os.fchmod(fd, mode)
        with os.fdopen(fd, "w") as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def _update_registry(reg: Path, remove: bool, apply: bool):
    if not reg.is_file():
        return None
    if reg.is_symlink():
        raise SystemExit(f"refusing to modify a symlinked registry: {reg}")
    doc = json.loads(reg.read_text())
    if doc.get("schema") != "nuxel.app-registry/1" or not isinstance(doc.get("apps"), list):
        return None
    apps = [x for x in doc["apps"] if x.get("id") != ENTRY["id"]]
    if not remove:
        apps.append(dict(ENTRY))
    print(("remove " if remove else "add ") + ENTRY["id"] + f"  [{reg}]")
    if not apply:
        return doc
    doc["apps"] = apps
    info = reg.stat()
    backup = reg.with_name(reg.name + ".pre-nuxel-bookplayer")
    if not backup.exists():
        shutil.copy2(reg, backup)
        print("backup:", backup)
    _write_atomic(reg, json.dumps(doc, indent=2, ensure_ascii=False) + "\n",
                  stat.S_IMODE(info.st_mode))
    print("registry updated:", reg)
    return doc


def _publish_icon(remove: bool):
    for target_dir in HOME_ASSET_DIRS:
        d = Path(target_dir)
        if not d.is_dir():
            continue
        target = d / ASSET_NAME
        if remove:
            if target.exists():
                target.unlink()
                print("removed icon asset:", target)
            continue
        source = next((Path(s) for s in ICON_SOURCES if Path(s).is_file()), None)
        if source is None:
            print("warning: no Book Player logo found to publish into", d)
            continue
        shutil.copyfile(source, target)
        os.chmod(target, 0o644)
        print("icon asset:", target, "->", source)


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--registry", type=Path,
                   default=Path("/etc/nuxel/app-registry/app_registry.json"))
    p.add_argument("--runtime-registry", type=Path,
                   default=Path("/var/lib/nuxel/app-registry/app_registry.json"))
    p.add_argument("--no-runtime", action="store_true",
                   help="only update the system registry")
    p.add_argument("--no-icon", action="store_true",
                   help="do not publish the logo into the Home asset tree")
    p.add_argument("--remove", action="store_true")
    p.add_argument("--apply", action="store_true")
    a = p.parse_args()
    if a.apply and not a.remove and not Path("/usr/libexec/nuxel/nuxel-bookplayer-supervise").is_file():
        raise SystemExit("install the nuxel-bookplayer package first")
    updated = _update_registry(a.registry, a.remove, a.apply)
    if updated is None:
        raise SystemExit(f"not the expected Nuxel launcher registry: {a.registry}; no change")
    if not a.no_runtime and a.runtime_registry.is_file():
        _update_registry(a.runtime_registry, a.remove, a.apply)
    if a.apply and not a.no_icon:
        _publish_icon(a.remove)
    if not a.apply:
        print("dry run; pass --apply to write")


if __name__ == "__main__":
    main()

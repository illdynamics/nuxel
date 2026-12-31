#!/usr/bin/env python3
"""Install a Nuxel live-userspace staging tarball on the running phone.

The tarball is produced by scripts/nuxel-deploy-live.py and contains:

    plan.json                  [{source,target,mode,sha256,bytes}, ...]
    files/<repo-relative>      exact bytes from tools/s10plus/a43/package-live.py

This installer is intentionally userspace-only.  It refuses any target outside
the phone userspace roots, backs up every replaced file, installs atomically and
rolls the whole transaction back if a service health check fails.

Usage (normally invoked by nuxel-deploy-live.py):
  sudo python3 nuxel-live-install.py --payload /tmp/nuxel-live.tar.gz

Safety:
  * no partition, kernel, DTB/DTBO, firmware, modem/EFS or block-device writes;
  * every source is SHA-256 checked against the plan before one byte is written;
  * the previous file bytes are kept under
    /var/lib/nuxel/live-deploy/rollback-<stamp>/<absolute target>;
  * --root DIR installs into a local test root and never calls systemctl.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

# Exact compatible graphics assets; do not allow arbitrary system libraries.
GPU_TARGETS = {
    "/usr/sbin/phoc",
    "/usr/lib64/libwlroots-0.19.so", "/usr/lib64/libEGL_mesa.so.0.0.0",
    "/usr/lib64/libgallium_dri.so", "/usr/share/glvnd/egl_vendor.d/50_mesa.json",
    # Native WebKitGTK/JSC generation (kbase-dmabuf patched) + process bins.
    "/usr/lib64/libwebkit2gtk-4.1.so.0.24.4",
    "/usr/lib64/libjavascriptcoregtk-4.1.so.0.11.8",
    "/usr/lib64/webkit2gtk-4.1/injected-bundle/libwebkit2gtkinjectedbundle.so",
    "/usr/libexec/webkit2gtk-4.1/WebKitWebProcess",
    "/usr/libexec/webkit2gtk-4.1/WebKitNetworkProcess",
    "/usr/libexec/webkit2gtk-4.1/WebKitGPUProcess",
}
ALLOWED_PREFIXES = (
    "/usr/share/nuxel/",
    "/usr/share/doc/nuxel/",
    "/usr/share/applications/",
    "/usr/share/xdg-desktop-portal/",
    # Declarative polkit policy/action files shipped with the camera portal;
    # they grant only named org.nuxel DBus actions and contain no device path.
    "/usr/share/polkit-1/",
    "/etc/polkit-1/",
    "/usr/share/dbus-1/services/",
    "/etc/xdg-desktop-portal/",
    "/usr/lib/nuxel/",
    "/usr/libexec/nuxel/",
    # Historical handset mirror kept beside the rootfs docroot.  Recorder
    # is mirrored here by scripts/nuxel-deploy-live.py so both trees carry
    # identical PWA bytes after a live update and after reboot.
    "/nuxel/",
    "/usr/bin/nuxel-",
    "/etc/nuxel/",
    # Forwarding/rp_filter tunables shared by USB tethering and the hotspot.
    # The deploy mapper has always produced /etc/sysctl.d/90-nuxel-tether.conf
    # as a target; without this prefix the whole deploy was refused on the
    # phone even though every other hash had verified.  Declarative sysctl
    # only - no block-device path and nothing loaded from it here.
    "/etc/sysctl.d/",
    # v0.8.5: the firewall rulesets + unit.  /etc/nftables contains only
    # declarative rules (no block device path; the tool refuses those).
    "/etc/nftables/",
    # v0.8.5: kernel tethering sysctls are declarative parameter files (no
    # block device, firmware or modem write); the payload ships
    # configs/nuxel/sysctl/90-nuxel-tether.conf here.
    "/etc/sysctl.d/",
    "/etc/profile.d/",
    "/etc/xrdp/",
    "/etc/pam.d/",
    "/etc/dbus-1/system.d/",
    # Session-bus policy for the in-app consent surface (org.nuxel.PhoshAgent).
    # Session policy files cannot grant device or root privileges; they only
    # control who may own/call one session bus name.
    "/etc/dbus-1/session.d/",
    "/etc/systemd/system/",
    "/usr/lib/systemd/system/",
    # Session user units (the camera portal is a per-user session service).
    "/usr/lib/systemd/user/",
    # S10+ NetworkManager policy: wlan0 is the station NM owns and wlan1 is
    # reserved for hostapd (managed=0).  This is declarative conf.d text with
    # no device path; it is required for single-owner hotspot behaviour.
    "/etc/NetworkManager/conf.d/",
    "/usr/lib/udev/rules.d/",
    "/usr/local/libexec/nuxel/",
    "/usr/local/bin/nuxel-",
)
FORBIDDEN_PARTS = ("/dev/", "/boot/", "/proc/", "/sys/", "/run/", "/var/lib/nuxel/live-deploy/")
FORBIDDEN_SUFFIXES = (".img", ".dtb", ".dtbo", ".gz", ".tar", ".ko")

# v0.8.2: the legacy profile hook printed a second, different ASCII banner on
# top of sshd's canonical /etc/banner.  /etc/profile.d/nuxel-banner.sh is now
# the one local-TTY hook and is silent for SSH; retire the duplicate.
LEGACY_REMOVE = ("/etc/profile.d/99-nuxel-banner.sh",)

# ---------------------------------------------------------------------------
# PERF20 — Operation Silent Penguin upgrade migration.
#
# Deleting the cinema/startup-cue bytes from Git does not delete what an older
# image installed.  This exact-path, idempotent transaction inventories every
# retired target (hash, owner, mode, symlink target), backs it up for rollback
# and only then removes it.  Only the one controller process is stopped; no
# other mpv, media or audio process is touched, and no unit is masked.
#
# A target is only removed when it still belongs to the retired component:
#   * the controller/units/config must carry a known retired fingerprint;
#   * the boot-cue assets must be byte-identical to the retired canonical cue;
#   * .bak/.rollback siblings are removed only for a retired base name.
# Anything else is reported and LEFT IN PLACE.
# ---------------------------------------------------------------------------
PERF20_RETIRED_BASENAMES = (
    "nuxel-preload-cinema", "nuxel-preload-cinema.service",
    "nuxel-preload-cover.jpg", "nuxel-preload-cover.png",
    "preload-cinema.json", "preload-status.json",
    "preload-cinema.overlay", "preload-cinema.receipt",
    "nuxel-preload-cinema.done", "nuxel-preload-cinema.log",
    "nuxel-preload-cinema.out", "nuxel-preload-session.owner",
    "nuxel-boot-sound.service", "nuxel-boot-sound.path",
    "nuxel-sound-cue",
)
PERF20_RETIRED_EXACT = (
    "/usr/lib/nuxel/nuxel-preload-cinema",
    "/usr/lib/nuxel/nuxel-preload-cinema.sh",
    "/etc/nuxel/boot/preload-cinema.json",
    "/run/nuxel/preload-cinema.overlay",
    "/run/nuxel/preload-cinema.receipt",
    "/run/nuxel/preload-cinema.done",
    "/run/nuxel/preload-cinema.lock",
    "/run/nuxel/preload-cinema.out",
    "/run/nuxel-preload-cinema.out",
    "/run/nuxel-preload-session.owner",
    "/usr/share/nuxel/pwa/nuxel-home/preload-status.json",
    "/usr/share/nuxel/nuxel-home/preload-status.json",
    "/usr/share/nuxel/pwa/nuxel-home/assets/nuxel-preload-cover.jpg",
    "/usr/share/nuxel/pwa/nuxel-home/assets/nuxel-preload-cover.png",
    "/usr/share/nuxel/nuxel-home/assets/nuxel-preload-cover.jpg",
    "/usr/share/nuxel/nuxel-home/assets/nuxel-preload-cover.png",
    "/usr/share/nuxel/nuxel-home/preload-status.json",
    "/usr/share/nuxel/preload/nuxel-preloading-screen.mp4",
    "/usr/share/nuxel/preload/nuxel-preloading-screen.mp4.sha256",
    "/var/lib/nuxel/preload-cinema.done",
    "/etc/systemd/system/nuxel-preload-cinema.service",
    "/usr/lib/systemd/system/nuxel-preload-cinema.service",
    "/etc/systemd/system/nuxel-boot-sound.service",
    "/etc/systemd/system/nuxel-boot-sound.path",
    "/usr/lib/systemd/system/nuxel-boot-sound.service",
    "/usr/lib/systemd/system/nuxel-boot-sound.path",
    "/usr/libexec/nuxel/nuxel-sound-cue",
    "/run/nuxel-boot-sound.played",
    "/var/log/nuxel/preload-cinema.log",
)
PERF20_RETIRED_DIRS = (
    "/etc/systemd/system/nuxel-boot-sound.service.d",
    "/etc/systemd/system/nuxel-preload-cinema.service.d",
)
PERF20_RETIRED_TEXT_MARKERS = (
    b"pre-lockscreen cinema", b"preload-cinema", b"PRELOAD_CINEMA",
    b"nuxel-boot-sound", b"nuxel-boot-merged.mp4",
)
PERF20_RETIRED_CUE_SHA256 = frozenset((
    # The canonical startup cue bytes this mission retires (all three copies).
    "cbacfcf706cf8e93dfa44c14cc7786c973d9af9995781243e2ae24cd6a178896",
))


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _retired_basename(path: Path) -> bool:
    name = path.name
    for base in PERF20_RETIRED_BASENAMES:
        if name == base or name.startswith(base + "."):
            return True
    return False


def _read_head(path: Path, limit: int = 1 << 20) -> bytes:
    try:
        with path.open("rb") as fh:
            return fh.read(limit)
    except OSError:
        return b""


def _owned_by_retired_component(path: Path) -> tuple[bool, str]:
    """True only when the current bytes still belong to the retired feature."""
    name = path.name
    lower = name.lower()
    if lower.startswith("nuxel-boot-audio"):
        data = _read_head(path)
        if _sha256_bytes(data) in PERF20_RETIRED_CUE_SHA256:
            return True, "retired startup cue bytes"
        return False, "boot-audio file has different bytes; not removed"
    if "preload-cover" in lower:
        return True, "preload presentation cover"
    if path.is_dir() and not path.is_symlink():
        return _retired_basename(path), "retired drop-in directory"
    if path.is_symlink():
        return True, "retired enablement/alias link"
    if lower.startswith("nuxel-preloading-screen"):
        return True, "retired preload clip"
    if lower in ("nuxel-sound-cue",):
        head = _read_head(path)
        return (b"boot" in head and b"volume" not in head,
                "startup-cue-only helper")
    if "preload-cinema" in lower or "nuxel-boot-sound" in lower or \
            lower == "nuxel-sound-cue" or "preload-status" in lower:
        if "preload-status" in lower or "preload-cinema" in lower:
            return True, "retired cinema status/receipt"
        head = _read_head(path)
        for marker in PERF20_RETIRED_TEXT_MARKERS:
            if marker in head:
                return True, "content names a retired component"
        if lower.startswith("nuxel-boot-sound"):
            return True, "retired startup-cue unit"
        if lower == "nuxel-sound-cue":
            # Only the boot-cue path is retired; the volume cue action (if any
            # other caller still needs it) passes the ownership check below.
            return (b"boot" in head and b"volume" not in head,
                    "startup-cue-only helper")
        return False, "no longer references the retired feature"
    head = _read_head(path)
    for marker in PERF20_RETIRED_TEXT_MARKERS:
        if marker in head:
            return True, "content names a retired component"
    return _retired_basename(path), "retired basename"


def _perf20_inventory_targets(root: Path) -> list[str]:
    roots = (
        "etc/systemd/system", "usr/lib/systemd/system", "usr/lib/nuxel",
        "usr/libexec/nuxel", "usr/local/bin", "usr/local/sbin", "etc/nuxel",
        "usr/share/nuxel", "run", "var/lib/nuxel", "var/log/nuxel",
    )
    found: list[str] = []
    seen: set[str] = set()

    def add(abs_path: str) -> None:
        if abs_path in seen:
            return
        seen.add(abs_path)
        found.append(abs_path)

    for rel in roots:
        base = root / rel
        if not base.exists():
            continue
        try:
            children = list(base.iterdir())
        except OSError:
            continue
        for child in children:
            if child.name.startswith("."):
                continue
            name = child.name
            looks_retired = (
                _retired_basename(child)
                or name.startswith("nuxel-boot-audio")
            )
            if child.is_dir() and not child.is_symlink():
                try:
                    grandchildren = list(child.iterdir())
                except OSError:
                    grandchildren = []
                if looks_retired:
                    add("/" + str(child.relative_to(root)))
                for gc in grandchildren:
                    if _retired_basename(gc) or gc.name.startswith("nuxel-boot-audio"):
                        add("/" + str(gc.relative_to(root)))
                continue
            if looks_retired:
                add("/" + str(child.relative_to(root)))
    # Enablement links can live one directory deeper than the unit roots.
    for rel in ("etc/systemd/system/multi-user.target.wants",
                "etc/systemd/system/paths.target.wants",
                "etc/systemd/system/sockets.target.wants",
                "etc/systemd/system/timers.target.wants",
                "etc/systemd/system/graphical.target.wants"):
        base = root / rel
        if not base.exists():
            continue
        try:
            for link in base.iterdir():
                if _retired_basename(link) or link.name.startswith("nuxel-boot-audio"):
                    add("/" + str(link.relative_to(root)))
        except OSError:
            pass
    # The media library copies (system-wide, ignored source duplicate, owner
    # library, stale archive).  Only byte-identical retired cue bytes qualify.
    for rel in ("usr/share/nuxel/nuxel-home/assets",
                "usr/share/nuxel/pwa/nuxel-home/assets",
                "usr/share/nuxel/sounds", "home/nuxel/Sounds",
                "home/nuxel/.local/share/nuxel/sounds",
                "usr/share/nuxel/assets/nuxel-sounds",
                "usr/share/nuxel/assets/nuxel-sounds 2"):
        base = root / rel
        if not base.is_dir():
            continue
        try:
            for f in base.iterdir():
                if f.name.startswith("nuxel-boot-audio"):
                    add("/" + str(f.relative_to(root)))
        except OSError:
            pass
    return found


def perf20_restore_retired(root: Path, backup_root: Path) -> int:
    """Recreate the exact retired set from a previous migration's backup."""
    restored = 0
    newest = None
    cands = [c for c in (root / "var/lib/nuxel/live-deploy").glob("rollback-*")
             if (c / "perf20").is_dir()]
    if not cands:
        cands = [c for c in (root / "var/lib/nuxel/live-deploy").glob("rollback-*")
                 if (c / "perf20-inventory" / "inventory.json").is_file()]
    if not cands:
        print("PERF20 restore: no migration backup found", file=sys.stderr)
        return 1
    newest = max(cands, key=lambda c: (
        (c / "perf20-inventory" / "inventory.json").stat().st_mtime
        if (c / "perf20-inventory" / "inventory.json").exists() else 0,
        len([p for p in (c / "perf20").rglob("*") if p.is_file()])))
    # If the newest tree is partial, merge every later backup over the earlier.
    restore_dirs = sorted(cands, key=lambda c: (
        (c / "perf20-inventory" / "inventory.json").stat().st_mtime
        if (c / "perf20-inventory" / "inventory.json").exists() else 0))
    if newest is None:
        print("PERF20 restore: no migration backup found", file=sys.stderr)
        return 1
    src_root = newest / "perf20"
    last_modified = (newest / "perf20-inventory" / "inventory.json").stat().st_mtime \
        if (newest / "perf20-inventory" / "inventory.json").exists() else 0
    for cand in restore_dirs:
        if cand == newest:
            continue
        mtime = (cand / "perf20-inventory" / "inventory.json").stat().st_mtime \
            if (cand / "perf20-inventory" / "inventory.json").exists() else 0
        if mtime < last_modified:
            continue
        for src in sorted((cand / "perf20").rglob("*")):
            rel = src.relative_to(cand / "perf20")
            dest = root / rel
            if src.is_dir():
                dest.mkdir(parents=True, exist_ok=True)
            elif perf20_safe_target("/" + rel.as_posix()):
                dest.parent.mkdir(parents=True, exist_ok=True)
                if not dest.exists():
                    if src.is_symlink():
                        dest.symlink_to(os.readlink(src))
                    else:
                        shutil.copy2(src, dest)
                    restored += 1
    restore_dirs = [newest]
    for src in sorted(src_root.rglob("*")):
        rel = src.relative_to(src_root)
        dest = root / rel
        if src.is_dir():
            dest.mkdir(parents=True, exist_ok=True)
            continue
        if not perf20_safe_target("/" + rel.as_posix()):
            print("PERF20 restore: skipping unsafe %s" % rel, file=sys.stderr)
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        if src.is_symlink():
            if dest.is_symlink() or dest.exists():
                dest.unlink()
            dest.symlink_to(os.readlink(src))
        else:
            shutil.copy2(src, dest)
        restored += 1
    # assets the launcher preloaded must reappear in their original stores
    for rel in ("usr/share/nuxel/assets/nuxel-boot-audio.mp3",
                "usr/share/nuxel/assets/nuxel-sounds/nuxel-boot-audio.mp3",
                "usr/share/nuxel/nuxel-sounds/library/nuxel-boot-audio.mp3",
                "home/nuxel/Sounds/nuxel-boot-audio.mp3"):
        if (src_root / rel).is_file() and not (root / rel).exists():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_root / rel, root / rel)
            restored += 1
    for unit in ("nuxel-preload-cinema.service", "nuxel-boot-sound.service"):
        src = root / "etc/systemd/system" / unit
        if src.is_file():
            os.chmod(src, 0o644)
    for rel in ("usr/lib/nuxel/nuxel-preload-cinema", "usr/libexec/nuxel/nuxel-sound-cue"):
        src = root / rel
        if src.is_file():
            os.chmod(src, 0o755)
    print("PERF20 restore: %d retired path(s) recreated from %s" % (restored, newest))
    return 0


def perf20_safe_target(target: str) -> bool:
    return target.startswith("/etc/systemd/system/") or \
        target.startswith("/usr/lib/nuxel/") or \
        target.startswith("/usr/libexec/nuxel/") or \
        target.startswith("/etc/nuxel/") or \
        target.startswith("/usr/share/nuxel/") or \
        target.startswith("/home/nuxel/Sounds/") or \
        target.startswith("/usr/local/bin/") or \
        target.startswith("/var/lib/nuxel/")


def perf20_migrate(root: Path, backup_root: Path) -> int:
    """Idempotent exact-path removal of the retired cinema/startup cue."""
    removed: list[str] = []
    kept: list[str] = []
    inventory: list[dict] = []
    manifest_dir = backup_root / "perf20-inventory"
    candidates = _perf20_inventory_targets(root)
    for target in PERF20_RETIRED_EXACT:
        if target not in candidates:
            candidates.append(target)
    for target in candidates:
        dest = root / target.lstrip("/")
        if not dest.exists() and not dest.is_symlink():
            continue
        record = {"path": target, "kind": "symlink" if dest.is_symlink()
                  else "dir" if dest.is_dir() else "file"}
        if dest.is_symlink():
            record["link_target"] = os.readlink(dest)
            record["sha256"] = _sha256_bytes(os.readlink(dest).encode())
        elif dest.is_file():
            st = dest.stat()
            record.update(mode="%04o" % (st.st_mode & 0o7777), uid=st.st_uid,
                          gid=st.st_gid, bytes=st.st_size,
                          sha256=sha256_file(dest))
        owned, why = _owned_by_retired_component(dest)
        record["verdict"] = ("retired" if owned else "kept") + ": " + why
        inventory.append(record)
        if not owned:
            kept.append(target)
            print("PERF20 kept %s (%s)" % (target, why))
            continue
        # Back up (symlink form preserved) before deleting.
        backup = backup_root / "perf20" / target.lstrip("/")
        backup.parent.mkdir(parents=True, exist_ok=True)
        try:
            if dest.is_symlink():
                backup.symlink_to(os.readlink(dest))
            elif dest.is_dir():
                shutil.copytree(dest, backup, symlinks=True)
            else:
                shutil.copy2(dest, backup)
        except OSError as exc:
            print("PERF20 backup failed %s: %s — not removed" % (target, exc),
                  file=sys.stderr)
            kept.append(target)
            continue
        try:
            if dest.is_dir() and not dest.is_symlink():
                shutil.rmtree(dest)
            else:
                dest.unlink()
            removed.append(target)
            print("PERF20 removed %s (%s)" % (target, why))
        except OSError as exc:
            print("PERF20 remove failed %s: %s" % (target, exc), file=sys.stderr)
            kept.append(target)
    manifest_dir.mkdir(parents=True, exist_ok=True)
    (manifest_dir / "inventory.json").write_text(json.dumps(inventory, indent=2) + "\n")
    (manifest_dir / "removed.txt").write_text("".join(p + "\n" for p in removed))
    (manifest_dir / "removed.json").write_text(json.dumps(removed, indent=2) + "\n")
    (manifest_dir / "kept.txt").write_text("".join(p + "\n" for p in kept))
    # Stop only the retired controller.  Never send a blanket mpv kill.
    ps = subprocess.run(["ps", "-eo", "pid=,args="], capture_output=True, text=True)
    for line in (ps.stdout or "").splitlines():
        pid, _, args = line.strip().partition(" ")
        if args.startswith("/usr/lib/nuxel/nuxel-preload-cinema") or \
                "nuxel-preload-cinema --early" in args:
            try:
                os.kill(int(pid), 15)
                print("PERF20 stopped retired controller pid=%s" % pid)
            except (OSError, ValueError):
                pass
    # Preload presentation can live in the installed WebKit caches/state.  Drop
    # only those namespaced entries; unrelated caches and app data stay.
    for rel in ("root/.local/share/nuxel-pwa-host/localstorage",
                "root/.cache/nuxel-pwa-host/CacheStorage",
                "root/.local/share/nuxel-pwa-host/serviceworkers"):
        base = root / rel
        if not base.is_dir():
            continue
        for entry in list(base.iterdir()):
            name = entry.name.lower()
            if "preload" in name or "preload-status" in name:
                try:
                    if entry.is_dir():
                        shutil.rmtree(entry)
                    else:
                        entry.unlink()
                    print("PERF20 cleared preload cache entry %s" % entry)
                except OSError:
                    pass
    if root == Path("/"):
        systemctl("daemon-reload")
    # Make sure nothing left behind still tries to activate the retired units.
    for unit in ("nuxel-preload-cinema.service", "nuxel-boot-sound.path",
                 "nuxel-boot-sound.service"):
        if (root / ("etc/systemd/system/" + unit)).exists():
            print("PERF20 unit file still present: %s" % unit)
        elif root == Path("/"):
            systemctl("reset-failed", unit)
    (manifest_dir / "summary.json").write_text(json.dumps({
        "schema": "nuxel.perf20.migration/1",
        "removed": removed, "kept": kept,
    }, indent=2) + "\n")
    print("PERF20 migration: removed=%d kept=%d rollback=%s/perf20"
          % (len(removed), len(kept), backup_root))
    return 0


# The bridge is the authority for the permission store and location provider.
# A bridge that exited during a previous deploy can remain inside systemd's
# StartLimitIntervalSec window, so clear that rate-limit state before the real
# restart and only then health-test THIS installation.
UNIT_RESTART_CLEAN = ("nuxel-bridge",)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_target(target: str) -> bool:
    if not target.startswith("/") or ".." in target.split("/"):
        return False
    if target not in GPU_TARGETS and not any(target.startswith(prefix) for prefix in ALLOWED_PREFIXES):
        return False
    if any(part in target for part in FORBIDDEN_PARTS):
        return False
    if target.endswith(FORBIDDEN_SUFFIXES):
        return False
    return True


def under_root(root: Path, target: str) -> Path:
    return root / target.lstrip("/")


def rollback(root: Path, backup_root: Path, entries: list[dict], changed: list[str]) -> None:
    for target in reversed(changed):
        dest = under_root(root, target)
        backup = backup_root / target.lstrip("/")
        try:
            if backup.exists() or backup.is_symlink():
                dest.parent.mkdir(parents=True, exist_ok=True)
                # Restore without truncating an inode mapped by a live process.
                with tempfile.TemporaryDirectory(prefix=".nuxel-rollback-", dir=dest.parent) as tmpdir:
                    tmp = Path(tmpdir) / "restored"
                    if backup.is_symlink():
                        tmp.symlink_to(os.readlink(backup))
                    else:
                        shutil.copy2(backup, tmp)
                        os.chown(tmp, backup.stat().st_uid, backup.stat().st_gid)
                    os.replace(tmp, dest)
                print("ROLLBACK restored %s" % target)
            elif dest.exists() or dest.is_symlink():
                dest.unlink()
                print("ROLLBACK removed %s" % target)
        except OSError as exc:
            print("ROLLBACK FAILED %s: %s" % (target, exc), file=sys.stderr)


def systemctl(*args: str, check: bool = False) -> int:
    return subprocess.run(["systemctl", *args], check=check, timeout=60).returncode


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--payload", required=True)
    ap.add_argument("--stamp", default=time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))
    ap.add_argument("--root", default="/")
    ap.add_argument("--restart", default="nuxel-bridge,nuxel-http-bridge,nuxel-soundd,nuxel-clockd")
    ap.add_argument("--no-restart", action="store_true")
    ap.add_argument("--files-only", action="store_true",
                    help="Install plan and reload units only; no service activation or legacy cleanup")
    ap.add_argument("--health-timeout", type=float, default=25.0)
    ap.add_argument("--restore-retired", action="store_true",
                    help="PERF20 qualification only: recreate the exact retired "
                         "units/assets from the newest rollback so an unchanged "
                         "baseline can be re-measured; never used for release")
    args = ap.parse_args(argv)

    root = Path(args.root).resolve()
    local = root == Path("/")
    payload = Path(args.payload)
    if not payload.is_file():
        print("missing payload: %s" % payload, file=sys.stderr)
        return 2
    # The release generation on the phone always follows the payload's VERSION.
    version_src = Path(__file__).resolve().parents[1] / "VERSION"
    version_bytes = version_src.read_bytes() if version_src.is_file() else None

    work = Path(tempfile.mkdtemp(prefix="nuxel-live-install-"))
    changed: list[str] = []
    backup_root = root / "var/lib/nuxel/live-deploy" / ("rollback-" + args.stamp)
    try:
        with tarfile.open(payload, "r:gz") as tf:
            for member in tf.getmembers():
                name = Path(member.name)
                if name.is_absolute() or ".." in name.parts or member.issym() or member.islnk() or member.isdev():
                    raise SystemExit("unsafe payload member: %s" % member.name)
            tf.extractall(work, filter="data")

        plan = json.loads((work / "plan.json").read_text())
        if not isinstance(plan, list) or not plan:
            raise SystemExit("plan.json is empty")
        payload_version = None
        if version_bytes is not None:
            payload_version = version_bytes.decode("utf-8", "replace").strip()
        if payload_version:
            for entry in plan:
                if entry.get("target") == "/usr/share/nuxel/VERSION":
                    staged = Path(work) / "files" / entry["source"]
                    got_v = staged.read_text(encoding="utf-8").strip() if staged.is_file() else ""
                    if got_v != payload_version:
                        raise SystemExit("payload VERSION %r != repository %r"
                                         % (got_v, payload_version))

        # Validate the whole plan before touching the device.
        # Keyed by (source, target): several repository sources legitimately map
        # to more than one installed path (the bridge's nfc_provider.py exists in
        # both trees).  Keying by target alone left the second copy unwritten.
        seen: dict[tuple[str, str], str] = {}
        for entry in plan:
            target = entry["target"]
            source = entry["source"]
            if not safe_target(target):
                raise SystemExit("refused target: %s" % target)
            gid = entry.get("gid")
            if gid is not None and (not isinstance(gid, int) or gid < 0):
                raise SystemExit("invalid gid for %s" % target)
            src = work / "files" / source
            if not src.is_file():
                raise SystemExit("payload missing source: %s" % source)
            got = sha256_file(src)
            if got != entry["sha256"]:
                raise SystemExit("payload hash mismatch for %s: %s != %s" % (source, got, entry["sha256"]))
            key = (source, target)
            previous = next((v for (src_name, tgt), v in seen.items()
                             if tgt == target), None)
            if previous is not None and previous != got:
                raise SystemExit("conflicting bytes for target %s" % target)
            seen[key] = got
        print("VALIDATED %d file(s), %d target(s)" % (len(plan), len(seen)))

        backup_root.mkdir(parents=True, exist_ok=False, mode=0o700)
        os.chmod(backup_root, 0o700)

        # Back up and install.
        for entry in plan:
            source, target, mode = entry["source"], entry["target"], int(entry["mode"])
            gid = entry.get("gid")
            src = work / "files" / source
            dest = under_root(root, target)
            if dest.exists() and dest.is_dir():
                raise SystemExit("refusing to replace directory: %s" % target)
            # Two sources may share one target only when their bytes are equal
            # (validated above); install it once.
            if target not in changed:
                # A full payload often includes byte-identical policy and
                # shared libraries. Keep their inodes and avoid triggering
                # an unnecessary D-Bus reload or invalidating live mappings.
                if (dest.is_file() and not dest.is_symlink()
                        and (dest.stat().st_mode & 0o7777) == mode
                        and (gid is None or dest.stat().st_gid == gid)
                        and sha256_file(dest) == entry["sha256"]):
                    continue
                if dest.exists() or dest.is_symlink():
                    backup = backup_root / target.lstrip("/")
                    backup.parent.mkdir(parents=True, exist_ok=True)
                    if dest.is_symlink():
                        backup.symlink_to(os.readlink(dest))
                    else:
                        shutil.copy2(dest, backup)
                        os.chown(backup, dest.stat().st_uid, dest.stat().st_gid)
                dest.parent.mkdir(parents=True, exist_ok=True)
                tmp = dest.with_name(dest.name + ".nuxel-new")
                shutil.copyfile(src, tmp)
                os.chmod(tmp, mode)
                if gid is not None:
                    # Group-readable grant records are consumed by the
                    # unprivileged bridge; the store's group is resolved on the
                    # phone by nuxel-deploy-live.py, never guessed here.
                    os.chown(tmp, -1, gid)
                os.replace(tmp, dest)
                changed.append(target)
            got = sha256_file(dest)
            if got != entry["sha256"]:
                raise SystemExit("installed hash mismatch for %s: %s != %s" % (target, got, entry["sha256"]))
        for target in (() if args.files_only else LEGACY_REMOVE):
            if any(tgt == target for _, tgt in seen):
                continue
            dest = under_root(root, target)
            if not dest.exists() and not dest.is_symlink():
                continue
            backup = backup_root / target.lstrip("/")
            backup.parent.mkdir(parents=True, exist_ok=True)
            if dest.is_symlink():
                os.symlink(os.readlink(dest), backup)
            elif dest.is_file():
                shutil.copy2(dest, backup)
            dest.unlink()
            changed.append(target)
            print("RETIRED legacy file %s" % target)
        if version_bytes is not None:
            vdest = root / "usr/share/nuxel/VERSION"
            vdest.parent.mkdir(parents=True, exist_ok=True)
            old = vdest.read_bytes() if vdest.is_file() else None
            if old != version_bytes:
                if vdest.is_file():
                    (backup_root / "usr/share/nuxel").mkdir(parents=True, exist_ok=True)
                    shutil.copy2(vdest, backup_root / "usr/share/nuxel/VERSION")
                vdest.write_bytes(version_bytes)
                changed.append("/usr/share/nuxel/VERSION")
                print("VERSION %s" % version_bytes.decode().strip())
        print("INSTALLED %d target(s); rollback=%s" % (len(changed), backup_root))

        if not local:
            print("SKIP systemd checks for --root %s" % root)
            print("DEPLOY_COMPLETE stamp=%s targets=%d" % (args.stamp, len(changed)))
            return 0

        systemctl("daemon-reload", check=True)
        # PERF20 upgrade migration runs for every real apply (files-only too);
        # it is idempotent and purely exact-path.
        if args.restore_retired:
            perf20_restore_retired(root, backup_root)
        else:
            perf20_migrate(root, backup_root)
        systemctl("daemon-reload", check=True)
        if args.files_only:
            (backup_root / "COMMITTED").write_text(args.stamp + "\n")
            # Camera unit activation is explicit and staged-safe: file-only
            # installs never start hardware, but the enabled boot gate is made
            # visible to the next normal boot without touching the live unit.
            camera_unit = os.path.join(root, "etc/systemd/system/nuxel-camera-provider.service")
            if os.path.exists(camera_unit):
                systemctl("enable", "nuxel-camera-provider.service")
            print("DEPLOY_COMPLETE stamp=%s targets=%d activation=deferred" % (args.stamp, len(changed)))
            return 0
        # Reload system policy without dropping existing bus connections.
        # Session policy belongs to the actual graphical session bus, not
        # the system bus. Activate it through the session lifecycle instead.
        if any(t.startswith("/etc/dbus-1/system.d/") for t in changed):
            if args.no_restart:
                print("DBUS_POLICY_ACTIVATION_DEFERRED")
            elif systemctl("reload", "dbus") != 0:
                rollback(root, backup_root, plan, changed)
                systemctl("daemon-reload")
                systemctl("reload", "dbus")
                print("DBUS_RELOAD_FAILED; rolled back", file=sys.stderr)
                return 1
        if any(t.startswith("/etc/dbus-1/session.d/") or
               t == "/etc/dbus-1/session-local.conf" for t in changed):
            print("SESSION_POLICY_ACTIVATION_REQUIRES_SESSION_RELOAD")
        if not args.no_restart and args.restart.strip():
            services = [s.strip() for s in args.restart.split(",") if s.strip()]
            for svc in services:
                # A bridge that exited during a previous deploy may still be
                # inside systemd's StartLimitIntervalSec window.  Clearing that
                # rate-limit state is a precondition for testing THIS install.
                if svc in UNIT_RESTART_CLEAN:
                    systemctl("reset-failed", svc)
                # A unit that was stopped by hand (or never enabled on an older
                # image) must still be brought up by a deploy.
                systemctl("reset-failed", svc)
                systemctl("restart", svc)
            deadline = time.time() + args.health_timeout
            failed = [svc for svc in services if systemctl("is-active", "--quiet", svc) != 0]
            while failed and time.time() < deadline:
                failed = [svc for svc in services if systemctl("is-active", "--quiet", svc) != 0]
                if not failed:
                    break
                time.sleep(1)
            if not failed:
                # A bridge that starts then exits (for example because one
                # grant file is unreadable) can look "active" to a single early
                # probe.  Require the same healthy set across a short stability
                # window before committing the deployment.
                stable_until = time.time() + 2.0
                while time.time() < stable_until and not failed:
                    time.sleep(0.5)
                    failed = [svc for svc in services if systemctl("is-active", "--quiet", svc) != 0]
            if failed:
                print("HEALTH_FAILED %s; rolling back" % ",".join(failed), file=sys.stderr)
                rollback(root, backup_root, plan, changed)
                systemctl("daemon-reload")
                if any(t.startswith("/etc/dbus-1/system.d/") for t in changed):
                    systemctl("reload", "dbus")
                for svc in services:
                    systemctl("restart", svc)
                return 1
            print("HEALTH_OK %s" % ",".join(services))

        # NUXEL: the audio socket permissions unit must be enabled so a reboot
        # cannot take the microphone away from session-user apps again.
        # The audio daemon recreates pulse/ (and the per-user link) at every
        # start/restart of THIS deploy, so re-run the permission unit last.
        audio_unit = os.path.join(root, "etc/systemd/system/nuxel-audio-perms.service")
        if os.path.exists(audio_unit):
            if systemctl("enable", "nuxel-audio-perms.service") != 0:
                print("WARN could not enable nuxel-audio-perms.service", file=sys.stderr)
            if systemctl("start", "nuxel-audio-perms.service") != 0:
                print("WARN nuxel-audio-perms.service did not start", file=sys.stderr)
            else:
                print("AUDIO_PERMS_OK")
        # Flatpak apps cannot reach the session Pulse server (their sandbox
        # remaps XDG_RUNTIME_DIR to /run/user/0); the relay is what makes the
        # microphone visible to Ferdium/WhatsApp/Signal.  Keep it enabled and
        # running across reboots and deploys.
        relay_unit = os.path.join(root, "etc/systemd/system/nuxel-flatpak-pulse-relay.service")
        if os.path.exists(relay_unit):
            systemctl("enable", "nuxel-flatpak-pulse-relay.service")
            if systemctl("restart", "nuxel-flatpak-pulse-relay.service") == 0:
                print("FLATPAK_PULSE_RELAY_OK")
            else:
                print("WARN nuxel-flatpak-pulse-relay.service did not start",
                      file=sys.stderr)
        # Deployments must leave the permission daemon running: it is enabled,
        # but an image that booted without it leaves it inactive, and both the
        # verification step below and Settings depend on it being live.
        if os.path.exists(os.path.join(root, "etc/systemd/system/nuxel-permd.service")):
            systemctl("reset-failed", "nuxel-permd")
            if systemctl("start", "nuxel-permd") != 0:
                print("WARN nuxel-permd.service did not start", file=sys.stderr)
            else:
                print("PERMD_OK")

        # The firewall must survive a reboot, not merely import.  v0.8.5 live
        # fix: the unit was installed but left disabled (and its configured
        # /usr/sbin/nft condition is false on this userland, where nft lives in
        # /usr/bin), so the device booted with no ruleset.  Enable it, start it
        # now and verify it is active; a failure is reported, never hidden.
        fw_unit = os.path.join(root, "etc/systemd/system/nuxel-firewall.service")
        if os.path.exists(fw_unit):
            systemctl("enable", "nuxel-firewall.service")
            systemctl("reset-failed", "nuxel-firewall.service")
            if systemctl("start", "nuxel-firewall.service") != 0:
                print("WARN nuxel-firewall.service did not start", file=sys.stderr)
            elif systemctl("is-active", "--quiet", "nuxel-firewall.service") != 0:
                print("WARN nuxel-firewall.service is not active", file=sys.stderr)
            else:
                print("FIREWALL_OK")

        # Hotspot self-heal: the Broadcom driver resets the shared phy during
        # late boot, which kills hostapd/dnsmasq started moments earlier.  The
        # watchdog timer must be enabled so every boot (and any later phy
        # reset) re-arms the AP from its persisted state.
        hs_timer = os.path.join(root, "etc/systemd/system/nuxel-hotspot-watchdog.timer")
        if os.path.exists(hs_timer):
            systemctl("daemon-reload")
            systemctl("enable", "nuxel-hotspot-watchdog.timer")
            systemctl("reset-failed", "nuxel-hotspot-watchdog.service")
            systemctl("reset-failed", "nuxel-hotspot-watchdog.timer")
            systemctl("start", "nuxel-hotspot-watchdog.timer")
            # An active timer sits in "waiting", so is-active must succeed.
            # The hotspot is owner-controlled: never force-enable its boot unit
            # here.  An ON was already persisted by nuxel-hotspot start; a
            # deploy of a disabled hotspot must not turn it on at next boot.
            if systemctl("is-active", "--quiet", "nuxel-hotspot-watchdog.timer") != 0:
                print("WARN nuxel-hotspot-watchdog.timer is not active", file=sys.stderr)
            elif systemctl("is-enabled", "--quiet", "nuxel-hotspot.service") != 0:
                print("WARN nuxel-hotspot.service is not enabled for boot", file=sys.stderr)
            elif not os.path.exists(os.path.join(root, "etc/nuxel/hotspot/enabled")):
                # Owner choice is OFF (no durable ON marker): leave it off.
                print("HOTSPOT_OFF_BY_OWNER")
            elif systemctl("is-active", "--quiet", "nuxel-hotspot.service") != 0:
                systemctl("reset-failed", "nuxel-hotspot.service")
                if systemctl("restart", "nuxel-hotspot.service") != 0:
                    print("WARN nuxel-hotspot.service did not restart",
                          file=sys.stderr)
                else:
                    print("HOTSPOT_REARMED")
            else:
                print("HOTSPOT_WATCHDOG_OK")

        # The firewall provider is imported by the bridge; prove the installed
        # layout resolves before declaring the deploy complete.
        sys.path.insert(0, "/usr/lib/nuxel/nuxel-firewall")
        try:
            import nuxel_firewall.provider  # noqa: F401
            print("FIREWALL_IMPORT_OK")
        except Exception as exc:  # pragma: no cover - on-device check
            print("FIREWALL_IMPORT_FAILED %s; rolling back" % exc, file=sys.stderr)
            rollback(root, backup_root, plan, changed)
            systemctl("daemon-reload")
            return 1

        (backup_root / "COMMITTED").parent.mkdir(parents=True, exist_ok=True)
        (backup_root / "COMMITTED").write_text(args.stamp + "\n")
        print("DEPLOY_COMPLETE stamp=%s targets=%d" % (args.stamp, len(changed)))
        return 0
    except SystemExit:
        if changed:
            rollback(root, backup_root, [], changed)
        raise
    except Exception as exc:
        print("DEPLOY_FAILED %s" % exc, file=sys.stderr)
        if changed:
            rollback(root, backup_root, [], changed)
        return 1
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())

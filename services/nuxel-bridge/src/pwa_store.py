#!/usr/bin/env python3
"""Nuxel PWA application persistence layer (PWNAGE-30000).

The HTTP bridge is the one root-owned process PWAs can reach on the phone, but
the D-Bus bridge is sandboxed and has never implemented the storage/caldav/mail
methods the registry advertises.  Those RPCs therefore failed with a dbus-error
and every app silently fell back to browser localStorage, which is not durable
across a launcher/webview rebuild and is not shared between apps.

This module provides a small, honest, file-backed store for the PWA apps:

  * calendar events          (schema-versioned JSON, atomic tmp+rename)
  * notes and generic keys   (schema-versioned JSON per key)
  * contacts                 (vCard-shaped JSON, de-duplicated by id)
  * file manager             (real files under a fixed, canonical root)
  * mail accounts + messages (JSON, credentials are NEVER stored here)

All writes are atomic (write tmp + os.replace) and all paths are canonicalized.
The file manager root is derived from NUXEL_APP_DATA_DIR (default
/var/lib/nuxel/app-data/files) and every path is resolved with realpath and
checked to stay inside the root before any operation; archive extraction uses
zipfile in a controlled way and refuses absolute paths, '..' and symlinks.

For tests the root can be pointed at a temp directory via
NUXEL_APP_DATA_DIR so no real user data is ever touched.
"""
from __future__ import annotations

import hashlib
import json
import mimetypes
import os
import pwd
import re
import shutil
import stat
import struct
import subprocess
import tempfile
import threading
import time
import zipfile
from collections import OrderedDict
from pathlib import Path

try:
    import dbus  # only used by the haptics writer (optional on dev hosts)
except Exception:  # pragma: no cover - dbus is absent on some test hosts
    dbus = None

DEFAULT_DATA_DIR = "/var/lib/nuxel/app-data"

# Media extensions Gallery can browser without guessing file types from bytes.
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".heic", ".heif", ".avif"}
VIDEO_EXTS = {".mp4", ".m4v", ".mov", ".webm", ".mkv", ".avi", ".3gp"}
AUDIO_EXTS = {".wav", ".mp3", ".m4a", ".aac", ".ogg", ".oga", ".opus", ".flac"}
THUMB_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def _session_user():
    """Resolve the desktop session user without hard-coding a username.

    The HTTP bridge runs as root on the phone, so os.getuid() is not the
    session user.  NUXEL_SESSION_USER is set by the unit; if it is absent we
    fall back to the first ordinary account with a home under /home.  Tests set
    NUXEL_APP_DATA_DIR and never reach this path.
    """
    candidates = []
    for key in ("NUXEL_SESSION_USER", "SUDO_USER", "LOGNAME", "USER"):
        value = os.environ.get(key)
        if value:
            candidates.append(value)
    for name in candidates:
        try:
            return pwd.getpwnam(name)
        except KeyError:
            continue
    try:
        for entry in pwd.getpwall():
            if entry.pw_uid >= 1000 and entry.pw_uid < 65534 and entry.pw_dir.startswith("/home/"):
                return entry
    except Exception:
        pass
    return None

_SCHEMA_VERSION = 1
_KEY_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_CONTACT_FIELDS = ("name", "phone", "email", "organization", "note")

# Gallery thumbnail cache policy.  A 320px JPEG is small, so these defaults
# bound the disposable cache to a predictable footprint even after years of
# edited/re-exported media (each source mtime/size creates a new cache key).
DEFAULT_THUMBNAIL_MAX_BYTES = 64 * 1024 * 1024
DEFAULT_THUMBNAIL_MAX_ENTRIES = 2048
_THUMBNAIL_LOCKS = tuple(threading.Lock() for _ in range(64))
_THUMBNAIL_PRUNE_LOCK = threading.Lock()
DEFAULT_WAVEFORM_CACHE_ENTRIES = 64
_WAVEFORM_CACHE: "OrderedDict[tuple, dict]" = OrderedDict()
_WAVEFORM_CACHE_LOCK = threading.RLock()
_WAVEFORM_KEY_LOCKS = tuple(threading.Lock() for _ in range(32))


def clear_waveform_cache() -> None:
    """Drop disposable in-memory waveform models (used by tests)."""
    with _WAVEFORM_CACHE_LOCK:
        _WAVEFORM_CACHE.clear()


def _waveform_cache_limit() -> int:
    return _env_int("NUXEL_WAVEFORM_CACHE_ENTRIES",
                    DEFAULT_WAVEFORM_CACHE_ENTRIES, 1)


def _waveform_response(doc: dict, *, cached: bool) -> dict:
    out = dict(doc)
    out["peak"] = list(doc.get("peak") or [])
    out["rms"] = list(doc.get("rms") or [])
    out["cached"] = bool(cached)
    return out


def _env_int(name: str, default: int, minimum: int) -> int:
    raw = os.environ.get(name, "")
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return default
    return max(minimum, value) if value > 0 else default


def thumbnail_generation_lock(key: str):
    """Striped in-process lock coalescing duplicate decodes of one key."""
    return _THUMBNAIL_LOCKS[hash(key) % len(_THUMBNAIL_LOCKS)]


def thumbnail_cache_key(path: Path | str, *, tag: str = "") -> str:
    """Stable cache identity for a media file's 320px thumbnail.

    Device, inode and ctime are included alongside path/size/mtime so an
    atomic replacement or in-place rewrite that preserves size and mtime
    cannot serve a stale thumbnail.  The key is opaque and never exposes the
    source filename in the cache directory.
    """
    p = Path(path)
    st = p.stat()
    raw = "%s\0%d\0%d\0%d\0%d\0%d\0%d" % (
        str(p), st.st_dev, st.st_ino, st.st_size,
        int(st.st_mtime_ns), int(st.st_ctime_ns), 320,
    )
    if tag:
        raw += "\0" + tag
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def valid_jpeg(path: Path) -> bool:
    """A complete JPEG cache file with SOI and EOI markers."""
    try:
        size = path.stat().st_size
        if size < 4:
            return False
        with path.open("rb") as fh:
            head = fh.read(2)
            fh.seek(-2, os.SEEK_END)
            tail = fh.read(2)
        return head == b"\xff\xd8" and tail == b"\xff\xd9"
    except OSError:
        return False


def thumbnail_tmp_path(out: Path) -> Path:
    """Unique same-directory temp path so concurrent threads never collide."""
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(out.parent, 0o700)
    except OSError:
        pass
    fd, name = tempfile.mkstemp(prefix="." + out.name + ".tmp-",
                                suffix=out.suffix, dir=str(out.parent))
    os.close(fd)
    return Path(name)


class StoreError(Exception):
    """A user-facing, non-secret persistence error."""


class PwaStore:
    def __init__(self, root: str | None = None):
        # Application data (calendar, notes, mail accounts) always lives in the
        # root-owned app-data tree.  The FILES app, however, is a real explorer:
        # on the phone it must open the session user's home directory, not a
        # synthetic directory under /var/lib/nuxel.  An explicit root or
        # NUXEL_APP_DATA_DIR (used by tests) keeps the old isolated layout.
        explicit = root is not None or bool(os.environ.get("NUXEL_APP_DATA_DIR"))
        root = root or os.environ.get("NUXEL_APP_DATA_DIR") or DEFAULT_DATA_DIR
        self.root = Path(root).resolve()
        self._user = _session_user() if not explicit else None
        self.session_user = self._user.pw_name if self._user else None
        self.session_uid = self._user.pw_uid if self._user else None
        self.session_gid = self._user.pw_gid if self._user else None
        if explicit:
            self.files_root = self.root / "files"
        else:
            configured = os.environ.get("NUXEL_FILES_ROOT")
            if configured:
                self.files_root = Path(configured).expanduser().resolve()
            elif self._user and self._user.pw_dir:
                self.files_root = Path(self._user.pw_dir).resolve()
            else:
                self.files_root = self.root / "files"
        self._ensured = set()

    # ---- ownership helpers -------------------------------------------------
    def _chown(self, path: Path) -> None:
        """Best-effort ownership transfer for files created by the root bridge."""
        if self.session_uid is None or os.geteuid() != 0:
            return
        try:
            os.chown(path, self.session_uid, self.session_gid)
        except OSError:
            pass

    def _chown_tree(self, path: Path) -> None:
        if self.session_uid is None or os.geteuid() != 0:
            return
        self._chown(path)
        if path.is_dir():
            for base, dirs, files in os.walk(path):
                for name in dirs + files:
                    self._chown(Path(base) / name)

    def home_info(self) -> dict:
        return {
            "success": True,
            "home": str(self.files_root),
            "user": self.session_user,
            "uid": self.session_uid,
            "path": "/",
        }

    # ---- low-level helpers -------------------------------------------------
    def _mkdir(self, path: Path) -> None:
        path.mkdir(parents=True, exist_ok=True)

    def _read_json(self, path: Path, default):
        try:
            with path.open("r", encoding="utf-8") as fh:
                return json.load(fh)
        except FileNotFoundError:
            return default
        except (OSError, ValueError) as exc:
            raise StoreError("cannot read %s: %s" % (path, exc))

    def _write_json(self, path: Path, doc) -> None:
        self._mkdir(path.parent)
        tmp = path.with_suffix(path.suffix + ".tmp")
        data = json.dumps(doc, indent=2, sort_keys=True) + "\n"
        with tmp.open("w", encoding="utf-8") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)

    def _key_path(self, key: str) -> Path:
        if not isinstance(key, str) or not _KEY_RE.match(key):
            raise StoreError("invalid storage key")
        return self.root / "keys" / (key + ".json")

    # ---- generic key/value store ------------------------------------------
    def storage_read(self, key: str):
        doc = self._read_json(self._key_path(key), None)
        if doc is None:
            return {"success": True, "data": None, "missing": True}
        return {"success": True, "data": doc.get("data"), "schema_version": doc.get("schema_version")}

    def storage_write(self, key: str, data) -> dict:
        self._write_json(self._key_path(key), {"schema_version": _SCHEMA_VERSION,
                                               "key": key, "updated_at": int(time.time()),
                                               "data": data})
        return {"success": True, "saved": True, "key": key}

    # ---- calendar ----------------------------------------------------------
    @property
    def events_path(self) -> Path:
        return self.root / "calendar" / "events.json"

    def caldav_list(self) -> dict:
        doc = self._read_json(self.events_path, {"schema_version": _SCHEMA_VERSION, "events": []})
        events = doc.get("events")
        if not isinstance(events, list):
            raise StoreError("calendar data is corrupted (events is not a list)")
        return {"success": True, "events": events, "schema_version": doc.get("schema_version")}

    def caldav_put(self, events) -> dict:
        if not isinstance(events, list):
            raise StoreError("calendar events must be a list")
        self._write_json(self.events_path, {"schema_version": _SCHEMA_VERSION,
                                            "events": events, "updated_at": int(time.time())})
        return {"success": True, "saved": len(events)}

    # ---- contacts ----------------------------------------------------------
    @property
    def contacts_path(self) -> Path:
        return self.root / "contacts" / "contacts.json"

    def contacts_list(self) -> dict:
        doc = self._read_json(self.contacts_path, {"schema_version": _SCHEMA_VERSION, "contacts": []})
        contacts = doc.get("contacts")
        if not isinstance(contacts, list):
            raise StoreError("contacts data is corrupted")
        return {"success": True, "contacts": contacts, "schema_version": doc.get("schema_version")}

    def contacts_upsert(self, contact: dict) -> dict:
        if not isinstance(contact, dict):
            raise StoreError("contact must be an object")
        name = (contact.get("name") or "").strip()
        if not name:
            raise StoreError("a contact needs a name")
        doc = self._read_json(self.contacts_path, {"schema_version": _SCHEMA_VERSION, "contacts": []})
        contacts = doc.get("contacts")
        if not isinstance(contacts, list):
            raise StoreError("contacts data is corrupted")
        cid = str(contact.get("id") or "")
        clean = {"id": cid or ("contact-%d" % int(time.time() * 1000))}
        for f in _CONTACT_FIELDS:
            clean[f] = str(contact.get(f) or "").strip()
        clean["updated_at"] = int(time.time())
        idx = None
        if cid:
            for i, c in enumerate(contacts):
                if isinstance(c, dict) and c.get("id") == cid:
                    idx = i
                    break
        if idx is not None:
            contacts[idx] = clean
        else:
            # Do not create a duplicate with the same id on repeated save.
            contacts.append(clean)
        self._write_json(self.contacts_path, {"schema_version": _SCHEMA_VERSION,
                                              "contacts": contacts,
                                              "updated_at": int(time.time())})
        return {"success": True, "contact": clean, "count": len(contacts)}

    def contacts_delete(self, cid: str) -> dict:
        doc = self._read_json(self.contacts_path, {"schema_version": _SCHEMA_VERSION, "contacts": []})
        contacts = doc.get("contacts")
        if not isinstance(contacts, list):
            raise StoreError("contacts data is corrupted")
        remaining = [c for c in contacts if not (isinstance(c, dict) and c.get("id") == cid)]
        if len(remaining) == len(contacts):
            return {"success": False, "error": "contact not found", "error_code": "NOT_FOUND"}
        self._write_json(self.contacts_path, {"schema_version": _SCHEMA_VERSION,
                                              "contacts": remaining,
                                              "updated_at": int(time.time())})
        return {"success": True, "deleted": True, "count": len(remaining)}

    # ---- notes (~/Notes) ---------------------------------------------------
    @property
    def notes_root(self) -> Path:
        root = self.files_root / "Notes"
        self._mkdir(root)
        try:
            os.chmod(root, 0o700)
            self._chown(root)
        except OSError:
            pass
        return root

    @staticmethod
    def _note_id(value: str) -> str:
        raw = str(value or "").strip()
        raw = re.sub(r"[^A-Za-z0-9._-]+", "-", raw).strip(".-")
        if not raw:
            raw = "note-%d" % int(time.time() * 1000)
        return raw[:100]

    def _note_path(self, note_id: str) -> Path:
        safe = self._note_id(note_id)
        if safe != str(note_id or "").strip():
            raise StoreError("invalid note id")
        root = self.notes_root.resolve()
        path = (root / (safe + ".json")).resolve()
        if path.parent != root:
            raise StoreError("note path escapes ~/Notes")
        return path

    def notes_list(self) -> dict:
        root = self.notes_root
        rows = []
        try:
            entries = sorted(root.iterdir(), key=lambda p: p.name.lower())
        except OSError as exc:
            return {"success": False, "error": "cannot read ~/Notes: %s" % exc,
                    "error_code": "READ_ERROR", "notes": []}
        for path in entries:
            if path.name.startswith(".") or path.suffix.lower() != ".json":
                continue
            if not path.is_file() or path.is_symlink():
                continue
            try:
                doc = self._read_json(path, None)
            except StoreError:
                continue
            if not isinstance(doc, dict):
                continue
            note = {
                "id": str(doc.get("id") or path.stem),
                "title": str(doc.get("title") or "Untitled"),
                "body": str(doc.get("body") or ""),
                "createdAt": doc.get("createdAt") or doc.get("created_at"),
                "updatedAt": doc.get("updatedAt") or doc.get("updated_at"),
                "pinned": bool(doc.get("pinned")),
                "tags": doc.get("tags") if isinstance(doc.get("tags"), list) else [],
                "path": "/Notes/" + path.name,
                "absolute_path": str(path),
                "size": path.stat().st_size,
            }
            try:
                os.chmod(path, 0o600)
                self._chown(path)
            except OSError:
                pass
            rows.append(note)
        rows.sort(key=lambda n: str(n.get("updatedAt") or ""), reverse=True)
        return {"success": True, "notes": rows, "count": len(rows),
                "dir": str(root), "format": "json-file-per-note"}

    def notes_save(self, note: dict) -> dict:
        if not isinstance(note, dict):
            raise StoreError("note must be an object")
        note_id = self._note_id(note.get("id") or note.get("title") or "")
        path = self._note_path(note_id)
        now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        doc = {
            "schema_version": 1,
            "id": note_id,
            "title": str(note.get("title") or "Untitled").strip()[:300] or "Untitled",
            "body": str(note.get("body") or ""),
            "createdAt": note.get("createdAt") or note.get("created_at") or now,
            "updatedAt": now,
            "pinned": bool(note.get("pinned")),
            "tags": [str(t)[:40] for t in (note.get("tags") or []) if isinstance(t, (str, int, float))][:32],
            "reminder": note.get("reminder") if isinstance(note.get("reminder"), dict) else None,
        }
        self._write_json(path, doc)
        os.chmod(path, 0o600)
        self._chown(path)
        saved_note = {
            "id": note_id, "title": doc["title"], "body": doc["body"],
            "createdAt": doc["createdAt"], "updatedAt": doc["updatedAt"],
            "pinned": doc["pinned"], "tags": doc["tags"],
            "path": "/Notes/" + path.name, "absolute_path": str(path),
        }
        return {"success": True, "saved": True, "note": saved_note,
                "dir": str(self.notes_root)}

    def notes_delete(self, note_id: str) -> dict:
        path = self._note_path(note_id)
        if not path.exists():
            return {"success": False, "error": "note not found", "error_code": "NOT_FOUND"}
        try:
            path.unlink()
        except OSError as exc:
            return {"success": False, "error": "delete failed: %s" % exc,
                    "error_code": "WRITE_ERROR"}
        return {"success": True, "deleted": True, "id": note_id}

    def notes_rename(self, note_id: str, title: str) -> dict:
        path = self._note_path(note_id)
        try:
            doc = self._read_json(path, None)
        except StoreError as exc:
            return {"success": False, "error": str(exc)}
        if not isinstance(doc, dict):
            return {"success": False, "error": "note not found", "error_code": "NOT_FOUND"}
        doc["title"] = str(title or "Untitled").strip()[:300] or "Untitled"
        doc["updatedAt"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        self._write_json(path, doc)
        self._chown(path)
        return {"success": True, "renamed": True, "note": doc}

    # ---- file manager ------------------------------------------------------
    def _fs_path(self, path: str, follow_final: bool = True) -> Path:
        """Map a PWA path ("/" or "/docs/…") onto the file-manager root.

        Paths use "/" as the separator and may carry a leading slash.  "..",
        backslashes and empty-root escape attempts are refused before any
        filesystem access, and the resolved path must stay under the root.

        follow_final=False is used by rename/delete so a symlink is operated on
        as a link, never silently replaced by its target.  Its parent is still
        resolved and checked, so a symlink cannot be used to escape the root.
        """
        path = (path or "/").replace("\\", "/")
        parts = [p for p in path.split("/") if p not in ("", ".")]
        if any(p == ".." for p in parts):
            raise StoreError("path escapes the file manager root")
        root = self.files_root.resolve()
        candidate = root.joinpath(*parts) if parts else root
        if candidate == root:
            return root
        parent = candidate.parent.resolve()
        if parent != root and not parent.is_relative_to(root):
            raise StoreError("path escapes the file manager root")
        if not follow_final:
            return candidate
        resolved = candidate.resolve()
        if resolved != root and not resolved.is_relative_to(root):
            raise StoreError("path escapes the file manager root")
        return resolved

    def _entry(self, p: Path, root: Path, st=None) -> dict:
        # PWNAGE-54000: one lstat per entry.  The old code called lstat plus
        # is_symlink()/is_dir()/is_file() (four stat syscalls) and the sort key
        # added two more; on a large folder that made Files feel frozen.
        if st is None:
            st = p.lstat()
        rel = p.relative_to(root).as_posix()
        mode = st.st_mode
        if stat.S_ISLNK(mode):
            kind = "symlink"
        elif stat.S_ISDIR(mode):
            kind = "folder"
        else:
            kind = "file"
        mime = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        return {"name": p.name or "/", "path": "/" + rel if rel != "." else "/",
                "type": kind, "size": st.st_size if kind == "file" else 0,
                "modified": int(st.st_mtime), "mime": mime,
                "readable": os.access(p, os.R_OK)}

    def storage_list_dir(self, path: str) -> dict:
        self._mkdir(self.files_root)
        target = self._fs_path(path)
        if not target.is_dir():
            return {"success": False, "error": "not a directory", "error_code": "NOT_A_DIRECTORY"}
        entries = []
        scanned = []
        try:
            with os.scandir(target) as it:
                for de in it:
                    try:
                        st = de.stat(follow_symlinks=False)
                    except OSError:
                        st = None
                    scanned.append((de.name, Path(de.path), st))
            # One stat-backed sort: folders first, then case-insensitive name.
            scanned.sort(key=lambda row: (
                0 if (row[2] is not None and stat.S_ISDIR(row[2].st_mode)) else 1,
                row[0].lower()))
            for name, child, st in scanned:
                try:
                    entries.append(self._entry(child, self.files_root, st))
                except OSError:
                    entries.append({"name": name, "path": "", "type": "unreadable",
                                    "size": 0, "modified": 0})
        except OSError as exc:
            return {"success": False, "error": "cannot list directory: %s" % exc,
                    "error_code": "READ_ERROR"}
        rel = target.relative_to(self.files_root).as_posix()
        return {"success": True,
                "path": "/" + rel.lstrip(".").strip("/"),
                "absolute_path": str(target),
                "home": str(self.files_root),
                "entries": entries, "count": len(entries)}

    def storage_mkdir(self, path: str) -> dict:
        target = self._fs_path(path)
        if target.exists():
            return {"success": False, "error": "path already exists", "error_code": "EXISTS"}
        try:
            target.mkdir(parents=True)
            self._chown(target)
        except OSError as exc:
            return {"success": False, "error": "cannot create folder: %s" % exc,
                    "error_code": "WRITE_ERROR"}
        return {"success": True, "created": True, "path": path}

    def storage_rename(self, src: str, dst: str) -> dict:
        s = self._fs_path(src, follow_final=False)
        d = self._fs_path(dst, follow_final=False)
        if not s.exists():
            return {"success": False, "error": "source does not exist", "error_code": "NOT_FOUND"}
        if d.exists():
            return {"success": False, "error": "destination already exists", "error_code": "EXISTS"}
        try:
            s.rename(d)
        except OSError as exc:
            return {"success": False, "error": "rename failed: %s" % exc, "error_code": "WRITE_ERROR"}
        return {"success": True, "renamed": True}

    def storage_delete(self, path: str) -> dict:
        target = self._fs_path(path, follow_final=False)
        if path in ("", "/") or target == self.files_root:
            return {"success": False, "error": "refusing to delete the file manager root",
                    "error_code": "REFUSED"}
        if not target.exists():
            return {"success": False, "error": "path does not exist", "error_code": "NOT_FOUND"}
        try:
            if target.is_dir() and not target.is_symlink():
                shutil.rmtree(target)
            else:
                target.unlink()
        except OSError as exc:
            return {"success": False, "error": "delete failed: %s" % exc, "error_code": "WRITE_ERROR"}
        return {"success": True, "deleted": True}

    def _ensure_not_inside(self, src: Path, dst: Path) -> None:
        s = src.resolve()
        d = dst.resolve()
        if d.is_relative_to(s):
            raise StoreError("cannot copy or move a folder into itself")

    def storage_copy(self, src: str, dst: str) -> dict:
        s = self._fs_path(src)
        d = self._fs_path(dst)
        if not s.exists():
            return {"success": False, "error": "source does not exist", "error_code": "NOT_FOUND"}
        if d.exists():
            return {"success": False, "error": "destination already exists", "error_code": "EXISTS"}
        try:
            self._ensure_not_inside(s, d)
            if s.is_dir() and not s.is_symlink():
                shutil.copytree(s, d, symlinks=True)
                self._chown_tree(d)
            elif s.is_symlink():
                os.symlink(os.readlink(s), d)
                self._chown(d)
            else:
                shutil.copy2(s, d)
                self._chown(d)
        except (StoreError,) as exc:
            raise
        except OSError as exc:
            return {"success": False, "error": "copy failed: %s" % exc, "error_code": "WRITE_ERROR"}
        return {"success": True, "copied": True}

    def storage_move(self, src: str, dst: str) -> dict:
        s = self._fs_path(src)
        d = self._fs_path(dst)
        if not s.exists():
            return {"success": False, "error": "source does not exist", "error_code": "NOT_FOUND"}
        if d.exists():
            return {"success": False, "error": "destination already exists", "error_code": "EXISTS"}
        try:
            self._ensure_not_inside(s, d)
            shutil.move(str(s), str(d))
            self._chown_tree(d)
        except (StoreError,) as exc:
            raise
        except OSError as exc:
            return {"success": False, "error": "move failed: %s" % exc, "error_code": "WRITE_ERROR"}
        return {"success": True, "moved": True}

    # ---- archives (zip only; extraction is traversal-protected) ------------
    def storage_write_file(self, path: str, data_b64: str, overwrite: bool = False) -> dict:
        import base64
        target = self._fs_path(path)
        if not overwrite and target.exists():
            return {"success": False, "error": "destination already exists", "error_code": "EXISTS"}
        try:
            data = base64.b64decode(data_b64 or "", validate=False)
        except Exception as exc:
            return {"success": False, "error": "invalid base64 payload: %s" % exc,
                    "error_code": "BAD_PAYLOAD"}
        # A file upload through the PWA bridge is bounded; real large-media
        # ingestion is owned by the Gallery/Camera store, not this path.
        if len(data) > 64 * 1024 * 1024:
            return {"success": False, "error": "file exceeds the 64 MB PWA write cap",
                    "error_code": "PAYLOAD_TOO_LARGE"}
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            self._chown(target.parent)
            tmp = target.with_suffix(target.suffix + ".tmp")
            tmp.write_bytes(data)
            os.chmod(tmp, 0o644)
            os.replace(tmp, target)
            self._chown(target)
        except OSError as exc:
            return {"success": False, "error": "write failed: %s" % exc, "error_code": "WRITE_ERROR"}
        return {"success": True, "written": True, "size": len(data), "path": path,
                "absolute_path": str(target)}

    def storage_read_file(self, path: str) -> dict:
        import base64
        target = self._fs_path(path)
        if not target.is_file():
            return {"success": False, "error": "not a file", "error_code": "NOT_FOUND"}
        try:
            data = target.read_bytes()
        except OSError as exc:
            return {"success": False, "error": "read failed: %s" % exc, "error_code": "READ_ERROR"}
        # Inline only bounded previews; larger files must be opened by the
        # platform handler instead of being pushed through the bridge.
        if len(data) > 32 * 1024 * 1024:
            return {"success": False, "error": "file too large to inline (32 MB cap); use the media URL",
                    "error_code": "PAYLOAD_TOO_LARGE"}
        mime = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        return {"success": True, "size": len(data), "mime": mime,
                "absolute_path": str(target),
                "data_b64": base64.b64encode(data).decode("ascii")}

    def storage_waveform(self, path: str, buckets: int = 240) -> dict:
        """Return downsampled peak/RMS buckets for a recorded PCM WAV.

        Successful models are cached in process memory by resolved path,
        inode, size, mtime and bucket count.  The cache is bounded and never
        writes media-derived data to disk.  Concurrent requests for one key
        share a single PCM decode; errors and files changed during a decode are
        not cached.
        """
        target = self._fs_path(path)
        if not target.is_file():
            return {"success": False, "error": "not a file", "error_code": "NOT_FOUND"}
        try:
            buckets = max(16, min(1024, int(buckets or 240)))
        except (TypeError, ValueError):
            buckets = 240
        try:
            st = target.stat()
        except OSError as exc:
            return {"success": False, "error": "waveform read failed: %s" % exc,
                    "error_code": "READ_ERROR"}
        key = (str(target), st.st_dev, st.st_ino, st.st_size,
               st.st_mtime_ns, st.st_ctime_ns, buckets)
        with _WAVEFORM_CACHE_LOCK:
            hit = _WAVEFORM_CACHE.get(key)
            if hit is not None:
                _WAVEFORM_CACHE.move_to_end(key)
                return _waveform_response(hit, cached=True)
        with _WAVEFORM_KEY_LOCKS[hash(key) % len(_WAVEFORM_KEY_LOCKS)]:
            with _WAVEFORM_CACHE_LOCK:
                hit = _WAVEFORM_CACHE.get(key)
                if hit is not None:
                    _WAVEFORM_CACHE.move_to_end(key)
                    return _waveform_response(hit, cached=True)
            result = self._storage_waveform_uncached(target, buckets)
            if result.get("success"):
                result["cached"] = False
                try:
                    after = target.stat()
                except OSError:
                    after = None
                unchanged = after is not None and (
                    after.st_dev, after.st_ino, after.st_size,
                    after.st_mtime_ns, after.st_ctime_ns
                ) == (st.st_dev, st.st_ino, st.st_size,
                      st.st_mtime_ns, st.st_ctime_ns)
                if unchanged:
                    with _WAVEFORM_CACHE_LOCK:
                        _WAVEFORM_CACHE[key] = _waveform_response(result, cached=False)
                        _WAVEFORM_CACHE.move_to_end(key)
                        limit = _waveform_cache_limit()
                        while len(_WAVEFORM_CACHE) > limit:
                            _WAVEFORM_CACHE.popitem(last=False)
            return result

    def _storage_waveform_uncached(self, target: Path, buckets: int) -> dict:
        """Stream PCM WAV frames into fixed-size peak/RMS buckets."""
        try:
            with open(target, "rb") as fh:
                header = fh.read(12)
                if len(header) < 12 or header[:4] != b"RIFF" or header[8:12] != b"WAVE":
                    return {"success": False, "error": "not a RIFF/WAVE file",
                            "error_code": "UNSUPPORTED_FORMAT"}
                fmt = {}
                data_offset = data_size = None
                while True:
                    ch = fh.read(8)
                    if len(ch) < 8:
                        break
                    cid = ch[:4]
                    size = struct.unpack("<I", ch[4:8])[0]
                    if cid == b"fmt ":
                        raw = fh.read(size)
                        if len(raw) < 16:
                            return {"success": False, "error": "short fmt chunk"}
                        tag, channels, rate, _byte_rate, block_align, bits = struct.unpack("<HHIIHH", raw[:16])
                        fmt = {"format": tag, "channels": channels, "sample_rate": rate,
                               "block_align": block_align, "bits": bits}
                    elif cid == b"data":
                        data_offset = fh.tell()
                        data_size = size
                        fh.seek(size, os.SEEK_CUR)
                    else:
                        fh.seek(size + (size & 1), os.SEEK_CUR)
                if not fmt or data_offset is None:
                    return {"success": False, "error": "WAV has no fmt/data chunk",
                            "error_code": "INVALID_WAV"}
                if fmt["format"] not in (1, 3) or fmt["bits"] not in (16, 24, 32):
                    return {"success": False, "error": "unsupported WAV PCM layout",
                            "error_code": "UNSUPPORTED_WAV"}
                channels = max(1, int(fmt["channels"]))
                block_align = max(1, int(fmt["block_align"]))
                frame_count = max(0, int(data_size) // block_align)
                if frame_count == 0:
                    return {"success": True, "path": str(target), "duration": 0.0,
                            "buckets": buckets, "peak": [0.0] * buckets,
                            "rms": [0.0] * buckets, "sample_rate": fmt["sample_rate"],
                            "channels": channels, "format": "wav",
                            "size": target.stat().st_size}
                frames_per_bucket = max(1, (frame_count + buckets - 1) // buckets)
                peak = [0.0] * buckets
                rms = [0.0] * buckets
                cursor = data_offset
                block_frames = 16384
                done = 0
                while done < frame_count:
                    n = min(block_frames, frame_count - done)
                    fh.seek(cursor)
                    raw = fh.read(n * block_align)
                    if not raw:
                        break
                    usable = len(raw) // block_align
                    for f in range(usable):
                        idx = (done + f) // frames_per_bucket
                        if idx >= buckets:
                            idx = buckets - 1
                        base = f * block_align
                        if fmt["bits"] == 16:
                            sample = struct.unpack_from("<h", raw, base)[0] / 32768.0
                        elif fmt["bits"] == 24:
                            b0, b1, b2 = raw[base:base + 3]
                            v = b0 | (b1 << 8) | (b2 << 16)
                            if v & 0x800000:
                                v -= 1 << 24
                            sample = v / 8388608.0
                        else:
                            sample = struct.unpack_from("<i", raw, base)[0] / 2147483648.0
                        a = abs(sample)
                        if a > peak[idx]:
                            peak[idx] = a
                        rms[idx] += sample * sample
                    done += usable
                    cursor += usable * block_align
                for i in range(buckets):
                    frames = min(frames_per_bucket, max(0, frame_count - i * frames_per_bucket))
                    if frames > 0:
                        rms[i] = (rms[i] / frames) ** 0.5
                    else:
                        rms[i] = 0.0
                    peak[i] = max(0.0, min(1.0, peak[i]))
                    rms[i] = max(0.0, min(1.0, rms[i]))
                return {"success": True, "path": str(target),
                        "duration": round(frame_count / float(fmt["sample_rate"] or 1), 3),
                        "buckets": buckets, "peak": peak, "rms": rms,
                        "sample_rate": fmt["sample_rate"], "channels": channels,
                        "format": "wav", "size": target.stat().st_size}
        except (OSError, struct.error) as exc:
            return {"success": False, "error": "waveform read failed: %s" % exc,
                    "error_code": "READ_ERROR"}

    def storage_archive_create(self, sources, dest: str) -> dict:
        if not isinstance(sources, list) or not sources:
            raise StoreError("choose at least one file or folder to compress")
        d = self._fs_path(dest)
        if d.exists():
            return {"success": False, "error": "destination already exists", "error_code": "EXISTS"}
        try:
            d.parent.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(d, "w", zipfile.ZIP_DEFLATED) as zf:
                for src in sources:
                    s = self._fs_path(src)
                    if not s.exists():
                        return {"success": False, "error": "source does not exist: %s" % src,
                                "error_code": "NOT_FOUND"}
                    if s.is_dir():
                        for base, _dirs, files in os.walk(s):
                            for f in files:
                                fp = Path(base) / f
                                zf.write(fp, fp.relative_to(s.parent).as_posix())
                    else:
                        zf.write(s, s.name)
        except OSError as exc:
            return {"success": False, "error": "archive creation failed: %s" % exc,
                    "error_code": "WRITE_ERROR"}
        self._chown(d)
        return {"success": True, "created": True, "path": dest,
                "absolute_path": str(d)}

    def storage_archive_extract(self, archive: str, dest: str) -> dict:
        a = self._fs_path(archive)
        d = self._fs_path(dest)
        if not a.is_file():
            return {"success": False, "error": "archive does not exist", "error_code": "NOT_FOUND"}
        d.mkdir(parents=True, exist_ok=True)
        root = self.files_root.resolve()
        try:
            with zipfile.ZipFile(a) as zf:
                for info in zf.infolist():
                    name = info.filename
                    if name.startswith("/") or ".." in name.replace("\\", "/").split("/"):
                        return {"success": False, "error": "archive contains an unsafe path: %s" % name,
                                "error_code": "UNSAFE_ARCHIVE"}
                    target = (d / name).resolve()
                    if not target.is_relative_to(root):
                        return {"success": False, "error": "archive extraction escapes the file root",
                                "error_code": "UNSAFE_ARCHIVE"}
                    mode = (info.external_attr >> 16) & 0o170000
                    if mode == 0o120000:
                        return {"success": False, "error": "archive contains a symlink entry: %s" % name,
                                "error_code": "UNSAFE_ARCHIVE"}
                    if target.exists():
                        return {"success": False, "error": "refusing to overwrite existing path: %s" % name,
                                "error_code": "EXISTS"}
                    target.parent.mkdir(parents=True, exist_ok=True)
                    self._chown(target.parent)
                    with zf.open(info) as src_fh, open(target, "wb") as dst_fh:
                        shutil.copyfileobj(src_fh, dst_fh)
                    os.chmod(target, 0o644)
                    self._chown(target)
        except zipfile.BadZipFile as exc:
            return {"success": False, "error": "not a valid zip archive: %s" % exc,
                    "error_code": "BAD_ARCHIVE"}
        except OSError as exc:
            return {"success": False, "error": "extraction failed: %s" % exc,
                    "error_code": "WRITE_ERROR"}
        return {"success": True, "extracted": True, "to": dest}

    # ---- media browsing (Gallery) -------------------------------------------
    def storage_media_list(self) -> dict:
        """List real photos/videos from the user's media folders.

        The scan is bounded, never follows symlinked directories out of the
        home root, and returns metadata only (pixels are fetched through
        /api/v1/storage/file).  Nothing is invented when the folders are empty.
        """
        self._mkdir(self.files_root)
        folders = [self.files_root / name for name in
                   ("Gallery", "Pictures", "Videos", "DCIM", "VoiceRecordings")]
        items = []
        seen = set()
        for base in folders:
            if not base.is_dir() or base.is_symlink():
                continue
            for dirpath, dirnames, filenames in os.walk(base, followlinks=False):
                depth = len(Path(dirpath).relative_to(base).parts)
                if depth >= 4:
                    dirnames[:] = []
                dirnames[:] = [d for d in sorted(dirnames)
                               if not d.startswith(".") and not (Path(dirpath) / d).is_symlink()]
                for name in sorted(filenames):
                    if name.startswith("."):
                        continue
                    ext = Path(name).suffix.lower()
                    if ext in IMAGE_EXTS:
                        kind = "photo"
                    elif ext in VIDEO_EXTS:
                        kind = "video"
                    elif ext in AUDIO_EXTS:
                        kind = "audio"
                    else:
                        continue
                    path = Path(dirpath) / name
                    try:
                        st = path.lstat()
                    except OSError:
                        continue
                    # A zero-byte image/video is a failed capture, not media.
                    # It used to appear in Gallery as an "unable to decode"
                    # tile.  Keep it out of the index; the owner can recover
                    # space with Safe Cleanup.
                    if st.st_size <= 0:
                        continue
                    rel = path.relative_to(self.files_root).as_posix()
                    if rel in seen:
                        continue
                    seen.add(rel)
                    items.append({
                        "id": rel,
                        "name": name,
                        "path": "/" + rel,
                        "album": Path(rel).parts[0] if len(Path(rel).parts) > 1 else "Gallery",
                        "kind": kind,
                        "mime": mimetypes.guess_type(name)[0] or "application/octet-stream",
                        "size": st.st_size,
                        "modified": int(st.st_mtime),
                        "taken": int(st.st_mtime * 1000),
                    })
                    if len(items) >= 2000:
                        break
                if len(items) >= 2000:
                    break
            if len(items) >= 2000:
                break
        items.sort(key=lambda x: x["modified"], reverse=True)
        return {"success": True, "home": str(self.files_root),
                "media": items, "count": len(items),
                "folders": [str(f) for f in folders if f.is_dir()]}

    def storage_media_file(self, path: str):
        """Resolve a media path for the streaming HTTP endpoint."""
        target = self._fs_path(path)
        if not target.is_file():
            raise StoreError("media file does not exist")
        return target

    # ---- haptics -----------------------------------------------------------
    # The haptics daemon owns /run/nuxel-haptics/haptics.cmd.  We only write a
    # single newline-terminated command through the FIFO; we never invent a
    # vibrator node and never claim the motor was felt.
    # ---- video thumbnails -------------------------------------------------
    @property
    def thumbnail_root(self) -> Path:
        configured = os.environ.get("NUXEL_THUMBNAIL_DIR")
        return Path(configured).expanduser().resolve() if configured else Path("/var/cache/nuxel/thumbnails")

    def _thumbnail_key(self, target: Path, *, tag: str = "") -> str:
        return thumbnail_cache_key(target, tag=tag)

    def _thumbnail_input(self, path: str) -> Path:
        """Resolve a media path and prove it stays inside the media root."""
        if not path:
            raise StoreError("no media path supplied")
        target = Path(path)
        # Bridge media paths are home-root-relative with a leading slash
        # ("/Gallery/a.mp4").  Accept those and genuine absolute paths, but
        # never let either resolve outside the Files root.
        if not target.is_absolute():
            target = self.files_root / path.lstrip("/")
        elif not target.exists():
            target = self.files_root / path.lstrip("/")
        try:
            resolved = target.resolve(strict=True)
            root = self.files_root.resolve()
            if os.path.commonpath([str(root), str(resolved)]) != str(root):
                raise StoreError("media path escapes the user's media root")
        except FileNotFoundError:
            raise StoreError("media file not found")
        except OSError as exc:
            raise StoreError("media path check failed: %s" % exc)
        if not resolved.is_file():
            raise StoreError("not a media file")
        try:
            if resolved.stat().st_size <= 0:
                raise StoreError("media file is empty (failed capture)")
        except OSError as exc:
            raise StoreError("media stat failed: %s" % exc)
        if resolved.suffix.lower() not in (IMAGE_EXTS | VIDEO_EXTS | AUDIO_EXTS):
            raise StoreError("unsupported media type")
        # Refuse to decode a file a symlink swapped after validation.
        if resolved.is_symlink():
            raise StoreError("symlinked media is not decoded")
        return resolved

    @staticmethod
    def _decoder_available(name: str) -> bool:
        return shutil.which(name) is not None

    def _generate_thumbnail(self, target: Path, out: Path) -> bool:
        """Generate a still with the first installed decoder.

        ffmpeg is preferred when present; mpv and GStreamer are both shipped on
        the current S10+ image.  Subprocesses use argv arrays (shell=False) with
        a hard timeout.  A missing/corrupt codec returns False; the caller keeps
        the poster and reports the real playback limitation.
        """
        out.parent.mkdir(parents=True, exist_ok=True)
        tmpdir = tempfile.mkdtemp(prefix="nuxel-thumb-", dir=str(out.parent))
        try:
            # 1) ffmpeg
            if self._decoder_available("ffmpeg"):
                cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin",
                       "-ss", "1", "-i", str(target), "-frames:v", "1",
                       "-vf", "scale=320:-2", "-y", str(out)]
                try:
                    r = subprocess.run(cmd, capture_output=True, timeout=20, shell=False)
                    if r.returncode == 0 and valid_jpeg(out):
                        return True
                    if out.exists():
                        out.unlink(missing_ok=True)
                except (OSError, subprocess.SubprocessError):
                    pass
            # 2) mpv image output
            if self._decoder_available("mpv"):
                cmd = ["mpv", "--no-config", "--really-quiet", "--no-audio",
                       "--start=1", "--frames=1", "--vo=image",
                       "--vo-image-format=jpg", "--vo-image-outdir=" + tmpdir,
                       "--vf=scale=320:-2", str(target)]
                try:
                    r = subprocess.run(cmd, capture_output=True, timeout=20, shell=False)
                    produced = sorted(Path(tmpdir).glob("*.jpg")) + sorted(Path(tmpdir).glob("*.jpeg"))
                    if r.returncode == 0 and produced:
                        os.replace(produced[0], out)
                        if valid_jpeg(out):
                            return True
                        out.unlink(missing_ok=True)
                except (OSError, subprocess.SubprocessError):
                    pass
            # 3) GStreamer decodebin -> jpeg
            if self._decoder_available("gst-launch-1.0"):
                cmd = ["gst-launch-1.0", "-q", "filesrc", "location=" + str(target),
                       "!", "decodebin", "!", "videoconvert", "!", "videoscale",
                       "!", "video/x-raw,width=320", "!", "jpegenc", "!",
                       "filesink", "location=" + str(out)]
                try:
                    r = subprocess.run(cmd, capture_output=True, timeout=25, shell=False)
                    if r.returncode == 0 and valid_jpeg(out):
                        return True
                    if out.exists():
                        out.unlink(missing_ok=True)
                except (OSError, subprocess.SubprocessError):
                    pass
            return False
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)
            if out.exists() and out.stat().st_size == 0:
                try: out.unlink()
                except OSError: pass

    def storage_thumbnail(self, path: str) -> dict:
        try:
            target = self._thumbnail_input(path)
        except StoreError as exc:
            return {"success": False, "error": str(exc), "error_code": "INVALID_PATH"}
        if target.suffix.lower() in IMAGE_EXTS:
            # Photos are already stills; the grid can use the normal file URL.
            return {"success": True, "thumbnail": False, "kind": "photo",
                    "path": path, "mime": mimetypes.guess_type(target.name)[0]}
        if target.suffix.lower() in AUDIO_EXTS:
            return {"success": True, "thumbnail": False, "kind": "audio",
                    "path": path, "mime": mimetypes.guess_type(target.name)[0],
                    "waveform": "/api/v1/storage/waveform?path=" + str(path)}
        try:
            key = self._thumbnail_key(target)
        except OSError as exc:
            return {"success": False, "error": str(exc), "error_code": "STAT_FAILED"}
        out = self.thumbnail_root / (key + ".jpg")
        if valid_jpeg(out):
            try: os.chmod(out, 0o600)
            except OSError: pass
            return {"success": True, "thumbnail": True, "cached": True,
                    "path": path, "key": key, "mime": "image/jpeg"}
        out.unlink(missing_ok=True)
        with thumbnail_generation_lock(key):
            if valid_jpeg(out):
                return {"success": True, "thumbnail": True, "cached": True,
                        "path": path, "key": key, "mime": "image/jpeg"}
            tmp = thumbnail_tmp_path(out)
            try:
                ok = self._generate_thumbnail(target, tmp)
                if not ok:
                    return {"success": False,
                            "error": "no installed decoder could extract a frame",
                            "error_code": "THUMBNAIL_UNAVAILABLE",
                            "path": path, "name": target.name}
                os.chmod(tmp, 0o600)
                os.replace(tmp, out)
            finally:
                try: tmp.unlink()
                except OSError: pass
            self.prune_thumbnail_cache(keep=out)
        return {"success": True, "thumbnail": True, "cached": False,
                "path": path, "key": key, "mime": "image/jpeg"}

    def prune_thumbnail_cache(self, *, keep: Path | None = None) -> None:
        """Bound the disposable thumbnail cache by bytes and entry count.

        Oldest cache JPEGs are evicted first.  Active decodes use unique hidden
        temp names and are never considered entries; ``keep`` (the just-written
        file) is never evicted by the same call.
        """
        root = self.thumbnail_root
        if not root.is_dir():
            return
        max_bytes = _env_int("NUXEL_THUMBNAIL_MAX_BYTES",
                             DEFAULT_THUMBNAIL_MAX_BYTES, 1024)
        max_entries = _env_int("NUXEL_THUMBNAIL_MAX_ENTRIES",
                               DEFAULT_THUMBNAIL_MAX_ENTRIES, 1)
        keep_resolved = keep.resolve() if keep is not None else None
        with _THUMBNAIL_PRUNE_LOCK:
            entries = []
            try:
                for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
                    dirnames[:] = [d for d in dirnames
                                   if not (Path(dirpath) / d).is_symlink()]
                    try: os.chmod(dirpath, 0o700)
                    except OSError: pass
                    for name in filenames:
                        if name.startswith(".") or "tmp" in name.lower():
                            continue
                        if not name.lower().endswith((".jpg", ".jpeg")):
                            continue
                        path = Path(dirpath) / name
                        if path.is_symlink():
                            continue
                        try:
                            st = path.stat()
                            os.chmod(path, 0o600)
                        except OSError:
                            continue
                        entries.append((st.st_mtime_ns, st.st_size, path))
            except OSError:
                return
            total_bytes = sum(size for _, size, _ in entries)
            count = len(entries)
            entries.sort(key=lambda row: (row[0], str(row[2])))
            for _mtime, size, path in entries:
                if total_bytes <= max_bytes and count <= max_entries:
                    break
                if keep_resolved is not None and path.resolve() == keep_resolved:
                    continue
                try:
                    path.unlink()
                    total_bytes -= size
                    count -= 1
                except OSError:
                    continue

    def thumbnail_file(self, path: str):
        """Return (Path, mime) for an existing cached thumbnail, or raise."""
        try:
            target = self._thumbnail_input(path)
        except StoreError as exc:
            raise StoreError(str(exc))
        if target.suffix.lower() in IMAGE_EXTS:
            return target, mimetypes.guess_type(target.name)[0] or "image/jpeg"
        key = self._thumbnail_key(target)
        out = self.thumbnail_root / (key + ".jpg")
        if not valid_jpeg(out):
            result = self.storage_thumbnail(path)
            if not result.get("success"):
                raise StoreError(result.get("error", "thumbnail unavailable"))
        if not valid_jpeg(out):
            raise StoreError("thumbnail unavailable")
        return out, "image/jpeg"

    def _generate_still_thumbnail(self, target: Path, out: Path) -> bool:
        """Downscale a still image to a bounded 320px JPEG with an installed decoder.

        The Gallery grid is a wall of cells; without a cached downscale every
        cell decodes the full-resolution source (a 12 MP JPEG is ~48 MiB of
        RGBA) and the compositor scales it again per cell.  A single 320px
        still keeps the grid's decode + texture size proportional to the cell.
        No decoder is a soft failure: callers fall back to the source image.
        """
        out.parent.mkdir(parents=True, exist_ok=True)
        # ffmpeg handles stills without a seek; keep the still path explicit so
        # it never reuses the video helper's "-ss 1" frame extraction.
        if self._decoder_available("ffmpeg"):
            cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin",
                   "-i", str(target), "-frames:v", "1",
                   "-vf", "scale=320:-2", "-y", str(out)]
            try:
                r = subprocess.run(cmd, capture_output=True, timeout=20, shell=False)
                if r.returncode == 0 and valid_jpeg(out):
                    return True
                out.unlink(missing_ok=True)
            except (OSError, subprocess.SubprocessError):
                pass
        # GStreamer is installed on the handset; decodebin decodes stills.
        if self._decoder_available("gst-launch-1.0"):
            cmd = ["gst-launch-1.0", "-q", "filesrc", "location=" + str(target),
                   "!", "decodebin", "!", "videoconvert", "!", "videoscale",
                   "!", "video/x-raw,width=320", "!", "jpegenc", "!",
                   "filesink", "location=" + str(out)]
            try:
                r = subprocess.run(cmd, capture_output=True, timeout=25, shell=False)
                if r.returncode == 0 and valid_jpeg(out):
                    return True
                out.unlink(missing_ok=True)
            except (OSError, subprocess.SubprocessError):
                pass
        out.unlink(missing_ok=True)
        return False

    def still_thumbnail_file(self, path: str, *, allow_source: bool = False):
        """Cached bounded JPEG thumbnail for a still image, or raise.

        Never returns a video frame path.  With allow_source=False a missing
        decoder or failed downscale raises StoreError so the HTTP layer can
        report THUMBNAIL_UNAVAILABLE; with allow_source=True the original file
        is returned as the last-resort tile (it is a verified media file).
        """
        try:
            target = self._thumbnail_input(path)
        except StoreError as exc:
            raise StoreError(str(exc))
        if target.suffix.lower() not in IMAGE_EXTS:
            raise StoreError("not a still image")
        key = self._thumbnail_key(target, tag="still")
        out = self.thumbnail_root / (key + ".still.jpg")
        if valid_jpeg(out):
            try: os.chmod(out, 0o600)
            except OSError: pass
            return out, "image/jpeg"
        out.unlink(missing_ok=True)
        with thumbnail_generation_lock(key):
            if valid_jpeg(out):
                return out, "image/jpeg"
            tmp = thumbnail_tmp_path(out)
            try:
                generated = self._generate_still_thumbnail(target, tmp)
                if generated:
                    os.chmod(tmp, 0o600)
                    os.replace(tmp, out)
            finally:
                try: tmp.unlink()
                except OSError: pass
            if generated:
                self.prune_thumbnail_cache(keep=out)
                return out, "image/jpeg"
        if allow_source:
            return target, mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        raise StoreError("no installed decoder could downscale the still image")

    @property
    def haptics_fifo(self) -> Path:
        return Path(os.environ.get("NUXEL_HAPTICS_FIFO", "/run/nuxel-haptics/haptics.cmd"))

    def haptics_pulse(self, kind: str = "tap") -> dict:
        if kind not in ("tap", "scroll", "navigation", "switch", "long", "error", "test"):
            return {"success": False, "error": "unknown haptics pattern", "error_code": "BAD_PATTERN"}
        fifo = self.haptics_fifo
        if not fifo.exists():
            return {"success": False, "error": "haptics service is not running (no FIFO)",
                    "error_code": "UNAVAILABLE", "software_path": False}
        try:
            fd = os.open(str(fifo), os.O_WRONLY | os.O_NONBLOCK)
        except OSError as exc:
            return {"success": False, "error": "haptics FIFO is not writable: %s" % exc,
                    "error_code": "UNAVAILABLE"}
        try:
            os.write(fd, (kind + "\n").encode("ascii"))
        except OSError as exc:
            return {"success": False, "error": "haptics request was not accepted: %s" % exc,
                    "error_code": "WRITE_ERROR"}
        finally:
            os.close(fd)
        # Request dispatched to the single haptics owner.  Whether the motor
        # physically moved is reported by the daemon's state file, not this write.
        return {"success": True, "dispatched": True, "pattern": kind, "software_path": True}

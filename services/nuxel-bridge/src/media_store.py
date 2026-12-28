"""media_store.py — durable, file-backed media store for Nuxel Camera/Photos.

Replaces the historical ``localStorage`` photo database with real files on disk:

* canonical media root (default ``/var/lib/nuxel/media``, overridable via
  ``NUXEL_MEDIA_DIR`` so the host test-suite and the device agree on one layout);
* photos -> ``<root>/pictures/Nuxel Camera/``, videos -> ``<root>/videos/Nuxel Camera/``;
* independent sandboxed camera apps (e.g. Flatpak GNOME Snapshot) write
  straight into user XDG dirs (``$XDG_PICTURES_DIR/Camera``,
  ``$XDG_VIDEOS_DIR/Camera``); those directories are scanned in place so their
  genuine captures appear in the Gallery without copying bytes;
* atomic write (temp file in the SAME directory -> fsync -> rename) so a crash or
  out-of-space can never leave a half file indexed as finished;
* collision-safe ISO filenames, a rebuildable ``media-index.json`` (reconciled by
  scanning the directories, never the authority), dedupe by content hash;
* delete removes the real file AND the index entry (never an index-only delete).

Only standard-library imports: it must run unchanged on the host test suite and on
the device (Python 3.14).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import stat
import time
import uuid

# Bounded single-capture size cap (sanity bound for a single photo; keeps one
# base64 photo from exhausting RAM/bridge message size).  A full-res JPEG from a
# 12 MP sensor is normally well under this.
MAX_PHOTO_BYTES = 16 * 1024 * 1024   # 16 MiB
MAX_VIDEO_BYTES = 512 * 1024 * 1024  # 512 MiB (bounded recordings)
PHOTO_EXTS = (".jpg", ".jpeg", ".png", ".webp")
VIDEO_EXTS = (".webm", ".mp4", ".mkv")
_MEDIA_KIND = {"photo", "video"}


def _default_root() -> str:
    return os.environ.get("NUXEL_MEDIA_DIR") or "/var/lib/nuxel/media"


def _default_staging_dir() -> str:
    """Same-filesystem staging directory for large (video) captures.

    The native GTK camera runs as the unprivileged session user and cannot
    write into the canonical root; it finalizes its MP4 in this shared
    ``root:nuxel 1770`` directory (provided by tmpfiles.d) and then asks the
    bridge to publish it by name over D-Bus.  Publishing is an atomic
    ``os.replace`` in the same directory tree — no base64 IPC payload and no
    full-file copy in memory.  Overridable for the host test-suite.
    """
    override = os.environ.get("NUXEL_CAMERA_STAGING_DIR")
    if override:
        return os.path.abspath(override)
    return os.path.join(_default_root(), ".staging")


def _default_user_roots() -> list:
    """User XDG camera directories written by independent sandboxed apps.

    Flatpak camera applications (GNOME Snapshot, COSMIC Camera, ...) save real
    captures straight into ``$XDG_PICTURES_DIR/Camera`` / ``$XDG_VIDEOS_DIR/
    Camera`` inside the user's home — never through this bridge's canonical
    root.  Discover those directories under ``/home/*/Pictures/Camera`` and
    ``/home/*/Videos/Camera`` (override with ``NUXEL_USER_MEDIA_ROOTS``, a
    colon-separated list of explicit directories) so their genuine media is
    indexed in place by the Gallery.
    """
    override = os.environ.get("NUXEL_USER_MEDIA_ROOTS")
    if override:
        return [p for p in override.split(":") if p.strip()]
    roots = []
    try:
        homes = sorted(os.listdir("/home"))
    except OSError:
        homes = []
    for user in homes:
        base = os.path.join("/home", user)
        for sub in ("Pictures/Camera", "Videos/Camera"):
            d = os.path.join(base, sub)
            if os.path.isdir(d):
                roots.append(d)
    return roots


def _utc_iso(ts: float | None = None) -> str:
    return time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(ts if ts is not None else time.time()))


def _safe_name(name: str) -> str:
    """Collapse a user/provided name to a safe file component."""
    name = re.sub(r"[^A-Za-z0-9._-]", "_", name or "")
    name = name.strip("._") or "capture"
    return name[:64]


class MediaStoreError(Exception):
    pass


class MediaStore:
    def __init__(self, root: str | None = None):
        self.root = os.path.abspath(root or _default_root())
        self.photo_dir = os.path.join(self.root, "pictures", "Nuxel Camera")
        self.video_dir = os.path.join(self.root, "videos", "Nuxel Camera")
        self.index_path = os.path.join(self.root, "media-index.json")
        self.user_roots = _default_user_roots()
        self.staging_dir = _default_staging_dir()

    # ---- low-level helpers -------------------------------------------------
    def _dir_for(self, kind: str) -> str:
        if kind == "photo":
            return self.photo_dir
        if kind == "video":
            return self.video_dir
        raise MediaStoreError("unknown media kind %r" % kind)

    def _ensure_dirs(self) -> None:
        for d in (self.photo_dir, self.video_dir):
            os.makedirs(d, mode=0o750, exist_ok=True)

    def _ext_for(self, kind: str, mime: str | None) -> str:
        if kind == "photo":
            if mime == "image/png":
                return ".png"
            if mime == "image/webp":
                return ".webp"
            return ".jpg"
        if kind == "video":
            if mime == "video/mp4":
                return ".mp4"
            return ".webm"
        raise MediaStoreError("unknown media kind %r" % kind)

    def _media_dirs(self) -> list:
        """Canonical + XDG media directories in deterministic scan order."""
        dirs = [("photo", self.photo_dir), ("video", self.video_dir)]
        canon_real = {os.path.realpath(p) for _, p in dirs}
        for d in self.user_roots:
            if os.path.realpath(d) in canon_real:
                continue
            kind = "video" if os.sep + "Videos" + os.sep in d else "photo"
            dirs.append((kind, d))
        return dirs

    @staticmethod
    def _record(kind: str, path: str, name: str, st: os.stat_result) -> dict:
        return {
            "id": name,
            "kind": kind,
            "name": name,
            "path": path,
            "size": st.st_size,
            "mtime": st.st_mtime,
            "taken": st.st_mtime,
        }

    def _merge_record_meta(self, rec: dict, meta: dict) -> dict:
        extra = meta.get(rec["id"]) or {}
        if isinstance(extra, dict):
            for k in ("width", "height", "orientation", "camera", "duration", "mime"):
                if extra.get(k) is not None:
                    rec[k] = extra[k]
        return rec

    def _scan(self) -> list:
        """Rebuild the authoritative record list by scanning the directories.

        The on-disk files are the source of truth; the index JSON is a cache.
        """
        records = []
        seen_ids = set()
        for kind, d in self._media_dirs():
            try:
                names = os.listdir(d)
            except OSError:
                continue
            for name in sorted(names):
                p = os.path.join(d, name)
                ext = os.path.splitext(name)[1].lower()
                if kind == "photo" and ext not in PHOTO_EXTS:
                    continue
                if kind == "video" and ext not in VIDEO_EXTS:
                    continue
                try:
                    st = os.lstat(p)
                except OSError:
                    continue
                # Camera media is a file store, never a symlink escape into a
                # user-controlled target.  lstat + S_ISREG rejects symlinks,
                # directories, devices and sockets before indexing.
                if not stat.S_ISREG(st.st_mode):
                    continue
                if name in seen_ids:
                    continue
                seen_ids.add(name)
                records.append(self._record(kind, p, name, st))
        records.sort(key=lambda r: r.get("taken", 0), reverse=True)
        return records

    def _read_index(self) -> dict:
        try:
            with open(self.index_path) as fh:
                data = json.load(fh)
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def _write_index(self, index: dict) -> None:
        tmp = self.index_path + ".tmp"
        with open(tmp, "w") as fh:
            json.dump(index, fh, indent=2, sort_keys=True)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, self.index_path)

    # ---- public API --------------------------------------------------------
    def reconcile(self) -> list:
        """Return records reconciled with the filesystem; refresh the index cache."""
        try:
            os.makedirs(self.root, exist_ok=True)
        except OSError:
            pass
        records = self._scan()
        meta = self._read_index().get("records", {})
        # Merge persisted metadata (width/height/camera/orientation) onto scan rows.
        for rec in records:
            self._merge_record_meta(rec, meta)
        self._write_index({"version": 1, "records": {r["id"]: {
            "kind": r["kind"], "size": r["size"], "mtime": r["mtime"],
            "width": r.get("width"), "height": r.get("height"),
            "orientation": r.get("orientation"), "camera": r.get("camera"),
            "duration": r.get("duration"), "mime": r.get("mime"),
        } for r in records}})
        return records

    def save(self, kind: str, data: bytes, *, mime: str | None = None,
             width: int | None = None, height: int | None = None,
             orientation: int | None = None, camera: str | None = None,
             duration: float | None = None, taken: float | None = None) -> dict:
        if kind not in _MEDIA_KIND:
            raise MediaStoreError("unknown media kind %r" % kind)
        if not isinstance(data, (bytes, bytearray)) or not data:
            raise MediaStoreError("empty capture payload")
        cap = MAX_PHOTO_BYTES if kind == "photo" else MAX_VIDEO_BYTES
        if len(data) > cap:
            raise MediaStoreError("%s exceeds size cap (%d > %d bytes)" % (kind, len(data), cap))
        self._ensure_dirs()
        d = self._dir_for(kind)
        ext = self._ext_for(kind, mime)
        digest = hashlib.sha256(data).hexdigest()
        stamp = _utc_iso(taken)
        candidate = "nuxel-%s-%s%s" % (stamp, digest[:10], ext)
        # Collision-safe: append a short suffix rather than overwrite.
        final = os.path.join(d, candidate)
        n = 0
        while os.path.exists(final):
            n += 1
            final = os.path.join(d, "nuxel-%s-%s-%d%s" % (stamp, digest[:10], n, ext))
        tmp = final + ".part"
        try:
            with open(tmp, "wb") as fh:
                fh.write(data)
                fh.flush()
                os.fsync(fh.fileno())
            os.chmod(tmp, 0o640)
            os.replace(tmp, final)
        except OSError as exc:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise MediaStoreError("save failed: %s" % exc) from exc
        rec = {
            "id": os.path.basename(final),
            "kind": kind,
            "name": os.path.basename(final),
            "path": final,
            "size": len(data),
            "mtime": taken or time.time(),
            "taken": taken or time.time(),
            "sha256": digest,
            "mime": mime,
            "width": width,
            "height": height,
            "orientation": orientation,
            "camera": camera,
            "duration": duration,
        }
        index = self._read_index()
        records = index.setdefault("records", {})
        records[rec["id"]] = {
            "kind": kind, "size": rec["size"], "mtime": rec["mtime"],
            "width": width, "height": height, "orientation": orientation,
            "camera": camera, "duration": duration, "mime": mime,
        }
        self._write_index(index)
        return rec

    # ---- staged large-video publication (Mission 15) ----------------------
    STAGED_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")

    def staging_path(self, name: str) -> str:
        """Resolve a caller-supplied staged file name inside the staging dir.

        Only a bare file name is accepted (no separators, no '..', no leading
        dot) and the resolved path must remain inside staging_dir.  Symlinks
        are rejected by the caller's O_NOFOLLOW open + fstat.
        """
        if not isinstance(name, str) or not self.STAGED_NAME_RE.match(name):
            raise MediaStoreError("invalid staged name")
        base = os.path.realpath(self.staging_dir)
        cand = os.path.join(base, name)
        if os.path.realpath(os.path.dirname(cand)) != base:
            raise MediaStoreError("staged path escapes staging dir")
        return cand

    @staticmethod
    def _hash_file_stream(path: str, limit: int) -> tuple[str, int]:
        digest = hashlib.sha256()
        total = 0
        with open(path, "rb") as fh:
            while True:
                chunk = fh.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > limit:
                    raise MediaStoreError("staged file exceeds size cap")
                digest.update(chunk)
        return digest.hexdigest(), total

    def save_staged(self, kind: str, name: str, *, mime: str | None = None,
                    width=None, height=None, orientation=None, camera=None,
                    duration=None, taken: float | None = None) -> dict:
        """Atomically publish an already-finalized file from the staging dir.

        The bytes never travel through IPC: the native app writes the MP4 in
        the staging directory (same filesystem as the media store), the bridge
        validates it (bare name, regular file, no symlink, bounded size),
        hashes it in 1 MiB chunks and moves it into the canonical media folder
        with os.replace() — atomic, no full-file buffer, no extra copy.
        """
        if kind not in _MEDIA_KIND:
            raise MediaStoreError("unknown media kind %r" % kind)
        if kind != "video":
            raise MediaStoreError("staged publication is for bounded video only")
        cap = MAX_VIDEO_BYTES
        src = self.staging_path(name)

        # O_NOFOLLOW rejects symlinks; the fstat verifies a regular file and
        # its exact size before any bytes are read.
        try:
            fd = os.open(src, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        except OSError as exc:
            raise MediaStoreError("staged file unavailable: %s" % exc) from exc
        try:
            st = os.fstat(fd)
            if not stat.S_ISREG(st.st_mode):
                raise MediaStoreError("staged entry is not a regular file")
            if st.st_size <= 0 or st.st_size > cap:
                raise MediaStoreError("staged file size out of bounds (%d)" % st.st_size)
        finally:
            os.close(fd)

        digest, total = self._hash_file_stream(src, cap)
        self._ensure_dirs()
        d = self._dir_for(kind)
        ext = self._ext_for(kind, mime)
        stamp = _utc_iso(taken)
        candidate = "nuxel-%s-%s%s" % (stamp, digest[:10], ext)
        final = os.path.join(d, candidate)
        n = 0
        while os.path.exists(final):
            n += 1
            final = os.path.join(d, "nuxel-%s-%s-%d%s" % (stamp, digest[:10], n, ext))

        try:
            os.chmod(src, 0o640)
        except OSError:
            pass
        try:
            os.replace(src, final)          # atomic when same filesystem
        except OSError:
            # Cross-device fallback: bounded streaming copy into the canonical
            # dir's own .part then atomic rename (never an in-memory buffer).
            tmp = final + ".part"
            try:
                with open(src, "rb") as rf, open(tmp, "wb") as wf:
                    while True:
                        chunk = rf.read(1024 * 1024)
                        if not chunk:
                            break
                        wf.write(chunk)
                    wf.flush()
                    os.fsync(wf.fileno())
                os.chmod(tmp, 0o640)
                os.replace(tmp, final)
            except OSError as exc:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
                raise MediaStoreError("publish failed: %s" % exc) from exc
            try:
                os.unlink(src)
            except OSError:
                pass
        try:
            dfd = os.open(d, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(dfd)
            finally:
                os.close(dfd)
        except OSError:
            pass

        rec = {
            "id": os.path.basename(final),
            "kind": kind,
            "name": os.path.basename(final),
            "path": final,
            "size": total,
            "mtime": taken or time.time(),
            "taken": taken or time.time(),
            "sha256": digest,
            "mime": mime,
            "width": width,
            "height": height,
            "orientation": orientation,
            "camera": camera,
            "duration": duration,
        }
        index = self._read_index()
        records = index.setdefault("records", {})
        records[rec["id"]] = {
            "kind": kind, "size": rec["size"], "mtime": rec["mtime"],
            "width": width, "height": height, "orientation": orientation,
            "camera": camera, "duration": duration, "mime": mime,
        }
        self._write_index(index)
        return rec

    def sweep_staging(self, max_age: float = 3600.0) -> int:
        """Remove stale staged files left by a crashed/terminated recorder.

        Bounded: only regular files in the staging directory older than
        max_age seconds are unlinked; never touches the canonical media dirs.
        """
        removed = 0
        try:
            names = os.listdir(self.staging_dir)
        except OSError:
            return 0
        now = time.time()
        for nm in names:
            p = os.path.join(self.staging_dir, nm)
            try:
                st = os.lstat(p)
            except OSError:
                continue
            if not stat.S_ISREG(st.st_mode):
                continue
            if now - st.st_mtime < max_age:
                continue
            try:
                os.unlink(p)
                removed += 1
            except OSError:
                pass
        return removed

    def update_meta(self, media_id: str, *, width=None, height=None,
                    orientation=None, camera=None, duration=None) -> dict | None:
        """Persist completed-recording metadata without changing media bytes."""
        records = self._scan()
        rec = next((r for r in records if r["id"] == media_id), None)
        if rec is None:
            return None
        index = self._read_index()
        row = index.setdefault("records", {}).setdefault(media_id, {})
        row.update({"kind": rec["kind"], "size": rec["size"], "mtime": rec["mtime"]})
        for key, value in (("width", width), ("height", height),
                           ("orientation", orientation), ("camera", camera),
                           ("duration", duration)):
            if value not in (None, ""):
                row[key] = value
        self._write_index(index)
        return row

    def list(self, kind: str | None = None) -> list:
        records = self.reconcile()
        if kind is not None:
            records = [r for r in records if r["kind"] == kind]
        return records

    def lookup(self, media_id: str) -> dict | None:
        """Resolve one exact indexed filename without reading its bytes.

        Unlike ``reconcile()`` this is a read-only hot path: it stats only the
        known media directories and reads the index metadata, never rewriting
        the index or buffering a (potentially 512 MiB) media file.  Ids are
        bare filenames; separators and traversal are rejected before any stat.
        """
        if not isinstance(media_id, str) or not media_id or media_id in (".", ".."):
            return None
        if "/" in media_id or "\\" in media_id or os.path.basename(media_id) != media_id:
            return None
        ext = os.path.splitext(media_id)[1].lower()
        meta = None
        for kind, d in self._media_dirs():
            if kind == "photo" and ext not in PHOTO_EXTS:
                continue
            if kind == "video" and ext not in VIDEO_EXTS:
                continue
            path = os.path.join(d, media_id)
            try:
                st = os.lstat(path)
            except OSError:
                continue
            # Do not turn a user-created symlink inside a watched media folder
            # into a root bridge read of an arbitrary target file.
            if not stat.S_ISREG(st.st_mode):
                continue
            if meta is None:
                meta = self._read_index().get("records", {})
            return self._merge_record_meta(self._record(kind, path, media_id, st), meta)
        return None

    def get(self, media_id: str, *, max_bytes: int | None = None) -> tuple[dict, bytes] | None:
        rec = self.lookup(media_id)
        if rec is None:
            return None
        fd = None
        try:
            fd = os.open(rec["path"], os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
            st = os.fstat(fd)
            if not stat.S_ISREG(st.st_mode):
                return None
            if max_bytes is not None and st.st_size > max_bytes:
                return None
            with os.fdopen(fd, "rb") as fh:
                fd = None
                return rec, fh.read()
        except OSError:
            return None
        finally:
            if fd is not None:
                try:
                    os.close(fd)
                except OSError:
                    pass

    def delete(self, media_id: str) -> bool:
        records = self.reconcile()
        target = next((r for r in records if r["id"] == media_id), None)
        if target is None:
            return False
        try:
            os.unlink(target["path"])
        except OSError:
            return False
        index = self._read_index()
        index.setdefault("records", {}).pop(media_id, None)
        self._write_index(index)
        return True


def media_store(root: str | None = None) -> MediaStore:
    return MediaStore(root)

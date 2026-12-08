"""Library service: scans roots, indexes books in the background, reconciles
existing books (rescan safety, relocation, missing files) and provides search.

This module never touches the GTK main loop directly; callers pass a progress
callback which the UI marshals to its own thread.
"""
import os
import threading
import time
from pathlib import Path

from . import metadata
from .artwork import ArtworkCache
from .scanner import ScanOptions, discover, sort_files_with_tags
from .timeline import build_file_chapters
from .util import natural_key, now_ns


class LibraryService:
    def __init__(self, repo, artwork=None, probe=None):
        self.repo = repo
        self.artwork = artwork or ArtworkCache()
        self._probe = probe or metadata.probe_file
        self._scan_lock = threading.Lock()
        self._cancel = threading.Event()
        self._cancel_armed = False
        self.last_report = {}

    # ------------------------------------------------------------------ scan
    def cancel(self):
        self._cancel.set()
        self._cancel_armed = True

    def scan(self, progress=None, roots=None):
        """Perform a scan of enabled roots. Returns a report dict.

        A cancelled or partially failed scan never marks books missing: we only
        reconcile "missing" for folders that the scan actually had a complete
        chance to observe.
        """
        if not self._scan_lock.acquire(blocking=False):
            return {"status": "busy"}
        # A cancellation request that arrives before the scan has started must
        # take effect: clear the flag only when no prior-cancel marker exists.
        if getattr(self, "_cancel_armed", False):
            self._cancel.set()
            self._cancel_armed = False
        else:
            self._cancel.clear()
        started = time.time()
        report = {"status": "ok", "added": 0, "updated": 0, "removed": 0,
                  "missing": 0, "probed": 0, "errors": [], "issues": [],
                  "roots": [], "started_ns": now_ns(), "uncovered_roots": []}
        total = 0
        seen_folders = set()
        complete_roots = []
        try:
            if roots is None:
                root_rows = self.repo.roots()
                enabled = [r for r in root_rows if r["enabled"]]
                roots = [r["path"] for r in enabled]
                opts_by_root = {r["path"]: ScanOptions(
                    hidden=bool(r["hidden"]),
                    author_grouping=(r["grouping"] == "author")) for r in enabled}
            else:
                opts_by_root = {r: ScanOptions() for r in roots}
            exclusions = [e["pattern"] for e in self.repo.exclusions()]
            for root in roots:
                if self._cancel.is_set():
                    report["status"] = "cancelled"
                    break
                if not os.path.isdir(root):
                    report["errors"].append({"path": root, "error": "root missing or not a directory"})
                    continue
                opts = opts_by_root.get(root) or ScanOptions()
                opts.exclusions = exclusions
                try:
                    result = discover(root, opts)
                except ValueError as exc:
                    report["errors"].append({"path": root, "error": str(exc)})
                    continue
                report["issues"].extend({"path": i.path, "reason": i.reason}
                                        for i in result.issues)
                report["errors"].extend({"path": e, "error": "inaccessible"}
                                        for e in result.errors)
                if not self._cancel.is_set() and not result.errors:
                    complete_roots.append(os.path.realpath(root))
                for book in result.books:
                    if self._cancel.is_set():
                        break
                    folder = os.path.realpath(book.folder)
                    if folder in seen_folders:
                        continue
                    seen_folders.add(folder)
                    total += 1
                    try:
                        self._index_book(book, report)
                    except Exception as exc:  # one bad book must not abort the scan
                        report["errors"].append({"path": folder, "error": str(exc)})
                    if progress:
                        progress(total, book.name)
            if self._cancel.is_set():
                report["status"] = "cancelled"
            # Missing reconciliation is only safe once every enabled root was
            # scanned to completion.  A cancelled scan or an unreadable root
            # must never flip existing books to "missing".
            if report["status"] == "ok" and len(complete_roots) == len(roots):
                self._mark_missing(seen_folders, report)
            else:
                report["uncovered_roots"] = [r for r in roots
                                             if os.path.realpath(r) not in complete_roots]
            report["roots"] = roots
            self._release_probed = report["probed"]
        finally:
            self._scan_lock.release()
            report["duration_s"] = round(time.time() - started, 2)
            self.last_report = report
            if progress:
                progress(total, "done")
        return report

    def _index_book(self, scan_book, report):
        folder = os.path.realpath(scan_book.folder)
        existing = self.repo.book_by_folder(folder)
        title = scan_book.name
        guessed_author = scan_book.author_hint
        title_guess, title_author = metadata.guess_title_from_folder(title)
        author = guessed_author or title_author
        if existing is None:
            # relocation: same uuid persisted in a portable sidecar? otherwise new
            book_id = self.repo.create_book(folder, title_guess if not guessed_author else title,
                                            display_folder=title,
                                            author=author)
            report["added"] += 1
        else:
            book_id = existing.id
            report["updated"] += 1
            if existing.missing:
                self.repo.update_book_fields(book_id, missing=0)
        probed_meta = self._index_files(book_id, scan_book, report)
        self._build_chapters(book_id, scan_book)
        self._resolve_artwork(book_id, scan_book, report, probed_meta)
        self.repo.recompute_total(book_id)

    def _index_files(self, book_id, scan_book, report):
        existing = {f.rel_path: f for f in self.repo.files(book_id)}
        durations = {}
        entries = []
        # Probe new files, files we never probed successfully, and files whose
        # size or modification time changed since the last index (a replaced or
        # re-encoded chapter must not keep its stale duration/title).
        changed = [f for f in scan_book.files
                   if f.rel_path not in existing
                   or self._file_changed(existing[f.rel_path], f)
                   or existing[f.rel_path].duration_ns <= 0]
        probed_meta = {}
        for sf in changed:
            if self._cancel.is_set():
                break
            meta = self._probe(sf.abs_path)
            probed_meta[sf.rel_path] = meta
            report["probed"] += 1
        for sf in scan_book.files:
            meta = probed_meta.get(sf.rel_path)
            old = existing.get(sf.rel_path)
            if meta is not None:
                durations[sf.rel_path] = meta.duration_ns
                entries.append({
                    "rel_path": sf.rel_path, "abs_path": sf.abs_path,
                    "size": sf.size, "mtime_ns": sf.mtime_ns,
                    "duration_ns": meta.duration_ns,
                    "title": meta.title or Path(sf.rel_path).stem,
                    "track": meta.track, "disc": meta.disc,
                    "codec": meta.codec, "format": meta.format,
                    "sample_rate": meta.sample_rate, "channels": meta.channels,
                    "bitrate": meta.bitrate,
                    "probe_state": "done" if meta.ok else "error",
                })
            else:
                entries.append({
                    "rel_path": sf.rel_path, "abs_path": sf.abs_path,
                    "size": sf.size, "mtime_ns": sf.mtime_ns,
                    "duration_ns": old.duration_ns if old else 0,
                    "title": old.title if old else Path(sf.rel_path).stem,
                    "track": old.track if old else None,
                    "disc": old.disc if old else None,
                    "codec": old.codec if old else None,
                    "format": old.format if old else None,
                    "sample_rate": old.sample_rate if old else None,
                    "channels": old.channels if old else None,
                    "bitrate": old.bitrate if old else None,
                    "probe_state": old.probe_state if old else "pending",
                })
                if old:
                    durations[sf.rel_path] = old.duration_ns
        # honour tags for ordering
        tags = {e["rel_path"]: {"disc": e["disc"], "track": e["track"]} for e in entries}
        scan_files = [type("F", (), {"rel_path": e["rel_path"]})() for e in entries]
        ordered = sort_files_with_tags(scan_files, tag_lookup=lambda rel: tags.get(rel))
        order = {f.rel_path: i for i, f in enumerate(ordered)}
        entries.sort(key=lambda e: order.get(e["rel_path"], 0))
        entry_by_rel = {e["rel_path"]: e for e in entries}
        entries = [entry_by_rel[f.rel_path] for f in ordered]
        # book-level metadata from album tags (first file with tags wins)
        metas = [probed_meta.get(e["rel_path"]) for e in entries]
        metas = [m for m in metas if m]
        if metas:
            self._apply_meta(book_id, metas[0], metas)
        self.repo.replace_files(book_id, entries, durations)
        self._store_embedded_chapters(book_id, entries, probed_meta)
        return probed_meta

    @staticmethod
    def _file_changed(old, sf):
        """True when the on-disk file differs from what we indexed."""
        if old is None:
            return True
        if getattr(old, "probe_state", None) in ("error", "pending"):
            return True
        old_size = getattr(old, "file_size", None)
        old_mtime = getattr(old, "mtime_ns", None)
        if old_size is None and old_mtime is None:
            # Repository row did not expose these columns; fall back to a stat.
            try:
                st = os.stat(sf.abs_path)
            except OSError:
                return False
            return int(st.st_size) != int(sf.size) or int(st.st_mtime_ns) != int(sf.mtime_ns)
        same_size = (old_size is not None and int(old_size) == int(sf.size))
        same_mtime = (old_mtime is not None and int(old_mtime) == int(sf.mtime_ns))
        return not (same_size and same_mtime)

    def _apply_meta(self, book_id, first_meta, all_meta=None):
        """Prefer album-level tags from the first file; ignore per-file titles."""
        book = self.repo.book(book_id)
        if not book or book.metadata_source not in (None, "folder"):
            return
        sources = [m for m in (all_meta or []) if m] or [first_meta]
        fields = {}
        album = next((m.album for m in sources if getattr(m, "album", None)), None)
        artist = next((m.album_artist or m.artist for m in sources
                       if getattr(m, "album_artist", None) or getattr(m, "artist", None)), None)
        narrator = next((m.narrator for m in sources if getattr(m, "narrator", None)), None)
        genre = next((m.genre for m in sources if getattr(m, "genre", None)), None)
        year = next((m.year for m in sources if getattr(m, "year", None)), None)
        if album and album.strip():
            fields["title"] = album.strip()
        elif first_meta and first_meta.title and not book.author and book.grouping_mode != "auto":
            fields["title"] = first_meta.title.strip()
        if artist:
            fields["author"] = artist.strip()
        if narrator:
            fields["narrator"] = narrator.strip()
        if genre:
            fields["genre"] = genre.strip()
        if year:
            fields["year"] = year.strip()[:10]
        if fields:
            fields["metadata_source"] = "tags"
            self.repo.update_book_fields(book_id, **fields)

    def _store_embedded_chapters(self, book_id, entries, probed_meta):
        chapters = []
        durations = [e["duration_ns"] for e in entries]
        for i, e in enumerate(entries):
            m = probed_meta.get(e["rel_path"])
            if m and m.chapters:
                from .timeline import embedded_to_book
                chapters.extend(embedded_to_book(durations, i, m.chapters))
        if not chapters:
            # A partial rescan (unchanged files were not re-probed) yields no
            # TOC here.  Keep the previously stored embedded chapter table
            # rather than silently replacing it with the one-chapter-per-file
            # fallback in _build_chapters.
            return
        for i, ch in enumerate(chapters):
            ch["ordinal"] = i
        self.repo.replace_chapters(book_id, chapters, source="embedded")

    def _build_chapters(self, book_id, scan_book):
        files = self.repo.files(book_id)
        durations = [f.duration_ns for f in files]
        existing = self.repo.chapters(book_id)
        if existing:
            # Never downgrade richer chapter sources with the file fallback.
            if any(c.source in ("embedded", "cue") for c in existing):
                return
            if any(c.manual for c in existing) and \
                    all(c.source == "manual" for c in existing) and \
                    len(existing) > 1:
                return
        titles = [f.title or f.rel_path for f in files]
        chapters = build_file_chapters(durations, titles)
        for i, ch in enumerate(chapters):
            ch["ordinal"] = i
            ch["manual"] = 0
        self.repo.replace_chapters(book_id, chapters, source="file")

    def _resolve_artwork(self, book_id, scan_book, report, probed_meta=None):
        book = self.repo.book(book_id)
        # A previously resolved cover (extracted embedded artwork or a local
        # image) stays valid across rescans; do not re-open the first audio
        # files on every scan just to re-extract it.
        if book.cover_file:
            return
        local = metadata.local_artwork(scan_book.folder)
        try:
            if local:
                path, digest = self.artwork.store_file(book.uuid, local, source="local")
                self.repo.update_book_fields(book_id, cover_file=path)
                self.repo.record_artwork(book_id, "cover", path, source="local", sha256=digest)
                return
            # Embedded artwork from the first file that has some.  When the
            # file was just probed in this scan, reuse that single lookup
            # instead of opening it a second time.
            for sf in scan_book.files[:4]:
                meta = (probed_meta or {}).get(sf.rel_path)
                # Tags were read without artwork during indexing; fetch the
                # artwork exactly once here when no cover is resolved yet.
                if meta is None or not getattr(meta, "artwork", None):
                    try:
                        meta = self._probe(sf.abs_path, want_artwork=True)
                    except TypeError:
                        meta = self._probe(sf.abs_path)
                if getattr(meta, "artwork", None):
                    ext = ".jpg" if meta.artwork_mime == "image/jpeg" else ".png"
                    path, digest = self.artwork.store_bytes(
                        book.uuid, meta.artwork, source="embedded", ext=ext)
                    self.repo.update_book_fields(book_id, cover_embedded_cache=path,
                                                 cover_file=path)
                    self.repo.record_artwork(book_id, "cover", path, source="embedded",
                                             sha256=digest)
                    break
        except (ValueError, OSError) as exc:
            report["issues"].append({"path": scan_book.folder, "reason": f"artwork: {exc}"})

    def _mark_missing(self, seen_folders, report):
        for b in self.repo.books():
            if b.folder_path and os.path.realpath(b.folder_path) not in seen_folders:
                if os.path.isdir(b.folder_path):
                    # exists but excluded / not under a root -> leave
                    continue
                if not b.missing:
                    self.repo.update_book_fields(b.id, missing=1)
                    report["missing"] += 1

    # -------------------------------------------------------------- reconcile
    def reconcile_relocated(self, book_id, new_folder):
        """Point an existing book at a moved folder, keeping uuid & progress."""
        new_folder = os.path.abspath(new_folder)
        if not os.path.isdir(new_folder):
            raise ValueError("not a directory")
        other = self.repo.book_by_folder(new_folder)
        if other and other.id != book_id:
            raise ValueError("another book already points at that folder")
        self.repo.update_book_fields(book_id, folder_path=new_folder, missing=0,
                                     display_folder=Path(new_folder).name)
        result = discover(new_folder, ScanOptions())
        if result.books:
            self._index_book(result.books[0], {"added": 0, "updated": 1, "probed": 0,
                                              "issues": []})
        return self.repo.book(book_id)

    # ------------------------------------------------------------- quick import
    def import_folder_now(self, folder):
        """Add a folder as a library root and index just that folder."""
        folder = self.repo.add_root(folder)
        result = discover(folder, ScanOptions(exclusions=[
            e["pattern"] for e in self.repo.exclusions()]))
        report = {"added": 0, "updated": 0, "probed": 0, "issues": []}
        for book in result.books:
            self._index_book(book, report)
        return report


def search_books(books, query):
    q = (query or "").strip().casefold()
    if not q:
        return list(books)
    terms = q.split()
    out = []
    for b in books:
        hay = " ".join(str(x) for x in (
            b.title, b.author, b.narrator, b.series, b.genre, b.year,
            b.display_folder, b.description or "")).casefold()
        if all(t in hay for t in terms):
            out.append(b)
    return out


def sort_books(books, key="title", descending=False):
    keymap = {
        "title": lambda b: natural_key(b.title or ""),
        "author": lambda b: natural_key(b.author or b.title or ""),
        "narrator": lambda b: natural_key(b.narrator or ""),
        "duration": lambda b: b.total_duration_ns or 0,
        "progress": lambda b: b.percent or 0,
        "recent": lambda b: b.last_played_ns or 0,
        "added": lambda b: b.created_ns or 0,
        "year": lambda b: (b.year or ""),
        "series": lambda b: natural_key((b.series or "") + " " + (b.series_index or "")),
    }
    fn = keymap.get(key, keymap["title"])
    return sorted(books, key=fn, reverse=bool(descending))

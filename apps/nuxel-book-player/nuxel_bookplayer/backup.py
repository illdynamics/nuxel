"""Portable, versioned backup/restore of user data (never the audio files).

Format: ``nuxel-bookplayer-backup/1`` JSON.  Restore merges by audiobook UUID
and, when no UUID is known, by folder path.  Conflicts are resolved
deterministically: the entry with the later ``last_played_ns`` wins unless the
caller asks to replace.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

from . import APP_VERSION
from .util import now_ns

FORMAT = "nuxel-bookplayer-backup/1"
BOOK_FORMAT = "nuxel-bookplayer-book/1"

_TABLES = ("books", "playback_state", "audio_files", "chapters", "bookmarks",
           "characters", "notes", "queue", "book_settings")


def _book_key(book):
    return book.uuid or book.folder_path or book.display_title


def export_backup(repo, settings, include_history=True):
    data = {
        "format": FORMAT,
        "app_version": APP_VERSION,
        "exported_ns": now_ns(),
        "preferences": settings.values,
        "library_roots": [dict(r) for r in repo.roots()],
        "exclusions": repo.exclusions(),
        "books": [],
        "sessions": [],
        "daily": [],
        "history": [],
    }
    for book in repo.books(include_excluded=True):
        bundle = repo.book_bundle(book.id, include_history=False)
        if bundle:
            data["books"].append(bundle)
    if include_history:
        data["history"] = [h.__dict__ for h in repo.history(limit=100000)]
        data["sessions"] = [dict(s) for s in repo.sessions_since(0)] if False else \
            [dict(r) for r in repo.db.query("SELECT * FROM sessions")]
        data["daily"] = [dict(r) for r in repo.db.query("SELECT * FROM daily_stats")]
    return data


def export_book(repo, book_id):
    bundle = repo.book_bundle(book_id)
    return {"format": BOOK_FORMAT, "app_version": APP_VERSION,
            "exported_ns": now_ns(), "books": [bundle] if bundle else []}


def load_backup(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"cannot read backup: {exc}")
    if not isinstance(data, dict):
        raise ValueError("backup must be a JSON object")
    fmt = data.get("format")
    if fmt not in (FORMAT, BOOK_FORMAT):
        raise ValueError(f"unsupported backup format: {fmt}")
    books = data.get("books")
    if not isinstance(books, list):
        raise ValueError("backup has no book list")
    return data


def preview_changes(repo, data):
    new = update = conflicts = 0
    by_uuid = {b.uuid: b for b in repo.books(include_excluded=True)}
    by_folder = {b.folder_path: b for b in repo.books(include_excluded=True) if b.folder_path}
    for item in data.get("books", []):
        existing = by_uuid.get(item.get("uuid")) or by_folder.get(item.get("folder"))
        if not existing:
            new += 1
        else:
            current = repo.progress(existing.id) or {}
            incoming = item.get("progress") or {}
            if (incoming.get("updated_ns") or 0) > (current.get("updated_ns") or 0):
                update += 1
            else:
                conflicts += 1
    return {"new": new, "update": update, "conflicts": conflicts}


def apply_backup(repo, data, replace=False):
    stats = {"new": 0, "updated": 0, "skipped": 0}
    by_uuid = {b.uuid: b for b in repo.books(include_excluded=True)}
    by_folder = {b.folder_path: b for b in repo.books(include_excluded=True) if b.folder_path}
    for item in data.get("books", []):
        existing = by_uuid.get(item.get("uuid")) or by_folder.get(item.get("folder"))
        if existing:
            _update_book(repo, existing, item, replace)
            stats["updated"] += 1
        else:
            _create_book(repo, item)
            stats["new"] += 1
    for s in data.get("sessions", []):
        try:
            repo.db.execute(
                "INSERT INTO sessions(book_id,started_ns,ended_ns,elapsed_ns,content_ns,"
                "speed_sum,speed_samples,finished) VALUES(?,?,?,?,?,?,?,?)",
                (s.get("book_id"), s.get("started_ns"), s.get("ended_ns"),
                 s.get("elapsed_ns") or 0, s.get("content_ns") or 0,
                 s.get("speed_sum") or 0, s.get("speed_samples") or 0,
                 s.get("finished") or 0))
        except Exception:
            continue
    for d in data.get("daily", []):
        try:
            repo.db.execute("INSERT INTO daily_stats(day,book_id,elapsed_ns,content_ns) "
                            "VALUES(?,?,?,?) ON CONFLICT(day,book_id) DO UPDATE SET "
                            "elapsed_ns=MAX(elapsed_ns,excluded.elapsed_ns),"
                            "content_ns=MAX(content_ns,excluded.content_ns)",
                            (d.get("day"), d.get("book_id"), d.get("elapsed_ns") or 0,
                             d.get("content_ns") or 0))
        except Exception:
            continue
    return stats


def _update_book(repo, book, item, replace):
    current = repo.progress(book.id) or {}
    incoming = item.get("progress") or {}
    take = replace or (incoming.get("updated_ns") or 0) > (current.get("updated_ns") or 0)
    fields = {k: item.get(k) for k in ("title", "author", "narrator", "series",
                                       "series_index", "genre", "year", "language",
                                       "isbn", "description", "publisher")}
    repo.update_book_fields(book.id, **fields)
    if take and incoming:
        repo.db.execute(
            "UPDATE playback_state SET file_index=?,file_rel_path=?,position_ns=?,"
            "book_position_ns=?,percent=?,speed=?,finished=?,updated_ns=? WHERE book_id=?",
            (incoming.get("file_index") or 0, incoming.get("file_rel_path"),
             incoming.get("position_ns") or 0, incoming.get("book_position_ns") or 0,
             incoming.get("percent") or 0, incoming.get("speed") or 1.0,
             incoming.get("finished") or 0, incoming.get("updated_ns"),
             book.id))
    for bm in item.get("bookmarks", []):
        if repo.find_bookmark_by_uuid(bm.get("uuid")):
            continue
        repo.db.execute(
            "INSERT INTO bookmarks(book_id,uuid,label,note,file_index,file_rel_path,"
            "position_ns,book_position_ns,chapter,favorite,kind,created_ns,updated_ns) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (book.id, bm.get("uuid") or "", bm.get("label"), bm.get("note"),
             bm.get("file_index") or 0, bm.get("file_rel_path"),
             bm.get("position_ns") or 0, bm.get("book_position_ns") or 0,
             bm.get("chapter"), int(bool(bm.get("favorite"))), bm.get("kind") or "user",
             bm.get("created_ns"), bm.get("updated_ns")))
    existing_chars = {c.name.casefold() for c in repo.characters(book.id)}
    for ch in item.get("characters", []):
        if (ch.get("name") or "").casefold() in existing_chars:
            continue
        repo.add_character(book.id, name=ch.get("name", "?"), aliases=ch.get("aliases"),
                           role=ch.get("role"), description=ch.get("description"),
                           relationships=ch.get("relationships"), notes=ch.get("notes"),
                           first_appearance_ns=ch.get("first_appearance_ns"),
                           spoiler=bool(ch.get("spoiler")))
    for n in item.get("notes", []):
        repo.add_note(book.id, n.get("title"), n.get("body") or "", n.get("position_ns"))


def _create_book(repo, item):
    from .db import new_uuid
    folder = item.get("folder")
    title = item.get("title") or (Path(folder).name if folder else "Imported audiobook")
    book_id = repo.create_book(folder, title, display_folder=item.get("display_folder"))
    if item.get("uuid"):
        repo.set_book_id_uuid(book_id, item["uuid"])
    _update_book(repo, repo.book(book_id), item, replace=True)
    files = item.get("files") or []
    repo.replace_files(book_id, [{"rel_path": f.get("rel_path"),
                                  "abs_path": str(Path(folder or "") / f.get("rel_path", "")),
                                  "duration_ns": f.get("duration_ns") or 0,
                                  "probe_state": "done"} for f in files])

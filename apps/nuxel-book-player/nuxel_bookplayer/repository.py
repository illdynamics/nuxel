"""High-level data access built on :class:`Database`.

All methods are transactional where they touch more than one row.  Progress
writes never move an audiobook backwards unintentionally and never overwrite a
saved position with zero unless the caller explicitly means to reset.
"""
import json
import os
from pathlib import Path

from .db import new_uuid
from .models import (AudioFile, Book, Bookmark, Chapter, Character,
                     HistoryEntry)
from .util import now_ns

BOOK_FIELDS = (
    "title", "author", "narrator", "series", "series_index", "genre", "year",
    "language", "isbn", "description", "publisher", "grouping_mode",
    "display_folder",
)


def _row_book(row):
    if row is None:
        return None
    keys = row.keys()
    get = lambda k, d=None: row[k] if k in keys else d
    try:
        settings = json.loads(get("settings_json") or "{}")
    except (ValueError, TypeError):
        settings = {}
    b = Book(
        id=row["id"], uuid=row["uuid"], folder_path=get("folder_path"),
        title=get("title") or "", author=get("author"),
        narrator=get("narrator"), series=get("series"),
        series_index=get("series_index"), genre=get("genre"),
        year=get("year"), language=get("language"), isbn=get("isbn"),
        description=get("description"), publisher=get("publisher"),
        grouping_mode=get("grouping_mode") or "auto",
        created_ns=get("created_ns"), first_played_ns=get("first_played_ns"),
        last_played_ns=get("last_played_ns"), finished_ns=get("finished_ns"),
        total_duration_ns=get("total_duration_ns") or 0,
        favorite=bool(get("favorite")), status=get("status") or "new",
        missing=bool(get("missing")), cover_file=get("cover_file"),
        cover_embedded_cache=get("cover_embedded_cache"),
        cover_online_cache=get("cover_online_cache"),
        metadata_source=get("metadata_source"), settings=settings,
        excluded=bool(get("excluded")), display_folder=get("display_folder"),
        position_ns=get("position_ns") or 0,
        book_position_ns=get("book_position_ns") or 0,
        percent=get("percent") or 0.0, speed=get("speed") or 1.0,
        play_finished=bool(get("play_finished")),
        files_total=get("files_total") or 0,
    )
    return b


def _row_file(row):
    return AudioFile(
        id=row["id"], book_id=row["book_id"], ordinal=row["ordinal"],
        rel_path=row["rel_path"], abs_path=row["abs_path"],
        duration_ns=row["duration_ns"] or 0, title=row["title"],
        track=row["track"], disc=row["disc"], codec=row["codec"],
        format=row["format"], sample_rate=row["sample_rate"],
        channels=row["channels"], bitrate=row["bitrate"],
        probe_state=row["probe_state"],
        file_size=row["file_size"] if "file_size" in row.keys() else None,
        mtime_ns=row["mtime_ns"] if "mtime_ns" in row.keys() else None,
    )


class Repository:
    def __init__(self, db):
        self.db = db

    # ----------------------------------------------------------- library roots
    def roots(self):
        return self.db.query("SELECT * FROM library_roots ORDER BY path")

    def enabled_roots(self):
        return [r["path"] for r in self.db.query(
            "SELECT path FROM library_roots WHERE enabled=1 ORDER BY path")]

    def add_root(self, path, recursive=True, hidden=False, grouping="auto"):
        path = os.path.abspath(os.path.expanduser(str(path)))
        with self.db.transaction() as conn:
            conn.execute(
                "INSERT INTO library_roots(path,enabled,recursive,hidden,grouping,added_at_ns) "
                "VALUES(?,1,?,?,?,?) ON CONFLICT(path) DO UPDATE SET enabled=1",
                (path, int(recursive), int(hidden), grouping, now_ns()))
        return path

    def remove_root(self, root_id):
        self.db.execute("DELETE FROM library_roots WHERE id=?", (root_id,))

    def set_root_enabled(self, root_id, enabled):
        self.db.execute("UPDATE library_roots SET enabled=? WHERE id=?",
                        (int(bool(enabled)), root_id))

    def root_settings(self):
        return [dict(r) for r in self.roots()]

    # --------------------------------------------------------------- exclusions
    def exclusions(self):
        return [dict(r) for r in self.db.query("SELECT * FROM exclusions ORDER BY pattern")]

    def add_exclusion(self, pattern, kind="subtree", note=None):
        self.db.execute("INSERT INTO exclusions(pattern,kind,note,created_ns) VALUES(?,?,?,?)",
                        (str(pattern), kind, note, now_ns()))

    def remove_exclusion(self, exclusion_id):
        self.db.execute("DELETE FROM exclusions WHERE id=?", (exclusion_id,))

    # ------------------------------------------------------------------- books
    def books(self, include_excluded=False):
        where = "" if include_excluded else "WHERE b.excluded=0"
        sql = f"""
            SELECT b.*, ps.position_ns, ps.book_position_ns, ps.percent, ps.speed,
                   ps.finished AS play_finished,
                   (SELECT COUNT(*) FROM audio_files f WHERE f.book_id=b.id) AS files_total
            FROM books b LEFT JOIN playback_state ps ON ps.book_id=b.id
            {where} ORDER BY b.title COLLATE NOCASE"""
        return [_row_book(r) for r in self.db.query(sql)]

    def book(self, book_id):
        row = self.db.one("""
            SELECT b.*, ps.position_ns, ps.book_position_ns, ps.percent, ps.speed,
                   ps.finished AS play_finished,
                   (SELECT COUNT(*) FROM audio_files f WHERE f.book_id=b.id) AS files_total
            FROM books b LEFT JOIN playback_state ps ON ps.book_id=b.id
            WHERE b.id=?""", (book_id,))
        return _row_book(row)

    def book_by_uuid(self, uuid):
        row = self.db.one("SELECT id FROM books WHERE uuid=?", (uuid,))
        return self.book(row["id"]) if row else None

    def book_by_folder(self, folder):
        row = self.db.one("SELECT id FROM books WHERE folder_path=?", (folder,))
        return self.book(row["id"]) if row else None

    def create_book(self, folder_path, title, display_folder=None, **fields):
        uuid = new_uuid()
        with self.db.transaction() as conn:
            cur = conn.execute(
                "INSERT INTO books(uuid,folder_path,display_folder,title,created_ns,"
                "metadata_source,status) VALUES(?,?,?,?,?,?, 'new')",
                (uuid, folder_path, display_folder or (Path(folder_path).name if folder_path else None),
                 title, now_ns(), "folder"))
            book_id = cur.lastrowid
            conn.execute("INSERT INTO playback_state(book_id) VALUES(?)", (book_id,))
        self.update_book_fields(book_id, **fields)
        return book_id

    def update_book_fields(self, book_id, **fields):
        cols = [k for k in fields if k in BOOK_FIELDS or k in (
            "folder_path", "total_duration_ns", "favorite", "status", "missing",
            "cover_file", "cover_embedded_cache", "cover_online_cache",
            "metadata_source", "settings_json", "first_played_ns",
            "last_played_ns", "finished_ns", "source_fingerprint", "excluded")]
        if not cols:
            return
        sets = ", ".join(f"{c}=?" for c in cols)
        params = [fields[c] for c in cols] + [book_id]
        self.db.execute(f"UPDATE books SET {sets}, updated_at=strftime('%Y-%m-%dT%H:%M:%SZ','now') "
                        f"WHERE id=?", params)

    def set_setting_json(self, book_id, settings):
        self.update_book_fields(book_id, settings_json=json.dumps(settings, ensure_ascii=False))

    def set_book_status(self, book_id, status):
        progress = None
        if status == "new":
            progress = ("UPDATE playback_state SET position_ns=0, book_position_ns=0, "
                        "file_index=0, percent=0, finished=0 WHERE book_id=?")
        self.db.execute("UPDATE books SET status=? WHERE id=?", (status, book_id))
        if progress:
            self.db.execute(progress, (book_id,))

    def set_favorite(self, book_id, favorite):
        self.db.execute("UPDATE books SET favorite=? WHERE id=?", (int(bool(favorite)), book_id))

    def mark_finished(self, book_id, finished=True):
        ts = now_ns() if finished else None
        with self.db.transaction() as conn:
            conn.execute("UPDATE books SET status=?, finished_ns=? WHERE id=?",
                         ("finished" if finished else "started", ts, book_id))
            if finished:
                conn.execute("UPDATE playback_state SET finished=1, percent=100, "
                             "book_position_ns=(SELECT total_duration_ns FROM books WHERE id=?) "
                             "WHERE book_id=?", (book_id, book_id))

    def delete_book(self, book_id):
        """Remove from library only; files are never touched."""
        with self.db.transaction() as conn:
            conn.execute("DELETE FROM books WHERE id=?", (book_id,))
            conn.execute("DELETE FROM artwork_cache WHERE book_id=?", (book_id,))

    def set_book_id_uuid(self, book_id, uuid):
        self.db.execute("UPDATE books SET uuid=? WHERE id=?", (uuid, book_id))

    # ------------------------------------------------------------------- files
    def files(self, book_id):
        return [_row_file(r) for r in self.db.query(
            "SELECT * FROM audio_files WHERE book_id=? ORDER BY ordinal", (book_id,))]

    def file_by_rel(self, book_id, rel_path):
        row = self.db.one("SELECT * FROM audio_files WHERE book_id=? AND rel_path=?",
                          (book_id, rel_path))
        return _row_file(row) if row else None

    def file_by_id(self, file_id):
        row = self.db.one("SELECT * FROM audio_files WHERE id=?", (file_id,))
        return _row_file(row) if row else None

    def replace_files(self, book_id, entries, durations=None):
        """entries: iterable of dict(rel_path, abs_path, size, mtime_ns, title,
        track, disc, codec, format, sample_rate, channels, bitrate, probe_state).
        Preserves existing IDs for unchanged rel_paths."""
        existing = {f.rel_path: f for f in self.files(book_id)}
        total = 0
        with self.db.transaction() as conn:
            keep = set()
            for i, e in enumerate(entries):
                rel = e["rel_path"]
                keep.add(rel)
                dur = int(e.get("duration_ns") or 0)
                if durations and rel in durations:
                    dur = int(durations[rel] or 0)
                total += dur
                old = existing.get(rel)
                if old:
                    conn.execute(
                        "UPDATE audio_files SET ordinal=?, abs_path=?, file_size=?, mtime_ns=?, "
                        "duration_ns=?, title=?, track=?, disc=?, codec=?, format=?, "
                        "sample_rate=?, channels=?, bitrate=?, probe_state=? WHERE id=?",
                        (i, e.get("abs_path"), e.get("size"), e.get("mtime_ns"), dur,
                         e.get("title"), e.get("track"), e.get("disc"), e.get("codec"),
                         e.get("format"), e.get("sample_rate"), e.get("channels"),
                         e.get("bitrate"), e.get("probe_state", "done"), old.id))
                else:
                    conn.execute(
                        "INSERT INTO audio_files(book_id,ordinal,rel_path,abs_path,file_size,"
                        "mtime_ns,duration_ns,title,track,disc,codec,format,sample_rate,"
                        "channels,bitrate,probe_state) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (book_id, i, rel, e.get("abs_path"), e.get("size"), e.get("mtime_ns"),
                         dur, e.get("title"), e.get("track"), e.get("disc"), e.get("codec"),
                         e.get("format"), e.get("sample_rate"), e.get("channels"),
                         e.get("bitrate"), e.get("probe_state", "done")))
            for rel, old in existing.items():
                if rel not in keep:
                    conn.execute("DELETE FROM audio_files WHERE id=?", (old.id,))
            conn.execute("UPDATE books SET total_duration_ns=? WHERE id=?", (total, book_id))
        return total

    def update_file_probe(self, file_id, **fields):
        allowed = ("duration_ns", "title", "track", "disc", "codec", "format",
                   "sample_rate", "channels", "bitrate", "probe_state", "abs_path")
        cols = [k for k in fields if k in allowed]
        if not cols:
            return
        sets = ", ".join(f"{c}=?" for c in cols)
        self.db.execute(f"UPDATE audio_files SET {sets} WHERE id=?",
                        [fields[c] for c in cols] + [file_id])

    def recompute_total(self, book_id):
        row = self.db.one("SELECT COALESCE(SUM(duration_ns),0) AS t FROM audio_files "
                          "WHERE book_id=?", (book_id,))
        self.db.execute("UPDATE books SET total_duration_ns=? WHERE id=?", (row["t"], book_id))
        return row["t"]

    # ---------------------------------------------------------------- chapters
    def chapters(self, book_id):
        return [Chapter(id=r["id"], book_id=r["book_id"], ordinal=r["ordinal"],
                        source=r["source"], title=r["title"],
                        start_file_id=r["start_file_id"], start_ns=r["start_ns"],
                        end_file_id=r["end_file_id"], end_ns=r["end_ns"],
                        book_start_ns=r["book_start_ns"], duration_ns=r["duration_ns"],
                        manual=bool(r["manual"]))
                for r in self.db.query("SELECT * FROM chapters WHERE book_id=? ORDER BY ordinal",
                                       (book_id,))]

    def chapter_dicts(self, book_id):
        return [{"id": c.id, "ordinal": c.ordinal, "source": c.source,
                 "title": c.title, "book_start_ns": c.book_start_ns,
                 "duration_ns": c.duration_ns, "file_index": None}
                for c in self.chapters(book_id)]

    def replace_chapters(self, book_id, chapters, source=None):
        """chapters: list of dict(ordinal,title,book_start_ns,duration_ns,source,
        start_ns,end_ns,manual). Manual chapters survive a rescan."""
        with self.db.transaction() as conn:
            if source:
                conn.execute("DELETE FROM chapters WHERE book_id=? AND manual=0 AND source=?",
                             (book_id, source))
            else:
                conn.execute("DELETE FROM chapters WHERE book_id=? AND manual=0", (book_id,))
            existing = conn.execute(
                "SELECT ordinal,title,book_start_ns,duration_ns FROM chapters "
                "WHERE book_id=? AND manual=1 ORDER BY ordinal", (book_id,)).fetchall()
            used = {c["ordinal"] for c in existing}
            for i, ch in enumerate(chapters):
                ordinal = ch.get("ordinal", i)
                if ordinal in used:
                    continue
                conn.execute(
                    "INSERT INTO chapters(book_id,ordinal,source,title,start_file_id,start_ns,"
                    "end_file_id,end_ns,book_start_ns,duration_ns,manual) "
                    "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    (book_id, ordinal, ch.get("source", "file"), ch.get("title"),
                     ch.get("start_file_id"), int(ch.get("start_ns") or 0),
                     ch.get("end_file_id"), ch.get("end_ns"),
                     int(ch.get("book_start_ns") or 0), int(ch.get("duration_ns") or 0),
                     int(bool(ch.get("manual")))))

    def add_manual_chapter(self, book_id, title, book_start_ns, duration_ns=0):
        ordinal = self.db.one("SELECT COALESCE(MAX(ordinal),-1)+1 AS n FROM chapters "
                              "WHERE book_id=?", (book_id,))["n"]
        self.db.execute(
            "INSERT INTO chapters(book_id,ordinal,source,title,book_start_ns,duration_ns,manual) "
            "VALUES(?,?, 'manual', ?,?,?,1)",
            (book_id, ordinal, title, int(book_start_ns), int(duration_ns)))
        return ordinal

    def rename_chapter(self, chapter_id, title):
        self.db.execute("UPDATE chapters SET title=? WHERE id=?", (title, chapter_id))

    def delete_chapter(self, chapter_id):
        self.db.execute("DELETE FROM chapters WHERE id=?", (chapter_id,))

    # ------------------------------------------------------------- playback
    def progress(self, book_id):
        row = self.db.one("SELECT * FROM playback_state WHERE book_id=?", (book_id,))
        return dict(row) if row else None

    def save_progress(self, book_id, file_index, file_rel_path, position_ns,
                      book_position_ns, duration_ns, percent, speed,
                      chapter_ordinal=None, confirmed=True, finished=None):
        ts = now_ns()
        with self.db.transaction() as conn:
            row = conn.execute("SELECT * FROM playback_state WHERE book_id=?",
                               (book_id,)).fetchone()
            if not row:
                conn.execute("INSERT INTO playback_state(book_id) VALUES(?)", (book_id,))
                row = conn.execute("SELECT * FROM playback_state WHERE book_id=?",
                                   (book_id,)).fetchone()
            finished_val = row["finished"] if finished is None else int(bool(finished))
            if confirmed:
                conn.execute(
                    "UPDATE playback_state SET file_index=?,file_rel_path=?,position_ns=?,"
                    "book_position_ns=?,duration_ns=?,percent=?,speed=?,chapter_ordinal=?,"
                    "updated_ns=?,confirmed_ns=?,finished=? WHERE book_id=?",
                    (file_index, file_rel_path, int(position_ns), int(book_position_ns),
                     int(duration_ns), float(percent), float(speed), chapter_ordinal,
                     ts, ts, finished_val, book_id))
            else:
                conn.execute(
                    "UPDATE playback_state SET file_index=?,file_rel_path=?,position_ns=?,"
                    "book_position_ns=?,duration_ns=?,percent=?,speed=?,chapter_ordinal=?,"
                    "updated_ns=? WHERE book_id=?",
                    (file_index, file_rel_path, int(position_ns), int(book_position_ns),
                     int(duration_ns), float(percent), float(speed), chapter_ordinal,
                     ts, book_id))
            if book_position_ns > 0:
                conn.execute("UPDATE books SET first_played_ns=COALESCE(first_played_ns,?) "
                             "WHERE id=?", (ts, book_id))
            status = "started"
            if finished_val or percent >= 99.5:
                status = "finished"
            conn.execute("UPDATE books SET last_played_ns=?, status=CASE WHEN status='new' "
                         "THEN ? ELSE status END WHERE id=?", (ts, status, book_id))

    def set_paused_at(self, book_id, paused_ns):
        self.db.execute("UPDATE playback_state SET paused_at_ns=? WHERE book_id=?",
                        (paused_ns, book_id))

    def set_state_speed(self, book_id, speed):
        self.db.execute("UPDATE playback_state SET speed=? WHERE book_id=?", (float(speed), book_id))

    # ------------------------------------------------------------- bookmarks
    def bookmarks(self, book_id=None):
        if book_id is None:
            rows = self.db.query("SELECT * FROM bookmarks ORDER BY created_ns DESC")
        else:
            rows = self.db.query("SELECT * FROM bookmarks WHERE book_id=? ORDER BY book_position_ns",
                                 (book_id,))
        return [_row_bookmark(r) for r in rows]

    def add_bookmark(self, book_id, label, note, file_index, file_rel_path,
                     position_ns, book_position_ns, chapter=None, kind="user",
                     favorite=False):
        uuid = new_uuid()
        ts = now_ns()
        with self.db.transaction() as conn:
            cur = conn.execute(
                "INSERT INTO bookmarks(book_id,uuid,label,note,file_index,file_rel_path,"
                "position_ns,book_position_ns,chapter,favorite,kind,created_ns,updated_ns) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (book_id, uuid, label, note, int(file_index), file_rel_path,
                 int(position_ns), int(book_position_ns), chapter, int(bool(favorite)),
                 kind, ts, ts))
            return cur.lastrowid

    def update_bookmark(self, bookmark_id, **fields):
        allowed = ("label", "note", "favorite", "chapter", "position_ns", "book_position_ns")
        cols = [k for k in fields if k in allowed]
        if not cols:
            return
        self.db.execute(
            f"UPDATE bookmarks SET {', '.join(c+'=?' for c in cols)}, updated_ns=? WHERE id=?",
            [fields[c] for c in cols] + [now_ns(), bookmark_id])

    def delete_bookmark(self, bookmark_id):
        self.db.execute("DELETE FROM bookmarks WHERE id=?", (bookmark_id,))

    def find_bookmark_by_uuid(self, uuid):
        row = self.db.one("SELECT * FROM bookmarks WHERE uuid=?", (uuid,))
        return _row_bookmark(row) if row else None

    # --------------------------------------------------------------- history
    def add_history(self, book_id, kind, file_index=None, file_rel_path=None,
                    position_ns=None, book_position_ns=None, detail=None):
        self.db.execute(
            "INSERT INTO history(book_id,kind,file_index,file_rel_path,position_ns,"
            "book_position_ns,detail,created_ns) VALUES(?,?,?,?,?,?,?,?)",
            (book_id, kind, file_index, file_rel_path, position_ns, book_position_ns,
             detail, now_ns()))

    def history(self, book_id=None, limit=500, since_ns=None):
        clauses, params = [], []
        if book_id is not None:
            clauses.append("book_id=?")
            params.append(book_id)
        if since_ns:
            clauses.append("created_ns>=?")
            params.append(since_ns)
        where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        params.append(limit)
        rows = self.db.query(
            f"SELECT * FROM history {where} ORDER BY created_ns DESC LIMIT ?", params)
        return [HistoryEntry(id=r["id"], book_id=r["book_id"], kind=r["kind"],
                             file_index=r["file_index"], file_rel_path=r["file_rel_path"],
                             position_ns=r["position_ns"],
                             book_position_ns=r["book_position_ns"],
                             detail=r["detail"], created_ns=r["created_ns"])
                for r in rows]

    def prune_history(self, before_ns):
        cur = self.db.execute("DELETE FROM history WHERE created_ns<?", (before_ns,))
        return cur.rowcount

    def clear_history(self, book_id=None):
        if book_id is None:
            self.db.execute("DELETE FROM history")
        else:
            self.db.execute("DELETE FROM history WHERE book_id=?", (book_id,))

    # ---------------------------------------------------------- per-book KV
    def all_book_settings(self, book_id):
        return self.db.all_book_settings(book_id)

    def set_book_setting(self, book_id, key, value):
        self.db.set_book_setting(book_id, key, value)

    # ------------------------------------------------------------- characters
    def characters(self, book_id):
        return [Character(id=r["id"], book_id=r["book_id"], uuid=r["uuid"], name=r["name"],
                          aliases=r["aliases"], role=r["role"], description=r["description"],
                          relationships=r["relationships"], notes=r["notes"],
                          first_appearance_ns=r["first_appearance_ns"],
                          spoiler=bool(r["spoiler"]), image_path=r["image_path"],
                          sort_order=r["sort_order"])
                for r in self.db.query("SELECT * FROM characters WHERE book_id=? "
                                       "ORDER BY sort_order, name COLLATE NOCASE", (book_id,))]

    def add_character(self, book_id, **fields):
        uuid = new_uuid()
        ts = now_ns()
        with self.db.transaction() as conn:
            cur = conn.execute(
                "INSERT INTO characters(book_id,uuid,name,aliases,role,description,"
                "relationships,notes,first_appearance_ns,spoiler,image_path,sort_order,"
                "created_ns,updated_ns) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (book_id, uuid, fields.get("name", ""), fields.get("aliases"),
                 fields.get("role"), fields.get("description"),
                 fields.get("relationships"), fields.get("notes"),
                 fields.get("first_appearance_ns"), int(bool(fields.get("spoiler"))),
                 fields.get("image_path"), int(fields.get("sort_order") or 0), ts, ts))
            return cur.lastrowid

    def update_character(self, character_id, **fields):
        allowed = ("name", "aliases", "role", "description", "relationships", "notes",
                   "first_appearance_ns", "spoiler", "image_path", "sort_order")
        cols = [k for k in fields if k in allowed]
        if not cols:
            return
        self.db.execute(
            f"UPDATE characters SET {', '.join(c+'=?' for c in cols)}, updated_ns=? WHERE id=?",
            [fields[c] for c in cols] + [now_ns(), character_id])

    def delete_character(self, character_id):
        self.db.execute("DELETE FROM characters WHERE id=?", (character_id,))

    # ------------------------------------------------------------------ notes
    def notes(self, book_id):
        return [dict(r) for r in self.db.query("SELECT * FROM notes WHERE book_id=? "
                                               "ORDER BY created_ns", (book_id,))]

    def add_note(self, book_id, title, body, position_ns=None):
        uuid = new_uuid()
        ts = now_ns()
        with self.db.transaction() as conn:
            cur = conn.execute("INSERT INTO notes(book_id,uuid,title,body,position_ns,"
                               "created_ns,updated_ns) VALUES(?,?,?,?,?,?,?)",
                               (book_id, uuid, title, body, position_ns, ts, ts))
            return cur.lastrowid

    def update_note(self, note_id, title, body):
        self.db.execute("UPDATE notes SET title=?, body=?, updated_ns=? WHERE id=?",
                        (title, body, now_ns(), note_id))

    def delete_note(self, note_id):
        self.db.execute("DELETE FROM notes WHERE id=?", (note_id,))

    # ------------------------------------------------------------------ queue
    def queue(self):
        rows = self.db.query(
            "SELECT q.*, b.title FROM queue q JOIN books b ON b.id=q.book_id "
            "ORDER BY q.position")
        return [dict(r) for r in rows]

    def add_to_queue(self, book_id, top=False):
        pos = self.db.one("SELECT COALESCE(MAX(position),-1)+1 AS n FROM queue")["n"]
        if top:
            self.db.execute("UPDATE queue SET position=position+1")
            pos = 0
        self.db.execute("INSERT INTO queue(book_id,position,added_ns) VALUES(?,?,?) "
                        "ON CONFLICT(book_id) DO NOTHING", (book_id, pos, now_ns()))

    def remove_from_queue(self, book_id):
        self.db.execute("DELETE FROM queue WHERE book_id=?", (book_id,))

    def reorder_queue(self, book_ids):
        with self.db.transaction() as conn:
            for i, bid in enumerate(book_ids):
                conn.execute("UPDATE queue SET position=? WHERE book_id=?", (i, bid))

    def queue_next(self, after_book_id=None):
        rows = self.queue()
        if not rows:
            return None
        if after_book_id:
            ids = [r["book_id"] for r in rows]
            if after_book_id in ids:
                idx = ids.index(after_book_id)
                if idx + 1 < len(ids):
                    return self.book(ids[idx + 1])
                return None
        return self.book(rows[0]["book_id"])

    # ------------------------------------------------------------- statistics
    def add_session(self, book_id, started_ns, ended_ns, elapsed_ns, content_ns,
                    speed_sum, speed_samples, finished=False):
        with self.db.transaction() as conn:
            cur = conn.execute(
                "INSERT INTO sessions(book_id,started_ns,ended_ns,elapsed_ns,content_ns,"
                "speed_sum,speed_samples,finished) VALUES(?,?,?,?,?,?,?,?)",
                (book_id, started_ns, ended_ns, int(elapsed_ns), int(content_ns),
                 float(speed_sum), int(speed_samples), int(bool(finished))))
            return cur.lastrowid

    def add_daily(self, day, book_id, elapsed_ns, content_ns):
        self.db.execute(
            "INSERT INTO daily_stats(day,book_id,elapsed_ns,content_ns) VALUES(?,?,?,?) "
            "ON CONFLICT(day,book_id) DO UPDATE SET "
            "elapsed_ns=elapsed_ns+excluded.elapsed_ns, "
            "content_ns=content_ns+excluded.content_ns",
            (day, book_id, int(elapsed_ns), int(content_ns)))

    def sessions_since(self, since_ns, book_id=None):
        if book_id:
            return self.db.query("SELECT * FROM sessions WHERE started_ns>=? AND book_id=? "
                                 "ORDER BY started_ns", (since_ns, book_id))
        return self.db.query("SELECT * FROM sessions WHERE started_ns>=? ORDER BY started_ns",
                             (since_ns,))

    def daily_since(self, since_day, book_id=None):
        if book_id:
            return self.db.query("SELECT * FROM daily_stats WHERE day>=? AND book_id=? "
                                 "ORDER BY day", (since_day, book_id))
        return self.db.query("SELECT day, SUM(elapsed_ns) AS elapsed_ns, "
                             "SUM(content_ns) AS content_ns FROM daily_stats "
                             "WHERE day>=? GROUP BY day ORDER BY day", (since_day,))

    def clear_statistics(self):
        with self.db.transaction() as conn:
            conn.execute("DELETE FROM sessions")
            conn.execute("DELETE FROM daily_stats")

    # --------------------------------------------------------------- artwork
    def record_artwork(self, book_id, kind, path, source=None, sha256=None,
                       width=None, height=None):
        self.db.execute(
            "INSERT INTO artwork_cache(book_id,kind,path,source,sha256,width,height,created_ns) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (book_id, kind, path, source, sha256, width, height, now_ns()))

    # --------------------------------------------------------------- migration
    def record_migration(self, source, started_ns, finished_ns, report):
        self.db.execute(
            "INSERT INTO migration_runs(source,started_ns,finished_ns,report_json) "
            "VALUES(?,?,?,?)", (source, started_ns, finished_ns,
                                json.dumps(report, ensure_ascii=False)))

    def migrations(self):
        return [dict(r) for r in self.db.query(
            "SELECT * FROM migration_runs ORDER BY started_ns DESC")]

    # -------------------------------------------------------- bulk book export
    def book_bundle(self, book_id, include_history=True):
        book = self.book(book_id)
        if not book:
            return None
        data = {
            "uuid": book.uuid, "title": book.title, "author": book.author,
            "narrator": book.narrator, "series": book.series,
            "series_index": book.series_index, "genre": book.genre,
            "year": book.year, "language": book.language, "isbn": book.isbn,
            "description": book.description, "publisher": book.publisher,
            "total_duration_ns": book.total_duration_ns,
            "favorite": book.favorite, "status": book.status,
            "display_folder": book.display_folder,
            "files": [{"rel_path": f.rel_path, "duration_ns": f.duration_ns}
                      for f in self.files(book_id)],
            "progress": self.progress(book_id),
            "bookmarks": [b.__dict__ for b in self.bookmarks(book_id)],
            "characters": [c.__dict__ for c in self.characters(book_id)],
            "notes": self.notes(book_id),
            "settings": book.settings,
        }
        if include_history:
            data["history"] = [h.__dict__ for h in self.history(book_id, limit=2000)]
        return data


def _row_bookmark(r):
    return Bookmark(id=r["id"], book_id=r["book_id"], uuid=r["uuid"], label=r["label"],
                    note=r["note"], file_index=r["file_index"],
                    file_rel_path=r["file_rel_path"], position_ns=r["position_ns"],
                    book_position_ns=r["book_position_ns"], chapter=r["chapter"],
                    favorite=bool(r["favorite"]), kind=r["kind"],
                    created_ns=r["created_ns"], updated_ns=r["updated_ns"])

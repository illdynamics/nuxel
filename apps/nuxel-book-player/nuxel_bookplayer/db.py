"""SQLite persistence layer.

Design notes
------------
* Versioned schema via ``PRAGMA user_version`` with an ordered migration list.
* WAL journal, ``synchronous=FULL`` for durability across power loss.
* Every write is a transaction; progress updates are small single-row upserts.
* Foreign keys are enforced.  Deleting an audiobook cascades to its child rows
  but never touches the filesystem.
* Books keep a stable ``uuid`` (primary identity) plus ``folder_path`` and a
  lightweight fingerprint used for relocation reconciliation.  We never hash
  whole audio files.
"""
import json
import os
import sqlite3
import threading
import time
import uuid
from pathlib import Path

from .paths import ensure_private
from . import util

SCHEMA_VERSION = 1

_SCHEMA_V1 = [
    # ------------------------------------------------------------------ library
    """CREATE TABLE library_roots (
        id INTEGER PRIMARY KEY,
        path TEXT NOT NULL UNIQUE,
        enabled INTEGER NOT NULL DEFAULT 1,
        recursive INTEGER NOT NULL DEFAULT 1,
        hidden INTEGER NOT NULL DEFAULT 0,
        grouping TEXT NOT NULL DEFAULT 'auto',
        added_at_ns INTEGER,
        last_scan_ns INTEGER,
        last_error TEXT
    )""",
    """CREATE TABLE exclusions (
        id INTEGER PRIMARY KEY,
        pattern TEXT NOT NULL,
        kind TEXT NOT NULL DEFAULT 'subtree',
        note TEXT,
        created_ns INTEGER
    )""",
    """CREATE TABLE books (
        id INTEGER PRIMARY KEY,
        uuid TEXT NOT NULL UNIQUE,
        folder_path TEXT,
        display_folder TEXT,
        title TEXT NOT NULL,
        author TEXT,
        narrator TEXT,
        series TEXT,
        series_index TEXT,
        genre TEXT,
        year TEXT,
        language TEXT,
        isbn TEXT,
        description TEXT,
        publisher TEXT,
        grouping_mode TEXT NOT NULL DEFAULT 'auto',
        created_ns INTEGER,
        first_played_ns INTEGER,
        last_played_ns INTEGER,
        finished_ns INTEGER,
        total_duration_ns INTEGER NOT NULL DEFAULT 0,
        favorite INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'new',
        missing INTEGER NOT NULL DEFAULT 0,
        source_fingerprint TEXT,
        cover_file TEXT,
        cover_embedded_cache TEXT,
        cover_online_cache TEXT,
        metadata_source TEXT,
        settings_json TEXT NOT NULL DEFAULT '{}',
        rss_last_error TEXT,
        excluded INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
        updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
    )""",
    "CREATE INDEX idx_books_status ON books(status)",
    "CREATE INDEX idx_books_favorite ON books(favorite)",
    "CREATE INDEX idx_books_last_played ON books(last_played_ns)",
    "CREATE INDEX idx_books_author ON books(author)",
    "CREATE INDEX idx_books_folder ON books(folder_path)",
    """CREATE TABLE audio_files (
        id INTEGER PRIMARY KEY,
        book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
        ordinal INTEGER NOT NULL,
        rel_path TEXT NOT NULL,
        abs_path TEXT NOT NULL,
        file_size INTEGER,
        mtime_ns INTEGER,
        duration_ns INTEGER NOT NULL DEFAULT 0,
        title TEXT,
        track TEXT,
        disc TEXT,
        format TEXT,
        codec TEXT,
        sample_rate INTEGER,
        channels INTEGER,
        bitrate INTEGER,
        probe_state TEXT NOT NULL DEFAULT 'pending',
        UNIQUE(book_id, rel_path)
    )""",
    "CREATE INDEX idx_files_book ON audio_files(book_id, ordinal)",
    """CREATE TABLE chapters (
        id INTEGER PRIMARY KEY,
        book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
        ordinal INTEGER NOT NULL,
        source TEXT NOT NULL,
        title TEXT,
        start_file_id INTEGER,
        start_ns INTEGER NOT NULL DEFAULT 0,
        end_file_id INTEGER,
        end_ns INTEGER,
        book_start_ns INTEGER NOT NULL DEFAULT 0,
        duration_ns INTEGER NOT NULL DEFAULT 0,
        manual INTEGER NOT NULL DEFAULT 0,
        UNIQUE(book_id, ordinal)
    )""",
    "CREATE INDEX idx_chapters_book ON chapters(book_id, book_start_ns)",
    # ---------------------------------------------------------------- playback
    """CREATE TABLE playback_state (
        book_id INTEGER PRIMARY KEY REFERENCES books(id) ON DELETE CASCADE,
        file_index INTEGER NOT NULL DEFAULT 0,
        file_rel_path TEXT,
        position_ns INTEGER NOT NULL DEFAULT 0,
        book_position_ns INTEGER NOT NULL DEFAULT 0,
        chapter_ordinal INTEGER,
        duration_ns INTEGER NOT NULL DEFAULT 0,
        percent REAL NOT NULL DEFAULT 0,
        speed REAL NOT NULL DEFAULT 1.0,
        finished INTEGER NOT NULL DEFAULT 0,
        updated_ns INTEGER,
        confirmed_ns INTEGER,
        paused_at_ns INTEGER,
        last_meaningful_play_ns INTEGER
    )""",
    """CREATE TABLE settings_kv (
        namespace TEXT NOT NULL,
        key TEXT NOT NULL,
        value TEXT,
        PRIMARY KEY (namespace, key)
    )""",
    """CREATE TABLE book_settings (
        book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
        key TEXT NOT NULL,
        value TEXT,
        PRIMARY KEY (book_id, key)
    )""",
    # ---------------------------------------------------------------- bookmarks
    """CREATE TABLE bookmarks (
        id INTEGER PRIMARY KEY,
        book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
        uuid TEXT NOT NULL UNIQUE,
        label TEXT,
        note TEXT,
        file_index INTEGER NOT NULL DEFAULT 0,
        file_rel_path TEXT,
        position_ns INTEGER NOT NULL DEFAULT 0,
        book_position_ns INTEGER NOT NULL DEFAULT 0,
        chapter TEXT,
        favorite INTEGER NOT NULL DEFAULT 0,
        kind TEXT NOT NULL DEFAULT 'user',
        created_ns INTEGER,
        updated_ns INTEGER
    )""",
    "CREATE INDEX idx_bookmarks_book ON bookmarks(book_id, book_position_ns)",
    # ------------------------------------------------------------------ history
    """CREATE TABLE history (
        id INTEGER PRIMARY KEY,
        book_id INTEGER REFERENCES books(id) ON DELETE CASCADE,
        kind TEXT NOT NULL,
        file_index INTEGER,
        file_rel_path TEXT,
        position_ns INTEGER,
        book_position_ns INTEGER,
        detail TEXT,
        created_ns INTEGER
    )""",
    "CREATE INDEX idx_history_book ON history(book_id, created_ns)",
    "CREATE INDEX idx_history_created ON history(created_ns)",
    # --------------------------------------------------------------------- notes
    """CREATE TABLE characters (
        id INTEGER PRIMARY KEY,
        book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
        uuid TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL,
        aliases TEXT,
        role TEXT,
        description TEXT,
        relationships TEXT,
        notes TEXT,
        first_appearance_ns INTEGER,
        spoiler INTEGER NOT NULL DEFAULT 0,
        image_path TEXT,
        sort_order INTEGER NOT NULL DEFAULT 0,
        created_ns INTEGER,
        updated_ns INTEGER
    )""",
    "CREATE INDEX idx_characters_book ON characters(book_id, name)",
    """CREATE TABLE notes (
        id INTEGER PRIMARY KEY,
        book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
        uuid TEXT NOT NULL UNIQUE,
        title TEXT,
        body TEXT,
        position_ns INTEGER,
        created_ns INTEGER,
        updated_ns INTEGER
    )""",
    "CREATE INDEX idx_notes_book ON notes(book_id)",
    # --------------------------------------------------------------- statistics
    """CREATE TABLE sessions (
        id INTEGER PRIMARY KEY,
        book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
        started_ns INTEGER NOT NULL,
        ended_ns INTEGER,
        elapsed_ns INTEGER NOT NULL DEFAULT 0,
        content_ns INTEGER NOT NULL DEFAULT 0,
        speed_sum REAL NOT NULL DEFAULT 0,
        speed_samples INTEGER NOT NULL DEFAULT 0,
        finished INTEGER NOT NULL DEFAULT 0
    )""",
    "CREATE INDEX idx_sessions_started ON sessions(started_ns)",
    "CREATE INDEX idx_sessions_book ON sessions(book_id, started_ns)",
    """CREATE TABLE daily_stats (
        day TEXT NOT NULL,
        book_id INTEGER REFERENCES books(id) ON DELETE CASCADE,
        elapsed_ns INTEGER NOT NULL DEFAULT 0,
        content_ns INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (day, book_id)
    )""",
    # -------------------------------------------------------------------- queue
    """CREATE TABLE queue (
        id INTEGER PRIMARY KEY,
        book_id INTEGER NOT NULL UNIQUE REFERENCES books(id) ON DELETE CASCADE,
        position INTEGER NOT NULL DEFAULT 0,
        added_ns INTEGER
    )""",
    # ---------------------------------------------------------------- migration
    """CREATE TABLE migration_runs (
        id INTEGER PRIMARY KEY,
        source TEXT NOT NULL,
        started_ns INTEGER,
        finished_ns INTEGER,
        report_json TEXT
    )""",
    """CREATE TABLE artwork_cache (
        id INTEGER PRIMARY KEY,
        book_id INTEGER REFERENCES books(id) ON DELETE CASCADE,
        kind TEXT NOT NULL,
        path TEXT NOT NULL,
        source TEXT,
        sha256 TEXT,
        width INTEGER,
        height INTEGER,
        created_ns INTEGER
    )""",
    "CREATE INDEX idx_artwork_book ON artwork_cache(book_id, kind)",
    """CREATE TABLE app_stats (
        key TEXT PRIMARY KEY,
        value TEXT
    )""",
]


def _open(path):
    conn = sqlite3.connect(str(path), timeout=30, isolation_level=None,
                           check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=FULL")
    conn.execute("PRAGMA busy_timeout=30000")
    conn.execute("PRAGMA temp_store=MEMORY")
    return conn


def _migrate(conn):
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    if version > SCHEMA_VERSION:
        raise RuntimeError(
            "database schema %d is newer than this build (%d)" % (version, SCHEMA_VERSION))
    if version == 0:
        conn.execute("BEGIN IMMEDIATE")
        try:
            for stmt in _SCHEMA_V1:
                conn.execute(stmt)
            conn.execute("PRAGMA user_version=%d" % SCHEMA_VERSION)
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise
    # future migrations append here with explicit upgrade blocks


class Database:
    """Thread-safe-ish façade; a per-thread connection is used for writes when
    called from a worker thread."""

    def __init__(self, path=None, memory=False):
        if memory:
            self.path = ":memory:"
            self._conn = sqlite3.connect(":memory:", isolation_level=None,
                                         check_same_thread=False)
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA foreign_keys=ON")
            self._migrate_direct()
        else:
            path = Path(path)
            ensure_private(path.parent)
            self.path = str(path)
            self._conn = _open(path)
            _migrate(self._conn)
        self._lock = threading.RLock()

    def _migrate_direct(self):
        for stmt in _SCHEMA_V1:
            self._conn.execute(stmt)
        self._conn.execute("PRAGMA user_version=%d" % SCHEMA_VERSION)

    # -- low level ---------------------------------------------------------
    @property
    def conn(self):
        return self._conn

    def execute(self, sql, params=()):
        with self._lock:
            return self._conn.execute(sql, params)

    def executemany(self, sql, rows):
        with self._lock:
            return self._conn.executemany(sql, rows)

    def query(self, sql, params=()):
        with self._lock:
            return self._conn.execute(sql, params).fetchall()

    def one(self, sql, params=()):
        with self._lock:
            return self._conn.execute(sql, params).fetchone()

    def transaction(self):
        return _Transaction(self)

    def checkpoint(self):
        try:
            self._conn.execute("PRAGMA wal_checkpoint(PASSIVE)")
        except sqlite3.Error:
            pass

    def integrity(self):
        try:
            rows = self._conn.execute("PRAGMA integrity_check").fetchall()
            return [r[0] for r in rows]
        except sqlite3.Error as exc:
            return ["error: %s" % exc]

    def backup_to(self, destination):
        dest = Path(destination)
        ensure_private(dest.parent)
        tmp = dest.with_suffix(dest.suffix + ".tmp")
        out = sqlite3.connect(str(tmp))
        with self._lock:
            self._conn.backup(out)
        out.close()
        os.replace(tmp, dest)
        return dest

    def close(self):
        with self._lock:
            try:
                self._conn.execute("PRAGMA optimize")
            except sqlite3.Error:
                pass
            self._conn.close()

    # -- settings kv -------------------------------------------------------
    def get_setting(self, namespace, key, default=None):
        row = self.one("SELECT value FROM settings_kv WHERE namespace=? AND key=?",
                       (namespace, key))
        if not row:
            return default
        try:
            return json.loads(row["value"])
        except (ValueError, TypeError):
            return default

    def set_setting(self, namespace, key, value):
        with self._lock:
            self._conn.execute(
                "INSERT INTO settings_kv(namespace,key,value) VALUES(?,?,?) "
                "ON CONFLICT(namespace,key) DO UPDATE SET value=excluded.value",
                (namespace, key, json.dumps(value, ensure_ascii=False)))

    def all_settings(self, namespace):
        out = {}
        for row in self.query("SELECT key,value FROM settings_kv WHERE namespace=?",
                              (namespace,)):
            try:
                out[row["key"]] = json.loads(row["value"])
            except (ValueError, TypeError):
                out[row["key"]] = None
        return out

    def book_setting(self, book_id, key, default=None):
        row = self.one("SELECT value FROM book_settings WHERE book_id=? AND key=?",
                       (book_id, key))
        if not row:
            return default
        try:
            return json.loads(row["value"])
        except (ValueError, TypeError):
            return default

    def set_book_setting(self, book_id, key, value):
        with self._lock:
            self._conn.execute(
                "INSERT INTO book_settings(book_id,key,value) VALUES(?,?,?) "
                "ON CONFLICT(book_id,key) DO UPDATE SET value=excluded.value",
                (book_id, key, json.dumps(value, ensure_ascii=False)))

    def all_book_settings(self, book_id):
        out = {}
        for row in self.query("SELECT key,value FROM book_settings WHERE book_id=?",
                              (book_id,)):
            try:
                out[row["key"]] = json.loads(row["value"])
            except (ValueError, TypeError):
                out[row["key"]] = None
        return out

    def app_stat(self, key, default=None):
        row = self.one("SELECT value FROM app_stats WHERE key=?", (key,))
        if not row:
            return default
        try:
            return json.loads(row["value"])
        except (ValueError, TypeError):
            return default

    def set_app_stat(self, key, value):
        self.execute("INSERT INTO app_stats(key,value) VALUES(?,?) "
                     "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                     (key, json.dumps(value, ensure_ascii=False)))


class _Transaction:
    def __init__(self, db):
        self.db = db

    def __enter__(self):
        self.db._lock.acquire()
        self.db._conn.execute("BEGIN IMMEDIATE")
        return self.db._conn

    def __exit__(self, exc_type, exc, tb):
        try:
            if exc_type is None:
                self.db._conn.execute("COMMIT")
            else:
                self.db._conn.execute("ROLLBACK")
        finally:
            self.db._lock.release()
        return False


def new_uuid():
    return str(uuid.uuid4())

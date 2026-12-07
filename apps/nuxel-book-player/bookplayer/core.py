"""Offline folder discovery, audiobook timeline and transactional storage."""
import os
import re
import sqlite3
import time
from pathlib import Path

EXT = {".mp3", ".m4b", ".m4a", ".aac", ".ogg", ".oga", ".opus", ".flac", ".wav", ".aiff", ".aif", ".wma", ".alac", ".mka", ".mp4", ".ac3"}
DISC = re.compile(r"^(?:cd|disc|disk|part|chapter|volume)[ _.-]*\d+$", re.I)

def natural(value):
    return tuple((1, int(x)) if x.isdecimal() else (0, x.casefold())
                 for x in re.split(r"(\d+)", str(value)))

def excluded(path):
    return path.name.startswith((".", "!"))

def discover(root):
    """Do not follow directory symlinks or alter source files.
    Folders with audio are books; numbered disc folders are grouped.
    """
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Select an audiobook directory")
    groups = {}
    errors = []
    for directory, dirs, names in os.walk(root, followlinks=False, onerror=errors.append):
        folder = Path(directory)
        dirs[:] = sorted((d for d in dirs if not excluded(Path(d))
                          and not (folder / d).is_symlink()), key=natural)
        tracks = [folder / n for n in names
                  if not excluded(Path(n)) and Path(n).suffix.lower() in EXT
                  and not (folder / n).is_symlink() and (folder / n).is_file()]
        if not tracks:
            continue
        book = folder
        while book != root and DISC.fullmatch(book.name):
            book = book.parent
        groups.setdefault(book, []).extend(tracks)
    if errors:
        raise OSError("Some folders are inaccessible; scan not applied: " + str(errors[0]))
    return [(str(p), sorted((str(x) for x in tracks),
                            key=lambda x: natural(Path(x).relative_to(p))))
            for p, tracks in sorted(groups.items(), key=lambda item: natural(item[0]))]

def locate(durations, position):
    """Resolve a whole-book nanosecond timestamp. Unknown durations are errors."""
    if not durations or any(d <= 0 for d in durations):
        raise ValueError("Complete duration information required")
    position = min(max(0, int(position)), sum(durations) - 1)
    for i, duration in enumerate(durations):
        if position < duration:
            return i, position
        position -= duration
    raise AssertionError("unreachable")

def rewind_seconds(elapsed):
    if elapsed < 10: return 0
    if elapsed < 60: return 3
    if elapsed < 600: return 10
    if elapsed < 3600: return 20
    return 30

def clock(ns):
    s = max(0, int(ns) // 1_000_000_000)
    return f"{s//3600:d}:{s//60%60:02d}:{s%60:02d}"

def data_path():
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home()/".local/share") / "nuxel-bookplayer"

class Store:
    def __init__(self, path=None):
        path = Path(path) if path is not None else data_path() / "library.sqlite3"
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        version = self.db.execute("PRAGMA user_version").fetchone()[0]
        if version > 1:
            self.db.close()
            raise ValueError("Database is from a newer version")
        if version == 0:
            self.db.executescript("""
            BEGIN;
            CREATE TABLE roots(path TEXT PRIMARY KEY);
            CREATE TABLE books(id INTEGER PRIMARY KEY, path TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL, root TEXT NOT NULL REFERENCES roots(path),
                favorite INTEGER NOT NULL DEFAULT 0, finished INTEGER NOT NULL DEFAULT 0,
                file TEXT, position INTEGER NOT NULL DEFAULT 0, speed REAL NOT NULL DEFAULT 1,
                updated REAL NOT NULL DEFAULT 0);
            CREATE TABLE tracks(book INTEGER REFERENCES books(id) ON DELETE CASCADE,
                path TEXT NOT NULL, ordinal INTEGER NOT NULL, duration INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY(book,path));
            CREATE TABLE bookmarks(id INTEGER PRIMARY KEY, book INTEGER NOT NULL REFERENCES books(id),
                file TEXT NOT NULL, position INTEGER NOT NULL, name TEXT NOT NULL, created REAL NOT NULL);
            CREATE TABLE history(id INTEGER PRIMARY KEY, book INTEGER NOT NULL REFERENCES books(id),
                file TEXT NOT NULL, position INTEGER NOT NULL, event TEXT NOT NULL, created REAL NOT NULL);
            CREATE TABLE notes(id INTEGER PRIMARY KEY, book INTEGER NOT NULL REFERENCES books(id),
                kind TEXT NOT NULL, name TEXT NOT NULL, body TEXT NOT NULL);
            CREATE INDEX track_order ON tracks(book,ordinal);
            CREATE INDEX history_book ON history(book,created);
            PRAGMA user_version=1;
            COMMIT;
            """)
    def roots(self):
        return [r[0] for r in self.db.execute("SELECT path FROM roots ORDER BY path")]
    def apply_scan(self, root, groups):
        root = str(Path(root).resolve())
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO roots VALUES (?)", (root,))
            for folder, tracks in groups:
                self.db.execute("INSERT OR IGNORE INTO books(path,title,root) VALUES (?,?,?)",
                                (folder, Path(folder).name, root))
                book = self.db.execute("SELECT id FROM books WHERE path=?", (folder,)).fetchone()[0]
                previous = {r["path"]:r["duration"] for r in self.tracks(book)}
                self.db.execute("DELETE FROM tracks WHERE book=?", (book,))
                self.db.executemany("INSERT INTO tracks VALUES (?,?,?,?)",
                                    [(book, p, i, previous.get(p,0)) for i,p in enumerate(tracks)])
            # Missing books are retained, including progress; never erase on unmount.
    def books(self):
        return list(self.db.execute("SELECT * FROM books ORDER BY updated DESC,title COLLATE NOCASE"))
    def get(self, book):
        return self.db.execute("SELECT * FROM books WHERE id=?", (book,)).fetchone()
    def tracks(self, book):
        return list(self.db.execute("SELECT * FROM tracks WHERE book=? ORDER BY ordinal", (book,)))
    def durations(self, book, values):
        with self.db:
            self.db.executemany("UPDATE tracks SET duration=? WHERE book=? AND path=?",
                                [(d,book,p) for p,d in values if d > 0])
    def save(self, book, file, pos, speed, finished=False):
        if pos < 0: raise ValueError("negative position")
        with self.db:
            self.db.execute("UPDATE books SET file=?,position=?,speed=?,finished=?,updated=? WHERE id=?",
                            (file,int(pos),float(speed),int(finished),time.time(),book))
    def event(self, book, file, pos, event):
        with self.db:
            self.db.execute("INSERT INTO history(book,file,position,event,created) VALUES (?,?,?,?,?)",
                            (book,file,int(pos),event,time.time()))
    def bookmark(self, book, file, pos, name):
        with self.db:
            self.db.execute("INSERT INTO bookmarks(book,file,position,name,created) VALUES (?,?,?,?,?)",
                            (book,file,int(pos),name,time.time()))
    def entries(self, book, kind):
        if kind == "bookmarks":
            return list(self.db.execute("SELECT * FROM bookmarks WHERE book=? ORDER BY created DESC",(book,)))
        if kind == "history":
            return list(self.db.execute("SELECT * FROM history WHERE book=? ORDER BY created DESC LIMIT 200",(book,)))
        raise ValueError("unknown entry type")
    def close(self):
        self.db.close()

"""Offline R7 data. No Home bridge, cloud account or system address book."""
import os
from pathlib import Path
import sqlite3
import stat
from urllib.parse import urlsplit

APPS = {
    "Calculator": "accessories-calculator",
    "Notes": "accessories-text-editor",
    "Contacts": "x-office-address-book",
    "Files": "system-file-manager",
    "Settings": "preferences-system",
    "Browser": "web-browser",
}


class Records:
    def __init__(self, directory, kind):
        if kind not in ("Notes", "Contacts"):
            raise ValueError("Unknown record type")
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.db = sqlite3.connect(directory / (kind.lower() + ".sqlite3"), timeout=1)
        self.db.execute("""CREATE TABLE IF NOT EXISTS records
                         (id INTEGER PRIMARY KEY, title TEXT NOT NULL, body TEXT NOT NULL)""")

    def search(self, query):
        match = query.casefold()
        for key, title, body in self.db.execute(
                "SELECT id, title, body FROM records ORDER BY title COLLATE NOCASE, id"):
            if match in title.casefold() or match in body.casefold():
                yield key, title

    def read(self, key):
        return self.db.execute("SELECT title, body FROM records WHERE id=?", (key,)).fetchone()

    def save(self, key, title, body):
        title = title.strip()
        if not title:
            raise ValueError("Enter a name or title.")
        if len(body) > 65536:
            raise ValueError("Use at most 65,536 characters.")
        with self.db:
            if key is None:
                return self.db.execute("INSERT INTO records(title,body) VALUES (?,?)",
                                       (title, body)).lastrowid
            if not self.db.execute("UPDATE records SET title=?, body=? WHERE id=?",
                                   (title, body, key)).rowcount:
                raise ValueError("Record missing. Go back and reopen.")
            return key

    def delete(self, key):
        with self.db:
            self.db.execute("DELETE FROM records WHERE id=?", (key,))


def entries(folder):
    with os.scandir(folder) as listing:
        return sorted(((not item.is_dir(follow_symlinks=False), item.name)
                       for item in listing if not item.name.startswith(".")
                       and (item.is_dir(follow_symlinks=False) or item.is_file(follow_symlinks=False))),
                      key=lambda pair: (pair[0], pair[1].casefold()))


def preview(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("Select a regular file.")
        raw = stream.read(65537)
    if len(raw) > 65536 or b"\0" in raw:
        raise ValueError("Preview supports UTF-8 text up to 64 KiB.")
    return raw.decode("utf-8")


def https(uri):
    try:
        parts = urlsplit(uri)
        return bool(parts.scheme == "https" and parts.hostname and parts.username is None
                    and not any(c.isspace() or c == chr(92) for c in uri)
                    and (parts.port is None or parts.port > 0))
    except ValueError:
        return False

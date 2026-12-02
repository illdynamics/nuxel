import os, random, sqlite3, tempfile
from contextlib import contextmanager
from pathlib import Path, PureWindowsPath
from urllib.parse import urlparse, unquote
import re

EXTENSIONS = {".mp3",".flac",".ogg",".oga",".opus",".wav",".m4a",".aac",".aiff",".aif",".wma",".ape",".mp4",".mka",".wv",".mp2"}
def path_value(value, windows=False):
    """Decode local paths and file URIs without mistaking drive letters for schemes.

    Remote URI schemes and file:// servers are intentionally not supported.
    Raw Windows UNC/device paths are rejected by the same local-only policy.
    """
    value = os.fspath(value)
    if not isinstance(value, str):
        raise ValueError("Expected a text path")
    if windows:
        if value.startswith(("\\\\", "//")):
            raise ValueError("Network/device paths are not enabled")
        if re.match(r"^[A-Za-z]:", value):
            if not PureWindowsPath(value).is_absolute():
                raise ValueError("Drive-relative paths are ambiguous")
            return value
    p = urlparse(value)
    if p.scheme.lower() == "file" and p.netloc.lower() in ("", "localhost"):
        if p.query or p.fragment:
            raise ValueError("Unexpected query or fragment in file URI")
        decoded = unquote(p.path)
        if windows:
            if re.match(r"^/[A-Za-z]:/", decoded):
                decoded = decoded[1:]
            if not PureWindowsPath(decoded).is_absolute() or decoded.startswith(("\\\\", "//")):
                raise ValueError("Expected a local absolute Windows file URI")
        return decoded
    if not p.scheme:
        return value
    raise ValueError("Only local audio is enabled in this release")
def local_path(value):
    return Path(path_value(value, os.name == 'nt')).expanduser()
def uri(value):
    return local_path(value).resolve().as_uri()
def label(value):
    return local_path(value).stem
def playlist_read(path):
    path = Path(path)
    out = []
    for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#"): continue
        try:
            p = local_path(line)
            if not p.is_absolute(): p = path.parent / p
            if p.is_file(): out.append(p.resolve().as_uri())
        except (ValueError, OSError): continue
    return out
def playlist_write(path, tracks):
    atomic_write(Path(path), "#EXTM3U\n" + "".join(t + "\n" for t in tracks))
def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=".amp-")
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f: f.write(data)
        os.replace(name,path)
    finally:
        if os.path.exists(name): os.unlink(name)
def scan(folder):
    for root, dirs, files in os.walk(folder, followlinks=False):
        for name in sorted(files):
            p = Path(root)/name
            if p.suffix.lower() in EXTENSIONS and p.is_file() and not p.is_symlink():
                yield p.resolve().as_uri()
class Queue:
    def __init__(self):
        self.items=[]; self.index=-1; self.shuffle=False; self.repeat="None"; self.history=[]
    @property
    def current(self):
        return self.items[self.index] if 0 <= self.index < len(self.items) else None
    def choose(self,i):
        if not 0 <= i < len(self.items): return None
        if self.index >= 0 and self.index != i: self.history.append(self.index)
        self.index=i
        return self.current
    def next(self, eos=False):
        if not self.items: return None
        if eos and self.repeat=="Track" and self.current: return self.current
        if self.shuffle and len(self.items)>1:
            return self.choose(random.choice([i for i in range(len(self.items)) if i!=self.index]))
        if self.index+1<len(self.items): return self.choose(self.index+1)
        if self.repeat=="Playlist": return self.choose(0)
        return None
    def previous(self):
        if not self.items: return None
        if self.shuffle and self.history:
            self.index=self.history.pop(); return self.current
        return self.choose(max(0,self.index-1))
    def remove(self,i):
        if not 0 <= i < len(self.items): return
        self.items.pop(i); self.history.clear()
        if i<self.index: self.index-=1
        elif i==self.index: self.index=-1
class Library:
    @contextmanager
    def connect(self):
        db=sqlite3.connect(self.path,timeout=10)
        try:
            with db:yield db
        finally:db.close()
    def __init__(self,path):
        self.path=path
        with self.connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("CREATE TABLE IF NOT EXISTS track(uri TEXT PRIMARY KEY, title TEXT NOT NULL, artist TEXT DEFAULT '', album TEXT DEFAULT '', duration INTEGER DEFAULT 0)")
            db.execute("CREATE TABLE IF NOT EXISTS scan_stamp(uri TEXT PRIMARY KEY, mtime_ns INTEGER, size INTEGER)")
            try:
                existing=db.execute("SELECT 1 FROM sqlite_master WHERE name='track_fts'").fetchone()
                db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS track_fts USING fts5(title,artist,album,content='track',content_rowid='rowid',tokenize='unicode61')")
                db.executescript("""
                    CREATE TRIGGER IF NOT EXISTS track_ai AFTER INSERT ON track BEGIN
                    INSERT INTO track_fts(rowid,title,artist,album) VALUES(new.rowid,new.title,new.artist,new.album); END;
                    CREATE TRIGGER IF NOT EXISTS track_ad AFTER DELETE ON track BEGIN
                    INSERT INTO track_fts(track_fts,rowid,title,artist,album) VALUES('delete',old.rowid,old.title,old.artist,old.album); END;
                    CREATE TRIGGER IF NOT EXISTS track_au AFTER UPDATE ON track BEGIN
                    INSERT INTO track_fts(track_fts,rowid,title,artist,album) VALUES('delete',old.rowid,old.title,old.artist,old.album);
                    INSERT INTO track_fts(rowid,title,artist,album) VALUES(new.rowid,new.title,new.artist,new.album); END;
                """)
                if not existing:db.execute("INSERT INTO track_fts(track_fts) VALUES('rebuild')")
                self.fts=True
            except sqlite3.OperationalError:
                self.fts=False
    def add(self,tracks):
        with self.connect() as db:
            db.executemany("INSERT OR IGNORE INTO track(uri,title) VALUES(?,?)",((u,label(u)) for u in tracks))
    def metadata(self,u,t,a,album,d):
        with self.connect() as db:
            db.execute("INSERT INTO track VALUES(?,?,?,?,?) ON CONFLICT(uri) DO UPDATE SET title=excluded.title,artist=excluded.artist,album=excluded.album,duration=excluded.duration",(u,t,a,album,d))
    def scan_stamp(self,u):
        with self.connect() as db:return db.execute("SELECT mtime_ns,size FROM scan_stamp WHERE uri=?",(u,)).fetchone()
    def set_scan_stamp(self,u,stamp):
        with self.connect() as db:db.execute("INSERT OR REPLACE INTO scan_stamp VALUES(?,?,?)",(u,*stamp))
    def details(self,tracks):
        result={}
        with self.connect() as db:
            for i in range(0,len(tracks),500):
                part=tracks[i:i+500]
                if part:
                    sql="SELECT uri,title,artist,duration FROM track WHERE uri IN ("+",".join("?" for _ in part)+")"
                    result.update({u:(t,a,d) for u,t,a,d in db.execute(sql,part)})
        return result
    def search(self,text="",limit=1000):
        with self.connect() as db:
            if self.fts and text.strip():
                # Treat user text as literal prefix tokens, never as FTS syntax.
                query=" AND ".join('"'+x.replace('"','""')+'"*' for x in text.split())
                try:
                    return db.execute("SELECT t.uri,t.title,t.artist,t.album,t.duration FROM track_fts JOIN track t ON t.rowid=track_fts.rowid WHERE track_fts MATCH ? ORDER BY rank LIMIT ?",(query,limit)).fetchall()
                except sqlite3.OperationalError:pass
            return db.execute("SELECT uri,title,artist,album,duration FROM track WHERE instr(lower(title||' '||artist||' '||album),lower(?))>0 OR ?='' ORDER BY lower(title) LIMIT ?",(text,text,limit)).fetchall()

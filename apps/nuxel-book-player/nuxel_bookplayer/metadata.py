"""Metadata extraction and cover artwork discovery.

Uses GStreamer's Discoverer (tag read only, no decode of full files) when
available.  Every function degrades gracefully when GStreamer/GDK-Pixbuf are
missing so that library indexing works on headless hosts.
"""
import os
import re
import threading
from dataclasses import dataclass, field
from pathlib import Path

from .constants import ARTWORK_FILENAMES
from .util import natural_key

GST_NS = 1_000_000_000

_gst_lock = threading.Lock()
_gst_ready = False
_discoverer = None


def _ensure_gst():
    global _gst_ready, _discoverer
    if _gst_ready:
        return True
    with _gst_lock:
        if _gst_ready:
            return True
        try:
            import gi
            gi.require_version("Gst", "1.0")
            gi.require_version("GstPbutils", "1.0")
            from gi.repository import Gst, GstPbutils
            if not Gst.is_initialized():
                Gst.init(None)
            # 30 s timeout: tag reading of large chaptered M4B must not hang.
            _discoverer = GstPbutils.Discoverer.new(30 * GST_NS)
            _discoverer.set_property("timeout", 30 * GST_NS)
            _gst_ready = True
        except Exception:
            _gst_ready = False
    return _gst_ready


@dataclass
class ChapterInfo:
    title: str
    start_ns: int
    end_ns: int | None


@dataclass
class FileMetadata:
    duration_ns: int = 0
    title: str | None = None
    artist: str | None = None
    album: str | None = None
    album_artist: str | None = None
    narrator: str | None = None
    genre: str | None = None
    year: str | None = None
    track: str | None = None
    disc: str | None = None
    codec: str | None = None
    format: str | None = None
    sample_rate: int | None = None
    channels: int | None = None
    bitrate: int | None = None
    has_artwork: bool = False
    artwork: bytes | None = None
    artwork_mime: str | None = None
    chapters: list = field(default_factory=list)
    ok: bool = False
    error: str | None = None


_TAG_KEYS = {
    "title": "title", "artist": "artist", "album": "album",
    "album-artist": "album_artist", "albumartist": "album_artist",
    "performer": "narrator", "composer": "narrator",
    "genre": "genre", "date": "year", "datetime": "year",
    "track-number": "track", "tracknumber": "track",
    "disc-number": "disc", "discnumber": "disc",
    "comment": "comment", "organization": "publisher",
}


def probe_file(path, want_artwork=False) -> FileMetadata:
    meta = FileMetadata()
    if not _ensure_gst():
        meta.error = "GStreamer discovery unavailable"
        return _probe_basic(path, meta)
    from gi.repository import Gst, GstPbutils
    uri = Path(path).resolve().as_uri()
    try:
        info = _discoverer.discover_uri(uri)
    except Exception as exc:  # GLib.Error or GLib.Error-based
        meta.error = str(exc)
        return meta
    if info is None:
        meta.error = "unreadable media"
        return meta
    res = info.get_result()
    if res == GstPbutils.DiscovererResult.URI_INVALID:
        meta.error = "invalid file URI"
        return meta
    duration = info.get_duration()
    if duration and duration != Gst.CLOCK_TIME_NONE and duration > 0:
        meta.duration_ns = int(duration)
    stream_info = info.get_audio_streams()
    if stream_info:
        s = stream_info[0]
        meta.codec = _safe(s, "get_codec")
        meta.sample_rate = _safe(s, "get_sample_rate")
        meta.channels = _safe(s, "get_channels")
        meta.bitrate = _safe(s, "get_bitrate")
        caps = s.get_caps()
        if caps and caps.get_size() > 0:
            st0 = caps.get_structure(0)
            if st0:
                meta.format = st0.get_name()
    tags = info.get_tags()
    if tags:
        _read_tags(tags, meta)
        if want_artwork:
            sample = None
            try:
                for i in range(tags.get_tag_size("image")):
                    value = tags.get_value_index("image", i)
                    target = value.get_buffer()
                    if target is not None:
                        sample = target
            except Exception:
                sample = None
            buf = _sample_bytes(sample)
            if buf:
                meta.artwork = buf
                meta.artwork_mime = _sniff_image(buf)
                meta.has_artwork = True
    # TOC chapters (M4B/ID3 chapters surface as a TOC on the container)
    try:
        toc = info.get_toc()
        if toc:
            for e in toc.get_entries():
                s_ns = e.get_start()
                d_ns = e.get_duration()
                tags_e = e.get_tags()
                title = None
                if tags_e:
                    from gi.repository import Gst
                    if tags_e.get_string(Gst.TAG_TITLE).success:
                        title = tags_e.get_string(Gst.TAG_TITLE).get_string()
                meta.chapters.append(ChapterInfo(
                    title=title, start_ns=int(s_ns or 0),
                    end_ns=int(s_ns + d_ns) if d_ns else None))
    except Exception:
        pass
    meta.ok = True
    del info
    return meta


def _safe(obj, name):
    fn = getattr(obj, name, None)
    if fn is None:
        return None
    try:
        return fn()
    except Exception:
        return None


def _tag_is_string(tags, key):
    """True when the tag's stored value is a string (or list of strings).

    ``Gst.TagList.get_string()`` raises a GLib critical for non-string tags
    (e.g. an ID3 track number stored as uint), so guard by value type first.
    """
    if not key:
        return False
    try:
        if tags.get_tag_size(key) <= 0:
            return False
        value = tags.get_value_index(key, 0)
        return isinstance(value, str) or (hasattr(value, "__iter__")
                                          and not isinstance(value, (bytes, dict)))
    except Exception:
        return False


def _read_tags(tags, meta):
    from gi.repository import Gst
    mapping = {
        Gst.TAG_TITLE: "title", Gst.TAG_ARTIST: "artist", Gst.TAG_ALBUM: "album",
        Gst.TAG_ALBUM_ARTIST: "album_artist", Gst.TAG_PERFORMER: "narrator",
        Gst.TAG_COMPOSER: "narrator", Gst.TAG_GENRE: "genre",
        Gst.TAG_DATE: "year", Gst.TAG_DATE_TIME: "year",
        Gst.TAG_TRACK_NUMBER: "track", Gst.TAG_ALBUM_VOLUME_NUMBER: "disc",
    }
    for key, attr in mapping.items():
        # Tag storage types vary between containers (id3v2 vs. vorbiscomments
        # vs. mp4): a uint/date tag queried with get_string() raises a GLib
        # critical.  Only read string-typed values; numerics are read below.
        if not _tag_is_string(tags, key):
            continue
        try:
            ok, value = tags.get_string(key)
        except Exception:
            ok, value = (False, None)
        if ok and value:
            current = getattr(meta, attr)
            if not current:
                setattr(meta, attr, value.strip())
        # also numeric track/disc
    for key, attr in ((Gst.TAG_TRACK_NUMBER, "track"),
                      (Gst.TAG_ALBUM_VOLUME_NUMBER, "disc")):
        try:
            ok, value = tags.get_uint(key)
            if ok and not getattr(meta, attr):
                setattr(meta, attr, str(value))
        except Exception:
            pass


def _sample_bytes(sample):
    if sample is None:
        return None
    try:
        buf = sample.get_buffer()
        if buf is None:
            return None
        ok, mapinfo = buf.map(0, -1)
        if not ok:
            return None
        try:
            return bytes(mapinfo.data[0:mapinfo.size]) if hasattr(mapinfo, "data") else None
        finally:
            buf.unmap(mapinfo)
    except Exception:
        return None


def _sniff_image(data):
    if not data:
        return None
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if data.startswith(b"GIF8"):
        return "image/gif"
    return None


def sniff_image_file(path):
    try:
        with open(path, "rb") as fh:
            head = fh.read(16)
    except OSError:
        return None
    return _sniff_image(head)


def _probe_basic(path, meta):
    """Fallback when GStreamer is unavailable: size only, unknown duration."""
    try:
        os.stat(path)
        meta.ok = True
        meta.error = None
    except OSError as exc:
        meta.error = str(exc)
    return meta


def local_artwork(folder):
    """Return the first recognised local cover path inside ``folder``."""
    folder = Path(folder)
    for name in ARTWORK_FILENAMES:
        candidate = folder / name
        if candidate.is_file() and sniff_image_file(candidate):
            return str(candidate)
    try:
        images = [p for p in folder.iterdir()
                  if p.is_file() and p.suffix.casefold() in (".jpg", ".jpeg", ".png", ".webp")
                  and not p.name.startswith(".")
                  and p.stat().st_size < 25 * 1024 * 1024]
    except OSError:
        return None
    if not images:
        return None
    images.sort(key=lambda p: (natural_key(p.name)))
    for p in images:
        if "cover" in p.name.casefold() or "front" in p.name.casefold() or "art" in p.name.casefold():
            return str(p)
    return str(images[0]) if len(images) == 1 else None


def guess_title_from_folder(folder_name):
    """'Author - Title' / 'Title - Author' heuristics -> (title, author)."""
    name = folder_name.strip()
    m = re.match(r"^(.+?)\s+-\s+(.+)$", name)
    if m:
        left, right = m.group(1).strip(), m.group(2).strip()
        # two-word author heuristic: "First Last - Title"
        if re.match(r"^[A-Z][\w.'-]+(?:\s+[A-Z][\w.'-]+){1,3}$", left) and \
                len(left.split()) <= 4 and not re.search(r"\d{3,}", left):
            return right, left
        return name, None
    return name, None

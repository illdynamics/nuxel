"""Bounded album-art extraction (embedded ID3 APIC / FLAC PICTURE -> PNG/JPEG).

Only the file Nuxel Amp is currently playing is ever read, the image is size
limited, and the result is written under the player's own data directory.  The
lockscreen/Quick-Settings card only ever receives the resulting local
``file://`` URL as a *display* detail; it is never used to open, execute or
navigate anywhere.
"""
from __future__ import annotations

import hashlib
import os
import struct
from pathlib import Path

MAX_ART_BYTES = 8 * 1024 * 1024
MAX_SOURCE_READ = 32 * 1024 * 1024


def _png_ok(data):
    return data[:8] == b"\x89PNG\r\n\x1a\n"


def _jpeg_ok(data):
    return data[:3] == b"\xff\xd8\xff"


def _id3_apic(path):
    """Return (mime, bytes) for the first embedded APIC frame, or None."""
    with open(path, "rb") as f:
        head = f.read(10)
        if len(head) < 10 or head[:3] != b"ID3":
            return None
        ver = head[3]
        tag_size = ((head[6] & 0x7F) << 21) | ((head[7] & 0x7F) << 14) | \
                   ((head[8] & 0x7F) << 7) | (head[9] & 0x7F)
        if tag_size <= 0 or tag_size > MAX_SOURCE_READ:
            return None
        data = f.read(tag_size)
    if ver == 4:
        # ID3v2.4 frame sizes are synchsafe (ID3v2.3 sizes are plain ints).
        def size(b):
            return (b[0] << 21) | (b[1] << 14) | (b[2] << 7) | b[3]
    else:
        def size(b):
            return struct.unpack(">I", b)[0]
    i = 0
    while i + 10 <= len(data):
        fid = data[i:i + 4]
        if not fid.strip(b"\x00"):
            break
        fsize = size(data[i + 4:i + 8])
        body = data[i + 10:i + 10 + fsize]
        if fid == b"APIC" and len(body) > 4:
            enc = body[0]
            j = 1
            mime_end = body.find(b"\x00", j)
            if mime_end < 0:
                break
            mime = body[j:mime_end].decode("latin-1", "replace").lower()
            j = mime_end + 1
            if j >= len(body):
                break
            j += 1  # picture type
            # description, terminated by 1 or 2 NULs depending on encoding
            if enc in (1, 2):
                k = j
                while k + 1 < len(body) and not (body[k] == 0 and body[k + 1] == 0):
                    k += 2
                j = k + 2
            else:
                k = body.find(b"\x00", j)
                j = len(body) if k < 0 else k + 1
            raw = body[j:j + MAX_ART_BYTES]
            if mime in ("image/png", "image/jpeg") and len(raw) > 64:
                if (mime == "image/png" and _png_ok(raw)) or (mime == "image/jpeg" and _jpeg_ok(raw)):
                    return mime, raw
        i += 10 + fsize
    return None


def _flac_picture(path):
    """Return (mime, bytes) for a FLAC PICTURE block, or None."""
    with open(path, "rb") as f:
        if f.read(4) != b"fLaC":
            return None
        last = False
        while not last:
            hdr = f.read(4)
            if len(hdr) < 4:
                return None
            last = bool(hdr[0] & 0x80)
            btype = hdr[0] & 0x7F
            length = int.from_bytes(hdr[1:4], "big")
            if length > MAX_SOURCE_READ:
                return None
            body = f.read(length)
            if btype == 6 and len(body) > 32:
                p = 0
                ptype = int.from_bytes(body[p:p + 4], "big"); p += 4
                mlen = int.from_bytes(body[p:p + 4], "big"); p += 4
                mime = body[p:p + mlen].decode("latin-1", "replace").lower(); p += mlen
                dlen = int.from_bytes(body[p:p + 4], "big"); p += 4
                raw = body[p:dlen + p][:MAX_ART_BYTES]
                if mime in ("image/png", "image/jpeg") and len(raw) > 64:
                    if (mime == "image/png" and _png_ok(raw)) or (mime == "image/jpeg" and _jpeg_ok(raw)):
                        return mime, raw
    return None


def extract(track_path, cache_dir):
    """Extract embedded art for one local audio file.

    Returns a ``file://`` URL under ``cache_dir`` or None.  Never raises.
    """
    try:
        p = Path(track_path)
        if not p.is_file():
            return None
        suf = p.suffix.lower()
        found = None
        if suf in (".mp3", ".aac", ".m4a"):
            found = _id3_apic(p)
        elif suf == ".flac":
            found = _flac_picture(p) or _id3_apic(p)
        if not found:
            return None
        mime, raw = found
        ext = ".png" if mime == "image/png" else ".jpg"
        digest = hashlib.sha256(raw).hexdigest()[:20]
        cache = Path(cache_dir)
        cache.mkdir(parents=True, exist_ok=True)
        out = cache / ("art-" + digest + ext)
        if not out.exists():
            tmp = out.with_name("." + out.name + ".tmp")
            with open(tmp, "wb") as f:
                f.write(raw)
            os.replace(tmp, out)
        return out.as_uri()
    except (OSError, struct.error, ValueError):
        return None

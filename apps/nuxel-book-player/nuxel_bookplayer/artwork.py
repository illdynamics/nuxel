"""Cover artwork cache with prioritised source resolution and thumbnails.

Priority: custom cover > local cover file > embedded artwork > cached online
cover > bundled default.  Images are validated by magic bytes and bounded in
size.  Thumbnails are produced with GDK-Pixbuf when available (falls back to a
copied original), cached by content hash and never repeatedly re-encoded.
"""
import hashlib
import os
import shutil
from pathlib import Path

from .paths import artwork_cache_dir, thumbnail_cache_dir, ensure_private

MAX_IMAGE_BYTES = 20 * 1024 * 1024
THUMB_SIZES = (96, 192, 384, 768)

_pixbuf_ready = None
_gi_missing = object()


def _pixbuf():
    global _pixbuf_ready
    if _pixbuf_ready is not None:
        return _pixbuf_ready or None
    try:
        import gi
        gi.require_version("GdkPixbuf", "2.0")
        from gi.repository import GdkPixbuf
        _pixbuf_ready = GdkPixbuf
    except Exception:
        _pixbuf_ready = False
    return _pixbuf_ready or None


def valid_image_bytes(data):
    if not data or len(data) > MAX_IMAGE_BYTES:
        return False
    if data.startswith(b"\xff\xd8\xff"):
        return True
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return True
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return True
    if data.startswith(b"GIF8"):
        return True
    return False


def valid_image_file(path):
    try:
        if os.path.getsize(path) > MAX_IMAGE_BYTES:
            return False
        with open(path, "rb") as fh:
            return valid_image_bytes(fh.read(32))
    except OSError:
        return False


def content_hash(data):
    return hashlib.sha256(data).hexdigest()[:32]


class ArtworkCache:
    def __init__(self, root=None, thumbs=None):
        self.root = ensure_private(Path(root) if root else artwork_cache_dir())
        self.thumbs = ensure_private(Path(thumbs) if thumbs else thumbnail_cache_dir())

    def store_bytes(self, book_uuid, data, source="unknown", kind="cover", ext=".jpg"):
        if not valid_image_bytes(data):
            raise ValueError("invalid image data")
        digest = content_hash(data)
        folder = self.root / book_uuid
        ensure_private(folder)
        path = folder / f"{kind}-{digest}{ext}"
        if not path.exists():
            tmp = path.with_suffix(path.suffix + ".tmp")
            with open(tmp, "wb") as fh:
                fh.write(data)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp, path)
        return str(path), digest

    def store_file(self, book_uuid, src_path, source="local", kind="cover"):
        if not valid_image_file(src_path):
            raise ValueError("invalid or oversized image")
        data = Path(src_path).read_bytes()
        ext = Path(src_path).suffix.lower()
        if ext not in (".jpg", ".jpeg", ".png", ".webp", ".gif"):
            # decode if possible, else reject
            ext = ".jpg"
        return self.store_bytes(book_uuid, data, source=source, kind=kind, ext=ext)

    def reference_external(self, book_uuid, src_path):
        """Register a user-selected image that should stay in place; copy for
        stability (the user may move the source)."""
        return self.store_file(book_uuid, src_path, source="custom", kind="cover")

    def thumbnail(self, image_path, size=192):
        """Return cached thumbnail path (or original if pixbuf unavailable)."""
        if not image_path or not os.path.isfile(image_path):
            return None
        size = int(size)
        try:
            st = os.stat(image_path)
        except OSError:
            return None
        key = f"{content_hash(str(image_path).encode())}-{st.st_mtime_ns}-{size}"
        out = self.thumbs / f"{key}.png"
        if out.exists():
            return str(out)
        pixbuf = _pixbuf()
        if pixbuf is None:
            return image_path
        try:
            pb = pixbuf.Pixbuf.new_from_file_at_scale(image_path, size, size, True)
            tmp = out.with_suffix(".tmp.png")
            pb.savev(str(tmp), "png", [], [])
            os.replace(tmp, out)
            return str(out)
        except Exception:
            return image_path

    def prune(self, keep_days=90):
        import time
        cutoff = time.time() - keep_days * 86400
        removed = 0
        for base in (self.root, self.thumbs):
            for entry in base.rglob("*"):
                try:
                    if entry.is_file() and entry.stat().st_atime < cutoff:
                        entry.unlink()
                        removed += 1
                except OSError:
                    continue
        return removed

    def clear(self):
        removed = 0
        for base in (self.root, self.thumbs):
            for entry in list(base.iterdir()) if base.exists() else []:
                try:
                    if entry.is_dir():
                        shutil.rmtree(entry)
                    else:
                        entry.unlink()
                    removed += 1
                except OSError:
                    pass
        return removed


def default_artwork_path():
    """Bundled theme-compatible placeholder (generated once, not the app logo)."""
    path = ensure_private(thumbnail_cache_dir()) / "default-artwork.png"
    if path.exists():
        return str(path)
    data = _generate_default()
    if data:
        path.write_bytes(data)
    return str(path) if path.exists() else None


def _generate_default():
    pixbuf = _pixbuf()
    if pixbuf is None:
        return _tiny_png()
    try:
        w = h = 512
        pb = pixbuf.Pixbuf.new(pixbuf.Colorspace.RGB, True, 8, w, h)
        pb.fill(0x101A20FF)
        # cyan rounded frame drawn with simple rectangles (no cairo dependency)
        for y in range(h):
            for x in range(0, w, 1):
                edge = min(x, y, w - 1 - x, h - 1 - y)
                if edge < 8:
                    idx = (y * pb.get_rowstride()) + x * pb.get_n_channels()
                    buf = pb.get_pixels()
                    # write is slow in python; instead fill via sub-rect below
        inner = pb.new_subpixbuf(24, 24, w - 48, h - 48)
        inner.fill(0x17242BFF)
        bar = pb.new_subpixbuf(64, h // 2 - 6, w - 128, 12)
        bar.fill(0x00DFF7FF)
        tmp = thumbnail_cache_dir() / "default-artwork.tmp.png"
        pb.savev(str(tmp), "png", [], [])
        return tmp.read_bytes()
    except Exception:
        return _tiny_png()


def _tiny_png():
    # 1x1 dark pixel PNG (still a valid placeholder if pixbuf is absent)
    import base64
    return base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")

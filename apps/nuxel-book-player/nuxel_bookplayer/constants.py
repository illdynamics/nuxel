"""Audio extensions, recognised artwork names and other stable tables."""

AUDIO_EXTENSIONS = {
    ".mp3", ".m4b", ".m4a", ".mp4", ".m4p", ".aac", ".ogg", ".oga", ".opus",
    ".flac", ".wav", ".aif", ".aiff", ".wma", ".mka", ".mkv", ".ac3", ".alac",
    ".ape", ".wv", ".mpc", ".spx", ".weba",
}

# Extensions GStreamer may decode but which should be probed rather than assumed.
PROBE_EXTENSIONS = {".mp4", ".m4a", ".m4b", ".mp4a", ".mov"}

ARTWORK_FILENAMES = [
    "cover.jpg", "cover.jpeg", "cover.png", "cover.webp",
    "folder.jpg", "folder.jpeg", "folder.png",
    "front.jpg", "front.jpeg", "front.png",
    "artwork.jpg", "artwork.jpeg", "artwork.png",
    "albumart.jpg", "albumart.png", "poster.jpg", "poster.png",
    "Cover.jpg", "Cover.png", "Folder.jpg", "Folder.png",
]

ARTWORK_MIME = {
    "image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp",
    "image/gif": ".gif",
}

IMAGE_MAGIC = {
    b"\xff\xd8\xff": "image/jpeg",
    b"\x89PNG\r\n\x1a\n": "image/png",
    b"RIFF": "image/webp",  # RIFF....WEBP checked further
    b"GIF87a": "image/gif",
    b"GIF89a": "image/gif",
}

SUBTITLE_EXTENSIONS = {".srt", ".vtt", ".lrc", ".txt", ".sub", ".ass", ".ssa"}

# Administrative / statistics directories that are never audiobooks.
ADMIN_DIR_NAMES = {
    "!smart audiobook player statistics",
    "!smart audiobook player",
    "nuxel book player data",
    ".nuxel-bookplayer",
    "@eadir",
    "$recycle.bin",
    "system volume information",
    ".trash", ".trashes", ".trash-1000",
}

# Directory names that group physical media inside a single audiobook.
DISC_DIR_RE = (
    r"^(?:cd|disc|disk|dvd|part|volume|tape)[ _.\-]*(\d{1,3})$"
)

# Names that mark nested chapter folders (treated as part of the same book).
CHAPTER_DIR_RE = (
    r"^(?:chapter|chap|part|section|track|file|scene|episode|ep)[ _.\-]*(\d{1,4})$"
)

SKIP_FILE_PREFIXES = ("._", "._", "~$")
SKIP_FILE_SUFFIXES = (".part", ".tmp", ".crdownload", ".download", ".partial", ".lock")

SEEK_SHORT = 10
SEEK_LONG = 60

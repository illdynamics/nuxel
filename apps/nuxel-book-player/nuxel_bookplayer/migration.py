"""Smart AudioBook Player sidecar migration.

Honesty policy
--------------
The ``position.sabp.dat`` format used by the Android app is not publicly
documented.  Nuxel Book Player therefore only *guarantees* manual migration
(choose chapter + timestamp).  Automatic parsing is implemented for the subset
of formats that has been verified with fixtures in ``tests/fixtures`` and is
described by :data:`VERIFIED_FORMATS`.  Files are only ever opened read-only.

The importer never writes to the Android folder or its sidecars.
"""
import json
import os
import struct
from dataclasses import dataclass, field
from pathlib import Path

from .util import NS, now_ns, parse_timestamp

SABP_SIDECAR_NAMES = ("position.sabp.dat", "position.sabp", "bookmark.sabp.dat")
STATS_DIR_NAMES = ("!Smart AudioBook Player Statistics", "!Smart AudioBook Player")

# Formats verified with a real fixture.  Empty until a genuine sample file is
# supplied and documented in tests/fixtures/SABP_FIXTURES.md.
VERIFIED_FORMATS = {}


@dataclass
class MigrationItem:
    field: str
    value: object = None
    status: str = "imported"   # imported | unsupported | failed | skipped
    note: str = ""


@dataclass
class MigrationReport:
    book_folder: str
    sidecar: str | None = None
    format: str = "manual"
    items: list = field(default_factory=list)
    warnings: list = field(default_factory=list)

    def add(self, field, value=None, status="imported", note=""):
        self.items.append(MigrationItem(field, value, status, note))

    def to_dict(self):
        return {"book_folder": self.book_folder, "sidecar": self.sidecar,
                "format": self.format,
                "items": [i.__dict__ for i in self.items],
                "warnings": self.warnings}


def find_sidecar(folder):
    folder = Path(folder)
    for name in SABP_SIDECAR_NAMES:
        candidate = folder / name
        if candidate.is_file():
            return str(candidate)
    return None


def snapshot_sidecar(path):
    """Remember size/mtime so a verification step can prove we did not modify it."""
    try:
        st = os.stat(path, follow_symlinks=False)
        return {"size": st.st_size, "mtime_ns": st.st_mtime_ns}
    except OSError:
        return None


def unchanged(path, snap):
    if not snap:
        return False
    try:
        st = os.stat(path, follow_symlinks=False)
        return {"size": st.st_size, "mtime_ns": st.st_mtime_ns} == snap
    except OSError:
        return False


def inspect_sidecar(path):
    """Describe the sidecar without claiming to understand it."""
    info = {"path": str(path), "size": None, "magic": None, "kind": "unknown"}
    try:
        data = Path(path).read_bytes()
    except OSError as exc:
        info["error"] = str(exc)
        return info
    info["size"] = len(data)
    info["magic"] = data[:16].hex()
    text = None
    if data[:1] in (b"{", b"["):
        try:
            json.loads(data.decode("utf-8"))
            info["kind"] = "json"
            text = data.decode("utf-8")
        except (ValueError, UnicodeDecodeError):
            pass
    if data[:4] in (b"PK\x03\x04", b"PK\x05\x06"):
        info["kind"] = "zip"
    if data[:8].startswith(b"SQLite f"):
        info["kind"] = "sqlite"
    if text is None and info["kind"] == "unknown" and len(data) < 4096:
        try:
            text = data.decode("utf-8")
            if all(ch.isprintable() or ch in "\r\n\t" for ch in text):
                info["kind"] = "text"
                info["sample"] = text[:512]
        except UnicodeDecodeError:
            pass
    if len(data) in (4, 8):
        info["kind"] = "integer"
        info["integer"] = int.from_bytes(data, "little", signed=False)
        info["integer_be"] = int.from_bytes(data, "big", signed=False)
    info["verified"] = info["kind"] in VERIFIED_FORMATS
    return info


def resolve_overall_position(files, overall_ns):
    """Map an overall audiobook timestamp to (file_index, in_file_ns).

    ``files`` is a list of audio file objects with ``duration_ns``.
    """
    remaining = max(0, int(overall_ns or 0))
    for i, f in enumerate(files):
        dur = int(f.duration_ns or 0)
        if dur <= 0:
            continue
        if remaining < dur:
            return i, remaining
        remaining -= dur
    if files:
        last = files[-1]
        return len(files) - 1, max(0, int(last.duration_ns or 0) - 1)
    return 0, 0


def manual_plan(book_id, files, file_index, position_ns, overall_ns=None):
    """Create a manual migration plan (always available)."""
    report = MigrationReport(book_folder="", format="manual")
    if overall_ns is not None:
        idx, within = resolve_overall_position(files, overall_ns)
    else:
        idx, within = int(file_index or 0), int(position_ns or 0)
    report.add("current_file", idx)
    report.add("position_ns", within)
    if overall_ns is not None:
        report.add("overall_position_ns", int(overall_ns))
    report.add("automatic_sidecar_import", None, "skipped",
               "No verified parser for this sidecar; manual position used.")
    return {"file_index": idx, "position_ns": within,
            "overall_ns": int(overall_ns) if overall_ns is not None else None,
            "report": report.to_dict()}


def analyze_book_folder(folder):
    """High-level scan used by the migration assistant UI."""
    folder = Path(folder)
    result = {"folder": str(folder), "sidecar": None, "analysis": None,
              "verified": False}
    sidecar = find_sidecar(folder)
    if sidecar:
        result["sidecar"] = sidecar
        analysis = inspect_sidecar(sidecar)
        result["analysis"] = analysis
        result["verified"] = bool(analysis.get("verified"))
    return result


def parse_verified(path):
    """Parse a sidecar only if its kind was verified; returns dict/None.

    Not implemented until a real fixture is documented.  Returning None makes
    the UI fall back to the manual migration form — no silent guessing.
    """
    info = inspect_sidecar(path)
    kind = info.get("kind")
    parser = VERIFIED_FORMATS.get(kind)
    if parser is None:
        return None
    try:
        return parser(Path(path).read_bytes())
    except Exception:
        return None

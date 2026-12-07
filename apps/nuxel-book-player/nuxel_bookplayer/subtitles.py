"""Subtitle / transcript parsing and matching (SRT, WebVTT, LRC, plain text)."""
import re
from dataclasses import dataclass
from pathlib import Path

from .util import NS, parse_lrc_time, parse_srt_time

SRT_SUBSCRIPTS = {".srt", ".vtt", ".lrc", ".txt"}
_TEXT_SUFFIXES = {".txt", ".md"}


@dataclass
class Cue:
    start_ns: int
    end_ns: int
    text: str


class SubtitleTrack:
    def __init__(self, path, cues, kind="subtitle"):
        self.path = path
        self.cues = sorted(cues, key=lambda c: c.start_ns)
        self.kind = kind
        self.offset_ns = 0

    def at(self, position_ns):
        pos = position_ns - self.offset_ns
        current = None
        for cue in self.cues:
            if cue.start_ns <= pos:
                current = cue
            else:
                break
        if current and (current.end_ns == 0 or pos <= current.end_ns):
            return current
        return None

    def nearest_before(self, position_ns):
        pos = position_ns - self.offset_ns
        for cue in reversed(self.cues):
            if cue.start_ns <= pos:
                return cue
        return None


def parse_srt(text):
    cues = []
    blocks = re.split(r"\n\s*\n", text.replace("\r\n", "\n").replace("\r", "\n"))
    for block in blocks:
        lines = [l for l in block.split("\n") if l.strip()]
        if not lines:
            continue
        ti = 0
        if re.fullmatch(r"\d+", lines[0].strip()):
            ti = 1
        if ti >= len(lines):
            continue
        m = re.match(r"\s*(\S+)\s*-->\s*(\S+)", lines[ti])
        if not m:
            continue
        start = parse_srt_time(m.group(1))
        end = parse_srt_time(m.group(2))
        if start is None:
            continue
        body = "\n".join(lines[ti + 1:]).strip()
        cues.append(Cue(start, end if end is not None else 0, body))
    return cues


def parse_vtt(text):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"^WEBVTT[^\n]*\n", "", text)
    return parse_srt(text)


def parse_lrc(text):
    cues = []
    lines = text.replace("\r\n", "\n").split("\n")
    offset_ms = 0
    for line in lines:
        m = re.match(r"\[offset:([+-]?\d+)\]", line.strip())
        if m:
            offset_ms = int(m.group(1))
    for line in lines:
        stamps = re.findall(r"\[(\d+:\d{1,2}(?:[.:]\d{1,3})?)\]", line)
        if not stamps:
            continue
        text_part = re.sub(r"\[[^\]]*\]", "", line).strip()
        for stamp in stamps:
            start = parse_lrc_time(f"[{stamp}]")
            if start is None:
                continue
            cues.append(Cue(start + offset_ms * 1_000_000, 0, text_part))
    cues.sort(key=lambda c: c.start_ns)
    # LRC has no end times: extend to next cue
    for i, cue in enumerate(cues):
        if cue.end_ns == 0:
            cue.end_ns = cues[i + 1].start_ns - 1 if i + 1 < len(cues) else 0
    return cues


def parse_plain_text(text):
    """Plain transcripts without timing become a single track of paragraphs."""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    return [Cue(0, 0, "\n\n".join(paragraphs))]


def load_track(path):
    p = Path(path)
    suffix = p.suffix.casefold()
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    if suffix == ".lrc":
        cues, kind = parse_lrc(text), "lyrics"
    elif suffix == ".vtt":
        cues, kind = parse_vtt(text), "subtitle"
    elif suffix == ".srt":
        cues, kind = parse_srt(text), "subtitle"
    else:
        cues, kind = parse_plain_text(text), "transcript"
    if not cues:
        return None
    return SubtitleTrack(str(p), cues, kind)


def find_candidates(folder, audio_rel_path, all_files=None):
    """Find subtitle files whose stem matches an audio file or the folder."""
    folder = Path(folder)
    stem = Path(audio_rel_path).stem if audio_rel_path else ""
    book_name = folder.name
    out = []
    try:
        entries = list(folder.iterdir())
    except OSError:
        return out
    for p in entries:
        if not p.is_file() or p.suffix.casefold() not in SRT_SUBSCRIPTS:
            continue
        name = p.stem.casefold()
        if name.startswith(stem.casefold()) or name in (
                book_name.casefold(), "subtitle", "subtitles", "transcript",
                "transcription", "lyrics"):
            out.append(str(p))
    return out


def export_vtt(track, out_path):
    lines = ["WEBVTT", ""]
    for c in track.cues:
        lines.append(_vtt_time(c.start_ns) + " --> " + _vtt_time(c.end_ns or c.start_ns + NS))
        lines.append(c.text)
        lines.append("")
    Path(out_path).write_text("\n".join(lines), encoding="utf-8")


def _vtt_time(ns):
    total_ms = int(ns // 1_000_000)
    h, rem = divmod(total_ms, 3600_000)
    m, ms = divmod(rem, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"

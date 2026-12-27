"""Pure whole-book timeline math: cross-file seeking and chapter mapping.

All positions are nanoseconds.  The timeline is backed by file durations.  If a
duration is unknown (0) it is treated as skipped for resolution but the module
never crashes on it.
"""
from dataclasses import dataclass


@dataclass
class Segment:
    index: int
    duration: int
    start: int  # whole-book start


def build(durations) -> list:
    out = []
    acc = 0
    for i, d in enumerate(durations):
        d = int(d or 0)
        out.append(Segment(i, d, acc))
        acc += d
    return out


def total(durations) -> int:
    return sum(int(d or 0) for d in durations)


def resolve(durations, book_ns):
    """Whole-book timestamp -> (file_index, in_file_ns)."""
    if not durations:
        return 0, 0
    raw = int(book_ns or 0)
    book_ns = max(0, raw)
    for i, d in enumerate(durations):
        d = int(d or 0)
        if d <= 0:
            continue
        if book_ns < d:
            return i, book_ns
        book_ns -= d
    # past the end: clamp to the last file
    for i in range(len(durations) - 1, -1, -1):
        if int(durations[i] or 0) > 0:
            return i, max(0, int(durations[i]) - 1)
    return 0, 0


def to_book(durations, file_index, in_file_ns):
    if not durations:
        return 0
    file_index = max(0, min(len(durations) - 1, int(file_index)))
    acc = sum(int(d or 0) for d in durations[:file_index])
    within = max(0, min(int(in_file_ns or 0), int(durations[file_index] or 0)))
    return acc + within


def relative_seek(durations, file_index, in_file_ns, delta_ns):
    """Seek ``delta_ns`` relative to the current point, crossing file
    boundaries correctly in both directions."""
    if not durations:
        return 0, 0
    target = to_book(durations, file_index, in_file_ns) + int(delta_ns)
    target = max(0, target)
    end = total(durations)
    if end > 0:
        target = min(target, end - 1)
    return resolve(durations, target)


def chapter_at(chapters, book_ns):
    """Return the chapter covering ``book_ns`` (list of dicts with
    book_start_ns/duration/title) or None."""
    current = None
    for ch in chapters:
        start = int(ch.get("book_start_ns") or 0)
        dur = int(ch.get("duration_ns") or 0)
        end = start + dur if dur else None
        if book_ns >= start and (end is None or book_ns < end):
            current = ch
            if end is not None:
                break
    return current


def chapter_progress(chapter, book_ns):
    if not chapter:
        return 0, 0
    start = int(chapter.get("book_start_ns") or 0)
    dur = int(chapter.get("duration_ns") or 0)
    return max(0, book_ns - start), dur


def build_file_chapters(durations, titles=None):
    """Fallback logical chapters: one per file."""
    out = []
    acc = 0
    for i, d in enumerate(durations):
        d = int(d or 0)
        title = None
        if titles and i < len(titles):
            title = titles[i]
        out.append({"ordinal": i, "source": "file", "title": title,
                    "book_start_ns": acc, "duration_ns": d,
                    "file_index": i, "in_file_ns": 0})
        acc += d
    return out


def embedded_to_book(durations, file_index, embedded):
    """Map embedded (per-file) chapters into whole-book offsets."""
    base = sum(int(d or 0) for d in durations[:file_index])
    file_dur = int(durations[file_index] or 0) if file_index < len(durations) else 0
    out = []
    for i, ch in enumerate(embedded):
        start = int(ch.start_ns or 0)
        end = ch.end_ns
        if not end:
            if i + 1 < len(embedded):
                end = int(embedded[i + 1].start_ns or 0)
            else:
                end = file_dur
        dur = max(0, int(end) - start)
        out.append({"title": ch.title, "book_start_ns": base + start,
                    "duration_ns": dur, "file_index": file_index,
                    "in_file_ns": start, "source": "embedded"})
    return out


def remaining_at_speed(remaining_ns, speed):
    speed = speed if speed and speed > 0 else 1.0
    return int((remaining_ns or 0) / speed)


def next_chapter(chapters, book_ns):
    for ch in sorted(chapters, key=lambda c: int(c.get("book_start_ns") or 0)):
        if int(ch.get("book_start_ns") or 0) > book_ns + 50_000_000:
            return ch
    return None


def previous_chapter(chapters, book_ns):
    """The chapter before the current position; restarts the current chapter
    when already more than 2 s into it.  A listener deep inside a chapter
    always lands on that chapter, never on an earlier one by accident."""
    ordered = sorted(chapters, key=lambda c: int(c.get("book_start_ns") or 0))
    prev = None
    for index, ch in enumerate(ordered):
        if int(ch.get("book_start_ns") or 0) <= book_ns:
            prev, prev_index = ch, index
        else:
            break
    if prev is None:
        return None
    if book_ns - int(prev.get("book_start_ns") or 0) > 2_000_000_000:
        return prev
    return ordered[max(0, prev_index - 1)]

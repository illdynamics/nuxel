"""Pure helpers: time formatting, natural sorting, parsing and safe coercion."""
import math
import re
import unicodedata
from datetime import datetime, timedelta, timezone

NS = 1_000_000_000
_NUM_RE = re.compile(r"(\d+)")


def now_ns() -> int:
    return int(datetime.now(timezone.utc).timestamp() * NS)


def utc_iso(ts_ns=None) -> str:
    if ts_ns is None:
        ts_ns = now_ns()
    return datetime.fromtimestamp(ts_ns / NS, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(value):
    if not value:
        return None
    try:
        dt = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        return int(dt.timestamp() * NS)
    except (ValueError, TypeError):
        return None


def clamp(value, low, high):
    return max(low, min(high, value))


def natural_key(value):
    """Natural sort key: Chapter 2 < Chapter 10, leading zeros compared numerically
    then by original length so 01 sorts before 1 only by a stable tie-breaker."""
    text = unicodedata.normalize("NFC", str(value))
    parts = _NUM_RE.split(text)
    key = []
    for part in parts:
        if part.isdigit():
            key.append((1, int(part), len(part)))
        elif part:
            key.append((0, part.casefold(), 0))
    return tuple(key)


def format_clock(ns, remaining=False):
    """H:MM:SS, or '-H:MM:SS' when ``remaining`` is set (never negative)."""
    ns = max(0, int(ns or 0))
    sign = "-" if remaining and ns > 0 else ""
    total = ns // NS
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{sign}{h}:{m:02d}:{s:02d}"


def format_duration(ns):
    return format_clock(ns)


def format_human(ns):
    """1h 02m / 12m / 45s style compact label."""
    total = max(0, int(ns or 0)) // NS
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h}h {m:02d}m"
    if m:
        return f"{m}m"
    return f"{s}s"


def format_clock_short(ns, with_hours=None):
    total = max(0, int(ns or 0)) // NS
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    if h or (with_hours is True):
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"


def faster_remaining(content_ns, speed):
    """Convert content-remaining to wall-clock remaining at the given speed."""
    speed = speed or 1.0
    if speed <= 0.05:
        speed = 1.0
    return int(content_ns / speed)


def parse_timestamp(text):
    """Parse '1:02:03', '12:34', '90' (seconds) or '1h 2m 3s' into ns."""
    if text is None:
        return None
    if isinstance(text, (int, float)):
        return int(float(text) * NS)
    s = str(text).strip().lower().replace(",", ".")
    if not s:
        return None
    if ":" in s:
        bits = s.split(":")
        try:
            bits = [float(b) for b in bits]
        except ValueError:
            return None
        total = 0.0
        for b in bits:
            total = total * 60 + b
        return int(total * NS)
    m = re.fullmatch(r"(?:(\d+)\s*h)?\s*(?:(\d+)\s*m)?\s*(?:(\d+(?:\.\d+)?)\s*s)?", s)
    if m and any(m.groups()):
        h = float(m.group(1) or 0)
        mi = float(m.group(2) or 0)
        se = float(m.group(3) or 0)
        return int((h * 3600 + mi * 60 + se) * NS)
    m = re.fullmatch(r"\d+(?:\.\d+)?", s)
    if m:
        return int(float(s) * NS)
    return None


def parse_srt_time(text):
    """00:01:02,500 -> ns"""
    m = re.match(r"\s*(\d+):(\d{1,2}):(\d{1,2})[,.](\d{1,3})\s*$", text)
    if not m:
        return None
    h, mi, se, ms = m.groups()
    return int((int(h) * 3600 + int(mi) * 60 + int(se)) * NS + int(ms.ljust(3, "0")) * 1_000_000)


def parse_lrc_time(text):
    m = re.match(r"\[(\d+):(\d{1,2})(?:[.:](\d{1,3}))?\]", text)
    if not m:
        return None
    mi, se, frac = m.groups()
    frac_ns = int(frac.ljust(3, "0")) * 1_000_000 if frac else 0
    return int((int(mi) * 60 + int(se)) * NS + frac_ns)


def format_speed(speed):
    return f"{speed:.2f}x".rstrip("0").rstrip(".") + "x" if False else f"{speed:g}x"


def format_bytes(n):
    n = float(n or 0)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if n < 1024 or unit == "TiB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TiB"


def safe_unlink(path):
    import os
    try:
        os.unlink(path)
        return True
    except OSError:
        return False


def same_directory(a, b):
    import os
    try:
        return os.path.realpath(a) == os.path.realpath(b)
    except OSError:
        return False


def decay_percent(position, duration):
    if not duration or duration <= 0:
        return 0.0
    return clamp(100.0 * position / duration, 0.0, 100.0)


def days_between(a_ns, b_ns):
    if not a_ns or not b_ns:
        return None
    return abs(b_ns - a_ns) / (NS * 86400)


def date_key(ts_ns):
    return datetime.fromtimestamp(ts_ns / NS).strftime("%Y-%m-%d")


def local_day_start(ts_ns, tz=None):
    dt = datetime.fromtimestamp(ts_ns / NS)
    start = dt.replace(hour=0, minute=0, second=0, microsecond=0)
    return int(start.timestamp() * NS)


def iso_week_key(ts_ns):
    y, w, _ = datetime.fromtimestamp(ts_ns / NS).isocalendar()
    return f"{y}-W{w:02d}"


def month_key(ts_ns):
    return datetime.fromtimestamp(ts_ns / NS).strftime("%Y-%m")


def week_start(ts_ns):
    dt = datetime.fromtimestamp(ts_ns / NS)
    d = dt - timedelta(days=dt.weekday())
    d = d.replace(hour=0, minute=0, second=0, microsecond=0)
    return int(d.timestamp() * NS)


def in_quiet_hours(timestamp, start_h, end_h):
    """True when local hour is within [start_h, end_h) possibly wrapping midnight."""
    hour = datetime.fromtimestamp(timestamp / NS).hour
    if start_h == end_h:
        return False
    if start_h < end_h:
        return start_h <= hour < end_h
    return hour >= start_h or hour < end_h


def deep_merge(base, override):
    out = dict(base)
    for k, v in (override or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def is_finite_number(x):
    try:
        return math.isfinite(float(x))
    except (TypeError, ValueError):
        return False

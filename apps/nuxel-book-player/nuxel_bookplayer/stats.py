"""Listening-statistics math (pure).

Two distinct quantities are tracked:
* ``elapsed_ns``  — real wall-clock time spent listening,
* ``content_ns``  — audiobook content consumed (elapsed * speed).
"""
from . import util

NS = 1_000_000_000


def summarize_sessions(sessions):
    total_elapsed = 0
    total_content = 0
    longest = 0
    count = 0
    speed_weighted = 0.0
    speed_samples = 0
    for s in sessions:
        elapsed = int(s["elapsed_ns"] or 0)
        total_elapsed += elapsed
        total_content += int(s["content_ns"] or 0)
        longest = max(longest, elapsed)
        count += 1
        speed_weighted += float(s["speed_sum"] or 0)
        speed_samples += int(s["speed_samples"] or 0)
    return {
        "elapsed_ns": total_elapsed,
        "content_ns": total_content,
        "sessions": count,
        "average_session_ns": int(total_elapsed / count) if count else 0,
        "longest_session_ns": longest,
        "average_speed": (speed_weighted / speed_samples) if speed_samples else 1.0,
    }


def totals(daily_rows, now_ns):
    day_start = util.local_day_start(now_ns)
    week_start = util.week_start(now_ns)
    month_start = _month_start(now_ns)
    year_start = _year_start(now_ns)
    out = {"today": 0, "week": 0, "month": 0, "year": 0, "total": 0}
    for row in daily_rows:
        day = row["day"]
        value = int(row["elapsed_ns"] or 0)
        out["total"] += value
        from datetime import date, datetime
        try:
            y, m, d = (int(x) for x in day.split("-"))
            ts = int(datetime(y, m, d).timestamp() * NS)
        except (ValueError, TypeError):
            continue
        if ts >= day_start:
            out["today"] += value
        if ts >= week_start:
            out["week"] += value
        if ts >= month_start:
            out["month"] += value
        if ts >= year_start:
            out["year"] += value
    return out


def _month_start(now_ns):
    from datetime import datetime
    dt = datetime.fromtimestamp(now_ns / NS).replace(day=1, hour=0, minute=0,
                                                     second=0, microsecond=0)
    return int(dt.timestamp() * NS)


def _year_start(now_ns):
    from datetime import datetime
    dt = datetime.fromtimestamp(now_ns / NS).replace(month=1, day=1, hour=0,
                                                     minute=0, second=0, microsecond=0)
    return int(dt.timestamp() * NS)


def streak_days(day_set, today_iso):
    """Consecutive days (ending today or yesterday) with any activity."""
    from datetime import date, timedelta
    if not day_set:
        return 0
    try:
        cursor = date.fromisoformat(today_iso)
    except ValueError:
        return 0
    if cursor.isoformat() not in day_set:
        cursor -= timedelta(days=1)
    streak = 0
    while cursor.isoformat() in day_set:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def remaining_library_ns(books):
    total = 0
    for b in books:
        total += max(0, (b.total_duration_ns or 0) - (b.book_position_ns or 0))
    return total


def completion_buckets(books):
    buckets = {"new": 0, "started": 0, "most": 0, "finished": 0}
    for b in books:
        p = b.percent or 0
        if b.status == "finished" or p >= 99.5:
            buckets["finished"] += 1
        elif p <= 0.0:
            buckets["new"] += 1
        elif p >= 50:
            buckets["most"] += 1
        else:
            buckets["started"] += 1
    return buckets


def top_authors(books, limit=10):
    agg = {}
    for b in books:
        key = (b.author or "Unknown author").strip() or "Unknown author"
        entry = agg.setdefault(key, {"author": key, "books": 0, "listened_ns": 0})
        entry["books"] += 1
        entry["listened_ns"] += b.book_position_ns or 0
    return sorted(agg.values(), key=lambda e: e["listened_ns"], reverse=True)[:limit]

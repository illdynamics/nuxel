#!/bin/bash
ffmpeg -v info -i /tmp/p8rec.mp4 -af "astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.Peak_level" -f null - 2>/dev/null > /tmp/p8-astats.txt
python3 - <<'PY'
import re
lines = open('/tmp/p8-astats.txt').read().splitlines()
cur_t = None
events = []
for ln in lines:
    m = re.search(r'pts_time:([0-9.]+)', ln)
    if m:
        cur_t = float(m.group(1))
    m2 = re.search(r'Peak_level=(-?[0-9.]+)', ln)
    if m2 and cur_t is not None:
        events.append((cur_t, float(m2.group(1))))
buckets = {}
for t, v in events:
    b = int(t)
    if b not in buckets or v > buckets[b]:
        buckets[b] = v
loud = sorted([(b, round(v,1)) for b, v in buckets.items() if v > -45])
print('total_events', len(events), 'last_t', events[-1][0] if events else 0)
print('loud_seconds(>-45dB):', loud[:40])
PY

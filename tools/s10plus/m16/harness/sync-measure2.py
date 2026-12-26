import wave, struct, math, re, sys, statistics
# sync-measure2: configurable video threshold margin over baseline
wav_path = sys.argv[1]; yavg_path = sys.argv[2]
margin = float(sys.argv[3]) if len(sys.argv) > 3 else 1.5
w = wave.open(wav_path, 'rb')
n = w.getnframes(); sr = w.getframerate()
samples = struct.unpack('<%dh' % n, w.readframes(n))
win = max(1, int(sr * 0.01))
runs = []; in_run = False; start = 0; peak = -99
for i in range(0, n - win + 1, win):
    chunk = samples[i:i+win]
    s = sum(v*v for v in chunk) / win
    db = 10 * math.log10(s / (32768.0**2)) if s > 0 else -99.0
    t = i / sr
    if db > -35:
        if not in_run: in_run = True; start = t; peak = db
        peak = max(peak, db)
    else:
        if in_run: runs.append((start, t, peak)); in_run = False
if in_run: runs.append((start, n/sr, peak))
merged = []
for r in runs:
    if merged and r[0] - merged[-1][1] < 0.6:
        merged[-1] = (merged[-1][0], r[1], max(merged[-1][2], r[2]))
    else:
        merged.append(r)
print("AUDIO_RUNS count=%d" % len(merged))
for r in merged[:8]:
    print("  audio onset=%.3fs end=%.3fs peak=%.1fdB" % (r[0], r[1], r[2]))
frames = []; cur_t = None
with open(yavg_path) as f:
    for line in f:
        m = re.search(r'pts_time:([0-9.]+)', line)
        if m: cur_t = float(m.group(1)); continue
        m = re.search(r'lavfi\.signalstats\.YAVG=([0-9.]+)', line)
        if m and cur_t is not None:
            frames.append((cur_t, float(m.group(1))))
print("VIDEO_FRAMES parsed=%d" % len(frames))
if not frames: sys.exit(1)
base = [y for t, y in frames if t < 6.0]
baseline = statistics.median(base) if base else statistics.median([y for _, y in frames[:60]])
thr = baseline + margin
lo = thr - max(1.0, 0.3 * margin)
edges = []; in_hi = False; hi_start = None; hi_peak = 0.0
for t, y in frames:
    if y > thr and not in_hi:
        in_hi = True; hi_start = t; hi_peak = y
    elif in_hi:
        hi_peak = max(hi_peak, y)
        if y <= lo:
            edges.append((hi_start, hi_peak)); in_hi = False
if in_hi: edges.append((hi_start, hi_peak))
print("BASELINE_YAVG=%.3f THR=%.3f (margin %.1f)" % (baseline, thr, margin))
print("VIDEO_RISING_EDGES count=%d" % len(edges))
for e, p in edges[:8]: print("  video edge pts=%.3fs peakYAVG=%.2f (+%.2f)" % (e, p, p - baseline))
ao = [r[0] for r in merged][:2]
ve = [e for e, p in edges][:2]
if len(ao) == 2 and len(ve) >= 1:
    off1 = ve[0] - ao[0]
    print("OFFSET1 video-audio = %.3fs" % off1)
    if len(ve) == 2:
        off2 = ve[1] - ao[1]
        print("OFFSET2 video-audio = %.3fs" % off2)
        print("DRIFT over %.2fs gap = %.3fs" % (ao[1]-ao[0], off2-off1))
    else:
        print("only one video edge; drift unmeasured")
else:
    print("PAIRING INCOMPLETE audio_runs=%d video_edges=%d" % (len(ao), len(ve)))

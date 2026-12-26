import re, sys, statistics
raw = sys.argv[1]; s = float(sys.argv[2]); e = float(sys.argv[3])
frames = []; cur = None
for line in open(raw):
    m = re.search(r'pts_time:([0-9.]+)', line)
    if m: cur = float(m.group(1)); continue
    m = re.search(r'lavfi\.signalstats\.YAVG=([0-9.]+)', line)
    if m and cur is not None: frames.append((cur, float(m.group(1))))
if not frames: print("NO_FRAMES"); sys.exit()
base = [y for t, y in frames if t < s] or [y for t, y in frames[:30]]
win = [(t, y) for t, y in frames if s <= t <= e]
bm = statistics.median(base)
print("frames=%d baseline_median=%.2f (n=%d)" % (len(frames), bm, len(base)))
if win:
    wmax = max(y for _, y in win); wmed = statistics.median([y for _, y in win])
    print("window_max=%.2f window_median=%.2f delta_max=%.2f" % (wmax, wmed, wmax - bm))
    thr = bm + max(3.0, 0.5 * bm)
    pk = [(t, y) for t, y in frames if y > thr]
    print("spike_frames_above_thr=%.2f count=%d" % (thr, len(pk)))
    for t, y in pk[:14]: print("  spike pts=%.3f YAVG=%.2f" % (t, y))
else: print("EMPTY_WINDOW")
diffs = [abs(frames[i+1][1] - frames[i][1]) for i in range(len(frames) - 1)]
print("frame_motion mean_abs_dY=%.3f max_dY=%.3f all_std=%.3f" % (statistics.mean(diffs), max(diffs), statistics.pstdev([y for _, y in frames])))

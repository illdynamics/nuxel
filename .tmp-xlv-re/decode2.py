import re

raw = open('bbd_patch_container.bin','rb').read()
m = re.search(rb'<Blob=', raw)
end = raw.find(b'>\n', m.end())
hexs = b''.join(re.findall(rb'[0-9A-Fa-f]{2}', raw[m.end():end]))
blob = bytes.fromhex(hexs.decode())

recs = []
off = 0
while off < len(blob):
    tag = blob[off]
    ln = blob[off+1] | (blob[off+2] << 8)
    body = blob[off+3:off+3+ln]
    dest = int.from_bytes(body[:4], 'little') if tag == 0xF1 else None
    recs.append((tag, ln, dest, body))
    off += 3 + ln

f1 = [(d, b[4:]) for t, l, d, b in recs if t == 0xF1]
lo = min(d for d,_ in f1); hi = max(d+len(b) for d,b in f1)
print("records", len(recs), "dest range 0x%08x..0x%08x span %d" % (lo, hi, hi-lo))

img = bytearray(hi-lo)
cov = bytearray(hi-lo)
for d, b in f1:
    i = d - lo
    img[i:i+len(b)] = b
    for k in range(i, min(i+len(b), len(cov))):
        cov[k] = 1

total_cov = sum(cov)
print("total covered bytes:", total_cov, "of", hi-lo)

# dest histogram per record (sorted)
srt = sorted(f1)
print("first 6 records by dest:")
for d, b in srt[:6]:
    print("  dest=0x%08x len=%d" % (d, len(b)))
print("last 4 records by dest:")
for d, b in srt[-4:]:
    print("  dest=0x%08x len=%d" % (d, len(b)))

# duplicate dests?
from collections import Counter
c = Counter(d for d,_ in f1)
dups = {k:v for k,v in c.items() if v>1}
print("duplicate dest count:", len(dups), list(dups.items())[:5])

open('ram_image.bin','wb').write(bytes(img))
open('ram_image_base.txt','w').write("%d\n" % lo)

needle = bytes.fromhex('78ae8f00')
hits = []
for d, b in f1:
    i = 0
    while True:
        j = b.find(needle, i)
        if j < 0: break
        hits.append(d+j); i = j+1
print("LE32 0x008fae78 embedded at:", [hex(h) for h in hits[:40]], "count", len(hits))

for addr in (0x8fae78, 0x864a40):
    t = addr - lo
    print("0x%08x covered: %s" % (addr, bool(cov[t]) if 0 <= t < len(cov) else "out-of-range"))

# gaps in coverage within span
gaps = []
run_start = None
for i in range(hi-lo):
    if not cov[i] and run_start is None:
        run_start = i
    elif cov[i] and run_start is not None:
        if i - run_start > 256:
            gaps.append((lo+run_start, lo+i, i-run_start))
        run_start = None
print("gaps>256B:", [(hex(a), hex(b), n) for a,b,n in gaps[:20]], "total", len(gaps))

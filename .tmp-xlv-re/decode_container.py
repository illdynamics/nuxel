import re, sys

raw = open('bbd_patch_container.bin','rb').read()
m = re.search(rb'<Blob=', raw)
end = raw.find(b'>\n', m.end())
hexs = b''.join(re.findall(rb'[0-9A-Fa-f]{2}', raw[m.end():end]))
blob = bytes.fromhex(hexs.decode())
print("blob_len", len(blob))

recs = []
off = 0
while off < len(blob):
    tag = blob[off]
    ln = blob[off+1] | (blob[off+2] << 8)
    body = blob[off+3:off+3+ln]
    dest = None
    if tag == 0xF1:
        dest = int.from_bytes(body[:4], 'little')
    recs.append((tag, ln, dest, body))
    off += 3 + ln
print("records", len(recs), "tags", sorted(set(t for t,_,_,_ in recs)))

f1 = [(d, b[4:]) for t, l, d, b in recs if t == 0xF1]
lo = min(d for d,_ in f1); hi = max(d+len(b) for d,b in f1)
print("dest range 0x%08x .. 0x%08x (span %d)" % (lo, hi, hi-lo))
img = bytearray(hi-lo)
cov = bytearray(hi-lo)
for d, b in f1:
    i = d-lo
    img[i:i+len(b)] = b
    cov[i:i+len(b)] = b'\x01'
# coverage summary per 64KB
for base in range(lo & ~0xFFFF, hi, 0x10000):
    s = max(base, lo)-lo; e = min(base+0x10000, hi)-lo
    if e <= s: continue
    n = sum(cov[s:e])
    print("0x%08x-0x%08x covered %d/%d" % (base, base+0xFFFF, n, e-s))

open('ram_image.bin','wb').write(bytes(img))
open('ram_image_base.txt','w').write("0x%08x\n" % lo)

# where does 0x008fae78 appear as embedded LE32?
needle = bytes.fromhex('78ae8f00')
hits = []
for d, b in f1:
    i = 0
    while True:
        j = b.find(needle, i)
        if j < 0: break
        hits.append(d+j)
        i = j+1
print("LE32 0x008fae78 embedded at:", [hex(h) for h in hits[:40]], "count", len(hits))

# is 0x8fae78 covered by any record?
t = 0x8fae78 - lo
print("0x8fae78 covered:", bool(cov[t]) if 0 <= t < len(cov) else "out of range")
t2 = 0x864a40 - lo
print("0x864a40 (patch_rpc_engine.cpp) covered:", bool(cov[t2]))

#!/usr/bin/env python3
import sys, os, mmap, struct, zlib

def png_chunk(t, data):
    return struct.pack('>I', len(data)) + t + data + struct.pack('>I', zlib.crc32(t + data) & 0xffffffff)

def write_png(path, w, h, rgb):
    sig = b'\x89PNG\r\n\x1a\n'
    ihdr = struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw += rgb[y*w*3:(y+1)*w*3]
    idat = zlib.compress(bytes(raw), 9)
    with open(path, 'wb') as f:
        f.write(sig)
        f.write(png_chunk(b'IHDR', ihdr))
        f.write(png_chunk(b'IDAT', idat))
        f.write(png_chunk(b'IEND', b''))

src = sys.argv[1] if len(sys.argv) > 1 else '/dev/fb0'
out = sys.argv[2] if len(sys.argv) > 2 else '/tmp/fb.png'
W = 1440
H = 3040
OW = int(sys.argv[3]) if len(sys.argv) > 3 else 360
OH = int(sys.argv[4]) if len(sys.argv) > 4 else 760
visible = W * 4 * H
fd = os.open(src, os.O_RDONLY)
m = mmap.mmap(fd, visible, flags=mmap.MAP_SHARED, prot=mmap.PROT_READ)
sx = W // OW
sy = H // OH
rgb = bytearray()
for oy in range(OH):
    for ox in range(OW):
        r = g = b = 0
        n = 0
        for yy in range(sy):
            base = ((oy * sy + yy) * W + ox * sx) * 4
            for xx in range(sx):
                p = base + xx * 4
                r += m[p]; g += m[p+1]; b += m[p+2]; n += 1
        rgb += bytes((r//n, g//n, b//n))
m.close()
os.close(fd)
write_png(out, OW, OH, bytes(rgb))
print('WROTE_PNG', out, 'size', os.path.getsize(out), 'dim', OW, 'x', OH)

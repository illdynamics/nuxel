import struct, sys

SRC = '/home/nuxel/Videos/Camera/Recording from 2026-12-25 23-45-44.854100.mp4'
data = open(SRC, 'rb').read()
print('file size', len(data))

# walk top-level boxes
pos = 0
mdats = []
while pos + 8 <= len(data):
    size = struct.unpack('>I', data[pos:pos+4])[0]
    typ = data[pos+4:pos+8]
    hdr = 8
    if size == 1:
        size = struct.unpack('>Q', data[pos+8:pos+16])[0]
        hdr = 16
    elif size == 0:
        size = len(data) - pos
    print('box', typ, 'size', size, 'at', pos)
    if typ == b'mdat':
        mdats.append((pos + hdr, size - hdr))
    if size < 8:
        break
    pos += size

print('mdats:', mdats)
out = open('/tmp/orphan.h264', 'wb')
total_nalu = 0
total_bytes = 0
for (start, ln) in mdats:
    payload = data[start:start+ln]
    p = 0
    while p + 4 <= len(payload):
        nlen = struct.unpack('>I', payload[p:p+4])[0]
        if nlen == 0 or p + 4 + nlen > len(payload):
            break
        out.write(b'\x00\x00\x00\x01')
        out.write(payload[p+4:p+4+nlen])
        p += 4 + nlen
        total_nalu += 1
    total_bytes = p
out.close()
print('NALUs', total_nalu, 'consumed', total_bytes)

#!/usr/bin/env python3
"""Append the exact stock setA 4032x2268@60 table to the pinned 2L4 container."""
import hashlib
import pathlib
import re
import struct

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'pwn/camera-tables-src/fimc-is-cis-2l4-setA.h'
FIRMWARE = ROOT / 'pwn/s5k-firmware-out/s5k2l4.s5k'
MANIFESTS = [ROOT / 'pwn/s5k-firmware-out/s5k-fw-manifest.h',
             ROOT / 'drivers/s10-camera-v4l2/s5k-fw-manifest.h']
OLD_SHA = 'b9a47b96c8068aebd0d386c942a53f63c78a17218edb08969374dad395a61239'
NAME = 'sensor_2l4_setfile_A_4032x2268_60fps'

source = SOURCE.read_text()
match = re.search(r'const u32 ' + NAME + r'\[\] = \{(.*?)\};', source, re.S)
assert match, NAME
triplets = re.findall(r'(0x[0-9A-Fa-f]+)\s*,\s*(0x[0-9A-Fa-f]+)\s*,\s*(0x[0-9A-Fa-f]+)\s*,', match.group(1))
assert triplets and len(re.findall(r'0x[0-9A-Fa-f]+', match.group(1))) == len(triplets) * 3
ops = bytearray()
for reg, val, length in triplets:
    reg, val, length = int(reg, 16), int(val, 16), int(length, 16)
    assert 0 <= reg < 0xfffe and 0 <= val <= 0xffff and length in (1, 2)
    ops += struct.pack('<HHB', reg, val, length)

old = FIRMWARE.read_bytes()
assert old[:8] == b'S10S5K1\0' and struct.unpack_from('<H', old, 14)[0] in (3, 4)
if struct.unpack_from('<H', old, 14)[0] == 4:
    assert struct.unpack_from('<I', old, 24 + 3 * 12 + 8)[0] == len(ops) // 5
    print('Already generated:', hashlib.sha256(old).hexdigest())
    raise SystemExit(0)
assert hashlib.sha256(old).hexdigest() == OLD_SHA
assert struct.unpack_from('<H', old, 16)[0] == 2
old_burst = struct.unpack_from('<I', old, 24 + 3 * 12)[0]
new = bytearray(old[:24])
struct.pack_into('<H', new, 14, 4)
struct.pack_into('<I', new, 20, len(old) + 12 + len(ops))
for i in range(3):
    ident, reserved, offset, count = struct.unpack_from('<HHII', old, 24 + i * 12)
    new += struct.pack('<HHII', ident, reserved, offset + 12, count)
new += struct.pack('<HHII', 0x102, 0, old_burst + 12, len(ops) // 5)
for i in range(2):
    offset, size = struct.unpack_from('<II', old, 24 + 3 * 12 + i * 8)
    new += struct.pack('<II', offset + 12 + len(ops), size)
new += old[24 + 3 * 12 + 2 * 8:old_burst]
new += ops
new += old[old_burst:]
assert len(new) == struct.unpack_from('<I', new, 20)[0]
sha = hashlib.sha256(new).hexdigest()
FIRMWARE.write_bytes(new)
for path in MANIFESTS:
    data = path.read_text().replace(OLD_SHA, sha)
    assert sha in data
    path.write_text(data)
print(f'{NAME}: {len(triplets)} writes, firmware SHA-256 {sha}')

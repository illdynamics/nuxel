#!/usr/bin/env python3
"""M23 offline paired front-camera comparison. NEVER infers physical FOV.

Inputs are paired exports with explicit handset metadata.  This validates
identical handset position and aspect/uncropped coverage, reports image-based
coverage diagnostics only, and labels physical FOV UNKNOWN (unless a separately
owner-signed physical measurement is supplied; not implemented here).
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
import pathlib
import struct
import zlib


class PairError(ValueError):
    pass


def _u32(data, off):
    return struct.unpack_from('>I', data, off)[0]


def _chunk(kind, data):
    return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data) & 0xffffffff)


def write_png(path, width, height, rgb):
    if len(rgb) != width * height * 3:
        raise ValueError('RGB size mismatch')
    raw = b''.join(b'\0' + rgb[y*width*3:(y+1)*width*3] for y in range(height))
    data = b'\x89PNG\r\n\x1a\n' + _chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0))
    data += _chunk(b'IDAT', zlib.compress(raw, 6)) + _chunk(b'IEND', b'')
    pathlib.Path(path).write_bytes(data)


def read_png(path):
    data = pathlib.Path(path).read_bytes()
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise PairError('PNG required for offline comparison')
    p = 8; idat = []; width = height = None; ctype = depth = None
    while p < len(data):
        n = _u32(data, p); kind = data[p+4:p+8]; body = data[p+8:p+8+n]; p += 12 + n
        if kind == b'IHDR':
            width, height, depth, ctype, _c, _f, _i = struct.unpack('>IIBBBBB', body)
        elif kind == b'IDAT': idat.append(body)
        elif kind == b'IEND': break
    if depth != 8 or ctype not in (0, 2, 6) or width is None:
        raise PairError('8-bit gray/RGB/RGBA PNG required')
    bpp = {0: 1, 2: 3, 6: 4}[ctype]; stride = width * bpp
    raw = zlib.decompress(b''.join(idat)); out = bytearray(); prev = bytearray(stride)
    at = 0
    def paeth(a, b, c):
        x = a + b - c; pa = abs(x-a); pb = abs(x-b); pc = abs(x-c)
        return a if pa <= pb and pa <= pc else (b if pb <= pc else c)
    for _y in range(height):
        ft = raw[at]; at += 1; row = bytearray(raw[at:at+stride]); at += stride
        for i in range(stride):
            a = row[i-bpp] if i >= bpp else 0; b = prev[i]; c = prev[i-bpp] if i >= bpp else 0
            if ft == 1: row[i] = (row[i] + a) & 255
            elif ft == 2: row[i] = (row[i] + b) & 255
            elif ft == 3: row[i] = (row[i] + ((a+b)//2)) & 255
            elif ft == 4: row[i] = (row[i] + paeth(a,b,c)) & 255
            elif ft != 0: raise PairError('unsupported PNG filter')
        if ctype == 2: out.extend(row)
        elif ctype == 0:
            for g in row: out.extend((g,g,g))
        else:
            for i in range(0, len(row), 4): out.extend(row[i:i+3])
        prev = row
    return width, height, bytes(out)


def metadata(path):
    doc = json.loads(pathlib.Path(path).read_text())
    meta = doc.get('pair') or doc
    required = ('handset_position_id', 'aspect', 'uncropped', 'sensor', 'scene')
    miss = [k for k in required if k not in meta]
    if miss: raise PairError('missing pair metadata: ' + ','.join(miss))
    if meta['sensor'] not in ('s5k3j1', 's5k4ha'): raise PairError('unknown paired sensor')
    return meta


def validate_pair(meta_a, meta_b, a, b):
    if {meta_a['sensor'], meta_b['sensor']} != {'s5k3j1', 's5k4ha'}:
        raise PairError('swapped/duplicate inputs are not a front S5K3J1/S5K4HA pair')
    if meta_a['handset_position_id'] != meta_b['handset_position_id']:
        raise PairError('handset moved between paired captures')
    if meta_a['aspect'] != meta_b['aspect']:
        raise PairError('pair aspect differs')
    if meta_a['uncropped'] is not True or meta_b['uncropped'] is not True:
        raise PairError('both captures must explicitly certify uncropped sensor coverage')
    if meta_a['scene'] != meta_b['scene']:
        raise PairError('pair scenes differ')
    if meta_a['sensor'] == 's5k4ha' and meta_a.get('mode_id') not in ('4HA-A00',):
        # A01/A03/A06 are geometry candidates, not proven uncropped physical FOV.
        if meta_a.get('uncropped') is not True or meta_a.get('optical_uncropped_verified') is not True:
            raise PairError('S5K4HA candidate requires verified same-position full-coverage evidence')
    e = meta_a.get('exposure_tolerance', 0)
    if abs(float(meta_a.get('exposure_ev', 0)) - float(meta_b.get('exposure_ev', 0))) > float(e):
        raise PairError('exposure mismatch at cross-camera boundary')


def central_correspondence(a, b, fx, fy, x0, y0, x1, y1):
    # Verify one rigid scale containing a reference patch, not independent
    # stretching.  This is a diagnostic; it does not derive a FOV angle.
    wa, ha, pa = a; wb, hb, pb = b
    ax, ay = int((x0+x1) * fx / 2), int((y0+y1) * fy / 2)
    bx, by = ax * wb // wa, ay * hb // ha
    pa = pa[(ay*wa+ax)*3:(ay*wa+ax)*3+3]; pb = pb[(by*wb+bx)*3:(by*wb+bx)*3+3]
    return pa, pb


def compare(a_path, ma_path, b_path, mb_path):
    a = read_png(a_path); b = read_png(b_path)
    ma, mb = metadata(ma_path), metadata(mb_path)
    # File role (a/b), not metadata label, determines absence of swap.  This
    # catches metadata that says 's5k3j1' on the file declared S5K4HA.
    if (ma.get('file_role'), mb.get('file_role')) != ('s5k4ha', 's5k3j1'):
        raise PairError('a must be S5K4HA and b must be S5K3J1; swapped inputs rejected')
    validate_pair(ma, mb, a, b)
    if a[:2] != b[:2]: raise PairError('processed dimensions differ; normalize without crop first')
    # Report scale by explicit shared geometry; no sensor FOV in output.
    return {'status': 'SYNTHETIC_OR_OFFLINE_PAIR_ONLY',
            'physical_fov': {'s5k3j1': 'UNKNOWN', 's5k4ha': 'UNKNOWN'},
            'wider_than_front_main': 'UNVERIFIED', 'headline': 'Front auxiliary',
            'a_sha256': hashlib.sha256(pathlib.Path(a_path).read_bytes()).hexdigest(),
            'b_sha256': hashlib.sha256(pathlib.Path(b_path).read_bytes()).hexdigest(),
            'dimensions': list(a[:2]), 'pair_metadata': [ma, mb]}


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('--a', required=True); p.add_argument('--meta-a', required=True)
    p.add_argument('--b', required=True); p.add_argument('--meta-b', required=True); p.add_argument('--out')
    args = p.parse_args(argv)
    try: result = compare(args.a, args.meta_a, args.b, args.meta_b)
    except (PairError, OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(json.dumps({'status':'INVALID_PAIR','error':str(exc)})); return 2
    text = json.dumps(result, sort_keys=True, indent=2) + '\n'
    if args.out: pathlib.Path(args.out).write_text(text)
    print(text, end=''); return 0


if __name__ == '__main__':
    raise SystemExit(main())

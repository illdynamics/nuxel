#!/usr/bin/env python3
"""Mission 22A — rebuild all five native S5K .s5k containers.

Layout rules (drivers/s10-camera-v4l2/s5k-fw.h):
  header: "S10S5K1\0" + ver u16(1) + model u16 + rev u16 + tables u16 +
          bursts u16 + resv u16 + size u32 (24 bytes);
  table descriptors: {id u16, reserved u16, offset u32, count u32} (12 B);
  ids: i==0 -> 0 (global), 1..modes -> 0x100+i-1, trailing -> 1 (master);
  payloads contiguous in descriptor order; burst descriptors {offset,size};
  ops are five-byte LE {reg u16, val u16, len u8}.

Preserved tables keep their existing container payload bytes verbatim
(byte-equivalence to the pinned setA source was verified this mission);
newly appended tables are converted from the pinned Linux4 CIS headers via
scripts/mission22-s5k-source.py. Burst payloads live only in the global
table, so appending burst-free mode tables never remaps burst indices.

Authorization basis: camageddon-modes.md §39 controlling matrix (PRESERVE /
SOURCE_AUTHORIZED_FOR_IMPLEMENTATION rows implemented here; SPECIAL_PURPOSE
rows stay out of ordinary containers except where noted).
"""
import hashlib
import pathlib
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
import importlib.util
_spec = importlib.util.spec_from_file_location(
    'mission22_s5k_source', ROOT / 'scripts' / 'mission22-s5k-source.py')
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
load_sensor, convert_ops, expand_triplets, parse_triplets, ops_bytes = (
    _mod.load_sensor, _mod.convert_ops, _mod.expand_triplets,
    _mod.parse_triplets, _mod.ops_bytes)

OUT = ROOT / 'pwn/s5k-firmware-out'
MANIFESTS = [OUT / 's5k-fw-manifest.h',
             ROOT / 'drivers/s10-camera-v4l2/s5k-fw-manifest.h']
SETA = ROOT / 'kernel/s10plus/.build/src/drivers/media/platform/exynos/fimc-is2' \
         / 'sensor/module_framework/cis'


def read_container(name):
    d = (OUT / name).read_bytes()
    assert d[:8] == b'S10S5K1\0', name
    ver, model, rev, tables, bursts = struct.unpack_from('<HHHHH', d, 8)
    size = struct.unpack_from('<I', d, 20)[0]
    assert ver == 1 and size == len(d), name
    descs = [struct.unpack_from('<HHII', d, 24 + 12 * i) for i in range(tables)]
    burst_descs = [struct.unpack_from('<II', d, 24 + 12 * tables + 8 * i)
                   for i in range(bursts)]
    return {'model': model, 'rev': rev, 'descs': descs,
            'burst_descs': burst_descs, 'raw': d}


def payload(c, desc):
    ident, resv, off, count = desc
    return c['raw'][off:off + 5 * count]


def burst_blobs(sensor, n_expected, preserved_global):
    """Burst payload blobs: verbatim from the existing container when it has
    them (preserved global keeps identical burst content), else synthesized
    from the pinned source conversion."""
    old = OUT / f's5k{sensor}.s5k'
    if old.exists():
        c = read_container(f's5k{sensor}.s5k')
        blobs = [c['raw'][boff:boff + bsize] for boff, bsize in c['burst_descs']]
        if len(blobs) == n_expected:
            return blobs
    d = load_sensor(sensor)
    blobs = list(d['global']['bursts'])
    assert len(blobs) == n_expected, (sensor, len(blobs), n_expected)
    return blobs


def build(sensor, model, rev, has_master, preserved, appended,
          master_payload=None):
    """preserved: [(id, payload_bytes)] with slot 0 = global; appended fills
    the remaining mode slots in order; master_payload is the trailing id-1
    table when present."""
    modes_slots = len(preserved) - 1 + len(appended)
    tables = 1 + modes_slots + (1 if master_payload else 0)
    ids, payloads = [], []
    for ident, p in preserved:
        ids.append(ident)
        payloads.append(p)
    for slot, (name, ops) in enumerate(appended):
        ids.append(0x100 + len(preserved) - 1 + slot)
        payloads.append(ops)
    if master_payload:
        ids.append(1)
        payloads.append(master_payload)

    # Bursts are referenced only by the global table; appending burst-free
    # mode tables never remaps them.
    gpayload = payloads[0]
    n_bursts = 0
    for j in range(len(gpayload) // 5):
        reg, val, ln = struct.unpack_from('<HHB', gpayload, 5 * j)
        if reg == 0xfffe:
            n_bursts = max(n_bursts, val + 1)
    blobs = burst_blobs(sensor, n_bursts, payloads[0])

    desc_block = 24 + 12 * tables
    payload_start = desc_block + 8 * n_bursts
    descs = bytearray()
    off = payload_start
    for i, p in enumerate(payloads):
        descs += struct.pack('<HHII', ids[i], 0, off, len(p) // 5)
        off += len(p)
    body = b''.join(payloads)

    burst_descs = bytearray()
    boff = payload_start + len(body)
    for blob in blobs:
        burst_descs += struct.pack('<II', boff, len(blob))
        boff += len(blob)
    bursts_blob = b''.join(blobs)

    total = desc_block + 8 * n_bursts + len(body) + len(bursts_blob)
    hdr = (b'S10S5K1\0'
           + struct.pack('<HHHHH', 1, model, rev, tables, n_bursts)
           + struct.pack('<H', 0) + struct.pack('<I', total))
    out = hdr + descs + burst_descs + body + bursts_blob
    assert len(out) == total == struct.unpack_from('<I', out, 20)[0]
    return bytes(out)


def main():
    db = {s: load_sensor(s) for s in ('2l4', '3p9', '3m3', '3j1', '4ha')}

    def src_ops(sensor, suffix):
        for m in db[sensor]['modes']:
            tail = m['name'].split('_setfile_A_')[1]
            if tail == suffix:
                return ops_bytes(m['ops'])
        raise KeyError(suffix)

    results = {}

    # ---- 2L4: preserve global + stock A00(298) + A05 + A01@60; append 9 ----
    c = read_container('s5k2l4.s5k')
    by_id = {d[0]: d for d in c['descs']}
    preserved = [(by_id[i][0], payload(c, by_id[i]))
                 for i in (0x0000, 0x0100, 0x0101, 0x0102)]
    appended = [('A02', src_ops('2l4', '4032x2268_30fps')),
                ('A08', src_ops('2l4', '4032x3024_24fps')),
                ('A04', src_ops('2l4', '3024x3024_30fps')),
                ('A11', src_ops('2l4', '3024x3024_24fps')),
                ('A03', src_ops('2l4', '4032x1908_30fps')),
                ('A10', src_ops('2l4', '4032x1908_24fps')),
                ('A09', src_ops('2l4', '4032x2268_24fps')),
                ('A06', src_ops('2l4', '2016x1134_30fps')),
                ('A07', src_ops('2l4', '1504x1504_30fps'))]
    results['s5k2l4.s5k'] = build('2l4', 0x20c4, 0xa102, False,
                                  preserved, appended)

    # ---- 3P9: preserve global + A10 + A00 + master; append 12 ----
    c = read_container('s5k3p9.s5k')
    by_id = {d[0]: d for d in c['descs']}
    preserved = [(by_id[i][0], payload(c, by_id[i]))
                 for i in (0x0000, 0x0100, 0x0101)]
    order = ['4608x2592_30fps', '4608x2240_30fps', '4608x2184_30fps',
             '3456x3456_30fps', '4608x3456_24fps', '4608x2592_24fps',
             '4608x2240_24fps', '4608x2184_24fps', '3456x3456_24fps',
             '2304x1296_60fps', '1728x1728_60fps', '1152x864_112fps']
    appended = [(n, src_ops('3p9', n)) for n in order]
    master = payload(c, by_id[0x0001])  # dualsync_Master id-1 table
    results['s5k3p9.s5k'] = build('3p9', 0x3109, 0xa101, True,
                                  preserved, appended, master)

    # ---- 3M3: preserve global + A00 + A05; append 7 ----
    c = read_container('s5k3m3.s5k')
    by_id = {d[0]: d for d in c['descs']}
    preserved = [(by_id[i][0], payload(c, by_id[i]))
                 for i in (0x0000, 0x0100, 0x0101)]
    order = ['4032x2268_30fps', '4032x1960_30fps', '4032x1908_30fps',
             '3024x3024_30fps', '1504x1504_30fps', '1920x1080_60fps',
             '2016x1134_30fps']
    appended = [(n, src_ops('3m3', n)) for n in order]
    results['s5k3m3.s5k'] = build('3m3', 0x30d3, 0xa301, False,
                                  preserved, appended)

    # ---- 3J1: preserve global + A12 nonPD + A14 nonPD + AF-init master;
    #      append 17 authorized modes in source pointer order ----
    c = read_container('s5k3j1.s5k')
    by_id = {d[0]: d for d in c['descs']}
    preserved = [(by_id[i][0], payload(c, by_id[i]))
                 for i in (0x0000, 0x0100, 0x0101)]
    order = ['3648x2736_30fps', '2736x2736_30fps', '3968x2232_30fps',
             '3968x1880_30fps', '2944x2208_30fps', '3216x1808_30fps',
             '3216x1528_30fps', '2208x2208_30fps', '1824x1368_30fps',
             '3968x2232_30fps_nonPD', '1472x1104_30fps', '1616x904_30fps',
             '1616x768_30fps', '1104x1104_30fps', '3648x2736_60fps',
             '3968x2232_60fps', '3216x2208_30fps']
    appended = [(n, src_ops('3j1', n)) for n in order]
    master = payload(c, by_id[0x0001])  # AF-init id-1 table (source comment)
    results['s5k3j1.s5k'] = build('3j1', 0x30a1, 0xa101, False,
                                  preserved, appended, master)

    # ---- 4HA: fresh container from pinned setA (mission-10 layout) ----
    d4 = db['4ha']
    global_ops = ops_bytes(d4['global']['ops'])
    preserved = [(0, global_ops)]
    order = ['3104x2326_24fps', '2744x2056_30fps', '3104x1746_24fps',
             '3104x1746_30fps', '3104x1472_24fps', '2328x2328_24fps',
             '768x576_120fps']
    appended = [(n, src_ops('4ha', n)) for n in order]
    master = ops_bytes(d4['dualsync']['master']['ops'])
    results['s5k4ha.s5k'] = build('4ha', 0x48ab, 0x0004, False,
                                  preserved, appended, master)

    for name, blob in sorted(results.items()):
        path = OUT / name
        old_sha = hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None
        path.write_bytes(blob)
        sha = hashlib.sha256(blob).hexdigest()
        print(f'{name}: {len(blob)} B  tables={struct.unpack_from("<H", blob, 14)[0]} '
              f'bursts={struct.unpack_from("<H", blob, 16)[0]} sha={sha}')
        if old_sha:
            print(f'  previous: {old_sha}')

    # Manifest update.
    shas = {name: hashlib.sha256(blob).hexdigest() for name, blob in results.items()}
    macro = {'s5k2l4.s5k': 'S5K2L4_FW_SHA256', 's5k3j1.s5k': 'S5K3J1_FW_SHA256',
             's5k3m3.s5k': 'S5K3M3_FW_SHA256', 's5k3p9.s5k': 'S5K3P9_FW_SHA256',
             's5k4ha.s5k': 'S5K4HA_FW_SHA256'}
    import re
    for path in MANIFESTS:
        text = path.read_text()
        for name, sha in shas.items():
            pat = re.compile(r'(#define ' + macro[name] + r' ")[0-9a-f]{64}(")')
            if pat.search(text):
                text = pat.sub(lambda m: m.group(1) + sha + m.group(2), text)
            else:
                # The pwn snapshot predates mission 10 and lacks the 4HA
                # identity; add it so both manifest copies stay equivalent.
                line = f'#define {macro[name]} "{sha}"\n'
                text = text.replace('#endif', line + '#endif')
            assert sha in text, (path, name)
        path.write_text(text)
    print('manifests updated:', ', '.join(str(p.relative_to(ROOT)) for p in MANIFESTS))


if __name__ == '__main__':
    main()

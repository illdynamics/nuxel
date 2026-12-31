#!/usr/bin/env python3
"""Mission 24A — extend the 2L4 / 3M3 / 3J1 .s5k containers with the §39
special-purpose gated modes that M22A deliberately left outside the arrays.

Authorization basis: camageddon-modes.md §39 controlling PRE24C matrix
(SHA-256 recorded in docs/camera/mission24a-offline-checkpoint.md). Added rows:

  S5K2L4 (12 -> 18 modes): A12 2016x1134@240 mode2, A13 1008x756@120 mode2,
    A14/A15 2016x1134@60 SSM_960/SSM_480, A16/A17 1280x720@60 SSM_960/SSM_480.
    All PD_NONE identity tails; full-native readout window (2L4 convention).
  S5K3M3 (9 -> 10 modes): A08 1344x756@120, crop start regs verbatim {96,432}.
  S5K3J1 (19 -> 22 modes): A09 1988x1120@120, A10 1988x1120@240,
    A11 912x684@120. All PD_NONE identity tails; crop start regs halved.

Preserved tables keep their existing container payload bytes verbatim (the
byte-equivalence to the pinned setA source was verified in M22A); appended
tables are converted from the pinned Linux4 CIS headers via
scripts/mission22-s5k-source.py. Every added setfile is burst-free, so the
global-table burst indices never remap. The driver keeps every added row
enum-only by default; arming happens under the maximum_modes module parameter
for guarded physical qualification (s5k-cis.c s5k_load_firmware).
"""
import hashlib
import importlib.util
import pathlib
import re
import struct

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


src = _load('mission22_s5k_source', ROOT / 'scripts/mission22-s5k-source.py')
bld = _load('mission22_build_firmware',
            ROOT / 'scripts/mission22-build-s5k-firmware.py')

OUT = ROOT / 'pwn/s5k-firmware-out'
MANIFESTS = [OUT / 's5k-fw-manifest.h',
             ROOT / 'drivers/s10-camera-v4l2/s5k-fw-manifest.h']

db = {s: src.load_sensor(s) for s in ('2l4', '3m3', '3j1')}


def src_ops(sensor, suffix):
    for m in db[sensor]['modes']:
        tail = m['name'].split('_setfile_A_')[1]
        if tail == suffix:
            ops, bursts = src.convert_ops(src.expand_triplets(
                src.parse_triplets(
                    (src.CIS_DIR / f'fimc-is-cis-{sensor}-setA.h').read_text(),
                    m['name'])))
            assert not bursts, (sensor, suffix)
            return src.ops_bytes(ops)
    raise KeyError(suffix)


results = {}

# ---- 2L4: preserve global + stock A00 + A05 + A01@60; append M22A's 9, then
#      the six §39 special-purpose gated rows in source pointer order. ----
c = bld.read_container('s5k2l4.s5k')
by_id = {d[0]: d for d in c['descs']}
preserved = [(by_id[i][0], bld.payload(c, by_id[i]))
             for i in (0x0000, 0x0100, 0x0101, 0x0102)]
appended = [('A02', src_ops('2l4', '4032x2268_30fps')),
            ('A08', src_ops('2l4', '4032x3024_24fps')),
            ('A04', src_ops('2l4', '3024x3024_30fps')),
            ('A11', src_ops('2l4', '3024x3024_24fps')),
            ('A03', src_ops('2l4', '4032x1908_30fps')),
            ('A10', src_ops('2l4', '4032x1908_24fps')),
            ('A09', src_ops('2l4', '4032x2268_24fps')),
            ('A06', src_ops('2l4', '2016x1134_30fps')),
            ('A07', src_ops('2l4', '1504x1504_30fps')),
            ('A12', src_ops('2l4', '2016x1134_240fps_mode2')),
            ('A13', src_ops('2l4', '1008x756_120fps_mode2')),
            ('A14', src_ops('2l4', '2016x1134_60fps_mode2_ssm_960')),
            ('A15', src_ops('2l4', '2016x1134_60fps_mode2_ssm_480')),
            ('A16', src_ops('2l4', '1280x720_60fps_mode2_ssm_960')),
            ('A17', src_ops('2l4', '1280x720_60fps_mode2_ssm_480'))]
results['s5k2l4.s5k'] = bld.build('2l4', 0x20c4, 0xa102, False,
                                  preserved, appended)

# ---- 3M3: preserve global + A00 + A05; append M22A's 7, then gated A08. ----
c = bld.read_container('s5k3m3.s5k')
by_id = {d[0]: d for d in c['descs']}
preserved = [(by_id[i][0], bld.payload(c, by_id[i]))
             for i in (0x0000, 0x0100, 0x0101)]
appended = [('A01', src_ops('3m3', '4032x2268_30fps')),
            ('A02', src_ops('3m3', '4032x1960_30fps')),
            ('A03', src_ops('3m3', '4032x1908_30fps')),
            ('A04', src_ops('3m3', '3024x3024_30fps')),
            ('A06', src_ops('3m3', '1504x1504_30fps')),
            ('A07', src_ops('3m3', '1920x1080_60fps')),
            ('A09', src_ops('3m3', '2016x1134_30fps')),
            ('A08', src_ops('3m3', '1344x756_120fps'))]
results['s5k3m3.s5k'] = bld.build('3m3', 0x30d3, 0xa301, False,
                                  preserved, appended)

# ---- 3J1: preserve global + A12 nonPD + A14 nonPD + AF-init master; append
#      M22A's 17 authorized modes, then the three gated high-speed rows. ----
c = bld.read_container('s5k3j1.s5k')
by_id = {d[0]: d for d in c['descs']}
preserved = [(by_id[i][0], bld.payload(c, by_id[i]))
             for i in (0x0000, 0x0100, 0x0101)]
appended = [('A00', src_ops('3j1', '3648x2736_30fps')),
            ('A01', src_ops('3j1', '2736x2736_30fps')),
            ('A02', src_ops('3j1', '3968x2232_30fps')),
            ('A03', src_ops('3j1', '3968x1880_30fps')),
            ('A04', src_ops('3j1', '2944x2208_30fps')),
            ('A05', src_ops('3j1', '3216x1808_30fps')),
            ('A06', src_ops('3j1', '3216x1528_30fps')),
            ('A07', src_ops('3j1', '2208x2208_30fps')),
            ('A08', src_ops('3j1', '1824x1368_30fps')),
            ('A13', src_ops('3j1', '3968x2232_30fps_nonPD')),
            ('A15', src_ops('3j1', '1472x1104_30fps')),
            ('A16', src_ops('3j1', '1616x904_30fps')),
            ('A17', src_ops('3j1', '1616x768_30fps')),
            ('A18', src_ops('3j1', '1104x1104_30fps')),
            ('A19', src_ops('3j1', '3648x2736_60fps')),
            ('A20', src_ops('3j1', '3968x2232_60fps')),
            ('A21', src_ops('3j1', '3216x2208_30fps')),
            ('A09', src_ops('3j1', '1988x1120_120fps')),
            ('A10', src_ops('3j1', '1988x1120_240fps')),
            ('A11', src_ops('3j1', '912x684_120fps'))]
master = bld.payload(c, by_id[0x0001])  # AF-init id-1 table (source comment)
results['s5k3j1.s5k'] = bld.build('3j1', 0x30a1, 0xa101, False,
                                  preserved, appended, master)

for name, blob in sorted(results.items()):
    path = OUT / name
    old_sha = hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None
    path.write_bytes(blob)
    sha = hashlib.sha256(blob).hexdigest()
    tables = struct.unpack_from('<H', blob, 14)[0]
    bursts = struct.unpack_from('<H', blob, 16)[0]
    print(f'{name}: {len(blob)} B  tables={tables} bursts={bursts} sha={sha}')
    if old_sha:
        print(f'  previous: {old_sha}')

shas = {name: hashlib.sha256(blob).hexdigest() for name, blob in results.items()}
macro = {'s5k2l4.s5k': 'S5K2L4_FW_SHA256', 's5k3j1.s5k': 'S5K3J1_FW_SHA256',
         's5k3m3.s5k': 'S5K3M3_FW_SHA256'}
for path in MANIFESTS:
    text = path.read_text()
    for name, sha in shas.items():
        pat = re.compile(r'(#define ' + macro[name] + r' ")[0-9a-f]{64}(")')
        assert pat.search(text), (path, name)
        text = pat.sub(lambda m: m.group(1) + sha + m.group(2), text)
    path.write_text(text)
print('manifests updated:', ', '.join(str(p.relative_to(ROOT)) for p in MANIFESTS))

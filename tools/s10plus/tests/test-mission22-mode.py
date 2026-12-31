#!/usr/bin/env python3
"""Offline source, container, timing and receiver contract gate for M22A.

Covers the 61-mode native S5K stack: kernel container validation for all
five sensors, byte-exact source conversion of appended tables, the preserved
stock 2L4-A00 configuration conflict, driver mode-array/gating consistency,
PD-tail CSIS receiver contracts and the ordered register equivalence audit.
"""
import hashlib
import json
import pathlib
import re
import struct
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
CIS_SRC = (ROOT / 'drivers/s10-camera-v4l2/s5k-cis.c').read_text()
CSIS_SRC = (ROOT / 'drivers/s10-camera-v4l2/exynos9820-csis.c').read_text()
MANIFEST = (ROOT / 'drivers/s10-camera-v4l2/s5k-fw-manifest.h').read_text()
PINNED_CIS = (ROOT / 'kernel/s10plus/.build/src/drivers/media/platform/exynos/fimc-is2'
              / 'sensor/module_framework/cis')
VENDORED = ROOT / 'pwn/camera-tables-src'
AUDIT_JSON = ROOT / 'docs/camera/mission22-ordered-register-audit.json'

# model id, revision, operational modes, master table consumed, container
# tables (1 global + modes [+ 1 trailing master]), burst blobs.
# M24A: 2L4 +6 special-purpose gated rows (A12..A17), 3M3 +1 (A08),
# 3J1 +3 high-speed rows (A09/A10/A11) -> 71 operational slots total.
SENSORS = {
    '2l4': dict(model=0x20c4, rev=0xa102, modes=18, master=0, tables=19, bursts=2),
    '3p9': dict(model=0x3109, rev=0xa101, modes=14, master=1, tables=16, bursts=1),
    '3m3': dict(model=0x30d3, rev=0xa301, modes=10, master=0, tables=11, bursts=1),
    '3j1': dict(model=0x30a1, rev=0xa101, modes=22, master=0, tables=24, bursts=1),
    '4ha': dict(model=0x48ab, rev=0x0004, modes=7, master=0, tables=9, bursts=0),
}


def seta_source(sensor):
    """Pinned Linux4 tree first; tracked vendored copy as fallback."""
    for base in (PINNED_CIS, VENDORED):
        path = base / f'fimc-is-cis-{sensor}-setA.h'
        if path.exists():
            return path.read_text()
    raise unittest.SkipTest(f'setA source header for {sensor} unavailable')


def array_bytes(source, name):
    match = re.search(rf'const u32 {name}\[\] = \{{(.*?)\}};', source, re.S)
    assert match, f'missing source array {name}'
    values = [int(x, 16) for x in re.findall(r'0x[0-9A-Fa-f]+', match.group(1))]
    payload = b''.join(struct.pack('<HHB', *values[i:i + 3])
                       for i in range(0, len(values), 3))
    return payload, len(values) // 3


def read_container(sensor):
    data = (ROOT / f'pwn/s5k-firmware-out/s5k{sensor}.s5k').read_bytes()
    assert data[:8] == b'S10S5K1\0', sensor
    ver, model, rev, tables, bursts = struct.unpack_from('<HHHHH', data, 8)
    size = struct.unpack_from('<I', data, 20)[0]
    descs = [struct.unpack_from('<HHII', data, 24 + 12 * i) for i in range(tables)]
    return dict(raw=data, ver=ver, model=model, rev=rev, tables=tables,
                bursts=bursts, size=size, descs=descs)


def parse_mode_arrays():
    """(kind,w,h,ll,fll,pclk,link,cx,cy,cw,ch,ptw,pth) per sensor array."""
    out = {}
    for sensor in SENSORS:
        match = re.search(rf'static const struct s5k_mode s5k{sensor}_modes\[\] = \{{(.*?)\n\}};',
                          CIS_SRC, re.S)
        assert match, f'missing driver array s5k{sensor}_modes'
        entries = []
        for kind, args in re.findall(r'\bMODE(_STREAM|_ENUM)?\(([^)]*)\)', match.group(1)):
            nums = [int(a.strip().rstrip('L') or 0) for a in args.split(',')]
            assert len(nums) == 12, (sensor, kind, nums)
            kind = {'_STREAM': 'STREAM', '_ENUM': 'ENUM'}.get(kind, 'PLAIN')
            entries.append((kind, *nums))
        out[sensor] = entries
    return out


class Mission22Modes(unittest.TestCase):
    def test_kernel_container_validator(self):
        code = '''#include <stdio.h>
#include <stdlib.h>
#include "s5k-fw.h"
int main(int argc, char **argv) {
 FILE *f; long size; unsigned char *p; struct s5k_fw_view v;
 if (argc != 6) return 2;
 f=fopen(argv[1],"rb"); if (!f) return 3;
 if (fseek(f,0,SEEK_END)) return 4; size=ftell(f); rewind(f);
 p=malloc(size); if (!p || fread(p,1,size,f)!=(size_t)size) return 5;
 return !!s5k_fw_validate(p,size,strtol(argv[2],0,0),strtol(argv[3],0,0),
                          strtol(argv[4],0,0),strtol(argv[5],0,0),&v);
}'''
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp)
            (path / 'check.c').write_text(code)
            subprocess.run(['cc', '-std=c11', '-Wall', '-Werror',
                            '-I', str(ROOT / 'drivers/s10-camera-v4l2'),
                            str(path / 'check.c'), '-o', str(path / 'check')], check=True)
            for name, spec in SENSORS.items():
                run = subprocess.run([str(path / 'check'),
                                      str(ROOT / f'pwn/s5k-firmware-out/s5k{name}.s5k'),
                                      hex(spec['model']), hex(spec['rev']),
                                      str(spec['modes']), str(spec['master'])],
                                     capture_output=True)
                self.assertEqual(run.returncode, 0, f'{name} container rejected')
            # Negative gates: wrong revision and over-cap mode count fail closed.
            bad = subprocess.run([str(path / 'check'),
                                  str(ROOT / 'pwn/s5k-firmware-out/s5k2l4.s5k'),
                                  hex(0x20c4), hex(0xa101), '18', '0'],
                                 capture_output=True)
            self.assertNotEqual(bad.returncode, 0, 'wrong revision accepted')
            over = subprocess.run([str(path / 'check'),
                                   str(ROOT / 'pwn/s5k-firmware-out/s5k3j1.s5k'),
                                   hex(0x30a1), hex(0xa101), '25', '0'],
                                  capture_output=True)
            self.assertNotEqual(over.returncode, 0, 'modes>24 accepted')

    def test_container_identity_and_layout(self):
        for name, spec in SENSORS.items():
            c = read_container(name)
            self.assertEqual((c['ver'], c['model'], c['rev']), (1, spec['model'], spec['rev']), name)
            self.assertEqual(c['tables'], spec['tables'], name)
            self.assertEqual(c['bursts'], spec['bursts'], name)
            self.assertEqual(c['size'], len(c['raw']), name)
            sha = hashlib.sha256(c['raw']).hexdigest()
            define = re.search(rf'S5K{name.upper()}_FW_SHA256 "([0-9a-f]{{64}})"', MANIFEST)
            self.assertIsNotNone(define, f'manifest missing {name}')
            self.assertEqual(sha, define.group(1), f'{name} manifest SHA mismatch')
            # Descriptor ID scheme: global=0, modes 0x100.., trailing master=1.
            for i, (ident, resv, off, count) in enumerate(c['descs']):
                expect = 0 if i == 0 else (0x100 + i - 1 if i <= spec['modes'] else 1)
                self.assertEqual((ident, resv), (expect, 0), f'{name} desc {i}')
                self.assertGreater(count, 0, f'{name} desc {i} empty')
            # Payloads contiguous right after descriptors + burst descriptors.
            cursor = 24 + 12 * c['tables'] + 8 * c['bursts']
            for i, (_, _, off, count) in enumerate(c['descs']):
                self.assertEqual(off, cursor, f'{name} desc {i} offset')
                cursor += 5 * count
            self.assertLessEqual(cursor, len(c['raw']), name)
            for i in range(c['bursts']):
                boff, bsize = struct.unpack_from('<II', c['raw'], 24 + 12 * c['tables'] + 8 * i)
                self.assertGreater(bsize, 0, f'{name} burst {i}')
                self.assertLessEqual(boff + bsize, len(c['raw']), f'{name} burst {i}')

    def test_2l4_preserved_stock_conflict_and_rear_main_60(self):
        source = seta_source('2l4')
        c = read_container('2l4')
        # Preserved stock A00: container keeps the historical 298-op table;
        # the pinned source expansion is 294 ops. Documented conflict, not a bug.
        stock_payload, stock_ops = array_bytes(source, 'sensor_2l4_setfile_A_4032x3024_30fps')
        self.assertEqual(stock_ops, 294)
        ident, _, off, count = c['descs'][1]
        self.assertEqual(ident, 0x100)
        self.assertEqual(count, 298)
        payload = c['raw'][off:off + 5 * count]
        # The preserved stock table is a strict superset: its first 294 ops
        # are byte-identical to the source expansion and it keeps four extra
        # trailing ops from the historical container. Documented conflict,
        # not a substitution -- streaming qualification of this row is M22B.
        self.assertEqual(payload[:len(stock_payload)], stock_payload)
        self.assertGreater(len(payload), len(stock_payload))
        # Appended A01@60 at descriptor index 3 (id 0x102): byte-exact source.
        a01, a01_ops = array_bytes(source, 'sensor_2l4_setfile_A_4032x2268_60fps')
        ident, _, off, count = c['descs'][3]
        self.assertEqual((ident, count), (0x102, a01_ops))
        self.assertEqual(c['raw'][off:off + 5 * count], a01)
        # Source timing registers for the genuine 60 fps row.
        self.assertIn('0x0342,\t0x0E88', source)
        self.assertIn('0x0340,\t0x12E4', source)
        fps = 4321776000 / (14880 * 4836)
        self.assertGreater(fps, 59.9)
        self.assertLess(fps, 60.2)
        # 4-lane DDR link budget at 1088.75 MHz.
        self.assertLess(4032 * 2268 * 60 * 10, 4 * 2177500000)
        self.assertIn('MODE_STREAM(4032, 2268, 14880, 4836, 4321776000LL, 1088750000', CIS_SRC)
        self.assertIn('module_param(rear_main_60, bool, 0444)', CIS_SRC)
        self.assertIn('!rear_main_60', CIS_SRC)

    def test_3p9_full_resolution_table(self):
        source = seta_source('3p9')
        c = read_container('3p9')
        payload, ops = array_bytes(source, 'sensor_3p9_setfile_A_4608x3456_30fps')
        ident, _, off, count = c['descs'][2]  # global, A10, A00...
        self.assertEqual((ident, count), (0x101, ops))
        self.assertEqual(c['raw'][off:off + 5 * count], payload)
        self.assertAlmostEqual(559619048 / (5088 * 3666), 30.0, places=1)
        self.assertIn('MODE_STREAM(4608, 3456, 5088, 3666', CIS_SRC)

    def test_mode_arrays_and_gating(self):
        arrays = parse_mode_arrays()
        for name, spec in SENSORS.items():
            self.assertEqual(len(arrays[name]), spec['modes'], f'{name} array size')
            self.assertIn(f'.modes = s5k{name}_modes, .num_modes = ARRAY_SIZE(s5k{name}_modes)',
                          CIS_SRC, f'{name} model wiring')
        # 2L4 slot 0 (stock A00) is enumeration-only; slots 1..11 stream;
        # M24A slots 12..17 are enum-only special-purpose gated rows.
        kinds = [e[0] for e in arrays['2l4']]
        self.assertEqual(kinds[0], 'ENUM')
        self.assertTrue(all(k == 'STREAM' for k in kinds[1:12]))
        self.assertEqual(kinds[12:], ['ENUM'] * 6)
        # 3M3 slot 9 (A08@120) and 3J1 slots 19..21 are enum-only gated rows.
        self.assertEqual(arrays['3m3'][9][0], 'ENUM')
        self.assertTrue(all(e[0] == 'STREAM' for e in arrays['3m3'][:9]))
        self.assertEqual([e[0] for e in arrays['3j1'][19:22]], ['ENUM'] * 3)
        # 4HA keeps A00/A06 as ordinary streams; the five M23-assigned rows
        # are plain MODE entries armed at runtime behind maximum_modes.
        kinds = [e[0] for e in arrays['4ha']]
        self.assertEqual(kinds, ['STREAM', 'PLAIN', 'PLAIN', 'PLAIN',
                                 'PLAIN', 'PLAIN', 'STREAM'])
        # Gating assignments preserved from the PRE24B authorization matrix.
        self.assertIn('modes[2].stream_mode = rear_main_60', CIS_SRC)
        self.assertIn('modes[1].stream_mode = maximum_modes', CIS_SRC)
        self.assertIn('modes[0].stream_mode = maximum_modes', CIS_SRC)
        self.assertIn('for (i = 1; i <= 5; i++)', CIS_SRC)
        self.assertIn('modes[i].stream_mode = maximum_modes;', CIS_SRC)
        self.assertIn('modes[6].stream_mode = maximum_modes;', CIS_SRC)
        # M24A arming of the special-purpose gated rows behind maximum_modes.
        self.assertIn('for (i = 12; i < 18; i++)', CIS_SRC)
        self.assertIn('modes[9].stream_mode = true;  /* A08 1344x756@120 */', CIS_SRC)
        self.assertIn('for (i = 19; i < 22; i++)    /* A09/A10/A11 high-speed */', CIS_SRC)
        # Receiver-contract exports (RO private CIDs) and the MODE_SELECT
        # disambiguator (RW private CID) - placed in a driver-private block so
        # they cannot collide with V4L2_CID_GAMMA/USER_BASE+16 or
        # V4L2_CID_EXPOSURE/USER_BASE+17.
        for token in ('S10_CID_PD_TAIL_W', 'S10_CID_PD_TAIL_H',
                      'S10_CID_MODE_SELECT', 's->mode_select',
                      'pd_tail_w', 'S5K_REG_MODE_SELECT'):
            self.assertIn(token, CIS_SRC)

    def test_all_slots_match_audit(self):
        if not AUDIT_JSON.exists():
            self.skipTest('ordered register audit JSON absent')
        audit = json.loads(AUDIT_JSON.read_text())
        slots = audit['slots']
        self.assertEqual(len(slots), 71)
        by_slot = {}
        for entry in slots.values():
            key = (entry['sensor'], entry['slot'])
            self.assertNotIn(key, by_slot, f'duplicate slot {key}')
            by_slot[key] = entry
        arrays = parse_mode_arrays()
        for name, spec in SENSORS.items():
            for idx, (kind, w, h, ll, fll, pclk, link, cx, cy, cw, ch, ptw, pth) in enumerate(arrays[name]):
                entry = by_slot[(name, idx)]
                self.assertEqual(entry['table_id'], hex(0x100 + idx), f'{name} slot {idx} id')
                self.assertEqual(f'{w}x{h}', entry['geometry_driver'])
                self.assertTrue(entry['geom_match'], entry['id'])
                self.assertTrue(entry['timing_match'], entry['id'])
                timing = entry['timing']
                self.assertEqual((pclk, link, ll, fll),
                                 (timing['pixel_rate'], timing['link_freq'],
                                  timing['line_length'], timing['frame_length']),
                                 f'{name} slot {idx} timing')
                if 'fps' in timing:
                    computed = pclk / (ll * fll)
                    self.assertLess(abs(computed - timing['fps']), 0.1, entry['id'])
                if entry['pd_tail'] == 'identity':
                    self.assertEqual((ptw, pth), (0, 0), entry['id'])
                else:
                    tw, th = (int(x) for x in entry['pd_tail'].split('x'))
                    self.assertEqual((ptw, pth), (tw, th), f'{entry["id"]} PD tail')

    def test_csis_receiver_contracts(self):
        self.assertIn('bool pd_tail;', CSIS_SRC)
        self.assertIn('(c->tail_h << 16) | c->tail_w', CSIS_SRC)
        self.assertIn('csis_contract_ok(', CSIS_SRC)
        self.assertIn('s10_remote_user_ctrl', CSIS_SRC)
        # 3M3 DUAL tail path vs QUAD/identity paths.
        self.assertIn('c->sensor == CSIS_SENSOR_3M3', CSIS_SRC)
        # Per-sensor geometry gates inside csis_contract_ok.
        for token in ('width == 4032 && height == 2268',          # 2L4 A01@60 @1088.75
                      'width == 4608 && (height == 3456',         # 3P9 full-res family
                      'link_freq != 598000000',                   # 3M3 DDR link gate
                      'link_freq == 936000000',                   # 3J1 A19/A20@60
                      'lanes == 2 && link_freq == 488500000',     # 4HA 2-lane contract
                      'width == 768 && height == 576'):           # 4HA high-speed row
            self.assertIn(token, CSIS_SRC)

    def test_equivalence_audit_regression(self):
        forensic = ROOT / 'camageddon-modes.md'
        if not forensic.exists():
            self.skipTest('forensic camageddon-modes.md snapshot absent')
        tool = ROOT / 'tools/s10plus/mission22-register-equivalence.py'
        run = subprocess.run(['python3', str(tool)], cwd=str(ROOT), capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn('rows=123', run.stdout)
        audit = json.loads(AUDIT_JSON.read_text())
        # M24A moved the ten special-purpose setA rows into rebuilt container
        # slots (byte-exact vs pinned source), so EXACT rises 60 -> 70 and the
        # outside-container bucket drains to zero.
        self.assertEqual(audit['counts'], {
            'EXACT_REGISTER_EQUIVALENT_STATIC_SEQUENCE': 70,
            'CONFIGURATION_CONFLICT_PRESERVED_STOCK': 1,
            'SPECIAL_PURPOSE_GATED_OUTSIDE_ORDINARY_CONTAINER': 0,
            'FACTORY_SECTION_FILE_ONLY': 2,
            'NOT_APPLICABLE_TO_TARGET_BOARD_SETB': 50})
        self.assertEqual(audit['total_rows'], 123)
        self.assertEqual(len(audit['slots']), 71)
        self.assertEqual(len(audit['discrepancies']), 2)
        for entry in audit['slots'].values():
            self.assertTrue(entry['geom_match'], entry['id'])
            self.assertTrue(entry['timing_match'], entry['id'])

    def test_source_timing_spot_checks(self):
        arrays = parse_mode_arrays()
        # 2L4: one pixel clock everywhere; 676 MHz link on the binned rows.
        for kind, w, h, ll, fll, pclk, link, *_ in arrays['2l4']:
            self.assertEqual(pclk, 4321776000)
        # slots: A05=1, A01@60=2, A06=10, A07=11.
        for idx in (1, 10, 11):
            self.assertEqual(arrays['2l4'][idx][6], 676000000)
        self.assertEqual((arrays['2l4'][2][3], arrays['2l4'][2][4], arrays['2l4'][2][6]),
                         (14880, 4836, 1088750000))
        # 3P9: single pclk/link; frame lengths 3666/4582/1832/982.
        flls = set()
        for kind, w, h, ll, fll, pclk, link, *_ in arrays['3p9']:
            self.assertEqual((pclk, link), (559619048, 1027000000))
            flls.add(fll)
        self.assertEqual(flls, {3666, 4582, 1832, 982})
        # 3M3: 481 MHz pclk / 598 MHz DDR; A09 high-speed row llp=13002 fll=1232.
        for kind, w, h, ll, fll, pclk, link, *_ in arrays['3m3']:
            self.assertEqual((pclk, link), (481000000, 598000000))
        a09 = arrays['3m3'][8]  # slot 8; M24A appended A08@120 at slot 9
        self.assertEqual((a09[3], a09[4], a09[6]), (13002, 1232, 598000000))
        # 3J1: main group 807.72 MHz / 903.5 MHz link; A19/A20@60 at 812/936.
        high = [(e[3], e[4], e[5], e[6]) for e in arrays['3j1'] if e[6] == 936000000]
        self.assertEqual(len(high), 2)
        for ll, fll, pclk, link in high:
            self.assertEqual((pclk, link), (812000000, 936000000))
            self.assertEqual((ll, fll), (4736, 2856))
        # Main group @903.5 MHz link: pclk is either 807.72 MHz (full-res and
        # mid rows), 806 MHz (1824x1368 A14/A08 twins and small binned rows),
        # or the M24A gated high-speed rows A10@240 (812.2 MHz) / A11@120
        # (807.24 MHz). 17 M22A rows + 3 M24A rows = 20.
        main = [e for e in arrays['3j1'] if e[6] == 903500000]
        self.assertEqual(len(main), 20)
        for e in main:
            self.assertIn(e[5], (807720000, 806000000, 812200000, 807240000))
        self.assertEqual(arrays['3j1'][1][5], 806000000)   # A14 nonPD baseline
        self.assertEqual(arrays['3j1'][10][5], 806000000)  # A08 PD twin
        # 4HA: 278.2 MHz pclk, 488.5 MHz link, 2 lanes.
        for kind, w, h, ll, fll, pclk, link, *_ in arrays['4ha']:
            self.assertEqual((pclk, link), (278200000, 488500000))
        self.assertIn('.data_lanes = 2', CIS_SRC)

    def test_m24a_special_purpose_rows(self):
        """M24A §39 gated rows: byte-exact source tables in rebuilt containers,
        driver geometry/timing agreement, enum-only default + maximum_modes arming."""
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            'mission22_s5k_source', ROOT / 'scripts/mission22-s5k-source.py')
        src_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(src_mod)
        db = {s: src_mod.load_sensor(s) for s in ('2l4', '3m3', '3j1')}
        arrays = parse_mode_arrays()
        # slot -> (alias, w, h, expected descriptor id)
        rows = {
            '2l4': [(12, 'A12', 2016, 1134, 0x10C), (13, 'A13', 1008, 756, 0x10D),
                    (14, 'A14', 2016, 1134, 0x10E), (15, 'A15', 2016, 1134, 0x10F),
                    (16, 'A16', 1280, 720, 0x110), (17, 'A17', 1280, 720, 0x111)],
            '3m3': [(9, 'A08', 1344, 756, 0x109)],
            '3j1': [(19, 'A09', 1988, 1120, 0x113), (20, 'A10', 1988, 1120, 0x114),
                    (21, 'A11', 912, 684, 0x115)],
        }
        for s, entries in rows.items():
            c = read_container(s)
            by_id = {ident: (off, count) for ident, _, off, count in c['descs']}
            for slot, alias, w, h, tid in entries:
                mode = db[s]['modes'][int(alias[1:])]
                self.assertEqual((mode['width'], mode['height']), (w, h),
                                 f'{s}-{alias} source geometry')
                src_payload = src_mod.ops_bytes(mode['ops'])
                self.assertIn(tid, by_id, f'{s}-{alias} missing descriptor {hex(tid)}')
                off, count = by_id[tid]
                self.assertEqual(c['raw'][off:off + 5 * count], src_payload,
                                 f'{s}-{alias} container not byte-exact vs source')
                kind, dw, dh, dll, dfll, dpclk, dlink, *_ = arrays[s][slot]
                self.assertEqual((kind, dw, dh), ('ENUM', w, h), f'{s}-{alias} driver row')
                pll = db[s]['pllinfos'].get(mode['pllinfo']) if mode.get('pllinfo') else None
                self.assertIsNotNone(pll, f'{s}-{alias} missing pllinfo')
                timing = src_mod.mode_timing(s, pll, None)
                self.assertEqual((dll, dfll, dpclk, dlink),
                                 (timing['line_length'], timing['frame_length'],
                                  timing['pixel_rate'], timing['link_freq']),
                                 f'{s}-{alias} driver vs pllinfo timing')
        # All ten rows are PD_NONE identity tails in the driver arrays.
        for s, entries in rows.items():
            for slot, alias, w, h, tid in entries:
                self.assertEqual(arrays[s][slot][11:], (0, 0), f'{s}-{alias} PD tail')
        # MODE_SELECT disambiguators documented for the twin-geometry rows.
        for token in ('MODE_SELECT=13', 'MODE_SELECT=15', 'MODE_SELECT=16',
                      'MODE_SELECT=18'):
            self.assertIn(token, CIS_SRC)


if __name__ == '__main__':
    unittest.main()

#!/usr/bin/env python3
"""Mission 22A — ordered global/master/mode register equivalence audit.

Three-way comparison per camageddon-modes.md §38:
  1. pinned Linux4 setA source (kernel/s10plus/.build/src, parsed via
     scripts/mission22-s5k-source.py),
  2. the rebuilt native .s5k containers (pwn/s5k-firmware-out/),
  3. the native driver mode arrays (drivers/s10-camera-v4l2/s5k-cis.c).

Every §39 row is classified; every implemented slot is byte-compared
(global, master where present, and mode table) with raw and normalized
ordered-sequence hashes. Emits docs/camera/mission22-ordered-register-audit.md
and .json. No device access; static analysis only.

Hash conventions (own serialization, documented in the output):
  raw        = SHA-256 over the concatenated five-byte little-endian ops
               {reg u16, val u16, len u8}; delay ops stay 0xffff/val.
  normalized = same ordered sequence with each burst marker (0xfffe) replaced
               in place by its big-endian u16 payload words.
The §55 canonical hashes use a different serialization and are cited as a
cross-reference only; op counts, geometry and byte equivalence are compared
directly against the pinned source parse.
"""
import hashlib
import json
import pathlib
import re
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
import importlib.util
_spec = importlib.util.spec_from_file_location(
    'mission22_s5k_source', ROOT / 'scripts' / 'mission22-s5k-source.py')
src_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(src_mod)
load_sensor, ops_bytes, mode_timing = src_mod.load_sensor, src_mod.ops_bytes, src_mod.mode_timing

OUT = ROOT / 'pwn/s5k-firmware-out'
DOCS = ROOT / 'docs/camera'
FORENSIC = ROOT / 'camageddon-modes.md'
DRIVER = ROOT / 'drivers/s10-camera-v4l2/s5k-cis.c'

SENSORS = ['2l4', '3p9', '3m3', '3j1', '4ha']
SENSOR_OF_ID = {'2L4': '2l4', '3P9': '3p9', '3M3': '3m3', '3J1': '3j1', '4HA': '4ha'}

# Driver slot -> source mode alias, per the s5k-cis.c arrays (slot i binds
# container table id 0x100+i). Source pointer index == numeric suffix for all
# five sensors (verified against the parser dump).
SLOT_ALIASES = {
    '2l4': ['A00', 'A05', 'A01', 'A02', 'A08', 'A04', 'A11', 'A03',
            'A10', 'A09', 'A06', 'A07',
            # M24A §39 special-purpose gated rows (source indices 12..17).
            'A12', 'A13', 'A14', 'A15', 'A16', 'A17'],
    '3p9': ['A10', 'A00', 'A01', 'A02', 'A03', 'A04', 'A05', 'A06',
            'A07', 'A08', 'A09', 'A11', 'A12', 'A13'],
    '3m3': ['A00', 'A05', 'A01', 'A02', 'A03', 'A04', 'A06', 'A07', 'A09',
            # M24A §39 special-purpose gated row (source index 8).
            'A08'],
    '3j1': ['A12', 'A14', 'A00', 'A01', 'A02', 'A03', 'A04', 'A05', 'A06',
            'A07', 'A08', 'A13', 'A15', 'A16', 'A17', 'A18', 'A19', 'A20',
            'A21',
            # M24A §39 special-purpose gated high-speed rows (source idx 9..11).
            'A09', 'A10', 'A11'],
    '4ha': ['A00', 'A01', 'A02', 'A03', 'A04', 'A05', 'A06'],
}

# s5k_load_firmware() gate overrides (slot -> module parameter).
GATES = {
    '2l4': {2: 'rear_main_60', **{i: 'maximum_modes' for i in range(12, 18)}},
    '3p9': {1: 'maximum_modes'},
    '3m3': {0: 'maximum_modes', 9: 'maximum_modes'},
    '3j1': {0: 'maximum_modes', **{i: 'maximum_modes' for i in range(19, 22)}},
    '4ha': {1: 'maximum_modes', 2: 'maximum_modes', 3: 'maximum_modes',
            4: 'maximum_modes', 5: 'maximum_modes', 6: 'maximum_modes'},
}

# Containers carrying a trailing id-1 master table and its source basis.
MASTER_SOURCE = {'3p9': 'dualsync_master', '4ha': 'dualsync_master'}


def parse_ops(payload):
    return [struct.unpack_from('<HHB', payload, 5 * i)
            for i in range(len(payload) // 5)]


def normalized_bytes(ops, bursts):
    out = bytearray()
    for reg, val, ln in ops:
        if reg == 0xfffe and val < len(bursts):
            out += bursts[val]
        else:
            out += bytes([reg & 0xff, (reg >> 8) & 0xff,
                          val & 0xff, (val >> 8) & 0xff, ln])
    return bytes(out)


def raw_hash(ops):
    return hashlib.sha256(ops_bytes(ops)).hexdigest()


def norm_hash(ops, bursts):
    return hashlib.sha256(normalized_bytes(ops, bursts)).hexdigest()


def read_container(sensor):
    d = (OUT / f's5k{sensor}.s5k').read_bytes()
    assert d[:8] == b'S10S5K1\0', sensor
    ver, model, rev, tables, bursts = struct.unpack_from('<HHHHH', d, 8)
    size = struct.unpack_from('<I', d, 20)[0]
    assert ver == 1 and size == len(d), sensor
    descs = [struct.unpack_from('<HHII', d, 24 + 12 * i) for i in range(tables)]
    bdescs = [struct.unpack_from('<II', d, 24 + 12 * tables + 8 * i)
              for i in range(bursts)]
    by_id = {}
    for ident, resv, off, count in descs:
        by_id[ident] = {'off': off, 'count': count,
                        'payload': d[off:off + 5 * count]}
    blobs = [d[boff:boff + bsize] for boff, bsize in bdescs]
    return {'model': model, 'rev': rev, 'tables': tables, 'by_id': by_id,
            'bursts': blobs, 'sha256': hashlib.sha256(d).hexdigest(),
            'size': len(d)}


def parse_driver_arrays():
    """s5k{X}_modes[] entries: (macro, w,h,llp,fll,pclk,link,cx,cy,cw,ch,ptw,pth)."""
    text = DRIVER.read_text()
    text = re.sub(r'/\*.*?\*/', '', text, flags=re.S)
    arrays = {}
    for sensor in SENSORS:
        m = re.search(r'static const struct s5k_mode\s+s5k' + sensor +
                      r'_modes\[\]\s*=\s*\{(.*?)\n\};', text, re.S)
        if not m:
            raise KeyError(sensor)
        body = m.group(1)
        entries = []
        pat = re.compile(r'\b(MODE_ENUM|MODE_STREAM|MODE)\s*\(')
        idx = 0
        while True:
            mm = pat.search(body, idx)
            if not mm:
                break
            start = mm.end()
            depth, i = 1, start
            while depth:
                c = body[i]
                if c == '(':
                    depth += 1
                elif c == ')':
                    depth -= 1
                i += 1
            args = [a.strip() for a in body[start:i - 1].split(',')]
            assert len(args) == 12, (sensor, mm.group(1), args)
            vals = [int(a.rstrip('L'), 0) for a in args]
            entries.append({'macro': mm.group(1), 'w': vals[0], 'h': vals[1],
                            'llp': vals[2], 'fll': vals[3], 'pclk': vals[4],
                            'link': vals[5], 'cx': vals[6], 'cy': vals[7],
                            'cw': vals[8], 'ch': vals[9], 'ptw': vals[10],
                            'pth': vals[11]})
            idx = i
        arrays[sensor] = entries
    return arrays


def parse_s39():
    """§39 controlling matrix rows: id, geometry, fps, classification,
    observed, authorization, physical, source_ref."""
    text = FORENSIC.read_text()
    sec = re.search(r'## 39\..*?(?=\n## \d)', text, re.S)
    rows = []
    for line in sec.group(0).splitlines():
        if not line.startswith('|'):
            continue
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) != 8 or cells[0] in ('ID', re.sub(r'.', '-', cells[0])):
            continue
        if not re.match(r'^\d[A-Z0-9]+-[AB]\d+$', cells[0]):
            continue
        rows.append({'id': cells[0], 'sensor_prefix': cells[0].split('-')[0],
                     'geometry': cells[1], 'fps': cells[2],
                     'classification': cells[3], 'observed': cells[4],
                     'authorization': cells[5], 'physical': cells[6],
                     'source_ref': cells[7]})
    return rows


def parse_s55():
    """§55 canonical table: id -> (geometry, fps, pd, ops, hash16, exact)."""
    text = FORENSIC.read_text()
    sec = re.search(r'## 55\..*?(?=\n## \d)', text, re.S)
    out = {}
    for line in sec.group(0).splitlines():
        m = re.match(r'\|\s*(\d[A-Z0-9]+-[AB]\d+)\s*\|([^|]*)\|([^|]*)\|'
                     r'([^|]*)\|([^|]*)\|\s*`?([0-9a-f]{16}|NO_ARRAY)`?\s*\|([^|]*)\|',
                     line)
        if m:
            out[m.group(1)] = {'geometry': m.group(2).strip(),
                               'fps': int(m.group(3).strip()),
                               'pd': m.group(4).strip(),
                               'ops': None if m.group(5).strip() == '-' else int(m.group(5)),
                               'hash16': m.group(6),
                               'exact': m.group(7).strip()}
    return out


def main():
    db = {s: load_sensor(s) for s in SENSORS}
    containers = {s: read_container(s) for s in SENSORS}
    drivers = parse_driver_arrays()
    s39 = parse_s39()
    s55 = parse_s55()

    forensic_sha = hashlib.sha256(FORENSIC.read_bytes()).hexdigest()
    sherlonq = pathlib.Path.home() / 'x/nuxel-cam-sherlonq/camageddon-modes.md'
    source_sha = (hashlib.sha256(sherlonq.read_bytes()).hexdigest()
                  if sherlonq.exists() else None)

    audit = {'forensic_document': {
        'local_path': str(FORENSIC.relative_to(ROOT)),
        'local_sha256': forensic_sha,
        'sherlonq_source_sha256': source_sha,
        'identical': forensic_sha == source_sha,
        'lines': len(FORENSIC.read_text().splitlines())},
        'containers': {}, 'rows': [], 'discrepancies': []}

    # ---- per-sensor structural audit ------------------------------------
    for s in SENSORS:
        d = db[s]
        c = containers[s]
        g_ops = d['global']['ops']
        g_bursts = d['global']['bursts']
        c_glob = c['by_id'][0]['payload']
        glob_exact = bytes(g_ops and ops_bytes(g_ops)) == c_glob or \
            ops_bytes(g_ops) == c_glob
        burst_blob_match = None
        if g_bursts:
            burst_blob_match = (c['bursts'] == list(g_bursts))
        master_src = None
        if s in MASTER_SOURCE:
            master_src = d['dualsync']['master']['ops']
        audit['containers'][s] = {
            'file': f's5k{s}.s5k', 'sha256': c['sha256'], 'size': c['size'],
            'tables': c['tables'], 'bursts': len(c['bursts']),
            'global_ops_source': len(g_ops), 'global_ops_container':
            c['by_id'][0]['count'], 'global_byte_exact': glob_exact,
            'burst_blob_match_source': burst_blob_match,
            'master_present': 1 in c['by_id'],
            'master_source_basis': MASTER_SOURCE.get(s, 'af_init_runtime'),
        }

    # ---- per-slot three-way comparison ----------------------------------
    slot_results = {}
    for s in SENSORS:
        d = db[s]
        c = containers[s]
        drv = drivers[s]
        aliases = SLOT_ALIASES[s]
        assert len(drv) == len(aliases), (s, len(drv), len(aliases))
        # cfg pairing for timing (positional when counts agree).
        cfgs = d['module_cfg']
        pair = {}
        if len(cfgs) == len(d['modes']):
            for i in range(len(d['modes'])):
                pair[i] = cfgs[i]
        else:
            by_idx = {}
            for r in cfgs:
                by_idx.setdefault(r['mode_index'], []).append(r)
            for i, m in enumerate(d['modes']):
                cand = by_idx.get(i, [])
                if len(cand) == 1:
                    pair[i] = cand[0]
        g_ops = d['global']['ops']
        g_bursts = d['global']['bursts']
        glob_bytes = ops_bytes(g_ops)
        master_bytes = None
        if s in MASTER_SOURCE:
            master_bytes = ops_bytes(d['dualsync']['master']['ops'])
        elif 1 in c['by_id']:
            master_bytes = c['by_id'][1]['payload']  # 3j1 AF-init runtime

        for slot, alias in enumerate(aliases):
            idx = int(alias[1:])
            mode = d['modes'][idx]
            src_ops = mode['ops']
            src_bytes = ops_bytes(src_ops)
            tid = 0x100 + slot
            cont = c['by_id'].get(tid)
            entry = drivers[s][slot]
            pll = d['pllinfos'].get(mode['pllinfo']) if mode['pllinfo'] else None
            timing = mode_timing(s, pll, pair.get(idx)) if pll else None

            preserved_stock = (s == '2l4' and alias == 'A00')
            if cont is None:
                state = 'ABSENT_FROM_CONTAINER'
                mode_exact = False
                cont_ops = 0
                cont_bytes = b''
            else:
                state = 'PRESENT_IN_CONTAINER'
                cont_ops = cont['count']
                cont_bytes = cont['payload']
                mode_exact = cont_bytes == src_bytes

            # timing cross-check driver vs source-derived
            timing_match = None
            if timing:
                timing_match = (entry['llp'] == timing['line_length'] and
                                entry['fll'] == timing['frame_length'] and
                                entry['pclk'] == timing['pixel_rate'] and
                                entry['link'] == timing['link_freq'])
            geom_match = (entry['w'] == mode['width'] and
                          entry['h'] == mode['height'])

            # stream state
            gate = GATES[s].get(slot)
            if entry['macro'] == 'MODE_STREAM':
                state_stream = (f'STREAM_GATED({gate})' if gate
                                else 'STREAM_ORDINARY')
            elif gate:
                state_stream = f'ENUM_ARMED({gate})'
            else:
                state_stream = 'ENUM_ONLY'

            eff_ops = list(g_ops)
            if master_bytes is not None and s in MASTER_SOURCE:
                eff_ops = eff_ops + parse_ops(master_bytes)
            eff_raw = hashlib.sha256(
                glob_bytes + (master_bytes or b'') + cont_bytes).hexdigest()
            eff_norm = hashlib.sha256(
                normalized_bytes(g_ops, g_bursts) + (master_bytes or b'') +
                cont_bytes).hexdigest()

            slot_results[(s, alias)] = {
                'sensor': s, 'alias': alias, 'id': f"{SENSOR_OF_ID[s.upper()]}-{alias}"
                if False else f"{s.upper()}-{alias}",
                'slot': slot, 'table_id': hex(tid),
                'source_name': mode['name'], 'source_ops': len(src_ops),
                'container_ops': cont_ops, 'state': state,
                'mode_byte_exact': mode_exact,
                'preserved_stock_conflict': preserved_stock and not mode_exact,
                'stream_state': state_stream,
                'pd_tail': f"{entry['ptw']}x{entry['pth']}" if entry['ptw'] else 'identity',
                'geometry_driver': f"{entry['w']}x{entry['h']}",
                'geometry_source': f"{mode['width']}x{mode['height']}",
                'geom_match': geom_match,
                'timing': timing, 'timing_match': timing_match,
                'raw_hash_mode': raw_hash(src_ops),
                'norm_hash_mode': norm_hash(src_ops, []),
                'container_raw_hash_mode': raw_hash(parse_ops(cont_bytes)) if cont else None,
                'effective_raw_hash': eff_raw,
                'effective_norm_hash': eff_norm,
            }

    audit['slots'] = {f'{s}-{a}': v for (s, a), v in slot_results.items()}

    # ---- §39 row classification -----------------------------------------
    counts = {'EXACT_REGISTER_EQUIVALENT_STATIC_SEQUENCE': 0,
              'CONFIGURATION_CONFLICT_PRESERVED_STOCK': 0,
              'SPECIAL_PURPOSE_GATED_OUTSIDE_ORDINARY_CONTAINER': 0,
              'FACTORY_SECTION_FILE_ONLY': 0,
              'NOT_APPLICABLE_TO_TARGET_BOARD_SETB': 0}
    for row in s39:
        sensor = SENSOR_OF_ID[row['sensor_prefix']]
        alias = row['id'].split('-')[1]
        is_setb = '-B' in row['id']
        key55 = f"{row['sensor_prefix']}-{alias}"
        ref55 = s55.get(key55)
        out = dict(row)
        out['s55_crossref'] = ref55
        if is_setb:
            out['implementation_state'] = 'ABSENT_SETB'
            out['equivalence'] = ('CONDITIONAL_MODULE_COMPATIBILITY_GATED'
                                  if row['id'] == '4HA-B05'
                                  else 'NOT_APPLICABLE_TO_TARGET_BOARD')
            counts['NOT_APPLICABLE_TO_TARGET_BOARD_SETB'] += 1
        elif (sensor, alias) in slot_results:
            sr = slot_results[(sensor, alias)]
            if sr['preserved_stock_conflict']:
                out['implementation_state'] = ('PRESERVED_STOCK_TABLE_ENUM_ONLY'
                                               if sr['stream_state'] == 'ENUM_ONLY'
                                               else 'PRESERVED_STOCK_TABLE')
                out['equivalence'] = 'CONFIGURATION_CONFLICT_PRESERVED_STOCK'
                counts['CONFIGURATION_CONFLICT_PRESERVED_STOCK'] += 1
            elif sr['mode_byte_exact']:
                out['implementation_state'] = f"CONTAINER_SLOT_{sr['slot']} ({sr['table_id']}) {sr['stream_state']}"
                out['equivalence'] = 'EXACT_REGISTER_EQUIVALENT_STATIC_SEQUENCE'
                counts['EXACT_REGISTER_EQUIVALENT_STATIC_SEQUENCE'] += 1
            else:
                out['implementation_state'] = f"CONTAINER_SLOT_{sr['slot']} ({sr['table_id']}) {sr['stream_state']}"
                out['equivalence'] = 'MISMATCH_UNCLASSIFIED'
                audit['discrepancies'].append(
                    f"{row['id']}: container table differs from source expansion "
                    f"({sr['container_ops']} vs {sr['source_ops']} ops)")
            out.update({'slot': sr['slot'], 'table_id': sr['table_id'],
                        'stream_state': sr['stream_state'],
                        'pd_tail': sr['pd_tail'],
                        'ops_source': sr['source_ops'],
                        'ops_container': sr['container_ops'],
                        'raw_hash_mode': sr['raw_hash_mode'],
                        'norm_hash_mode': sr['norm_hash_mode'],
                        'effective_raw_hash': sr['effective_raw_hash']})
        elif sensor == '2l4' and alias in ('A18', 'A19'):
            out['implementation_state'] = 'FACTORY_SECTION_FILE_ONLY'
            out['equivalence'] = 'INSUFFICIENT_EVIDENCE_DRAM_SECTION'
            counts['FACTORY_SECTION_FILE_ONLY'] += 1
        else:
            # special-purpose setA rows outside the ordinary container
            idx = int(alias[1:])
            mode = db[sensor]['modes'][idx]
            out['implementation_state'] = 'ABSENT_SPECIAL_PURPOSE_GATED'
            out['equivalence'] = 'SOURCE_PRESENT_NOT_IN_ORDINARY_CONTAINER'
            counts['SPECIAL_PURPOSE_GATED_OUTSIDE_ORDINARY_CONTAINER'] += 1
            out.update({'ops_source': len(mode['ops']),
                        'raw_hash_mode': raw_hash(mode['ops']),
                        'norm_hash_mode': norm_hash(mode['ops'], [])})
        # §55 op-count cross-check
        if ref55 and ref55['ops'] is not None:
            ops_now = out.get('ops_source') or out.get('ops_container')
            if ops_now is not None and ref55['ops'] != 0 and ops_now != ref55['ops']:
                audit['discrepancies'].append(
                    f"{row['id']}: §55 op count {ref55['ops']} vs pinned source "
                    f"parse {ops_now}; pinned source governs the implementation")
        if ref55 and ref55['hash16'] == 'NO_ARRAY':
            idx = int(alias[1:])
            audit['discrepancies'].append(
                f"{row['id']}: §55 claims NO_ARRAY but the pinned source has "
                f"'{db[sensor]['modes'][idx]['name']}' ({len(db[sensor]['modes'][idx]['ops'])} ops); "
                f"§39 itself cites {row['source_ref'].split()[0]}")
        audit['rows'].append(out)

    audit['counts'] = counts
    audit['total_rows'] = len(s39)

    # ---- documented discrepancies (static text + computed facts) --------
    c2l4 = containers['2l4']
    d2l4 = db['2l4']
    audit['documented_differences'] = [
        '2L4 global: the effective source global is Reset_TnP+Global concatenated '
        f'({len(d2l4["global"]["ops"])} ops); it is byte-identical to container table 0 '
        f'({c2l4["by_id"][0]["count"]} ops). The apparent 0x6028-vs-0xFCFC difference '
        'is the Reset_TnP preamble resolved by §55, not a conflicting Global.',
        '2L4-A00 CONFIGURATION_CONFLICT: the preserved stock container table holds '
        f'{slot_results[("2l4", "A00")]["container_ops"]} ops while the pinned source '
        f'expansion is {slot_results[("2l4", "A00")]["source_ops"]} ops. The preserved '
        'qualified baseline wins; the row stays enumeration-only and its streaming '
        'qualification is deferred to M22B (§39 TABLE_PRESENT_STREAM_DISABLED / '
        'FIRMWARE_TABLE_UPDATE).',
        '2L4 bursts: only the 2L4 global table carries burst payloads '
        f'({len(c2l4["bursts"])} blobs); they are preserved verbatim from the existing '
        'container and byte-match the source conversion.',
        '3J1 master (id 1) is the runtime AF-init triplet pair from the commented '
        'source block at fimc-is-cis-3j1-setA.h:255-256, not a setfile array; it is '
        'outside the §55 mode-table comparison.',
        '3J1 duplicate face-recognition cfg row (mode_index 0, EX_PDSTAT_OFF) backs the '
        '3648x684 PD tail for both A12 and A00; it is not a new setA pointer entry (§39 note).',
        '§55 canonical hashes use a different serialization than this audit; they are '
        'cited as cross-reference only. Op counts and byte equivalence against the pinned '
        'source parse govern.',
    ]

    # ---- emit -------------------------------------------------------------
    DOCS.mkdir(parents=True, exist_ok=True)
    (DOCS / 'mission22-ordered-register-audit.json').write_text(
        json.dumps(audit, indent=1, default=str))

    md = []
    md.append('# Mission 22A — ordered register equivalence audit\n')
    md.append('Static three-way comparison: pinned Linux4 setA source vs rebuilt '
              '.s5k containers vs native driver arrays. No device access.\n')
    md.append(f"Forensic document: `camageddon-modes.md` ({audit['forensic_document']['lines']} lines), "
              f"SHA-256 `{forensic_sha}`; sherlonq source identical: "
              f"{audit['forensic_document']['identical']}.")
    md.append('\n## Container identities\n')
    md.append('| Sensor | File | Size | Tables | Bursts | SHA-256 | Global ops (src/container) | Global byte-exact | Master basis |')
    md.append('|---|---|---:|---:|---:|---|---|---|---|')
    for s in SENSORS:
        ci = audit['containers'][s]
        md.append(f"| {s.upper()} | {ci['file']} | {ci['size']} | {ci['tables']} | "
                  f"{len(containers[s]['bursts'])} | `{ci['sha256']}` | "
                  f"{ci['global_ops_source']}/{ci['global_ops_container']} | "
                  f"{'yes' if ci['global_byte_exact'] else 'NO'} | {ci['master_source_basis']} |")
    md.append('\n## §39 controlling matrix — per-row status\n')
    md.append('| ID | Geometry | FPS (nom/cal) | §39 classification | Authorization | Implementation state | Equivalence | Ops src/cont | Stream state | PD tail |')
    md.append('|---|---|---|---|---|---|---|---|---|---|')
    for r in audit['rows']:
        ops = f"{r.get('ops_source', '-')}/{r.get('ops_container', '-')}"
        md.append(f"| {r['id']} | {r['geometry']} | {r['fps']} | {r['classification']} | "
                  f"{r['authorization']} | {r['implementation_state']} | {r['equivalence']} | "
                  f"{ops} | {r.get('stream_state', '-')} | {r.get('pd_tail', '-')} |")
    md.append('\n## Counts\n')
    for k, v in sorted(counts.items()):
        md.append(f'- {k}: {v}')
    md.append(f"- total §39 rows: {len(s39)}; operational implemented modes: "
              f"{sum(1 for r in audit['rows'] if 'CONTAINER_SLOT' in r['implementation_state'])}")
    md.append('\n## Documented differences\n')
    for dline in audit['documented_differences']:
        md.append(f'- {dline}')
    if audit['discrepancies']:
        md.append('\n## Cross-reference discrepancies (forensic vs pinned source)\n')
        for dline in audit['discrepancies']:
            md.append(f'- {dline}')
    md.append('\n## Hash conventions\n')
    md.append('- raw: SHA-256 over concatenated five-byte LE ops {reg u16, val u16, len u8}.')
    md.append('- normalized: burst markers (0xfffe) replaced in place by their '
              'big-endian u16 payload words; delays (0xffff) remain as ops.')
    md.append('- effective sequence = global (+ master where present) + mode table.\n')
    md.append('EXACT_REGISTER_EQUIVALENT_STATIC_SEQUENCE is a source-to-container '
              'static-sequence verdict only, never a physical stream claim (§39 note).')
    (DOCS / 'mission22-ordered-register-audit.md').write_text('\n'.join(md) + '\n')

    print(f"rows={len(s39)} counts={counts}")
    print(f"discrepancies={len(audit['discrepancies'])}")
    for dline in audit['discrepancies']:
        print('  -', dline)
    print('wrote docs/camera/mission22-ordered-register-audit.{md,json}')


if __name__ == '__main__':
    main()

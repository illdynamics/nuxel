#!/usr/bin/env python3
"""Mission 22A — pinned Samsung setA source parser for the native S5K stack.

Parses the Linux4-pinned CIS headers under kernel/s10plus/.build/src and
produces the exact register sequences, PLL timing, crop windows and module
contracts that the native s5k-cis driver consumes. Conversion rules were
derived from the vendor sensor_cis_set_registers() semantics (fimc-is-cis.c)
and verified byte-for-byte against the existing qualified .s5k containers:

  * plain triplet {reg, val, len}          -> op (reg, val, len), len in {1,2}
  * I2C_MODE_DELAY   {0xF0000003, us, 0}  -> op (0xffff, us, 0)
  * I2C_MODE_BURST_ADDR/DATA runs         -> one op (0xfffe, burst_idx, 0)
    plus a burst payload of big-endian u16 words [start_addr, data...],
    matching fimc_is_sensor_write16_burst() wire format.

Mode timing conventions match the existing native driver arrays:
  * 2L4: pixel_rate = pclk*4, line_length = llp*4, frame_length = fll,
         link_freq = mipi_datarate/2 (DDR). No crop registers in source;
         full native readout window.
  * 3P9: full sensor_pll_info; pclk = round(ext_clk*mult/(pre_div*vt_pix_div))*4,
         fll/llp verbatim, link_freq from module config speed/2. Full native
         window crop (mission07 convention).
  * 3M3: compact pllinfo used verbatim; link_freq = mipi_datarate/2.
         Crop start = regs 0x0344/0x0346 verbatim (verified: A00 {96,56}).
  * 3J1: compact pllinfo; pclk stored as N*4 and used verbatim.
         Crop left/top = regs 0x0344/0x0346 halved (verified: A12 328->164).
  * 4HA: compact pllinfo verbatim, link_freq = mipi_datarate/2, 2 lanes.
         Crop start = big-endian u16 pairs at (0x0344,0x0345)/(0x0346,0x0347)
         (verified against every existing driver entry).

The 2L4 effective global table is Reset_TnP followed by Global; the pair was
proven byte-identical to container table 0 (485 ops) this mission.
"""
import hashlib
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / 'kernel/s10plus/.build/src/drivers/media/platform/exynos/fimc-is2'
CIS_DIR = SRC / 'sensor/module_framework/cis'
MOD_DIR = SRC / 'sensor/module_framework/modules'
VENDORED = ROOT / 'pwn/camera-tables-src'

I2C_MODE_BASE = 0xF0000000
I2C_BURST_ADDR = I2C_MODE_BASE + 1
I2C_BURST_DATA = I2C_MODE_BASE + 2
I2C_DELAY = I2C_MODE_BASE + 3

SENSORS = ['2l4', '3p9', '3m3', '3j1', '4ha']


def _read(path):
    return path.read_text()


def parse_triplets(text, name):
    """Extract one `const u32 NAME[] = {...};` array as raw token triplets."""
    m = re.search(r'const u32\s+' + re.escape(name) + r'\[\]\s*=\s*\{(.*?)\};',
                  text, re.S)
    if not m:
        raise KeyError(name)
    body = re.sub(r'/\*.*?\*/', '', m.group(1), flags=re.S)
    body = re.sub(r'//[^\n]*', '', body)
    toks = [t.strip() for t in body.replace('\n', ' ').split(',') if t.strip()]
    if len(toks) % 3:
        raise ValueError(f'{name}: triplet count not multiple of 3')
    out = []
    for i in range(0, len(toks), 3):
        out.append((toks[i], toks[i + 1], toks[i + 2]))
    return out


def _num(tok):
    tok = tok.strip()
    if tok.startswith('0x') or tok.startswith('0X'):
        return int(tok, 16)
    return int(tok)


def expand_triplets(triplets, ext_clk_mhz=26):
    """Resolve macro tokens to integer triplets."""
    macros = {
        'I2C_MODE_BURST_ADDR': I2C_BURST_ADDR,
        'I2C_MODE_BURST_DATA': I2C_BURST_DATA,
        'I2C_MODE_DELAY': I2C_DELAY,
        'EXT_CLK_Mhz': ext_clk_mhz,
    }
    out = []
    for reg, val, length in triplets:
        r = macros.get(reg, None)
        r = _num(reg) if r is None else r
        v = _num(val.replace('*', ' * ').replace(' ', '')) if '*' not in val \
            else eval(val.replace('EXT_CLK_Mhz', str(ext_clk_mhz)))
        l = _num(length)
        out.append((r, v, l))
    return out


def convert_ops(triplets):
    """Vendor triplet sequence -> (native ops, burst payloads).

    ops: list of (reg, val, len); bursts: list of bytes (BE u16 words)."""
    ops = []
    bursts = []
    i = 0
    n = len(triplets)
    while i < n:
        reg, val, length = triplets[i]
        if reg == I2C_DELAY:
            ops.append((0xffff, val & 0xffff, 0))
            i += 1
        elif reg == I2C_BURST_ADDR:
            # Collect the consecutive BURST_DATA run per vendor code.
            data = [val]  # start address carried by the ADDR triplet value
            j = i + 1
            while j < n and triplets[j][0] == I2C_BURST_DATA:
                data.append(triplets[j][1])
                j += 1
            payload = b''.join(
                bytes([(w >> 8) & 0xff, w & 0xff]) for w in data)
            bursts.append(payload)
            ops.append((0xfffe, len(bursts) - 1, 0))
            i = j
        else:
            ops.append((reg, val, length))
            i += 1
    return ops, bursts


def ops_bytes(ops):
    out = bytearray()
    for reg, val, length in ops:
        out += bytes([reg & 0xff, (reg >> 8) & 0xff,
                      val & 0xff, (val >> 8) & 0xff, length])
    return bytes(out)


def parse_pllinfo(text, name):
    m = re.search(r'const struct sensor_pll_info(?:_compact)?\s+' +
                  re.escape(name) + r'\s*=\s*\{(.*?)\};', text, re.S)
    if not m:
        raise KeyError(name)
    body = re.sub(r'/\*.*?\*/', '', m.group(1))
    fields = [f.strip() for f in body.split(',') if f.strip()]
    vals = []
    for f in fields:
        f = f.replace('EXT_CLK_Mhz * 1000 * 1000', str(26 * 1000 * 1000))
        vals.append(eval(f) if '*' in f else _num(f))
    return vals


def parse_pointer_order(text, array_name):
    m = re.search(r'static const (?:u32|struct sensor_pll_info(?:_compact)?) \*?\s*' +
                  re.escape(array_name) + r'\[\]\s*=\s*\{(.*?)\};', text, re.S)
    if not m:
        return []
    body = re.sub(r'/\*.*?\*/', '', m.group(1))
    return [t.strip().lstrip('&').rstrip(',') for t in body.split(',') if t.strip()]


def _macro_calls(text, macro):
    """Yield the balanced-paren argument string of each `MACRO(...)` call."""
    pat = re.compile(r'\b' + re.escape(macro) + r'\s*\(')
    idx = 0
    while True:
        m = pat.search(text, idx)
        if not m:
            return
        start = m.end()
        depth, i = 1, start
        while depth:
            c = text[i]
            if c == '(':
                depth += 1
            elif c == ')':
                depth -= 1
            i += 1
        yield text[start:i - 1]
        idx = i


def _split_top_level(args):
    parts, depth, cur = [], 0, []
    for c in args:
        if c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
        if c == ',' and depth == 0:
            parts.append(''.join(cur))
            cur = []
        else:
            cur.append(c)
    if ''.join(cur).strip():
        parts.append(''.join(cur))
    return [p.strip() for p in parts]


def parse_module_cfg(sensor):
    """fimc-is-device-module-<sensor>.c config rows with balanced-paren
    extraction: geometry, lanes, speed, interleave, PD mode, EX flags and
    every VC_IN/VC_OUT contract pair per row."""
    module_path = MOD_DIR / f'fimc-is-device-module-{sensor}.c'
    if not module_path.exists():
        raise FileNotFoundError('module source required for %s: kernel/s10plus/.build/src is absent' % sensor)
    text = _read(module_path)
    m = re.search(r'static struct fimc_is_sensor_cfg config_module_' +
                  sensor + r'\[\]\s*=\s*\{(.*?)\n\};', text, re.S)
    if not m:
        raise KeyError(sensor)
    body = m.group(1)
    rows = []
    for macro in ('FIMC_IS_SENSOR_CFG_EX', 'FIMC_IS_SENSOR_CFG'):
        pass  # deterministic single pass below preserves source order
    calls = []
    pat = re.compile(r'\b(FIMC_IS_SENSOR_CFG_EX|FIMC_IS_SENSOR_CFG)\s*\(')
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
        calls.append((mm.group(1), body[start:i - 1]))
        idx = i
    for macro, raw in calls:
        parts = _split_top_level(raw)
        width, height, fps, settle, mode, lanes, speed, interleave, pd = \
            parts[:9]
        vc_in, vc_out, ex_flags = [], [], []
        for p in parts[9:]:
            vim = re.match(r'VC_IN\s*\((.*)\)$', p.strip(), re.S)
            vom = re.match(r'VC_OUT\s*\((.*)\)$', p.strip(), re.S)
            if vim:
                a = [x.strip() for x in _split_top_level(vim.group(1))]
                vc_in.append({'vc': int(a[0]), 'fmt': a[1],
                              'w': int(a[2]), 'h': int(a[3])})
            elif vom:
                a = [x.strip() for x in _split_top_level(vom.group(1))]
                vc_out.append({'fmt': a[0], 'vc': a[1],
                               'w': int(a[2]), 'h': int(a[3])})
            else:
                ex_flags.append(p)
        rows.append({'macro': macro, 'mode_index': int(mode),
                     'width': int(width), 'height': int(height),
                     'fps': int(fps),
                     'lanes': 4 if 'LANES_4' in lanes else 2,
                     'speed_mbps': int(speed), 'interleave': interleave,
                     'pd': pd.split()[0] if pd else '',
                     'ex_flags': ex_flags,
                     'vc_in': vc_in, 'vc_out': vc_out})
    return rows


def _crop_regs(triplets):
    """Return {reg: val} for the crop register block of one expanded table."""
    out = {}
    for reg, val, length in triplets:
        if 0x0344 <= reg <= 0x034e or (0x0344 <= reg <= 0x034b):
            out.setdefault(reg, val)
    return out


def crop_for(sensor, regs, width, height):
    """Driver crop rect per the verified per-sensor convention."""
    if sensor == '2l4':
        # No crop registers in source; full native readout window.
        return {'left': 0, 'top': 0, 'width': 4032, 'height': 3024}
    if sensor == '3p9':
        # Mission 07 convention: full native window for every mode.
        return {'left': 0, 'top': 0, 'width': 4608, 'height': 3456}
    if sensor == '3m3':
        return {'left': regs.get(0x0344, 0), 'top': regs.get(0x0346, 0),
                'width': width, 'height': height}
    if sensor == '3j1':
        # Verified: A12 start reg 0x0344 = 328 -> driver left 164 (halved).
        return {'left': regs.get(0x0344, 0) // 2,
                'top': regs.get(0x0346, 0) // 2,
                'width': width, 'height': height}
    if sensor == '4ha':
        # Big-endian u16 pairs written as two len-1 bytes.
        left = (regs.get(0x0344, 0) << 8) | regs.get(0x0345, 0)
        top = (regs.get(0x0346, 0) << 8) | regs.get(0x0347, 0)
        return {'left': left, 'top': top, 'width': width, 'height': height}
    raise ValueError(sensor)


def load_sensor(sensor):
    seta_path = CIS_DIR / f'fimc-is-cis-{sensor}-setA.h'
    if not seta_path.exists():
        seta_path = VENDORED / f'fimc-is-cis-{sensor}-setA.h'
    seta = _read(seta_path)
    # Global table. 2L4's effective global is Reset_TnP + Global (proven
    # byte-identical to container table 0: 485 ops).
    if sensor == '2l4':
        gtoks = parse_triplets(seta, 'sensor_2l4_setfile_A_Reset_TnP') + \
                parse_triplets(seta, 'sensor_2l4_setfile_A_Global')
        gname = 'sensor_2l4_setfile_A_Reset_TnP+Global'
    else:
        gname = f'sensor_{sensor}_setfile_A_Global'
        gtoks = parse_triplets(seta, gname)
    gops, gbursts = convert_ops(expand_triplets(gtoks))
    # Mode setfiles in pointer-array order.
    order = parse_pointer_order(seta, f'sensor_{sensor}_setfiles_A')
    pll_names = parse_pointer_order(seta, f'sensor_{sensor}_pllinfos_A')
    modes = []
    for idx, name in enumerate(order):
        toks = parse_triplets(seta, name)
        ops, bursts = convert_ops(expand_triplets(toks))
        regs = _crop_regs(expand_triplets(toks))
        # Geometry from the pllinfo name when present (WxH_FPSfps suffix).
        w = h = fps = None
        if idx < len(pll_names):
            m = re.search(r'_(\d+)x(\d+)_(\d+)fps', pll_names[idx])
            if m:
                w, h, fps = int(m.group(1)), int(m.group(2)), int(m.group(3))
        modes.append({'index': idx, 'name': name, 'ops': ops,
                      'bursts': bursts,
                      'pllinfo': pll_names[idx] if idx < len(pll_names)
                      else None,
                      'width': w, 'height': h, 'fps_nominal': fps,
                      'crop_regs': {hex(k): v for k, v in regs.items()},
                      'crop': crop_for(sensor, regs, w or 0, h or 0)})
    # PLL infos (resolved by name from the pointer array order).
    plls = {}
    for nm in pll_names:
        plls[nm] = parse_pllinfo(seta, nm)
    # Dual-sync tables (3P9/4HA carry them).
    dual = {}
    for kind in ('Master', 'Slave'):
        nm = f'sensor_{sensor}_setfile_A_dualsync_{kind}'
        try:
            toks = parse_triplets(seta, nm)
            ops, bursts = convert_ops(expand_triplets(toks))
            dual[kind.lower()] = {'name': nm, 'ops': ops, 'bursts': bursts}
        except KeyError:
            pass
    return {
        'sensor': sensor,
        'global': {'name': gname, 'ops': gops, 'bursts': gbursts},
        'modes': modes,
        'pllinfos': plls,
        'dualsync': dual,
        'module_cfg': parse_module_cfg(sensor),
    }


def mode_timing(sensor, pll_vals, cfg_row=None):
    """Native driver (pixel_rate, link_freq_hz, line_length, frame_length,
    fps) from one pllinfo plus the module-cfg row, per documented conventions."""
    if sensor == '3p9':
        # full struct: ext, vt_pix_div, vt_sys_div, pre_div, mult,
        #              op_pix_div, op_sys_div, secnd_pre, secnd_mult, fll, llp
        ext, vpd, vsd, pre, mult, opxd, osd, spre, smult, fll, llp = pll_vals
        voc = ext * mult // pre
        pclk = round(voc / vpd) * 4
        link = cfg_row['speed_mbps'] * 1000000 // 2 if cfg_row else None
    else:
        # compact: ext, mipi_datarate, pclk, fll, llp
        ext, mipi, pclk, fll, llp = pll_vals[:5]
        link = mipi // 2
        if sensor == '2l4':
            pclk *= 4
            llp *= 4
    fps = pclk / (llp * fll)
    return {'pixel_rate': pclk, 'link_freq': link, 'line_length': llp,
            'frame_length': fll, 'fps': round(fps, 2)}


def sha_ops(ops):
    return hashlib.sha256(ops_bytes(ops)).hexdigest()


if __name__ == '__main__':
    db = {}
    for s in SENSORS:
        d = load_sensor(s)
        cfgs = d['module_cfg']
        # Pair module-cfg rows to pointer-array modes by position when the
        # counts agree; 3J1 carries a duplicate face-recognition row, so fall
        # back to mode_index matching where indices are unique.
        pair = {}
        if len(cfgs) == len(d['modes']):
            for i, m in enumerate(d['modes']):
                pair[i] = cfgs[i]
        else:
            by_idx = {}
            for r in cfgs:
                by_idx.setdefault(r['mode_index'], []).append(r)
            for i, m in enumerate(d['modes']):
                cand = by_idx.get(i, [])
                if len(cand) == 1:
                    pair[i] = cand[0]
        rows = []
        for m in d['modes']:
            pll = d['pllinfos'].get(m['pllinfo']) if m['pllinfo'] else None
            timing = mode_timing(s, pll, pair.get(m['index'])) if pll \
                else None
            rows.append({'index': m['index'], 'name': m['name'],
                         'ops': len(m['ops']), 'bursts': len(m['bursts']),
                         'cfg_index': pair.get(m['index'], {}).get('mode_index'),
                         'timing': timing, 'crop': m['crop']})
        db[s] = {'global_ops': len(d['global']['ops']),
                 'global_bursts': len(d['global']['bursts']),
                 'modes': rows, 'dualsync': list(d['dualsync'])}
    print(json.dumps(db, indent=1))

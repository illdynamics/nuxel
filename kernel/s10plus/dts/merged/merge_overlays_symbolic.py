#!/usr/bin/env python3
"""Correctly merge two /plugin/ overlays as SYMBOLIC DTS (no baked phandles),
renumber the second's fragments, merge __symbols__/__fixups__/__local_fixups__,
and emit a single combined .dts ready for `dtc -@`.

Whitespace-insensitive-ish: works with canonical `dtc -I dtb -O dts` output
(4-space indentation, `\t` actually spaces as emitted), and with repo .dtso
(tab indentation). We normalize indentation to spaces for safe regex use.
"""
import re, sys

def read(path): return open(path).read()

def strip_header(dts):
    # Remove leading '/dts-v1/;' and '/plugin/;'
    dts = re.sub(r'^/dts-v1/;\s*', '', dts)
    dts = re.sub(r'^/plugin/;\s*', '', dts)
    return dts

def parse_root(dts):
    """Return (header_inner, fragments_start, maps) where header_inner is
    content inside '/ { ... }' before the first 'fragment@'."""
    # find first '/ {' 
    root_open = dts.index('/ {')
    # content after root_open+3 up to first 'fragment@'
    frag_i = dts.index('fragment@', root_open)
    header_inner = dts[root_open+3:frag_i]
    return header_inner

def find_maps(dts):
    """Split off __symbols__ etc. Return (frags_and_header, symbols_body, fixups_body, local_fixups_body)."""
    # from first 'fragment@' to end; find the maps sections
    frag_i = dts.index('fragment@')
    main = dts[frag_i:]
    maps = {}
    for name in ['__symbols__','__fixups__','__local_fixups__']:
        m = re.search(rf'\n\s*{re.escape(name)}\s*\{{', main)
        maps[name] = m.start() if m else None
    # order of maps in main
    positions = [(k,v) for k,v in maps.items() if v is not None]
    positions.sort(key=lambda kv: kv[1])
    if not positions:
        return main, None, None, None
    first_map = positions[0][1]
    frags_header = main[:first_map]
    result = {}
    for name, _ in positions:
        m = re.search(rf'\n\s*{re.escape(name)}\s*\{{', main)
        start_brace = m.start()
        brace = main.index('{', start_brace)
        depth = 0
        j = brace
        while True:
            c = main[j]
            if c == '{': depth += 1
            elif c == '}':
                depth -= 1
                if depth == 0:
                    result[name] = main[brace+1:j]  # inner body (between braces)
                    break
            j += 1
    return frags_header, result.get('__symbols__'), result.get('__fixups__'), result.get('__local_fixups__')

def parse_symbols(body):
    if body is None: return []
    d = {}
    for line in body.splitlines():
        line = line.strip()
        if not line or line == '};' or line == '{': continue
        m = re.match(r'([A-Za-z0-9_]+)\s*=\s*(.*?);?\s*$', line)
        if m:
            d[m.group(1)] = m.group(2)
    return d

def parse_fixups(body):
    if body is None: return []
    d = {}
    for line in body.splitlines():
        line = line.strip()
        if not line or line == '};' or line == '{': continue
        m = re.match(r'([A-Za-z0-9_]+)\s*=\s*(.*?);?\s*$', line)
        if m:
            key = m.group(1); val = m.group(2)
            paths = re.findall(r'"[^"]*"', val)
            d[key] = paths
    return d

def renumber_fragments(dts, remap):
    for old, new in sorted(remap.items(), key=lambda kv: -kv[0]):
        dts = re.sub(rf'\bfragment@{re.escape(str(old))}\b', f'fragment@{new}', dts)
    return dts

vendor = read('vendor-symbolic.dts')
cam = read('cam-symbolic.dts')

vendor = strip_header(vendor)
cam = strip_header(cam)

# vendor max numeric fragment id
vnums = [int(m) for m in re.findall(r'fragment@(\d+)\s*{', vendor)]
vmax = max(vnums)
print('vendor frags 0..%d (numeric), plus named' % vmax)

# camera numeric fragment ids
cnums = sorted(set(int(m) for m in re.findall(r'fragment@(\d+)\s*{', cam)))
remap = {old: vmax+1+i for i, old in enumerate(cnums)}
print('camera remap:', remap)
cam = renumber_fragments(cam, remap)

# split each into fragments (from first fragment@ to end) + maps
v_frags, v_sym, v_fix, v_lfix = find_maps(vendor)
c_frags, c_sym, c_fix, c_lfix = find_maps(cam)

# merge symbols (dedupe by key)
vsym = parse_symbols(v_sym)
csym = parse_symbols(c_sym)
sym_out = {}
for d in (vsym, csym):
    for k,v in d.items():
        sym_out.setdefault(k, v)

# merge fixups (merge path lists by key, preserving order, dedupe)
vfix = parse_fixups(v_fix)
cfix = parse_fixups(c_fix)
fix_out = {}
for d in (vfix, cfix):
    for k, paths in d.items():
        e = fix_out.setdefault(k, [])
        for p in paths:
            if p not in e:
                e.append(p)

# combine fragments (vendor + camera), strip trailing '};' markers appropriately
# vendor frags ends before its maps; camera frags ends before its maps.
combined_frags = v_frags.rstrip() + '\n' + c_frags.strip() + '\n'

# Build output
out = '/dts-v1/;\n/plugin/;\n\n/ {\n'
out += '\tcompatible = "samsung,beyond2lte", "samsung,exynos9820";\n'
out += '\tdtbo-hw_rev = <0x1a>;\n\tdtbo-hw_rev_end = <0xff>;\n\n'
out += combined_frags

# __symbols__
out += '\n\t__symbols__ {\n'
for k in sorted(sym_out):
    out += f'\t\t{k} = {sym_out[k]};\n'
out += '\t};\n'

# __fixups__
out += '\n\t__fixups__ {\n'
for k in sorted(fix_out):
    out += f'\t\t{k} = ' + ', '.join(fix_out[k]) + ';\n'
out += '\t};\n'

# __local_fixups__ = concat bodies (disjoint after renumber)
out += '\n\t__local_fixups__ {\n'
if v_lfix is not None: out += v_lfix.strip() + '\n'
if c_lfix is not None: out += '\n' + c_lfix.strip() + '\n'
out += '\t};\n'

out += '};\n'
open('merged-symbolic.dts','w').write(out)
print('wrote merged-symbolic.dts')
print('  symbols v/c=%d/%d merged=%d' % (len(vsym), len(csym), len(sym_out)))
print('  fixups v/c=%d/%d merged=%d' % (len(vfix), len(cfix), len(fix_out)))

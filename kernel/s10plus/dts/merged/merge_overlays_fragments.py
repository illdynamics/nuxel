#!/usr/bin/env python3
"""Merge two /plugin/ overlays by concatenating ONLY their fragment bodies
(dropping __symbols__/__fixups__/__local_fixups__), renumbering the second's
fragment IDs, then emit a source for `dtc -@` to regenerate all maps.
This avoids the phandle-collision / stale-fixup bugs of re-emitted maps."""
import re

def read(p): return open(p).read()

def strip_header(dts):
    dts = re.sub(r'^/dts-v1/;\s*', '', dts)
    return re.sub(r'^/plugin/;\s*', '', dts)

def fragments_only(dts):
    # find first fragment@; keep everything up to the first __symbols__/__fixups__/__local_fixups__
    frag_i = dts.index('fragment@')
    body = dts[frag_i:]
    # find earliest of __symbols__/__fixups__/__local_fixups__
    matches = []
    for name in ['__symbols__','__fixups__','__local_fixups__']:
        m = re.search(rf'\n\s*{re.escape(name)}\s*\{{', body)
        if m: matches.append(m.start())
    if matches:
        body = body[:min(matches)]
    return body

def renumber(dts, remap):
    for old, new in sorted(remap.items(), key=lambda kv: -kv[0]):
        dts = re.sub(rf'\bfragment@{re.escape(str(old))}\b', f'fragment@{new}', dts)
    return dts

vendor = strip_header(read('vendor-symbolic.dts'))
cam = strip_header(read('cam-symbolic.dts'))

vmax = max(int(m) for m in re.findall(r'fragment@(\d+)\s*\{', vendor))
cnums = sorted(set(int(m) for m in re.findall(r'fragment@(\d+)\s*\{', cam)))
remap = {o: vmax+1+i for i,o in enumerate(cnums)}
cam = renumber(cam, remap)

v_frags = fragments_only(vendor)
c_frags = fragments_only(cam)

out = '/dts-v1/;\n/plugin/;\n\n/ {\n'
out += '\tcompatible = "samsung,beyond2lte", "samsung,exynos9820";\n'
out += '\tdtbo-hw_rev = <0x1a>;\n\tdtbo-hw_rev_end = <0xff>;\n\n'
out += v_frags.rstrip() + '\n' + c_frags.strip() + '\n'
out += '};\n'
open('merged-fragments.dts','w').write(out)
print('wrote merged-fragments.dts; camera remap:', remap)

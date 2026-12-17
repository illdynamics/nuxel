#!/usr/bin/env python3
"""Read-only rev26 native CIS handoff gate, supplemental to camera-dt-gate.
Inputs must be bare, fully merged FDTs, never a base-only DT or overlay.
A pass is source/graph evidence, not proof of hardware or authorization to flash.
"""
import argparse
import hashlib
from pathlib import Path
import sys
import dt_graph as dg

MODELS = {
    '2l4': ('fimc-is-2l4@10', 0x10, ('retention', 'avdd28', 'avdd24', 'core', 'af', 'iovdd', 'vddq'), False),
    '3p9': ('fimc-is-3p9@2D', 0x2d, ('pre', 'avdd', 'dvdd', 'iovdd', 'vtio'), False),
    '3j1': ('fimc-is-3j1@10', 0x10, ('pre', 'avdd', 'iovdd', 'dvdd'), True),
    '3m3': ('fimc-is-3m3@2D', 0x2d, ('pre', 'avdd', 'dvdd', 'iovdd'), True),
}


def enabled(node):
    while node:
        prop = node.props.get('status')
        if prop is not None and prop.strings not in (['okay'], ['ok']):
            return False
        node = node.parent
    return True


def strings(node, key):
    prop = node.props.get(key)
    return list(prop.strings) if prop else []


def cells(node, key):
    prop = node.props.get(key)
    return list(prop.cells) if prop else []


def check(old, new, models):
    errors = []
    for model in models:
        name, addr, supplies, mux = MODELS[model]
        vendor = 'samsung,exynos5-fimc-is-cis-' + model
        native = 'samsung,s5k' + model
        matches = [n for n in old.nodes.values() if vendor in strings(n, 'compatible')
                   and enabled(n)]
        if len(matches) != 1:
            errors.append(f'{model}: expected one enabled vendor CIS baseline, got {len(matches)}')
            continue
        before = matches[0]
        if before.name != name or cells(before, 'reg') != [addr]:
            errors.append(f'{model}: vendor CIS name/reg differs from pinned rev26')
            continue
        after = new.nodes.get(before.path)
        if not after or not enabled(after):
            errors.append(f'{model}: native node must replace the exact enabled vendor path {before.path}')
            continue
        if native not in strings(after, 'compatible') or vendor in strings(after, 'compatible'):
            errors.append(f'{model}: native compatible missing or vendor compatible retained')
        if cells(after, 'reg') != [addr]:
            errors.append(f'{model}: native 7-bit reg changed')
        duplicates = [n.path for n in after.parent.children.values()
                      if enabled(n) and cells(n, 'reg') == [addr]]
        if duplicates != [after.path]:
            errors.append(f'{model}: conflicting active I2C clients {duplicates}')
        for supply in supplies:
            key = supply + '-supply'
            refs = cells(after, key)
            if len(refs) != 1 or refs[0] not in new.phandle_map:
                errors.append(f'{model}: missing/unresolved {key}')
            elif not enabled(new.nodes[new.phandle_map[refs[0]]]):
                errors.append(f'{model}: disabled regulator {key}')
        for key in ('reset-gpios', 'clocks') + (('mux-controls',) if mux else ()):
            refs = cells(after, key)
            if not refs or refs[0] not in new.phandle_map:
                errors.append(f'{model}: missing/unresolved {key}')
        reset = cells(after, 'reset-gpios')
        if len(reset) != 3 or not (reset[2] & 1):
            errors.append(f'{model}: reset GPIO must be explicitly active low')
        index = {'2l4': 0, '3m3': 0, '3j1': 1, '3p9': 3}[model]
        clocks = cells(after, 'clocks')
        if (strings(after, 'clock-names') != ['mclk', 'mclk-mux'] or
                len(clocks) != 4 or clocks != [clocks[0], 157 + index, clocks[0], 151 + index]):
            errors.append(f'{model}: expected CIS_CLK{index} and DFTMUX{index} on one provider')
        if not {'on_i2c', 'off_i2c'} <= set(strings(after.parent, 'pinctrl-names')):
            errors.append(f'{model}: adapter lacks I2C pin states')
        if not {'default', 'camera-on'} <= set(strings(after, 'pinctrl-names')):
            errors.append(f'{model}: sensor node lacks native driver pinctrl contract (default/camera-on)')
    return errors


def load(path):
    raw = path.read_bytes()
    if not dg.is_fdt(raw):
        raise ValueError(f'{path}: must be bare merged FDT')
    return dg.parse_fdt(dg.extract_fdts(raw)[0]), hashlib.sha256(raw).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline', type=Path, required=True)
    p.add_argument('--baseline-sha256', required=True)
    p.add_argument('--candidate', type=Path, required=True)
    p.add_argument('--sensor', choices=sorted(MODELS), action='append', required=True)
    a = p.parse_args()
    try:
        old, sha = load(a.baseline)
        if sha != a.baseline_sha256.lower():
            raise ValueError('baseline SHA256 mismatch')
        new, candidate_sha = load(a.candidate)
        errors = check(old, new, sorted(set(a.sensor)))
        if errors:
            raise ValueError('\n'.join(errors))
        print('CAMERA_I2C_HANDOFF_GRAPH_OK', candidate_sha, 'NOT hardware or flash approval')
        return 0
    except (OSError, ValueError, KeyError) as e:
        print('CAMERA_I2C_HANDOFF_FAIL:', e, file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())

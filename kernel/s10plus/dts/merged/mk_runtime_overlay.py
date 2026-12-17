#!/usr/bin/env python3
"""Build a runtime DTS for a *clean* rev26 live tree. Never writes partitions."""
import argparse
from pathlib import Path
import re
import struct

MODEL = 'Samsung BEYOND2LTE EUR OPEN 26 board based on EXYNOS9820'
# Linux4 f7194c1d15ed beyond2lte_eur_open_26. Validate both the PMIC output
# and the board rail. S-Boot need not assign the same phandles on each build.
RAILS = {
    '__ldo1_reg': ('s2mpb03-ldo1', 'VDDD_1.0V_CAM'),
    '__ldo2_reg': ('s2mpb03-ldo2', 'VDDQ_1.1V_CAM'),
    '__ldo3_reg': ('s2mpb03-ldo3', 'VDDIO_1.8V_CAM'),
    '__ldo4_reg': ('s2mpb03-ldo4', 'VDDD_RET_1.0V_CAM'),
    '__ldo5_reg': ('s2mpb03-ldo5', 'VDDA_2.4V_CAM'),
    '__ldo6_reg': ('s2mpb03-ldo6', 'VDDA_2.8V_CAM'),
    '_buck2_reg': ('s2mpb02-buck2', 'VDD_EXT_1P3_PB02'),
    '_ldo3_reg': ('s2mpb02-ldo3', 'VDDD_1.05V_SUB'),
    '_ldo4_reg': ('s2mpb02-ldo4', 'VDDD_1.05V_WIDESUB'),
    '_ldo5_reg': ('s2mpb02-ldo5', 'VDDD_1.05V_VT'),
    '_ldo6_reg': ('s2mpb02-ldo6', 'VDDIO_1.8V_VT'),
    '_ldo7_reg': ('s2mpb02-ldo7', 'VDDIO_1.8V_SUB'),
    '_ldo8_reg': ('s2mpb02-ldo8', 'VDDIO_1.8V_WIDESUB'),
    '_ldo11_reg': ('s2mpb02-ldo11', 'VDDA_2.8V_SUB'),
    '_ldo13_reg': ('s2mpb02-ldo13', 'VDDA_2.95V_VT'),
    '_ldo14_reg': ('s2mpb02-ldo14', 'VDDAF_COMMON_CAM'),
    '_ldo15_reg': ('s2mpb02-ldo15', 'VDDA_2.8V_WIDESUB'),
}


def text(path):
    return path.read_bytes().rstrip(b'\0').decode('ascii')


def rail_map(root):
    if text(root / 'model') != MODEL:
        raise ValueError('expected BEYOND2LTE EUR OPEN rev26')
    if any(root.glob('camera-csis@*')) or any(
            (root / n).exists() for n in ('camera-isppre-hold', 'subcam-mux')):
        raise ValueError('existing camera overlay, need a clean boot')
    nodes = {}
    for prop in root.rglob('regulator-name'):
        nodes.setdefault(prop.parent.name, []).append(prop.parent)
    result = {}
    for label, (output, name) in RAILS.items():
        matches = nodes.get(output, [])
        if len(matches) != 1 or text(matches[0] / 'regulator-name') != name:
            raise ValueError(f'expected unique {output} named {name}')
        node = matches[0]
        for path in (node, *node.parents):
            if path == root:
                break
            if (path / 'status').exists() and text(path / 'status') not in ('ok', 'okay'):
                raise ValueError(f'{path} disabled')
        handles = {p.read_bytes() for p in (node / 'phandle', node / 'linux,phandle') if p.exists()}
        if len(handles) != 1 or len(next(iter(handles))) != 4:
            raise ValueError(f'{name} has missing or inconsistent phandles')
        value, = struct.unpack('>I', handles.pop())
        if value in (0, 0xffffffff) or value in result.values():
            raise ValueError(f'{name} has invalid or duplicate phandle')
        result[label] = value
    return result


def render(src, root):
    # FIMC must be compiled out. Disabling vendor platform nodes at runtime
    # can trigger a fatal teardown in the downstream reconfiguration notifier.
    src, count = re.subn(r'(?m)^&fimc_is\w*\s*\{\s*status\s*=\s*"disabled";\s*\};', '', src)
    if count != 12 or re.search(r'&fimc_is\b|&fimc_is_', src):
        raise ValueError('unexpected FIMC fragments')
    for label, value in rail_map(root).items():
        src, count = re.subn(r'&' + label + r'\b', hex(value), src)
        if not count:
            raise ValueError(f'missing supply {label}')
    if re.search(r'-supply\s*=\s*<\s*&', src):
        raise ValueError('unresolved regulator')
    # Never assign a second phandle to existing clients.
    src, count = re.subn(r'\bs5k(?:2l4|3m3|3j1|3p9|4ha):\s*(fimc-is-\w+@\w+)\s*\{', r'\1 {', src)
    if count != 5:
        raise ValueError('unexpected CIS labels')
    return src


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--live-tree', required=True, type=Path,
                        help='unmodified /sys/firmware/devicetree/base or exact directory copy')
    args = parser.parse_args()
    try:
        result = render(args.source.read_text(), args.live_tree)
        with args.output.open('x') as out:
            out.write(result)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Stage native camera drivers in a scratch 4.14 kernel, or check config delta.
No live-device access; no flash. Existing different driver files fail closed.
"""
import argparse
from pathlib import Path
import re
import shutil

SOURCE = 'source "drivers/media/platform/s10-camera-v4l2/Kconfig"'
ANCHOR = 'source "drivers/media/platform/exynos/fimc-is2/Kconfig"'
OBJECT = 'obj-$(CONFIG_VIDEO_S10_CAMERA) += s10-camera-v4l2/'
REQUIRED = dict(MEDIA_CONTROLLER='y', VIDEO_V4L2_SUBDEV_API='y',
                V4L2_FWNODE='m', VIDEOBUF2_DMA_CONTIG='m',
                VIDEO_S10_CAMERA='m', MULTIPLEXER='m', MUX_GPIO='m')


def config(path):
    out = {}
    for line in path.read_text().splitlines():
        m = re.fullmatch(r'CONFIG_(\w+)=(.*)', line)
        n = re.fullmatch(r'# CONFIG_(\w+) is not set', line)
        if m or n:
            key = (m or n).group(1)
            if key in out:
                raise ValueError(f'duplicate CONFIG_{key}')
            out[key] = m.group(2) if m else 'n'
    return out


def verify_config(baseline, candidate):
    old, new = config(baseline), config(candidate)
    # A pre-existing built-in dependency is acceptable, not a downgrade.
    for key, want in REQUIRED.items():
        have = new.get(key, 'n')
        if have != want and not (key in ('V4L2_FWNODE', 'VIDEOBUF2_DMA_CONTIG',
                                         'MULTIPLEXER', 'MUX_GPIO') and have == 'y'):
            raise ValueError(f'CONFIG_{key}={have}, expected {want}')
    if old.get('VIDEO_EXYNOS_FIMC_IS2') != 'y' or new.get('VIDEO_EXYNOS_FIMC_IS2') != 'y':
        raise ValueError('vendor FIMC rollback must remain built in')
    changed = {k for k in old.keys() | new.keys()
               if old.get(k, 'n') != new.get(k, 'n')}
    unexpected = changed - REQUIRED.keys()
    if unexpected:
        raise ValueError('unexpected camera config delta: ' + ', '.join(sorted(unexpected)))
    for key in ('V4L2_FWNODE', 'VIDEOBUF2_DMA_CONTIG', 'MULTIPLEXER', 'MUX_GPIO'):
        if old.get(key) == 'y' and new.get(key) != 'y':
            raise ValueError(f'CONFIG_{key} downgraded from built-in')
    print('CAMERA_CONFIG_DELTA_OK:', ', '.join(sorted(changed)))


def stage(tree, drivers):
    platform = tree / 'drivers/media/platform'
    target = platform / 's10-camera-v4l2'
    kconfig, makefile = platform / 'Kconfig', platform / 'Makefile'
    if not (tree / 'Makefile').is_file() or not drivers.is_dir():
        raise ValueError('invalid scratch tree or camera driver directory')
    kc, mk = kconfig.read_text(), makefile.read_text()
    if kc.count(ANCHOR) != 1:
        raise ValueError('expected one vendor FIMC Kconfig anchor')
    if kc.count(SOURCE) > 1 or mk.count(OBJECT) > 1:
        raise ValueError('duplicate camera wiring')
    if SOURCE not in kc:
        kc = kc.replace(ANCHOR, ANCHOR + '\n' + SOURCE)
    if OBJECT not in mk:
        mk = mk.rstrip('\n') + '\n' + OBJECT + '\n'
    sources = sorted(p for p in drivers.iterdir() if p.is_file() and
                     (p.suffix in ('.c', '.h') or p.name in ('Kconfig', 'Makefile')))
    if not {'Kconfig', 'Makefile', 's5k-cis.c', 'exynos9820-csis.c',
            'ak7374.c', 's10-isppre-hold.c'} <= {p.name for p in sources}:
        raise ValueError('incomplete camera driver source set')
    if target.is_symlink() or any((target / p.name).is_symlink() for p in sources):
        raise ValueError('refusing symlinked camera destination')
    for p in sources:
        dest = target / p.name
        if dest.exists() and dest.read_bytes() != p.read_bytes():
            raise ValueError(f'{dest} differs; use clean scratch tree or reconcile explicitly')
    target.mkdir(exist_ok=True)
    for p in sources:
        if not (target / p.name).exists():
            shutil.copyfile(p, target / p.name)
    kconfig.write_text(kc)
    makefile.write_text(mk)
    print('CAMERA_SOURCE_STAGED:', len(sources), 'files; no hardware action')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--tree', type=Path)
    ap.add_argument('--drivers', type=Path)
    ap.add_argument('--verify-config', type=Path)
    ap.add_argument('--baseline', type=Path)
    a = ap.parse_args()
    try:
        if a.verify_config and a.baseline and not (a.tree or a.drivers):
            verify_config(a.baseline, a.verify_config)
        elif a.tree and a.drivers and not (a.verify_config or a.baseline):
            stage(a.tree, a.drivers)
        else:
            ap.error('choose --tree/--drivers or --verify-config/--baseline')
    except (OSError, ValueError) as e:
        ap.exit(1, f'CAMERA_STAGE_FAIL: {e}\n')


if __name__ == '__main__':
    main()

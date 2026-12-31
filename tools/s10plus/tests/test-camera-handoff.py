#!/usr/bin/env python3
"""Offline synthetic regression cases; no hardware or flash."""
import importlib.util
from pathlib import Path
import tempfile
from types import SimpleNamespace as N
import unittest

ROOT = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(ROOT))


def module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / (name + '.py'))
    out = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(out)
    return out


gate = module('camera-i2c-handoff')
stage = module('camera-stage-kernel')


def prop(cells=(), strings=()):
    return N(cells=list(cells), strings=list(strings))


def tree(native=False, duplicate=False, missing_supply=False):
    parent = N(path='/i2c@0', parent=None, props={'pinctrl-names': prop(strings=('on_i2c', 'off_i2c'))}, children={})
    name, addr, supplies, _ = gate.MODELS['2l4']
    props = {'reg': prop((addr,)), 'compatible': prop(strings=('samsung,s5k2l4' if native else 'samsung,exynos5-fimc-is-cis-2l4',)),
             'reset-gpios': prop((1, 0, 1)), 'clocks': prop((1, 157, 1, 151)), 'clock-names': prop(strings=('mclk', 'mclk-mux'))}
    if native:
        # Native s5k-cis.c prefers the sensor node's own default/camera-on
        # pinctrl states (commit f6dc4feb); the vendor baseline has on_i2c/
        # off_i2c on the adapter instead.
        props['pinctrl-names'] = prop(strings=('default', 'camera-on'))
    for key in supplies:
        props[key + '-supply'] = prop((1,))
    if missing_supply:
        del props['core-supply']
    node = N(path=parent.path+'/'+name, name=name, props=props, parent=parent)
    parent.children[name] = node
    if duplicate:
        parent.children['sensor@10'] = N(path=parent.path+'/sensor@10', props={'reg': prop((addr,))}, parent=parent)
    regulator = N(path='/regulator', parent=None, props={})
    return N(nodes={node.path: node, parent.path: parent, regulator.path: regulator}, phandle_map={1: regulator.path})


class Tests(unittest.TestCase):
    def test_graph(self):
        self.assertEqual(gate.check(tree(), tree(True), ['2l4']), [])
        self.assertTrue(gate.check(tree(), tree(True, duplicate=True), ['2l4']))
        self.assertTrue(gate.check(tree(), tree(True, missing_supply=True), ['2l4']))
        self.assertTrue(gate.check(tree(), tree(), ['2l4']))
        stale = tree(True)
        stale.nodes['/i2c@0/fimc-is-2l4@10'].props['clocks'] = prop((1, 157))
        self.assertTrue(gate.check(tree(), stale, ['2l4']))
        wrong_polarity = tree(True)
        wrong_polarity.nodes['/i2c@0/fimc-is-2l4@10'].props['reset-gpios'] = prop((1, 0, 0))
        self.assertTrue(gate.check(tree(), wrong_polarity, ['2l4']))

    def test_config(self):
        with tempfile.TemporaryDirectory() as d:
            old, new = Path(d)/'old', Path(d)/'new'
            old.write_text('CONFIG_VIDEO_EXYNOS_FIMC_IS2=y\nCONFIG_OTHER=y\n')
            new.write_text('CONFIG_VIDEO_EXYNOS_FIMC_IS2=n\nCONFIG_OF_OVERLAY=y\nCONFIG_OTHER=y\n'+
                           ''.join(f'CONFIG_{k}={v}\n' for k,v in stage.REQUIRED.items()))
            stage.verify_config(old, new)
            good = new.read_text()
            new.write_text(good.replace('CONFIG_VIDEO_EXYNOS_FIMC_IS2=n',
                                        'CONFIG_VIDEO_EXYNOS_FIMC_IS2=y'))
            with self.assertRaises(ValueError):
                stage.verify_config(old, new)
            new.write_text(good.replace('CONFIG_OF_OVERLAY=y', 'CONFIG_OF_OVERLAY=n'))
            with self.assertRaises(ValueError):
                stage.verify_config(old, new)
            new.write_text(good + 'CONFIG_SND_EXYNOS_USB_AUDIO=y\n')
            with self.assertRaises(ValueError):
                stage.verify_config(old, new)
            new.write_text(good.replace('CONFIG_MUX_GPIO=m', '# CONFIG_MUX_GPIO is not set'))
            with self.assertRaises(ValueError):
                stage.verify_config(old, new)
            new.write_text(good.replace('CONFIG_MUX_GPIO=m', 'CONFIG_MUX_GPIO=y'))
            stage.verify_config(old, new)
            old.write_text(old.read_text()+'CONFIG_MUX_GPIO=y\n')
            new.write_text(good)
            with self.assertRaises(ValueError):
                stage.verify_config(old, new)
            old.write_text(old.read_text().replace('CONFIG_MUX_GPIO=y\n', ''))
            new.write_text(good.replace('CONFIG_OTHER=y', 'CONFIG_OTHER=n'))
            with self.assertRaises(ValueError):
                stage.verify_config(old, new)

    def test_staging(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            tree, drivers = root/'kernel', root/'drivers'
            platform = tree/'drivers/media/platform'
            platform.mkdir(parents=True)
            drivers.mkdir()
            (tree/'Makefile').touch()
            (platform/'Kconfig').write_text(stage.ANCHOR+'\n')
            (platform/'Makefile').write_text('obj-y += existing/\n')
            for name in ('Kconfig','Makefile','s5k-cis.c','exynos9820-csis.c','ak7374.c','s10-isppre-hold.c'):
                (drivers/name).write_text('source')
            stage.stage(tree, drivers)
            stage.stage(tree, drivers)
            self.assertEqual((platform/'Kconfig').read_text().count(stage.SOURCE), 1)
            (drivers/'s5k-cis.c').write_text('new source')
            with self.assertRaises(ValueError):
                stage.stage(tree, drivers)


if __name__ == '__main__':
    unittest.main()

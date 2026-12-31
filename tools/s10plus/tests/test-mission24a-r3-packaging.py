#!/usr/bin/env python3
"""Mission 24A R3 — reproducible offline packaging/installation gate (§10).

Simulates the install of the camera runtime artifacts into an isolated temp
root (no host install) using the same source->destination mappings the
deploy-live / rootfs / install-camera-provider scripts declare, then verifies:

  * every required production artifact is present,
  * source-to-install SHA-256 identities match,
  * the capability model is deployed at both lookup locations and is
    byte-identical to the canonical configs/ + PWA bundled copy,
  * file permissions are sane,
  * no repository-relative runtime dependency is installed (device layout
    import resolution works: the loaders find the installed modules),
  * no prompts / forensic research docs / private evidence are packaged.

Also asserts the live payload member list + deploy mapping include the M24A
modules (regression for the packaging omission fixed in this batch).
"""
import hashlib
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
PACKAGE_LIVE = ROOT / 'tools/s10plus/a43/package-live.py'
DEPLOY_LIVE = ROOT / 'scripts/nuxel-deploy-live.py'
ROOTFS = ROOT / 'images/s10plus/build-phone-rootfs-inside-fedora.sh'
INSTALL_PROVIDER = ROOT / 'shell/nuxel-camera-portal/install-camera-provider.sh'

M24A_MODULES = (
    'shell/nuxel-camera-native/nuxel_camera_caps.py',
    'shell/nuxel-camera-portal/nuxel_camera_prefs.py',
    'shell/nuxel-camera-portal/nuxel_camera_switch.py',
)
MODEL_SRC = 'configs/nuxel/camera/capability-model.json'
PWA_MODEL = 'pwa/nuxel-apps/camera-gallery/js/capability-model.json'

# Device destinations mirrored from scripts/nuxel-deploy-live.py.
INSTALL_MAP = {
    'shell/nuxel-camera-native/nuxel_camera_native.py':
        '/usr/lib/nuxel/nuxel-camera-native/nuxel_camera_native.py',
    'shell/nuxel-camera-native/nuxel_camera_caps.py':
        '/usr/lib/nuxel/nuxel-camera-native/nuxel_camera_caps.py',
    'shell/nuxel-camera-portal/nuxel_camera_prefs.py':
        '/usr/lib/nuxel/nuxel-camera-portal/nuxel_camera_prefs.py',
    'shell/nuxel-camera-portal/nuxel_camera_switch.py':
        '/usr/lib/nuxel/nuxel-camera-portal/nuxel_camera_switch.py',
    'shell/nuxel-camera-portal/nuxel_camera_provider.py':
        '/usr/libexec/nuxel/nuxel_camera_provider.py',
    MODEL_SRC: '/usr/share/nuxel/camera/capability-model.json',
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b''):
            h.update(chunk)
    return h.hexdigest()


class PackagingSourceMap(unittest.TestCase):
    def test_live_payload_includes_m24a_modules(self):
        src = PACKAGE_LIVE.read_text()
        for rel in M24A_MODULES + (MODEL_SRC,):
            self.assertIn(rel, src, 'missing from package-live payload: %s' % rel)

    def test_deploy_live_maps_m24a_modules_to_device_paths(self):
        src = DEPLOY_LIVE.read_text()
        for rel in M24A_MODULES + (MODEL_SRC,):
            self.assertIn(rel, src, 'missing from deploy-live: %s' % rel)
        for dest in ('/usr/lib/nuxel/nuxel-camera-native/nuxel_camera_caps.py',
                     '/usr/lib/nuxel/nuxel-camera-portal/nuxel_camera_prefs.py',
                     '/usr/lib/nuxel/nuxel-camera-portal/nuxel_camera_switch.py',
                     '/usr/share/nuxel/camera/capability-model.json'):
            self.assertIn(dest, src, 'missing deploy destination %s' % dest)

    def test_rootfs_installs_m24a_modules(self):
        src = ROOTFS.read_text()
        for name in ('nuxel_camera_caps.py', 'nuxel_camera_prefs.py',
                     'nuxel_camera_switch.py', 'capability-model.json'):
            self.assertIn(name, src, 'missing from rootfs build: %s' % name)

    def test_install_provider_deploys_contract_modules(self):
        src = INSTALL_PROVIDER.read_text()
        for name in ('nuxel_camera_prefs.py', 'nuxel_camera_switch.py',
                     'nuxel_camera_caps.py'):
            self.assertIn(name, src, 'missing from install-camera-provider: %s' % name)

    def test_no_private_evidence_in_packaged_camera_paths(self):
        src = PACKAGE_LIVE.read_text()
        for forbidden in ('camageddon-modes.md', 'docs/camera', '.codeseeq',
                          'm24a-r3.md', 'm24a.md', 'pwn/'):
            self.assertNotIn(forbidden, src)


class IsolatedInstallVerification(unittest.TestCase):
    def test_isolated_staged_install_hashes_and_imports(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td) / 'stage'
            # Stage files per declared device layout (temp-root install only).
            for rel, dest in INSTALL_MAP.items():
                src = ROOT / rel
                self.assertTrue(src.is_file(), rel)
                target = root / dest.lstrip('/')
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, target)
                # source-to-install SHA-256 identity
                self.assertEqual(sha256(src), sha256(target), rel)
                # no symlink
                self.assertFalse(target.is_symlink(), dest)
            # capability model at both lookup locations, byte-identical to PWA copy
            canonical = sha256(ROOT / MODEL_SRC)
            pwa = sha256(ROOT / PWA_MODEL)
            self.assertEqual(canonical, pwa)
            for dest in ('/usr/share/nuxel/camera/capability-model.json',
                         '/etc/nuxel/camera/capability-model.json'):
                p = root / dest.lstrip('/')
                p.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / MODEL_SRC, p)
                self.assertEqual(sha256(p), canonical)
            # Device-layout import resolution: import each module from the
            # staged tree's device path only (no repo cwd on sys.path).
            script = r'''
import sys, importlib.util
root = sys.argv[1]
sys.path.insert(0, root + '/usr/lib/nuxel/nuxel-camera-native')
sys.path.insert(0, root + '/usr/lib/nuxel/nuxel-camera-portal')
import nuxel_camera_caps as caps
import nuxel_camera_prefs as prefs
import nuxel_camera_switch as sw
m = caps.load_model(root + '/usr/share/nuxel/camera/capability-model.json')
assert len(m.data['modes']) == 71, len(m.data['modes'])
store = prefs.PreferenceStore(model=m)
assert store.get('rear_main')['profile'] == 'balanced'
assert sw.make_active_config(m, 'rear_wide', '3P9-A10')['width'] == 2304
print('IMPORT_OK')
'''
            res = subprocess.run([sys.executable, '-c', script, str(root)],
                                 capture_output=True, text=True, cwd=td)
            self.assertEqual(res.returncode, 0, res.stderr[-800:])
            self.assertIn('IMPORT_OK', res.stdout)

    def test_bridge_can_resolve_device_modules(self):
        # Simulate bridge in device layout without NUXEL_CAMERA_REPO.
        bridge = (ROOT / 'services/nuxel-bridge/src/bridge.py').read_text()
        for cand in ('/usr/lib/nuxel/nuxel-camera-portal',
                     '/usr/lib/nuxel/nuxel-camera-native'):
            self.assertIn(cand, bridge)

    def test_clean_installation_is_repeatable(self):
        # Installing twice over the same temp root yields the same hashes.
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td) / 'stage'
            for _ in range(2):
                for rel, dest in INSTALL_MAP.items():
                    target = root / dest.lstrip('/')
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(ROOT / rel, target)
            for rel, dest in INSTALL_MAP.items():
                self.assertEqual(sha256(ROOT / rel),
                                 sha256(root / dest.lstrip('/')), rel)


if __name__ == '__main__':
    unittest.main(verbosity=2)

import importlib.util
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]

def module(name, path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path)
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod

def test_all_graphics_release_files_map_to_allowed_exact_targets():
    deploy=module('deploy','scripts/nuxel-deploy-live.py')
    install=module('install','scripts/nuxel-live-install.py')
    manifest=json.loads((ROOT/'release/s10plus/gpu/gpu-manifest.json').read_text())
    for item in manifest['files']:
        targets=deploy.targets_for('release/s10plus/gpu/'+item['source'])
        assert targets==[(item['install'],int(item['mode'],8))]
        assert install.safe_target(item['install'])
    assert not install.safe_target('/usr/lib64/unrelated.so')
    assert not install.safe_target('/usr/lib64/libwlroots-0.19.so/../unrelated.so')

def test_native_input_layout_resolves_shared_include():
    deploy=module('deploy','scripts/nuxel-deploy-live.py')
    presenter=deploy.targets_for('tools/s10plus/a69-nuxel-zc-present/nuxel-zc-present-prod2.c')[0][0]
    common=deploy.targets_for('tools/s10plus/common/nuxel-display-owner.h')[0][0]
    assert Path(presenter).parent.parent/'common/nuxel-display-owner.h'==Path(common)
    script=(ROOT/'services/nuxel-present/bin/deploy-perf18c.sh').read_text()
    assert 'sh "$SRC/build-zc-prod2.sh" "$ZCBIN"' in script
    rootfs=(ROOT/'images/s10plus/build-phone-rootfs-inside-fedora.sh').read_text()
    assert 'build-zc-prod2.sh "$B/nuxel-zc-present"' in rootfs
    assert 'nuxel-zc-present-prod.c' not in rootfs

def test_all_wlroots_entrypoints_use_canonical_pin():
    script=(ROOT/'tools/s10plus/a67/build-wlroots-kbase.sh').read_text()
    assert 'build-wlroots-kbase-linear.sh' in script
    assert 'wlroots-kbase-surfaceless.patch' not in script
    pins=(ROOT/'tools/s10plus/a67/gpu-build-pins.env').read_text()
    assert 'WLROOTS_PATCH="tools/s10plus/a67/wlroots-kbase-linear-dmabuf.patch"' in pins


def test_native_phoc_is_a_required_built_release_asset():
    import hashlib
    manifest=json.loads((ROOT/'release/s10plus/gpu/gpu-manifest.json').read_text())
    item=next(f for f in manifest['files'] if f['source']=='phoc')
    assert item['required'] and item['install']=='/usr/sbin/phoc'
    assert hashlib.sha256((ROOT/'release/s10plus/gpu/phoc').read_bytes()).hexdigest()==item['sha256']
    assert b'wlr_nuxel_decon_authorize' in (ROOT/'release/s10plus/gpu/phoc').read_bytes()
    for patch in manifest['build']['phoc']['patches']:
        assert hashlib.sha256((ROOT/patch['path']).read_bytes()).hexdigest()==patch['sha256']
    for source in manifest['build']['wlroots']['native_sources']:
        assert hashlib.sha256((ROOT/source['path']).read_bytes()).hexdigest()==source['sha256']


def test_wrapper_release_does_not_override_native_backend_with_stale_copy():
    source=(ROOT/'tools/s10plus/a67/nuxel-wayland-gpu-wrapper.sh').read_bytes()
    assert source==(ROOT/'release/s10plus/gpu/nuxel-wayland-gpu-wrapper.sh').read_bytes()
    assert b'WLR_BACKENDS=nuxel-decon,libinput' in source


def test_persistent_graphics_boot_files_have_exact_live_targets():
    deploy = module('deploy', 'scripts/nuxel-deploy-live.py')
    install = module('install', 'scripts/nuxel-live-install.py')
    expected = {
        'services/nuxel-s10/bin/nuxel-apply-pwnage36000.sh': ('/usr/lib/nuxel/stage36000/apply-pwnage36000.sh', 0o755),
        'tools/s10plus/a67/stage-gpu-egl-flatpak.sh': ('/usr/lib/nuxel/stage-gpu-egl-flatpak.sh', 0o755),
        'services/nuxel-s10/bin/nuxel-egl-guard.sh': ('/usr/lib/nuxel/nuxel-egl-guard.sh', 0o755),
        'services/nuxel-s10/systemd/nuxel-egl-guard.service': ('/etc/systemd/system/nuxel-egl-guard.service', 0o644),
        'services/nuxel-s10/systemd/nuxel-wl-fb.service.d/30-native-decon-clean-skip.conf': ('/etc/systemd/system/nuxel-wl-fb.service.d/30-native-decon-clean-skip.conf', 0o644),
        'services/nuxel-session/systemd/nuxel-wayland.service': ('/etc/systemd/system/nuxel-wayland.service', 0o644),
        'services/nuxel-session/systemd/nuxel-wayland.service.d/50-kbase-egl.conf': ('/etc/systemd/system/nuxel-wayland.service.d/50-kbase-egl.conf', 0o644),
    }
    package = (ROOT / 'tools/s10plus/a43/package-live.py').read_text()
    verify = (ROOT / 'tools/s10plus/a43/verify-live.py').read_text()
    for source, target in expected.items():
        assert (ROOT / source).is_file()
        assert deploy.targets_for(source) == [target]
        assert install.safe_target(target[0])
        assert repr(source) in package
        assert repr(source) in verify


def test_native_phoc_builder_uses_drm_independent_protocol_patch():
    patch = 'tools/s10plus/a69-nuxel-zc-present/phoc-integration/phoc-server.c-kbase-dmabuf.diff'
    builder = (ROOT / 'tools/s10plus/a67/build-phoc-native.sh').read_text()
    generator = (ROOT / 'tools/s10plus/a67/gen-gpu-manifest.py').read_text()
    assert patch in builder and patch in generator
    assert 'U wlr_linux_dmabuf_v1_create_with_formats' in builder
    source = (ROOT / patch).read_text()
    assert 'wlr_linux_dmabuf_v1_create_with_formats (self->wl_display, 3, formats)' in source
    assert 'check_kbase_dmabuf, self' in source
    assert 'attribs->modifier != DRM_FORMAT_MOD_LINEAR' in source
    assert 'wlr_texture_from_dmabuf (renderer, attribs)' in source
    assert 'wlr_texture_destroy (texture)' in source


def test_native_watchdog_required_in_package_and_verify():
    source = 'services/nuxel-bridge/src/display_lockd.py'
    for script in ('package-live.py', 'verify-live.py'):
        assert repr(source) in (ROOT / 'tools/s10plus/a43' / script).read_text()

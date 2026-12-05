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

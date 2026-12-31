"""R7 boot readiness, image provenance and atomic handoff contracts."""
import hashlib
import json
from pathlib import Path
import runpy
import types

import pytest

ROOT = Path(__file__).resolve().parents[2]
HELPER = ROOT / 'services/nuxel-remote-access/bin/nuxel-wait-zerotier'
GPU = ROOT / 'release/s10plus/gpu'


def test_address_filter_and_bad_snapshot(monkeypatch):
    code = runpy.run_path(str(HELPER))
    ready = code['ready']
    outputs = iter([b'not-json', b'[null]', b'[{}]', *[
        json.dumps([{'ifname': name, 'addr_info': [{'local': ip}]}])
        for name, ip in [('wlan0', code['ADDRESS']), ('zt0', '192.0.2.1'),
                         ('zt0', code['ADDRESS'])]]])
    monkeypatch.setattr(code['subprocess'], 'check_output', lambda *args, **kw: next(outputs))
    assert [ready() for _ in range(6)] == [False]*5 + [True]


@pytest.mark.parametrize('lost', [False, True])
def test_subscribe_before_snapshot_and_require_a_fresh_match(lost):
    wait = runpy.run_path(str(HELPER))['wait_for_address']
    log = []

    class Monitor:
        def bind(self, address):
            assert address == (0, 0x10)
            log.append('bound')

        def settimeout(self, seconds):
            assert 0 < seconds <= 1

        def recv(self, size):
            log.append('wake')
            if lost:
                raise OSError()
            return b'unrelated'

        def close(self):
            log.append('closed')

    def check():
        log.append('snapshot')
        return log.count('snapshot') == 3

    clock = types.SimpleNamespace(monotonic=lambda: 0, sleep=lambda n: log.append('fallback'))
    sock = types.SimpleNamespace(AF_NETLINK=16, SOCK_RAW=3, NETLINK_ROUTE=0,
                                 timeout=TimeoutError, socket=lambda *a: Monitor())
    wait.__globals__.update(ready=check, time=clock, socket=sock)
    assert wait()
    assert log[:3] == ['bound', 'snapshot', 'wake']
    assert log.count('closed') == 1
    assert log.count('fallback') == int(lost)
    assert log.count('snapshot') == 3


def test_address_wait_is_bounded_even_without_netlink():
    wait = runpy.run_path(str(HELPER))['wait_for_address']
    sleeps = []
    clock = types.SimpleNamespace(monotonic=lambda: sum(sleeps), sleep=sleeps.append)
    wait.__globals__.update(ready=lambda: False, time=clock, socket=types.SimpleNamespace())
    assert not wait()
    assert sum(sleeps) == 45


def test_matched_boot_assets():
    manifest = json.loads((GPU / 'gpu-manifest.json').read_text())
    host = manifest['build']['nuxel-pwa-host']
    assert hashlib.sha256((ROOT / host['path']).read_bytes()).hexdigest() == host['sha256']
    files = {f['source']: f for f in manifest['files']}
    for name in ('phoc', 'libwlroots-0.19.so', 'nuxel-pwa-host'):
        artifact = (GPU / name).read_bytes()
        assert files[name]['required'] and files[name]['build_id']
        assert hashlib.sha256(artifact).hexdigest() == files[name]['sha256']
        marker = b'Nuxel Home (boot lock)' if name == 'nuxel-pwa-host' else b'wlr_nuxel_decon_authorize_boot'
        assert marker in artifact
    assert (GPU / 'nuxel-session.sh').read_bytes() == (ROOT / 'tools/s10plus/a45/nuxel-session.sh').read_bytes()
    image = (ROOT / 'images/s10plus/build-phone-rootfs-inside-fedora.sh').read_text()
    for path in ('nuxel-efs-readonly.service', '20-efs-ordering.conf', 'nuxel-wait-zerotier', 'nuxel-pwa-host'):
        assert path in image


def test_boot_repack_rejects_an_unknown_candidate_or_ambiguous_init():
    code = runpy.run_path(str(ROOT / 'tools/bootageddon/r7/prepare-boot.py'))
    init = (ROOT / 'boot/initramfs/init.sh').read_bytes()
    handshake = code['handshake'](init)
    assert b'--wait-first-pan' in handshake
    assert b'fb-anim-failed' in handshake and b'fb-anim-ready' in handshake
    with pytest.raises(ValueError):
        code['handshake'](init + init)
    with pytest.raises(ValueError):
        code['prepare'](b'ANDROID!', b'', init)


def test_boot_shield_tracks_mapping_instead_of_initial_opacity():
    patch = (Path(__file__).resolve().parents[2] /
             'tools/s10plus/a69-nuxel-zc-present/phoc-integration/phoc-boot-lock.diff').read_text()
    assert 'phoc_output_shield_is_raised (priv->shield)' not in patch
    assert 'ctx->boot_pending && phoc_bling_is_mapped (PHOC_BLING (self->color_rect))' in patch
    assert 'ctx->boot_lock_drawn = false;' in patch
    assert '!render_context.boot_lock_drawn ||' in patch
    assert '!wlr_nuxel_decon_authorize_boot' in patch

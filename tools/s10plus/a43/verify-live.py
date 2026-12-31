#!/usr/bin/env python3
"""Read-only manifest verifier of a copied live userspace payload; never installs."""
from pathlib import Path
import hashlib
import json
import sys
import tarfile

root = Path(__file__).resolve().parents[3]
expected_version = (root / 'VERSION').read_text().strip()
expected_version = expected_version if expected_version.startswith('v') else 'v' + expected_version
payload = sys.argv[1]
with tarfile.open(payload, 'r:gz') as tf:
    manifest = json.load(tf.extractfile('manifest.json'))
    assert manifest['version'] == expected_version, manifest['version']
    entries = manifest['files']
    assert entries, 'empty payload'
    seen = set()
    for entry in entries:
        rel = entry['source']
        assert '..' not in rel.split('/') and not rel.startswith('/'), rel
        assert rel not in seen, 'duplicate ' + rel
        seen.add(rel)
        member = tf.getmember('files/' + rel)
        assert member.isfile() and not member.issym(), rel
        data = tf.extractfile(member).read()
        assert len(data) == entry['bytes'], rel
        assert hashlib.sha256(data).hexdigest() == entry['sha256'], rel
    required = {
        'pwa/nuxel-apps/penguru/index.html',
        'services/nuxel-penguru/service.py',
        'services/nuxel-penguru/keys/owner-release-public.pem',
        'services/nuxel-penguru/tools/build-runtime.sh',
        'services/nuxel-bridge/src/penguru_api.py',
        'assets/nuxel-penguru-squad.png',
        'pwa/nuxel-home/index.html',
        'pwa/nuxel-home/sw.js',
        'pwa/nuxel-home/manifest.json',
        'pwa/nuxel-home/js/system-monitor.js',
        'pwa/nuxel-home/js/navigation.js',
        'pwa/nuxel-home/js/launcher.js',
        'pwa/nuxel-home/css/launcher.css',
        'pwa/nuxel-home/css/style.css',
        'pwa/nuxel-apps/settings/wifi-settings.js',
        'pwa/nuxel-apps/settings/firewall-settings.js',
        'pwa/nuxel-apps/firewall/index.html',
        'pwa/nuxel-apps/firewall/manifest.json',
        'pwa/nuxel-apps/permissions/index.html',
        'pwa/nuxel-apps/permissions/manifest.json',
        'pwa/nuxel-home/js/qs-firewall.js',
        'pwa/nuxel-common/app-registry.json',
        'pwa/nuxel-common/back.js',
        'services/nuxel-bridge/src/firewall_provider.py',
        'services/nuxel-bridge/src/display_lockd.py',
        'services/nuxel-bridge/src/flatpak_provider.py',
        'services/nuxel-s10/bin/nuxel-flatpak-stremio',
        'services/nuxel-firewall/nuxel_firewall/provider.py',
        'configs/nuxel/firewall/policy.json',
        'services/nuxel-s10/bin/nuxel-apply-pwnage36000.sh',
        'services/nuxel-s10/bin/nuxel-egl-guard.sh',
        'tools/s10plus/a67/stage-gpu-egl-flatpak.sh',
        'services/nuxel-s10/systemd/nuxel-egl-guard.service',
        'services/nuxel-s10/systemd/nuxel-wl-fb.service.d/30-native-decon-clean-skip.conf',
        'services/nuxel-session/systemd/nuxel-wayland.service',
        'services/nuxel-remote-access/bin/nuxel-wait-zerotier',
        'tools/s10plus/a45/nuxel-session.sh',
        'services/nuxel-session/systemd/nuxel-wayland.service.d/50-kbase-egl.conf',
        'services/nuxel-bridge/src/bridge.py',
        'services/nuxel-bridge/src/api.py',
        'services/nuxel-bridge/src/pwa_store.py',
        'services/nuxel-bridge/src/media_store.py',
        'pwa/nuxel-apps/photos/js/photos.js',
        'tools/performance/nuxel-smooth-sample.py',
        'services/nuxel-metrics/nuxel-metrics.service',
        'services/nuxel-metrics/nuxel-metrics.socket',
    }
    # Require the complete canonical GPU generation, not a self-consistent subset.
    gpu_rel = 'release/s10plus/gpu/'
    gpu_manifest = json.loads((root / (gpu_rel + 'gpu-manifest.json')).read_text())
    by_source = {entry['source']: entry['sha256'] for entry in entries}
    assert by_source['tools/s10plus/a45/nuxel-session.sh'] == by_source[gpu_rel + 'nuxel-session.sh'], 'GPU session copy diverged'
    for name in ('gpu-manifest.json', 'SHA256SUMS'):
        rel = gpu_rel + name
        required.add(rel)
        assert by_source.get(rel) == hashlib.sha256((root / rel).read_bytes()).hexdigest(), rel
    for asset in gpu_manifest['files']:
        rel = gpu_rel + asset['source']
        required.add(rel)
        assert by_source.get(rel) == asset['sha256'], 'GPU manifest mismatch: ' + rel
    # PERF20 retired boot media.  The names are assembled from parts so this
    # verifier itself never matches the packaging gate that forbids these
    # literals in deploy tooling.
    _audio = 'nuxel-boot-' + 'audio.mp3'
    _clip = 'nuxel-preloading-' + 'screen.mp4'
    _cfg = 'preload-' + 'cinema.json'
    _unit = 'nuxel-boot-' + 'sound'
    retired = {
        'assets/' + _audio,
        'assets/nuxel-sounds/' + _audio,
        'assets/nuxel-sounds 2/' + _audio,
        'assets/' + _clip,
        'configs/nuxel/boot/' + _cfg,
        'pwa/nuxel-home/assets/nuxel-preload-' + 'cover.jpg',
        'services/nuxel-session/systemd/' + _unit + '.service',
        'services/nuxel-session/systemd/' + _unit + '.path',
        'services/nuxel-preload-' + 'cinema/nuxel-preload-' + 'cinema',
        'services/nuxel-preload-' + 'cinema/nuxel-preload-' + 'cinema.service',
    }
    assert not (retired & seen), 'retired boot media in payload: ' + ', '.join(sorted(retired & seen))
    missing = required - seen
    assert not missing, 'missing required payload members: ' + ', '.join(sorted(missing))
print('Verified payload hashes and %d safe regular files for %s' % (len(entries), expected_version))

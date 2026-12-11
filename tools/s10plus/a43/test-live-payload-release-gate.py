#!/usr/bin/env python3
"""Offline gate for the exact S10+ payload step the release workflow runs.

History
-------
The release failed with

    AssertionError: tools/s10plus/fimc-capture/nuxel-fimc-capture

in ``package-live.py`` because the manifest required a gitignored, *built*
aarch64 binary that a clean CI checkout never has.  After removing that
requirement, the ``--source-only`` parity gate then failed with

    runtime source has no installation mapping:
    images/s10plus/build-phone-rootfs-inside-fedora.sh

because a source-only provenance file had no deploy target.

This test replays the CI sequence without any phone, build tree or network:

  1. manifest entries are real, regular files; the only gitignored members
     are the ones CI regenerates with `make assets` -> tools/dedupe-assets.sh
     (the per-app nuxel-background.png wallpaper).  A built binary or any
     other generated output in the manifest fails immediately;
  2. make assets, then package-live.py -> a payload builds from a clean
     checkout exactly as in the release workflow;
  3. verify-live.py         -> hashes + required members are coherent;
  4. deploy targets_for()   -> every payload member has an install mapping
     (the same check verify-installed-image.py --source-only enforces);
  5. verify-installed-image.py --source-only --runtime-payload -> exits 0.

Run it in CI before the release job and locally after changing the payload
manifest or the deploy mapping:

    python3 tools/s10plus/a43/test-live-payload-release-gate.py
"""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PACKAGE = ROOT / 'tools/s10plus/a43/package-live.py'
VERIFY = ROOT / 'tools/s10plus/a43/verify-live.py'
SOURCE_GATE = ROOT / 'tools/release/verify-installed-image.py'
DEPLOY = ROOT / 'scripts/nuxel-deploy-live.py'


def fail(message: str) -> int:
    print('::error::live-payload-gate: ' + message, file=sys.stderr)
    return 1


def load_package_module():
    spec = importlib.util.spec_from_file_location('nuxel_package_live', PACKAGE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def ensure_lfs_hydrated() -> int:
    """The GPU release assets are Git LFS objects.  In a checkout without LFS
    smudge (e.g. a plain actions/checkout) they are small pointer files, so the
    payload tool reports a digest mismatch.  Hydrate them unless they are
    already the real objects; a pointer file is a few hundred bytes."""
    gpu = ROOT / 'release/s10plus/gpu'
    pointer = False
    for path in gpu.rglob('*'):
        if not path.is_file():
            continue
        try:
            head = path.read_bytes()[:64]
        except OSError:
            continue
        if head.startswith(b'version https://git-lfs.github.com/spec/'):
            pointer = True
            break
    if pointer:
        result = subprocess.run(['git', '-C', str(ROOT), 'lfs', 'pull',
                                 '--include=release/s10plus/gpu/**', '--exclude='],
                                capture_output=True, text=True)
        if result.returncode != 0:
            return fail('git lfs pull for GPU assets failed:\n' + result.stderr)
    return 0


def main() -> int:
    # 0. The payload hashes the LFS GPU assets; hydrate pointer files first.
    if ensure_lfs_hydrated():
        return 1
    # 1. The manifest's fixed entries must exist as plain files.  package-live
    #    builds a set while importing, so this reuses the exact source list.
    try:
        package = load_package_module()
    except (SystemExit, AssertionError) as exc:   # package-live raises SystemExit
        return fail('package-live manifest cannot build: %s' % (exc,))
    missing = sorted(rel for rel in package.items
                     if not (ROOT / rel).is_file() or (ROOT / rel).is_symlink())
    if missing:
        return fail('manifest members missing from the checkout: ' + ', '.join(missing))
    # The release build job runs `make assets` => tools/dedupe-assets.sh before
    # packaging, which regenerates the one gitignored member: every app's
    # copy of the single-source nuxel-background.png.  Anything else ignored is
    # a build output (that is exactly how nuxel-fimc-capture broke the release).
    GENERATED_BY_MAKE_ASSETS = 'pwa/**/assets/nuxel-background.png'
    ignored = []
    for rel in sorted(package.items):
        if subprocess.run(['git', '-C', str(ROOT), 'check-ignore', '-q', rel],
                          capture_output=True).returncode != 0:
            continue
        if rel.split('/')[-1] == 'nuxel-background.png' and '/assets/' in rel:
            continue
        ignored.append(rel)
    if ignored:
        return fail('manifest requires gitignored build outputs (not %s): %s'
                    % (GENERATED_BY_MAKE_ASSETS, ', '.join(ignored)))

    # 4. Every member must have a deploy target (mirrors --source-only).
    spec = importlib.util.spec_from_file_location('nuxel_deploy_mapping', DEPLOY)
    deploy = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(deploy)
    unmapped = sorted(rel for rel in package.items if not deploy.targets_for(rel))
    if unmapped:
        return fail('payload members without an installation mapping: ' + ', '.join(unmapped))

    # 2-3-5. Populate the single-source assets like the release build job does,
    # then build, verify and source-gate a real payload end to end.
    assets = subprocess.run(
        ['make', 'assets'], cwd=ROOT, capture_output=True, text=True)
    if assets.returncode != 0:
        return fail('make assets failed:\n' + assets.stdout + assets.stderr)
    with tempfile.TemporaryDirectory(prefix='nuxel-live-gate-') as tmp:
        payload = Path(tmp) / 'payload.tar.gz'
        env = dict(os.environ)
        for step in (
            [sys.executable, str(PACKAGE), str(payload)],
            [sys.executable, str(VERIFY), str(payload)],
            [sys.executable, str(SOURCE_GATE), '--source-only', '--runtime-payload', str(payload)],
        ):
            result = subprocess.run(step, cwd=ROOT, env=env, capture_output=True, text=True)
            if result.returncode != 0:
                return fail('%s failed:\n%s%s' % (
                    Path(step[1]).name, result.stdout, result.stderr))
        with tarfile.open(payload, 'r:gz') as archive:
            import json
            manifest = json.load(archive.extractfile('manifest.json'))
        print('Live payload release gate: PASS (%d files, version %s)' % (
            len(manifest['files']), manifest['version']))
    return 0


if __name__ == '__main__':
    sys.exit(main())

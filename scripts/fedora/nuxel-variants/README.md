# Historical Fedora worktree variants

These files were uncommitted in separate Fedora worktrees and were absent from
the R3 target checkout at capture time. They are preserved under their original
relative layouts as archival variants.

## `x-nuxel-old`

Ten unique source/config files from `/x/nuxel-old`:

- kernel cross-compile CI: `.github/workflows/kernel-build.yml`, `ci/kernel-build.sh`
- CS42L43 audio configuration: `configs/audio/**`
- NetworkManager templates: `configs/networkmanager/20-doht.conf`, `20-random-mac.conf`

Six additional files that differed from current tracked files were retained in
the private vault as near duplicates rather than overwritten here:
`docs/init-system.md`, `docs/upstream-engagement.md`,
`docs/volte-carrier-strategy.md`, `pwa/nuxel-common/bridge.js`,
`shell/config/openrc/nuxel-portal`, and `vm/utm-state-report.md`.

## `x-nuxel-r10-work`

`tools/s10plus/r10/test-r10-pipeline.py` and `asset-manifest.json` were
uncommitted in `/x/nuxel-r10-work`. The test depends on that worktree's R10
wallpaper/dock assets and modified home files, which were not merged here. The
script is retained as a qualification definition only; it is not directly
runnable from this archival location.

## Restore rules

Do not overwrite current files blindly. Review differences and restore a file
to its original relative path only after tests confirm the historical variant is
still wanted.

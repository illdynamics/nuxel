# Historical device deployment transaction scripts

Five scripts recovered from the Fedora host's
`/x/nuxel-untracked-backup/deploy-20261104T112828+0100/scripts/` backup were
found to be **byte-for-byte SHA-256 duplicates** of files already tracked in
this repository:

- `docs/beta-finalization/live/evidence/deploy-20261104T112828+0100/scripts/000-activate.sh`
- `docs/beta-finalization/live/evidence/deploy-20261104T112828+0100/scripts/001-nuxel-doom-launcher.sh`
- `docs/beta-finalization/live/evidence/deploy-20261104T112828+0100/scripts/002-nuxel-crispy-doom.sh`
- `docs/beta-finalization/live/evidence/deploy-20261104T112828+0100/scripts/003-nuxel-flatpak-doom.sh`
- `docs/beta-finalization/live/evidence/deploy-20261104T112828+0100/scripts/004-flatpak_provider.py.sh`

R3 therefore did **not** retain a second copy. The raw Fedora copies remain in
the private vault, and `scripts/tooling-manifest.tsv` records the exact
duplicate provenance against the existing canonical paths.

> **UNSAFE_DEVICE_MUTATION** — these scripts write under `/usr/lib/nuxel/`,
> replace staged files and restart a service when executed. They were **not**
> executed during rescue. Review target path, hashes, service state and rollback
> ownership before any use.

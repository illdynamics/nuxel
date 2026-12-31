# Historical device deployment transaction scripts

`unsafe-20261104T112828/` preserves five scripts recovered from the Fedora
host's `/x/nuxel-untracked-backup/deploy-20261104T112828+0100/scripts/` backup.
They contain staged-file hash checks, backup-before-replace logic and rollback
traps used for a historical deployment.

> **UNSAFE_DEVICE_MUTATION** — these scripts write under `/usr/lib/nuxel/`,
> replace staged files and restart a service when executed. They were **not**
> executed during rescue. Review target path, hashes, service state and rollback
> ownership before any use.

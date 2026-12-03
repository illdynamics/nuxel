# Rollback

The feature deploy backs up every replaced file:
`/var/backups/nuxel/amp-multimedia-<UTC-stamp>/` (path recorded in
`/run/nuxel-amp-backup-dir`).

```
tools/apps/nuxel-amp-multimedia/deploy-feature.sh --rollback=<stamp> root@10.11.12.99
```
restores the files, restarts `nuxel-bridge nuxel-http-bridge
nuxel-button-manager` and restarts the OSD.

RPM rollback: `rpm -U nuxel-amp-0.2.9-1.fc43.noarch.rpm` (previous package kept
in the repo root). Media volume state is plain JSON and can be deleted to revert
to the safe 80%/100% defaults.

# ROLLBACK-PROCEDURE (PERF18C)

## On-device (SSH, no TWRP)

```sh
# Restore the known-good CPU bridge and stop the experimental presenter.
sh /usr/local/bin/nuxel-perf18c-rollback.sh
```

The script:
1. stops `nuxel-present` and kills any `nuxel-zc-present*` process;
2. restores the backed-up `nuxel-wl-fb` binary from
   `/root/nuxel-perf18c-backup-*/`;
3. disables `nuxel-present.service` and enables `nuxel-wl-fb.service`;
4. reloads systemd and restarts `nuxel-wl-fb`; verifies the fb owner.

Backups: `/root/nuxel-perf18c-backup-20261204T195203` with
`/root/nuxel-perf18c-backup-manifest.txt` (sha256 of every backed-up component).

## Failure containment

During risky live transitions, the presenter itself restarts on failure
(`Restart=on-failure`, bounded `StartLimit*`) and the backend selector falls
back to the CPU bridge on init failure (rc 2..9), publishing
`/run/nuxel-present-fallback` so diagnostics never mislabel fallback as
zero-copy.

The CPU bridge is selected by the `multi-user.target.wants` symlink set on the
persistent ext4 rootfs, so the recovery survives reboot without TWRP.

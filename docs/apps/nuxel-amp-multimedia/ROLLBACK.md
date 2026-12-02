# Rollback

## Nuxel Amp
- `dnf downgrade nuxel-amp` (0.2.9 -> 0.2.8) or `dnf install ./nuxel-amp-0.2.8-1.fc43.noarch.rpm`.

## Shell/bridge/sound (this userspace delta)
- The live deploy keeps timestamped rollback copies under
  `/var/lib/nuxel/live-deploy/rollback-*`.  Restore the prior tree with the
  existing `scripts/rollback-restore-nuxel.sh` / `nuxel-live-install.py --rollback`.
- Key files to restore manually if needed:
  `/usr/share/nuxel/pwa/nuxel-home/js/{amp-lockscreen.js,qs-media.js,lock...}`,
  `/usr/lib/nuxel/nuxel-bridge/{api.py,lock_controls.py}`,
  `/usr/lib/nuxel/nuxel_volume_policy.py`.

## Consent state
- Delete `/var/lib/nuxel/audio/volume-consent.json` to reset to unauthorized.

## No kernel/boot/DTB partition changes were made.

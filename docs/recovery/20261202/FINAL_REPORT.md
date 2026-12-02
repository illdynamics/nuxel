# NUXEL-RESTORE-20261202 — Final Recovery Report

## Git status
- Original branch: feature/usb-c-audio
- Original HEAD: f56bd548bcd844e558fd08d2a839b3d945a06b32
- Backup branch: backup/pre-restore-20261202 (at f56bd548) — PUSHED ✅
- Backup branch SHA: f56bd548
- Restore branch: restore/known-good-20261202 — PUSHED ✅
- Base SHA: 63aede16
- PR62 head SHA: 3aa3defc
- Merge commit SHA: 5367b866 (two-parent: 63aede16 + 3aa3defc)
- Final restore SHA: 6203b75f
- Main modified: NO
- USB-C development resumed: NO

## Backup and rollback
- Host backup path: /Users/wicked/x/nuxel-backups/pre-restore-20261202/
- Device backup path: /var/lib/nuxel/rollback/pre-restore-20261202/ (226M, 14 archives)
- Manifest verification: PASS (all 14 SHA-256 verified)
- Current builds backed up: YES (usr-bin-nuxel, usr-lib-nuxel, usr-libexec-nuxel, usr-share-nuxel, usr-local-bin-nuxel)
- Nuxel Amp v0.2.7 backed up: YES (amp-0.2.7-files.tar.gz, rpm nuxel-amp-0.2.7-1.noarch)
- Rollback script: scripts/rollback-restore-nuxel.sh (+ device copy at /var/lib/nuxel/rollback/pre-restore-20261202/rollback-restore-nuxel.sh)
- Rollback dry-run: PASS
- Isolated rollback test: PASS (/tmp/rbtest, ownership/permissions preserved)
- Emergency recovery: script runs via SSH or locally; never flashes boot/modem

## Device state (post-reboot)
- Nuxel version: v0.8.7-beta
- Kernel: 4.14.253-gf7194c1d15ed-dirty (original good kernel, NOT modified)
- Boot partition modified: NO
- Nuxel Amp version: 0.2.7-1.noarch
- Jack audio: PRESERVED (f9cb5059 = BASE)
- LTE: working (CLAT 192.0.0.2 active, ims_pdn_active)
- Telephony: radiod active (new binary, media watchdog + live speaker-route)
- Wi-Fi: working (wlan0)
- Hotspot: active + watchdog.timer active
- SSH: active
- ZeroTier: ONLINE
- Firewall: nftables loaded
- Final reboot: boot id 2bbda234 → 78e6d1eb ✅

## Remaining limitation
- nuxel-cellular-compat.service shows 1 transient boot-ordering failure
  (mount namespace /run/nuxel-radio not present on very first boot attempt);
  self-recovers to status=0/SUCCESS on retry. Pre-existing, not a regression.

## Result
- Merge: success (both pinned SHAs ancestors, two-parent provenance)
- On-device build: radiod rc=0 (-Wall -Wextra -Werror clean)
- Live deployment: radiod atomically replaced, rebooted, verified
- USB-C: not resumed, no kernel flashed

## Mission status
RESTORE_DEPLOYED_VERIFICATION_PENDING
(owner physical audio/telephony confirmation outstanding; all autonomous
gates passed)

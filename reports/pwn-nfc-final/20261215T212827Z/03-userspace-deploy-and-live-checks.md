# PWN NFC FINAL — userspace deploy + live checks (2026-12-15, resumed session)

## Userspace deployment (safe, reversible)
Backup: /var/backups/nuxel/p65000-20261215T212808Z/
Installed (all md5 verified equal to repo):
  /usr/lib/nuxel/nuxel-nfc/nuxel_nfc/*.py (daemon.py 23914d88..., kernel_nci.py f271b260..., policy.py 10d2df16..., ...)
  /usr/libexec/nuxel/nuxel-nfc, /usr/libexec/nuxel/nuxel-nfc-aid (md5 41c19fb6b9cb5fda0aa330bf280fac1f)
  /usr/lib/nuxel/nuxel-nfc/nfcd-preflight.py, nfc_provider.py
  /etc/systemd/system/nuxel-nfcd.service (RestrictAddressFamilies=AF_UNIX AF_NETLINK AF_NFC)
  /usr/lib/udev/rules.d/90-nuxel-nfc.rules
systemctl daemon-reload + restart nuxel-nfcd -> active; selftest PASS.

## Live checks (kernel #5, boot 429386ff...)
- x nuxel-nfc enable: success, state READY (CORE_RESET/CORE_INIT/CORE_INIT_COMPLETE + RF discover map/discover all status 00)
- x nuxel-nfc scan --timeout 8 / 20 -> NO_TAG (no target present); RF poll accepted
- x nuxel-nfc disable -> RF_DEACTIVATE_RSP 41 06 01 00; re-enable -> READY
- permission gate: `nuxel-nfc --app-id org.nuxel.NoSuchApp scan` -> EPERM nfc_permission_denied
- harness after daemon disable: `PYTHONPATH=/usr/lib/nuxel/nuxel-nfc python3 /root/nuxel-nfc-hce/run-hce-test.py --timeout 5`
  -> {"error": "NO_TAG", "success": false, "targets": []}   (harness works; no Pixel/tag present)
- harness with daemon holding the device: EALREADY (expected: kernel poll already owned); the
  positive Pixel run requires `nuxel-nfc disable` first (or the daemon route).

## Offline gates re-run
- nuxel_nfc.daemon selftest: PASS
- pytest tests/pwnage65000/test_nfc_service.py + test_nfc_hce.py: 40 passed (incl. new
  test_kernel_nfc_wake_and_reinit_patch_present)
- tools/s10plus/verify-kernel-nfc.py --build kernel/s10plus/.build/out: PASS
- test-nfc-diag.py: all checks PASS

## Open physical gates (owner action)
- Install `tools/nuxel-nfc-hce/android/build/nuxel-hce-test.apk` on the Pixel, open
  org.nuxel.hcetest/.MainActivity, NFC on, screen unlocked; tap the Pixel to the S10+ back.
- Passive NTAG213/215/216 tags: tap and run `nuxel-nfc scan --timeout 30` to read NDEF.
- Negative controls, 10x repeatability, reboot/suspend repeats.

## Follow-up fixes found while re-arming the poll for the physical tap (commits e022c976, 91a35529)
- `KernelNci.targets()` clears the user-side `polling` flag when a target is found (the kernel
  ends the poll in nfc_targets_found: dev->polling=false; the target list stays for GET_TARGET).
  Without this, the next scan skipped START_POLL and would re-read a stale target list.
- `KernelNci.start_poll()` tolerates DEV_UP `EALREADY`: a restarted daemon inherits a still-up
  kernel device (nfc_genl's socket-release notifier stops the poll but leaves dev->dev_up set).
  Live: after `systemctl restart nuxel-nfcd`, `nuxel-nfc enable` now returns success READY
  (previously kernel:EALREADY -> ERROR).
- Unit tests added for both; 42 NFC/HCE tests pass.
- Live state at end of session: daemon READY, enabled=true, poll armed (RF_DISCOVER accepted).

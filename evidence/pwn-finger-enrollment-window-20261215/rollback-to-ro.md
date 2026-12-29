# Rollback procedure — restore EFS read-only after enrollment completes

Document ONLY. Do NOT run now; the enrollment window is open for Ricky's
physical setup (Gatekeeper credential entry + fingerprint touches).

Run in a FUTURE session, after enrollment has completed and the owner confirms
it. Commands are for `ssh -i ~/.ssh/wicked_wqn_id_rsa root@10.11.12.99`
(hostname spoofed "WIN-CLIENT" — it is the phone).

## 0. Pre-checks (verify the enrollment finished; do not reset anything)

```sh
# Confirm the new GATEKE state / fingerprint template exists (no credential bytes)
ls -la /mnt/vendor/efs/tee/srt/00000000-0000-0000-0000-474154454b45/2147483648/
ls -la /var/lib/nuxel/security/gatekeeper-handle.bin 2>/dev/null   # 58-byte handle, 0600
cat /etc/nuxel/security/biometric-unlock.json                       # owner's choice remains
systemctl is-active nuxel-http-bridge
```

## 1. Close the enrollment window in the bridge (stop the qualified native path)

```sh
rm -f /etc/systemd/system/nuxel-http-bridge.service.d/50-fp-enrollment-window.conf
systemctl daemon-reload
systemctl restart nuxel-http-bridge
# provider status must fall back to fail-closed (ready=false, state=BLOCKED_NATIVE_BACKEND)
```

(Alternative: keep the drop-in file but remove only the three
`Environment=NUXEL_FP_*` lines, then restart.)

## 2. Unmount the chroot EFS bind mount

```sh
umount /root/fp-ree-shim/rootfs/mnt/vendor/efs
# verify it is gone:
findmnt /root/fp-ree-shim/rootfs/mnt/vendor/efs || echo "chroot efs unmounted"
```

The chroot directory remains an empty directory (its original state).

## 3. Restore the host EFS read-only

```sh
mount -o remount,ro /mnt/vendor/efs
findmnt -no TARGET,SOURCE,FSTYPE,OPTIONS /mnt/vendor/efs
# expected: ro,nosuid,nodev,noexec,relatime,seclabel,norecovery,errors=remount-ro
```

## 4. Restart the TEE daemons in the documented order (as on every RO boot)

```sh
# stop tzts_daemon FIRST, then tzdaemon
pkill -TERM -x tzts_daemon; sleep 1
pkill -TERM -x tzdaemon;   sleep 1
# start tzdaemon, wait for vendor.tzdaemon=Ready, then tzts_daemon
setsid chroot /root/fp-ree-shim/rootfs /vendor/bin/tzdaemon --log=file --verbose=dbg \
  </dev/null >>/root/fp-ree-shim/rootfs/data/log/tzdaemon-runtime-stdout.log 2>&1 &
# wait until: grep "name=vendor.tzdaemon value=Ready" /root/fp-ree-shim/rootfs/data/log/propcore-runtime.log
setsid chroot /root/fp-ree-shim/rootfs /vendor/bin/tzts_daemon \
  </dev/null >>/root/fp-ree-shim/rootfs/data/log/tzts-runtime.log 2>&1 &
# wait until dmesg shows: "!@4 driver(s) were loaded"
```

## 5. Post-rollback verification

```sh
findmnt -no OPTIONS /mnt/vendor/efs          # must be ro
# the chroot path is again an empty directory (not the EFS bind)
ls -la /root/fp-ree-shim/rootfs/mnt/vendor/efs
# write denial check (must fail with "Read-only file system")
touch /mnt/vendor/efs/.nuxel-ro-check 2>&1 || true
# daemons alive and storage ready
ps -eo pid,cmd | grep -E 'tzdaemon|tzts_daemon' | grep -v grep
```

## 6. Regressions / invariants after RO restore

- `fp-tool --status` / `gk-tool --status` (non-mutating) still open origin 4.
- 4 baseline GATEKE objects intact (compare /mnt/vendor/efs/tee/srt sha256).
- `biometric-unlock.json` and PIN/pattern fallback unchanged; Vault intact.
- `nuxel-http-bridge` active; ZeroTier ONLINE; SSH functional.

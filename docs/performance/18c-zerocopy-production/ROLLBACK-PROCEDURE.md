# ROLLBACK-PROCEDURE (PERF18C)

The production default is already the CPU bridge. The zero-copy path is
opt-in. To return to the safe default after a bounded zero-copy test:

```sh
# On the phone (SSH):
rm -f /run/nuxel-zero-copy-opt-in /run/nuxel-present-fallback
systemctl disable --now nuxel-present.service
ln -sf /etc/systemd/system/nuxel-wl-fb.service \
  /etc/systemd/system/multi-user.target.wants/nuxel-wl-fb.service
systemctl restart nuxel-wl-fb.service
```

If the phone was left in a boot-loop (session dropped), from TWRP:

```sh
# ADB in TWRP; mount the Nuxel rootfs (userdata partition sda31):
mount /dev/block/platform/13d60000.ufs/by-name/userdata /data_nuxel
rm -f /data_nuxel/etc/systemd/system/multi-user.target.wants/nuxel-present.service
ln -sf /etc/systemd/system/nuxel-wl-fb.service \
  /data_nuxel/etc/systemd/system/multi-user.target.wants/nuxel-wl-fb.service
sync
umount -l /data_nuxel
reboot
```

This is exactly the fix applied on 2026-12-04 to break the boot-loop.

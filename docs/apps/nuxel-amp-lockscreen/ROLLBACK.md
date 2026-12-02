# Rollback

## Amp app
The patched files replace `/usr/share/nuxel-amp/nuxelamp/{app.py,mpris.py}`.
Restore the previous v0.2.2 bytes from the staged build root:

```sh
cp /tmp/amp222/usr/share/nuxel-amp/nuxelamp/app.py  /usr/share/nuxel-amp/nuxelamp/app.py
cp /tmp/amp222/usr/share/nuxel-amp/nuxelamp/mpris.py /usr/share/nuxel-amp/nuxelamp/mpris.py
systemctl restart nuxel-wayland   # or relaunch nuxel-amp
```

## Bridge
```sh
cp /var/lib/nuxel/live-deploy/rollback-<stamp>/usr/lib/nuxel/nuxel-bridge/lock_controls.py \
   /usr/lib/nuxel/nuxel-bridge/lock_controls.py
```

## Lockscreen PWA
The live installer (`scripts/nuxel-live-install.py`) keeps
`/var/lib/nuxel/live-deploy/rollback-<stamp>/` for every replaced file; restore
`lockscreen-controls.js`, `lockscreen.css` and `index.html` from there.

## App drawer
The self-healing guard is additive; deleting the `hiddenAppIds` entries is
persisted automatically. To fully reset the launcher layout manually, use the
existing Home settings "restore" action (or clear `nuxel.launcherLayout`).

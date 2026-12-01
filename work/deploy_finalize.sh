TS=$(date -u +%Y%m%dT%H%M%SZ)
echo "deployed at $TS"
# Note: the previous versions are also recoverable from rebuild sources; keep a rollback of the *unit* files if no prior backup exists.
ls -la /var/lib/nuxel/live-deploy/ | grep rollback-audio-pm
chmod 755 /usr/lib/nuxel/nuxel-abox-firmware-reload.sh /usr/lib/nuxel/nuxel-abox-firmware-reload-boot.sh /usr/lib/nuxel/nuxel-abox-keepawake.sh
chmod 644 /etc/systemd/system/nuxel-abox-firmware-reload.service /etc/systemd/system/nuxel-abox-firmware-reload.timer
systemctl daemon-reload
bash -n /usr/lib/nuxel/nuxel-abox-firmware-reload.sh && bash -n /usr/lib/nuxel/nuxel-abox-firmware-reload-boot.sh && sh -n /usr/lib/nuxel/nuxel-abox-keepawake.sh && echo SYNTAX_OK
systemctl restart nuxel-abox-firmware-reload.timer 2>&1
systemctl is-active nuxel-abox-firmware-reload.timer
systemctl list-timers nuxel-abox-firmware-reload.timer --no-pager

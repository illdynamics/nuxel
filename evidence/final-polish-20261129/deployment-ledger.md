# Final polish — deployment ledger (pre-reboot)

Boot at deployment: (see `journalctl -b` boot id recorded in report)
Host: SM-G975F / beyond2lte / root@10.11.12.99 (ZeroTier)

## Installed artefacts

| Path | Source (working tree) |
|---|---|
| /usr/lib/nuxel/nuxel-audio-route.sh | services/nuxel-s10/bin/nuxel-audio-route.sh |
| /etc/systemd/system/nuxel-audio-route-health.service | services/nuxel-s10/systemd/nuxel-audio-route-health.service |
| /usr/libexec/nuxel/nuxel-radiod | tools/s10plus/s5000ap-05 (audio_call.c flush, lease, evict) |
| /usr/libexec/nuxel/nuxel-radio-bridge | services/nuxel-radio-bridge (Start/StopDataSession + MobileDataEnabled) |
| /usr/lib/nuxel/nuxel-bridge/{bridge,api,privacy_provider,cellular}.py | services/nuxel-bridge/src |
| /usr/lib/nuxel/nuxel-bridge/cellular_link.py | tools/s10plus/s5000ap-05/scripts (unchanged, used by cellular.py) |
| /usr/share/nuxel/pwa/nuxel-apps/recorder/* | pwa/nuxel-apps/recorder |
| /usr/share/nuxel/pwa/nuxel-home/{index.html,manifest.json,sw.js,js/qs.js,js/status-bar.js,css/status-bar.css} | pwa/nuxel-home |
| /usr/share/nuxel/pwa/nuxel-common/app-registry.json | pwa/nuxel-common |
| /usr/bin/nuxel-dialer | shell/nuxel-shell/nuxel-dialer/main.c + nuxel-phone-data |
| /usr/share/nuxel/permissions/org.nuxel.Recorder.json, /var/lib/nuxel/permissions/... | configs/nuxel/permissions |

## Rollback
All replaced files were copied to `/root/p36500-backup-*`,
`/root/p36500-radiod.bak-*`, `/root/nuxel-radio-bridge.bak-p36500-*`,
`/root/nuxel-dialer.bak-p36500-*` before installation. The radio daemon's own
`/var/lib/nuxel/radio-install.*/rollback.sh` remains available.

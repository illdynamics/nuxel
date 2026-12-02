# Deployment & Rollback (2026-11-30 phone fixes)

## Method
Userspace only, over the USB/Wi-Fi SSH root shell (`root@10.11.12.99`).

    tools/s10plus/a45/deploy-phonefix-20261130.sh            # dry run: builds + on-target tests
    tools/s10plus/a45/deploy-phonefix-20261130.sh --apply    # backup, install, restart

The script builds every artifact **on the aarch64 handset** (native target:
gtk4, libadwaita, json-glib, wayland-client, cairo, pango), runs the native
regressions there, then (with `--apply`):

1. copies each replaced file to `/var/backups/nuxel/phonefix-<UTC>/`;
2. installs `nuxel-dialer`, `nuxel-messages`, `nuxel-contacts`,
   `nuxel-navdock`, `nuxel-statusbar`, bridge `api.py`/`network_manager.py`,
   Home `status-bar.css`/`qs.js`/`status-bar.js`;
3. restarts only user-space services: `nuxel-http-bridge` (and leaves the
   radio/telephony services untouched);
4. stops the three GUI app units so the launcher starts the fixed binaries.

It never touches BOOT/DTB/DTBO/RADIO/CP/EFS/TWRP, never flashes, never writes
`/dev/fb0`, never reboots, and never places a call or sends an SMS.

## What we did NOT restart
`nuxel-radiod` and `nuxel-radio-bridge` were left running (no radio firmware,
modem or IMS state was changed). Cellular (`rmnet0` + CLAT) and Wi-Fi (`wlan0`)
stayed up before and after the deployment (verified).

## Top bar and the session
The single top bar (`nuxel-statusbar`) is launched by
`/usr/lib/nuxel/nuxel-shell-chrome.sh` at every session start. The old chrome
supervisor (which only started the navdock) was replaced in place during this
deployment and the new one started it, so the bar is active now and will be
again after a reboot. It hides itself while the screen is locked and over Home
(Home draws the DOM bar).

## Evidence collected
- `tests/native-apps/run-on-device.sh` → `contacts_save=0 send_gate=0
  dialer_keypad=0`.
- Bridge provider on device: `mobile-data-status` →
  `enabled True, interface rmnet0, ipv6_link True, ipv4_clat True`,
  `telephony.modem_power_changed False`.
- `pgrep -x nuxel-statusbar` → exactly 1 (no duplicate overlay).
- `wlan0` operstate `up`; `/run/nuxel-radio/cellular-link.json` configured.
- `getent ahosts www.google.com` → addresses; HTTPS 200/302/404 to Google
  endpoints.

## Rollback
    B=$(cat /run/nuxel-phonefix-backup-dir)
    # restore the files you want from $B (same names), e.g.
    cp -a "$B"/nuxel-dialer /usr/bin/nuxel-dialer   # etc.
    systemctl restart nuxel-http-bridge

The GUI apps are relaunched by the launcher; the top bar restarts with the
supervisor (or a userspace restart). Data stores were not rewritten in a
non-reader-compatible way: the JSON schema is still `schema_version: 1`, and
the new code only adds fields behaviour, so older binaries can still read the
files.

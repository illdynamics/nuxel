# Owner Acceptance

## DONE (verified with evidence on the handset / repository)
- **Dialer crash on first keypad digit** — root cause: `clicked` wired directly
  to `dialer_append_digit()` (button passed as the digit string). Fixed with a
  dedicated callback and a user-action-only display path. Evidence: on-target
  `dialer_keypad` regression PASS (`display='456' call_sensitive=1`).
- **Messages Send greyed / could not press Send** — Send gate no longer depends
  on a modem poll; it is enabled with a valid recipient + body and refuses
  truthfully at send time. Thread re-renders are deferred during model rebuilds.
  Evidence: `send_gate` regression PASS (all five cases).
- **Contacts save could drop call log/messages** — now a locked
  read-modify-write preserving calls, messages, ids and `updated_at`.
  Evidence: `contacts_save` regression PASS (calls+message preserved, ids
  stable, untouched record keeps timestamp).
- **Data layer hardening** — control-byte JSON overflow fixed, invalid UTF-8
  sanitised, id collisions across reloads removed, optional flock+fsync saves.
  Evidence: `run-tests.sh` 99/99.
- **"unknown RPC network.mobile-data"** — provider verbs `mobile-data`,
  `mobile-data-status`, `mobile-data-set` implemented and routed; Home QS wired
  to them. Evidence: 11/11 provider tests; on-device provider returns
  `enabled True, interface rmnet0, ipv6_link True, ipv4_clat True`.
- **One top bar** — native `nuxel-statusbar` owned by the shell-chrome
  supervisor (single instance, verified `pgrep -x nuxel-statusbar` = 1), white
  Wi-Fi/cellular glyphs with a **red cross when not connected**, launched at
  session start. The dialer's second per-app header is gone.
- **LTE / Wi-Fi** — cellular link `rmnet0` configured, `wlan0` up, HTTPS to
  Google endpoints reachable after the change.

## DEFERRED / OWNER_ACTION_REQUIRED
- **Physical outgoing call to 1200 to hear audio**: the device screen is locked
  (`lock-state locked=true`, reason `boot:credential`, backlight `bl_power=4`),
  so it cannot be observed/driven. No emergency call was or will be placed.
  Owner action: unlock the screen, then launch Phone, dial 1200, and listen.
  (Or authorize a userspace reboot so the new top bar starts automatically.)
- **Live Google contacts sync**: needs the owner's own OAuth desktop client and
  consent (see GOOGLE-OAUTH-SETUP.md). Connectivity is verified; no credentials
  were requested or used.
- **Top bar restart with the session**: the bar is installed and launched by the
  supervisor on every session start; the current session was brought up via a
  supervisor restart. It hides while locked (by design).
- **Encrypted contacts/vault/master-password work** from the larger secure-data
  brief is not part of this mission's delivered code; baseline and constraints
  are recorded in BASELINE.md and THREAT-MODEL.md.

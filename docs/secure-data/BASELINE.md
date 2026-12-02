# Secure Data — Baseline (Phase A)

Captured: 2026-11-30 (Europe/Amsterdam), repository HEAD `6ea9806a`,
live handset `root@10.11.12.99` (Samsung Galaxy S10+ `beyond2lte`, aarch64).
Sanitized: **no contact values, message bodies, phone numbers, OAuth codes,
OTP seeds, keyring contents or passphrases** are recorded here. Only paths,
types, sizes, counts, ownership, modes and code hashes.

## 1. Source map (repo, current HEAD)

| Area | Path | Notes |
|---|---|---|
| Contacts GTK app | `shell/nuxel-shell/nuxel-contacts/main.c` | `load_contacts`, `save_contacts`, vCard, SIM mirror, "Back up all" |
| Dialer GTK app | `shell/nuxel-shell/nuxel-dialer/main.c` | Radio1 `Dial`/`HangupCall`, call log in shared store |
| Messages GTK app | `shell/nuxel-shell/nuxel-messages/main.c` | shared store, SIM import/sync, composer |
| Shared data layer | `shell/nuxel-shell/nuxel-phone-data/nuxel-phone-data.{c,h}` | plain C11 + hand-written JSON |
| Radio client | `shell/nuxel-shell/nuxel-phone-data/nuxel-radio-client.{c,h}` | D-Bus `nl.nuxel.Radio1` (system bus fallback) |
| Meson | `shell/nuxel-shell/meson.build` | builds the three phone apps + data-layer test |
| Desktop entries | `shell/config/nuxel-{contacts,dialer,messages}.desktop` | Contacts/Dialer declared `nuxel-sandbox`; device Exec is plain |
| Bridge | `services/nuxel-bridge/src/{api.py,bridge.py,network_manager.py,secret_service.py,keyring_api.py,security_provider.py}` | HTTP API owner + GNOME Keyring/Secret Service |
| Home PWA | `pwa/nuxel-home/js/{app.js,qs.js,navigation.js,lockscreen.js}`, `css/status-bar.css` | Quick Settings incl. `mobile` tile |
| Vault PWA | `pwa/nuxel-apps/vault/{index.html,js/app.js,js/archive.js,js/boot-guard.js,js/pwgen.js}` | GNOME Keyring via Secret Service + scrypt verifier sidecar |
| Authenticator PWA | `pwa/nuxel-apps/authenticator/{index.html,js/authenticator.js,js/vault.js,js/totp.js}` | `localStorage['nuxel-authenticator-envelope-v1']` |
| NuxStore bundles | `pwa/nuxel-apps/nuxtore/catalog/bundles/org.nuxel.{Vault,Authenticator}-1.0.0.bundle.json` | |
| Native chrome | `tools/s10plus/a45/{nuxel-shell-chrome.sh,nuxel-navdock.c,nuxel-pwa-host.c}` | navdock bottom OVERLAY layer; no status bar client |
| Radio daemon | `work/nexus-src/tools/s10plus/s5000ap-05/src/{radiod.c,mobile_data.c,...}` | **not on `main`**; deployed binary only on handset |

### Contact readers/writers (all read/write `~/.local/share/nuxel-contacts/*.json` directly)
- `nuxel-contacts` (authoritative writer of `contacts.json`, `sim-contacts.json`), vCard writer.
- `nuxel-dialer` reads/writes `contacts.json` (call log via `nuxel_phone_add_call`).
- `nuxel-messages` reads/writes `contacts.json` and `sim-messages.json`, reads `sim-contacts.json`.
- Bridge `api.py`, `pwa_store.py` and Home `apps.js` reference the directory for launch/paths.

### Keyring / Secret Service clients
- Vault PWA (GNOME Keyring via Secret Service, scrypt verifier sidecar)
- Authenticator PWA (legacy envelope; optional keyring item)
- Bridge `secret_service.py`, `keyring_api.py`, `fingerprint_provider.py`, `security_provider.py`
- Home `lockscreen*.js` / `security-lock.js`

## 2. Live runtime (sanitized)

- Kernel `4.14.253-gf7194c1d15ed-dirty`, aarch64. Session is `phoc` (phosh-compatible
  Wayland compositor) on the physical display `HEADLESS-1` 720x1520 @ scale 2.
- `/etc/os-release` strings are stock Windows-10 text (cosmetic; image is a Fedora-43
  userspace: `gtk4 4.20.4`, `libadwaita 1.8.8`, `meson 1.8.5`, `gcc` present on device).
- `nuxel-bridge.service`: User `nuxel-bridge` (uid 1000 family), bus = **session**.
- `nuxel-http-bridge.service`: User `root`, loopback `127.0.0.1:8080`, systemd sandbox.
- `nuxel-radio-bridge`: root, system bus `nl.nuxel.Radio1Bridge` / `nl.nuxel.Radio1Control`;
  phones reach Radio1 through this system-bus bridge.
- `gnome-keyring-daemon --components=secrets` running.

### Encrypted / private artifact inventory (paths, types, counts only)
| Path | Owner:Group | Mode | Observed |
|---|---|---|---|
| `~nuxel/.local/share/keyrings/` | nuxel | — | **0 collection files** → Vault/Authenticator **uninitialized** on this device |
| `~nuxel/.local/share/nuxel-contacts/contacts.json` | nuxel:nuxel | 0644 | **plaintext** contacts+calls+messages store (7509 B) |
| `~nuxel/.local/share/nuxel-contacts/sim-contacts.json` | nuxel:nuxel | 0644 | plaintext SIM phonebook mirror (254 B) |
| `~nuxel/.local/share/nuxel-contacts/sim-messages.json` | nuxel:nuxel | 0644 | plaintext SIM SMS mirror (1180 B) |
| `~nuxel/.local/share/nuxel-contacts/contacts-export.vcf` | nuxel:nuxel | 0644 | plaintext auto-export (162 B) |
| `/var/lib/nuxel-radio/sms.sqlite3{,-wal,-shm}` | root:root | 0600 | native SMS store (45056 B) — WAL contains plaintext SMS |
| `/run/nuxel/security/lock-state.json` | root | 0600 | screen-lock state (authority) |
| `/var/lib/nuxel-radio/mobile-data` | root | 0600 | `enabled` |
| `/run/nuxel-radio/cellular-link.json`, `clat.json` | root | 0600 | live cellular link (IPv6 + CLAT IPv4) |

No Vault or Authenticator ciphertext exists yet on this device (first-run state).

## 3. Owner-reported live symptoms (reproduced where possible)

1. **Dialer crash on first keypad digit** — reproduced by core-dump backtrace:
   SIGSEGV in `gtk_label_get_text()` called from `dialer_append_digit()` (built vs the
   installed binary). Root cause category: the periodic Radio1 status chain marks the
   dialer UI refreshing and mutates `display_label` outside the user's tap; the digit
   handler calls GTK with state it did not own. Fix in Phase B.
2. **Messages: Send greyed / cannot send** — `refresh_thread_if_open()` searches
   `conv->messages` while `native_refresh()` replaces the conversation array in the
   same main-loop cycle (`invalid cast from 'GtkViewport' to 'GtkScrolledWindow'` in
   the old build); Send gating depends on `modem_ready`. Fix in Phase B (one writer,
   stable conversation while rendering, recipient = number/name only).
3. **Top bar icons missing** — `nuxel-shell-chrome.sh` (HEAD) still restarts
   `/usr/lib/nuxel/nuxel-statusbar`, but that binary does **not exist** on the device.
   The status bar had no visible surface (only the Home DOM bar and the top strip of
   the three phone apps, which have their own dark navy header blocks).
4. **Second top bar over Phone/Messages/Contacts** — confirmed visually: each app
   draws its own dark header (account for the "one top bar only visible on top of
   Messages/Phone/Contacts"). The disconnected navdock OVERLAY surface shows
   `(36,38,46)` over most of the screen. This is a free-floating overlay/surface
   configuration issue — DELETE the extra top bar; keep one instance.
5. **QS mobile data toggle → "unknown RPC network.mobile-data"** — Home `qs.js`
   calls `network.mobile-data`; the bridge `NETWORK_MANAGER_VERBS` does not include
   it and `network_manager.handle()` has no such verb. Fix in Phase B.
6. **Wi-Fi / mobile data icons must stay visible with a red cross when not
   connected.** Not present today; implement in the new top bar.

## 4. Baseline test results (audit environment, this machine)

| Suite | Result |
|---|---|
| `shell/nuxel-shell/nuxel-phone-data/run-tests.sh` | **90 checks, 0 failures** |
| `pwa/nuxel-apps/authenticator/tests/test-totp-vectors.js` | **32 passed, 0 failed** |
| `pwa/nuxel-apps/authenticator/tests/test-vault.js` | **39 passed, 0 failed** |
| `pwa/nuxel-apps/vault/tests/test-archive.js` | **19 passed, 0 failed** |
| `pwa/nuxel-apps/vault/tests/test-pwgen.js` | **12 passed, 0 failed** |
| `node tests/pwnage63000/test_bridge_keyring.mjs` | **13 passed, 0 failed** |
| `pytest tests/pwnage63000 tests/pwnage49000/test_authenticator_p49000.py` | **29 passed, 2 failed** (pre-existing NuxStore bundle digest mismatch: `org.nuxel.Doom`, `org.nuxel.Console`, `org.example.UnsignedDemo`) |

Pre-existing failures are **not** introduced by this work; they are NuxStore fixture
digest drift and are recorded here so later gates are judged against a real baseline.

## 5. Security-domain observations (to address in later phases)

- Contacts are plaintext at rest in three JSON files plus an auto-export vCard, mode 0644.
- All three native apps rebuild the shared JSON from their own in-memory model, so a
  concurrent Dialer call-log write can drop Messaging/Contacts updates (last writer wins).
- `nuxel_phone_store_from_json()` re-adds every record on load without de-duplicating
  IDs; a store read by two processes can create duplicate IDs and ambiguous matches.
- The Vault/Authenticator PWA share the privileged WebKit origin; the bridge is loopback,
  root-owned, and token-gated. This is documented as total compromise on root/WebKit
  compromise (PWNAGE-63000).
- The Home status bar's quick-settings/mobile-data path and the missing native status bar
  are UI-layer regressions, not telephony-state-machine changes.

## 6. Rollback hashes (code/packages only, from live device)

```
25cd91d7c74708b4bd1aa4a4b92c61dcd7607940711af9dfd33028bca5ef9c1b  /usr/bin/nuxel-dialer
a4daf67068579807b6c5461fbbc9d20192d952e0306e12274fdfcea58610e693  /usr/bin/nuxel-messages
8c70315fff7aa50218d2acf749201be7d98f7e6fdbdabb11f871bbd93eb1a1d3  /usr/bin/nuxel-contacts
d6e3edbbbae06aa55aad56b5bd512843ab0ec27007e05e93e265d0be7bb77142  /usr/libexec/nuxel/nuxel-radio-bridge
e6d7758192dab259cbb4431e02bde5eb1eac0ef5c7521072843a1b29ada6d1f0  /usr/libexec/nuxel/nuxel-radiod
9d805223834f28d305a6c749ec642d02b3bda69708c07c4e4cc1a6548ad14cb2  /usr/lib/nuxel/nuxel-bridge/api.py
1af15d1d13ef17e074b26e5eed527d6a4153ceaf7077c492974ac1a58a17038f  /usr/lib/nuxel/nuxel-bridge/network_manager.py
80101f230e12fd5f5fea2ba4da99161f318e869fca447933015e5624b9ad3bc9  /usr/lib/nuxel/nuxel-pwa-host
c3731f5a6011ecc02d5f72a863165be310de3026c7c3fdb3c5600110af2eb2df  /usr/lib/nuxel/nuxel-navdock
```

Rollback is userspace-only: restore these files from the timestamped backup made by the
deployment script (`/var/backups/nuxel/...`). No boot/DTB/DTBO/radio/EFS/TWRP/kernel
changes are made by any phase of this work.

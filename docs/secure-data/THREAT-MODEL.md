# Secure Data — Threat Model (Phase A, this mission)

Scope: the 2026-11-30 phone-app repairs (dialer crash, Messages Send, single
top bar + icons, mobile-data QS toggle) and the design constraints they must
respect when the secure contacts/vault work continues.

## Trust boundaries (observed on device)
- Kernel 4.14 vendor, aarch64, single physical user. **Root compromise, a
  compromised compositor (phoc), or a compromised WebKit/PWA host is total
  compromise** of every local secret and the screen; this is accepted and
  documented rather than obfuscated (PWNAGE-63000).
- The Vault/Authenticator PWAs and Home share the privileged WebKit origin and
  the loopback bridge. No new externally reachable port is added by this work.
- The bridge HTTP API is root-owned, loopback-only, token-gated. The phone GUI
  apps are root children of phoc on this image (measured), so the Radio1 D-Bus
  caller checks are the effective authority for calls/SMS; a GUI-app compromise
  is equivalent to root compromise here.
- Contacts, call log and messages are **plaintext at rest** (`~nuxel/.local/
  share/nuxel-contacts/contacts.json` etc., mode 0644) and the SMS store is root
  `/var/lib/nuxel-radio/sms.sqlite3` (0600). The encrypted-at-rest migration is
  not part of this mission's delivered code; it remains `OWNER_ACTION_REQUIRED`
  scope from the 2026-11 secure-data prompt.
- The screen lock is enforced natively (lock-state file + compositor policy).
  While locked, no new client surface is mapped (measured), so the app-local
  top bar and the native status bar stay hidden by design.

## What this mission changes (and what it does NOT)
- No key material, password, OAuth token or OTP seed is read, moved or logged.
- The dialer digit fix removes a use of uninitialised/garbage pointers; it does
  not add any new input surface.
- The mobile-data provider touches only the already-established cellular IPv6
  link and its CLAT view; it never powers the modem, never reconfigures the IMS
  PDN, and never touches SMS/voice state machines.
- The top bar reads clock (local), Wi-Fi operstate (`/sys/class/net/*/operstate`)
  and Radio1 `GetVoiceStatus` registration. It shows a red cross on "no link"
  and never claims a green link it cannot verify.

## Residual risks
- A compromised GUI app could send SMS or place calls through Radio1 because it
  runs as root. That is a pre-existing image property; narrowing it requires
  running the GUI apps as the session user with a policy-constrained radio
  client (not changed here to avoid regressing working telephony).
- Lock-screen and display-of-secret guarantees rely on the compositor; there is
  no TEE-backed memory protection.
- Flash storage: any future "secure erase" of migrated plaintext is
  best-effort only (wear levelling).

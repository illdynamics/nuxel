# Google OAuth Setup (native installed app) — owner actions

Status of this mission: **code-path independent of any credentials implemented
only as documented requirements; live Google sync is OWNER_ACTION_REQUIRED.**
No Google client ID, secret, token or test account was used or fabricated.

## What the owner must do (one time, on a desktop browser)
1. Create/choose a **Google Cloud project** the owner controls.
2. Enable **People API**.
3. Configure the OAuth consent screen (External; add the owner's accounts as
   test users, or publish with the required verification for distribution).
4. Create an OAuth client of type **Desktop app** ("installed application").
   A desktop client is public: it has **no distributed secret** to protect.
5. Provide the client **configuration (client_id + client_secret/device
   metadata) through local settings or release packaging**, never hard-coded
   personal credentials. For distribution, complete Google's OAuth
   verification, privacy disclosure, limited-use and data-deletion requirements.
6. Scopes: **only** `https://www.googleapis.com/auth/contacts.readonly` (plus
   `openid`/`email` if the account label needs a validated subject). No Gmail,
   Drive, Calendar or other-contact scopes. Testing consent screens can expire
   refresh tokens in 7 days; People sync tokens expire in ~7 days — the two
   are different and handled separately.

## Native flow (what Nuxel implements when configured)
- System browser (never the privileged PWA or an embedded webview), auth-code
  with **PKCE S256**, one-use random `state`, OIDC `nonce`, ISS/AUD/exp/iat
  validation when `openid` is requested, exact redirect match.
- Ephemeral loopback listener on **127.0.0.1** with an OS-selected port, short
  timeout, one active transaction, replay protection. The browser return page
  contains no tokens and no remote assets.
- Code exchange natively over TLS (certificate validation). Tokens never in JS
  state, URLs after exchange, argv, logs, telemetry or crash reports.
- Direct `GET https://people.googleapis.com/v1/people/me/connections`, bounded
  pages, explicit `personFields`, sync tokens, 410 → staged full resync,
  429/5xx bounded backoff, 401 → one refresh, invalid_grant → reauth.
- **Read-only pull**; no write-back; local edits are never uploaded.

## Current device facts (verified 2026-11-30)
- `https://www.google.com/` 200, `https://accounts.google.com/` 302,
  `https://oauth2.googleapis.com/` 404 (TLS reachable), `google.com` resolves
  via NetworkManager/systemd-resolved on `rmnet0`. A direct `hosts` lookup of
  `www.google.com` can return "no result" intermittently while `getent ahosts`
  succeeds; this is resolver caching, not a network outage.
- Therefore the blocker for live sync is the **owner's OAuth client
  registration**, not connectivity.

## Why not Android/other paths
The phone is a Fedora-43 userspace on the Exynos/S10+ kernel. There are no
Google Play Services, microG, GApps or Android runtime, and none will be added.
No browser account integration, cloud vault or sync server is used.

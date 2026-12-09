# NUXEL — S5000AP Stage 06: Real Native LTE (Live Reconciliation, Final)

Date: 2026-12-08
Branch: cs/mobile-stage06-speaker-endgame (PR #109)
Device: SM-G975F beyond2lte / Exynos 9820 / Shannon S5000AP (root@10.11.12.99)

## Protection posture (concurrent graphics mission)
- WebKitGTK build COMPLETED on-device (libwebkit2gtk-4.1.so.0.24.4, 139 MB).
- A GFXBench build ran concurrently and completed; no interference, no reboot,
  no kill, no priority change, no Mesa/EGL/GTK/WebKit library replacement.

## Live baseline (captured now via D-Bus, read-only)
| Gate | Live value |
|---|---|
| CP_ONLINE | CpState = "ONLINE" |
| SIM_READY | GetSimState = "ready"; SimPresent = true; SimPinRequired = false |
| LTE_REGISTERED | Registered = true |
| MOBILE_DATA | rmnet0 (data) + rmnet1 (IMS) carry carrier IPv6; nuxclat CLAT up |
| IMS_REGISTRATION | state = "registered", reason = "native-sip-200-ok" |
| MODEM_OWNERSHIP | radiod sole Shannon owner; ModemManager reports "No modems found" |
| ACTIVE_CALLS | GetCalls = 0 (idle) |

## Deployment provenance (this phase)
- nuxel-radiod      md5 abe5ae24  (Contact/recording/async + RFC 4733 DTMF fix)
- nuxel-radio-bridge md5 22e9c2f1 (Radio1Control relay)
- nuxel-incoming-call-watch md5 fc1545ab (ghost-ringback suppression)
- nuxel-ofono-bridge md5 efc16e1c (oFono facade for GNOME Calls; org.ofono owner)
- nuxel-flatpak-calls md5 be252b38 (GSETTINGS_BACKEND=keyfile launcher)
- All running processes verified via /proc/<pid>/exe to match the new binaries.
- D-Bus policy: Radio1Bridge + Radio1Control in one least-privilege policy.

## Data/IMS separation
- internet CID/rmnet0, IMS rmnet1; NetworkManager owns ordinary data, radiod
  owns the control plane. No fake ModemManager object introduced.

## Outbound call (1200) verification
- Dial(1200) -> b true -> state "active" -> HangupCall -> b true -> GetCalls 0.
- Repeated over multiple call IDs; IMS stays registered after hangup.
- A 13.8 s 1200 call was recorded to a valid stereo WAV with stats sidecar.

## GNOME Calls runtime blockers fixed this run
- bridge service was `disabled` -> enabled + started (org.ofono now owned).
- GNOME runtime lacks dconf -> launcher now forces GSETTINGS_BACKEND=keyfile.
- flatpak org.ofono override was set as root -> corrected to uid 1000 (nuxel).
- Result: GNOME Calls logs `Adding origin Native IMS (radiod)`.

## Regression / truthful gaps
- Signal strength GetSignalInfo = -1 (CS->PS reporting not yet populated; not faked).
- RadioState property shows "unknown" while IMS is truthfully "registered";
  the authoritative IMS state is GetImsStatus, documented as the source of truth.
- REBOOT_PERSISTENCE remains PENDING (absolute no-reboot authorization).

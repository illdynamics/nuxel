# NUXEL — S5000AP Stage 06: Real Native LTE (Live Reconciliation)

Date: 2026-12-07/08 (Europe/Amsterdam)
Branch: cs/mobile-stage06-speaker-endgame (PR #109)
Device: SM-G975F beyond2lte / Exynos 9820 / Shannon S5000AP
Management: ZeroTier root@10.11.12.99 (nuxel-tri-link_ed25519)

## Protection posture (concurrent WebKitGTK mission)
- WebKitGTK `ninja -C /work/perf18s/webkit-source/build-gtk4 -j 2` remained ACTIVE
  throughout this mission (clean `nice -n 10`, 2 clang++ workers, WebCore unified
  sources phase). No reboot/shutdown/kill/priority change was performed.
- Load ~15, thermal BIG ~79C — the device was heavily loaded; only read-only
  checks and two lightweight `gcc -fsyntax-only` compiles were run on-device.

## Live baseline (captured via D-Bus, read-only)
| Gate | Live value |
|---|---|
| CP_ONLINE | (native CP initialized; radiod active pid 6881) |
| SIM_READY | GetSimState = "ready"; SimPresent = true |
| CARRIER_REGISTRATION | REGISTERED_HOME, home_plmn 20408 |
| LTE_DATA_BEARER | phase=ACTIVE, rat=LTE, connection=connected |
| CELLULAR_IPv6 | ipv6 configured, dns6 2a02:a47f:e000::54/53, cid=1 |
| IMS_REGISTRATION | state=registered (native-sip-200-ok), registered=true |
| VOLTE_AVAILABLE | GetVoiceStatus volte=available |
| ACTIVE_CALLS | GetCalls a(ussb) 0 |
| AUDIO_ROUTE | earpiece (default) |

- Data/IMS routing separation verified: internet CID1/rmnet0, IMS CID52/rmnet1
  (IMS PDN events observed in journal; `ims_pdn_pdp_context cid=2`).
- Registration maintenance: periodic protected SIP refresh ~8 s, port 5070->6000.

## Native NetworkManager reconciliation
- NetworkManager owns the ordinary data bearer; native Radio1 (radiod) is the
  authoritative control plane. ModemManager is present for compat but is NOT
  the source of truth. No fake ModemManager object was introduced.

## Source/defect reconciliation performed
1. `GetCapabilities` returned hardcoded `volte=false` and `voice=call-control-only`
   while `GetVoiceStatus` correctly reported `volte=available`.
   FIXED: `GetCapabilities` now reports truthful `voice`/`volte` from
   `g.volte_ready && ims_sip_tr_registered(&g.sip_tr)`.
2. Call-manager default route was hardcoded EARPIECE, diverging from
   audio_call.c's env-driven `NUXEL_CALL_DEFAULT_ROUTE` default. When the
   speakerphone-first policy set that env var, the two disagreed (route churn).
   FIXED: `alloc_call` now honours the same `NUXEL_CALL_DEFAULT_ROUTE` env var.

## Regression (offline, host)
- test_volte_call.c full scenario matrix: `answer`, `cancel-in` (NEW),
  `hangup-conn` (NEW), `established`, `reject`, `duplicate`, `gate`, `pai`,
  `cancel`, `busy`, `emergency`, `multi` PASS.
- `outgoing` and `route` scenarios expose a PRE-EXISTING divergence: the test
  still expects a LOUDSPEAKER default (from #61) while commit 94b4923d made the
  production default EARPIECE. Not a regression from this mission; documented,
  not silently "fixed" by flipping the production default.

## Deferred (reboot-dependent acceptance)
- REBOOT_PERSISTENCE, mobile-data toggle transitions, airplane-mode recovery and
  two-boot qualification remain PENDING_WEBKIT_BUILD_PROTECTION (absolute reboot
  prohibition while the graphics build is live).

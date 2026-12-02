# NUXEL-RESTORE-20261202 — Branch Integration Ledger

## Topology
- Merge base (common ancestor): 6ea9806a
- BASE (jack audio): 63aede16 = 6ea9806a -> PR#64 (v0.9.7-beta QS parity) -> jack audio
- PR62 head: 3aa3defc = 6ea9806a -> 28 commits (telephony/hotspot/icons)

## Key discovery
- Telephony s5000ap-05 files are add/add: BOTH branches imported the
  volte/physical-integration-20261128 branch (96b975e1) independently and diverged.
- BASE added telephony AUDIO robustness: media-pacer watchdog/stall backstop
  (radiod.c), stale SIP ESP SA flush (ims_security.c), pacer frame fixes (audio_call.c).
- PR62 added: VoLTE re-registration (df861997, 19f9b9e5), dialer fixes, call
  controls, hotspot rewrite, network icons.

## Resolution policy
1. Audio / jack: take BASE (preserve working 3.5mm analogue route).
2. Telephony s5000ap-05: take PR62, then RE-APPLY BASE's media watchdog +
   ims_security_flush_stale_sip().
3. Hotspot: take PR62 (complete ~1074-line implementation).
4. Network icons / statusbar / qs / pwa-home: take PR62.
5. Bridge/shell apps: reconcile manually (PR62 primary, BASE robustness preserved).
6. Docs: take PR62 where feature-complete, keep BASE jack docs.

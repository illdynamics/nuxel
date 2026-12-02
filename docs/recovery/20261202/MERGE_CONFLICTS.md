# NUXEL-RESTORE-20261202 — Merge Conflicts & Resolutions

41 files conflicted in the three-way merge. Resolutions:

## Category A — Audio (preserve BASE / jack audio)
- `services/nuxel-s10/bin/nuxel-audio-route.sh` → BASE (headphone_active() + HPOUT defer)
- `services/nuxel-sound/*` → auto-merged to include BASE CodecRoute jack detection

## Category B — Telephony s5000ap-05 (18 files) → PR62 base + watchdog
- Took PR62 (theirs) for all telephony, THEN re-applied BASE media-pacer
  liveness watchdog (g_media_step_ts / g_audio_stalled / media_stall_watchdog)
  into radiod.c, preserving the stale-SIP-SA flush approach already present in
  PR62's ims_security.c (NLM_F_REPLACE). Validated on-device build rc=0.

## Category C — UI / icons / hotspot (→ PR62)
- pwa/nuxel-home/js/status-bar.js, qs.js, app.js, index.html, manifest.json, sw.js
- tools/s10plus/a45/nuxel-statusbar.c, package-live.py
- hotspot.py + watchdog service/timer (complete ~1074-line implementation)

## Category D — Bridge / shell (→ PR62)
- api.py (already contained NATIVE_SURFACE_ID nuxel-dialer→org.nuxel.Dialer fix)
- bridge.py, nuxel-radio-bridge.c, dialer/contacts/messages, radio-client

## Live drift preserved (not in either branch)
- radiod.c speaker-route-during-ringing switch/case (13 lines from live production)
  re-applied into merged radiod.c so the restored tree is a strict superset.

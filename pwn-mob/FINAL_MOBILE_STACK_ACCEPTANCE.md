# NUXEL — Final Mobile Stack Acceptance (Stage 06/07) — LIVE DEPLOYMENT PASS

Date: 2026-12-08. Branch: cs/mobile-stage06-speaker-endgame (PR #109).
Device: SM-G975F beyond2lte / Shannon S5000AP. Truthful ledger.
Companion: FINAL_MOBILE_STACK_ACCEPTANCE.json.

## Final Acceptance Scoreboard
Legend: PASS / FAIL / BLOCKED / PENDING (never inflate).

| Gate | Status | Evidence |
|---|---|---|
| Graphics mission preserved | PASS | WebKitGTK lib built+running; GFXBench build completed; no interference |
| Native modem ownership preserved | PASS | ModemManager sees 0 modems; radiod sole Shannon owner |
| LTE registration | PASS | Registered=true, CpState=ONLINE, rmnet0/rmnet1 carrier IPv6 |
| Mobile internet | PASS | Default route via nuxclat (CLAT), wlan0, rmnet bearers up |
| IMS registration | PASS | state=registered, native-sip-200-ok |
| SIP Contact corrected | PASS | identity_user_part + copy_contact_user; 'contact' regression PASS |
| Radiod rebuilt/deployed | PASS | md5 abe5ae24 (DTMF fix); /proc/exe verified |
| Radio bridge rebuilt/deployed | PASS | md5 22e9c2f1; Radio1Control relay present |
| D-Bus policy corrected | PASS | Radio1Bridge + Radio1Control in one policy; stale conf removed |
| Nuxel Phone rebuilt/deployed | PASS* | dialer unchanged this phase; radiod+bridge+watch rebuilt |
| Green Dial button immediate feedback | FIXED | async audio open (was ~4 s blocking Pulse poll) |
| Nonblocking call setup | FIXED | INVITE sent before async audio open |
| No duplicate Dial requests | PASS | existing command_pending debounce intact |
| Ghost ringback eliminated | FIXED | incoming-call-watch live-call suppression; needs owner acoustic confirm |
| 1200 outbound call | PASS | Dial->active->Hangup->idle, multiple IDs |
| Physical speaker audio | PASS* | call established; acoustic owner confirm PENDING |
| Flathub auth repaired | PASS | per-user remote + install succeeded |
| GNOME Calls installed | PASS | org.gnome.Calls 51.1 (user scope) |
| In-call DTMF root cause | PASS | SDP never negotiated telephone-event; now_ms=0 broke emission |
| In-call DTMF implementation | PASS | RFC 4733 state machine + SDP negotiation (47d22c54) |
| In-call DTMF regression tests | PASS | test_dtmf PASS (aarch64 + host) |
| GNOME Calls native integration | PASS | bridge enabled+started (was disabled); org.ofono owned; /nuxel0 discovered |
| GNOME Calls native cellular origin | PASS | 'Adding origin Native IMS (radiod)'; radiod sole modem owner |
| GNOME Calls actual outbound call | PENDING | requires owner live 1200 test |
| GNOME Calls DTMF | PENDING | requires owner live test |
| REC button operational | PASS | live 13.8s WAV + stats recorded |
| Actual uplink recording | PASS* | left channel captured; owner mic confirmation PENDING |
| Actual downlink recording | PASS* | right channel captured; owner speaker confirmation PENDING |
| Recording file integrity | PASS | valid RIFF/WAVE header verified |
| Local recording playback | PENDING | files exist; owner playback confirmation pending |
| Own-number voicemail deposit | PENDING | needs owner present to speak |
| Carrier voicemail retrieval | PENDING | needs owner + retrieval number auth |
| Owner distinctive message heard | PENDING | end-to-end mic gate |
| Actual microphone uplink confirmed | PENDING | carrier-transmitted mic audio |
| Actual speaker downlink confirmed | PENDING | physical speaker playback |
| Incoming call answering | PASS* | regression + prior owner test; full re-verify pending |
| Simultaneous full-duplex conversation | PENDING | needs consenting second party |
| Clean hangup and call cleanup | PASS | GetCalls 0, IMS stays registered |
| Persistent installation | PASS | systemd units + binaries verified /proc/exe |
| Post-change reboot qualification | PENDING | absolute no-reboot authorization |
| Regression tests | PASS | test_volte_call 'contact' green; prior matrix green |
| Documentation | PASS | S5000AP-06/07 + this ledger updated |
| Feature branch pushed | PASS | 4bf1b6b7..8ff7c2d5 |
| PR updated | PENDING | commit + push done; PR comment pending |

* = mechanism verified; physical acoustic confirmation pending owner presence.

## Hard safety ledger
Emergency calls: 0. Unauthorized calls: 0 (only literal 1200 autonoms).
SMS sent: 0. Reboots: 0. Private numbers in repo: none. Recordings: on-device only.

## Commit log (this phase)
- 7d2ee5cd telephony: make GNOME Calls oFono origin discoverable end-to-end
- 2831cb35 telephony: fix malformed SIP Contact, ghost ringback, sluggish Dial
- a5cfdcb3 telephony: persistent call recordings + stats sidecar
- 651c36d5 telephony: auto-finalise call recording on hangup
- e5d739ab telephony: complete D-Bus policy Radio1Bridge + Radio1Control
- d383e3e1 telephony: fix call recording under ProtectHome sandbox
- 8ff7c2d5 telephony: radiod recordings ReadWritePaths drop-in

## v0.9.46-beta — live-device reconciliation (2026-12-08, run 3)

Reconciled the integrated feature branch (HEAD 17b61206) with the live Samsung
and committed previously device-only telephony fixes, then rebuilt +
checksum-verified on-device.

| Gate | Result | Evidence |
| ---- | ------ | -------- |
| Mic capture rate race fixed | PASS | `a->cap_rate=a->play_rate=48000` set pre-thread (chipmunk→silence root cause) |
| Direct-ALSA capture handle lifecycle | PASS | drop/close `a->cap` between calls; idempotence keys on `a->cap` |
| GNOME Calls outbound call binding | PASS | ofono-bridge polls GetCalls → real `/nuxel0/voicecallNN` |
| GNOME Calls Speaker/Mute relay in repo | PASS | `services/nuxel-callaudio-bridge/` added |
| Speakerphone default route | PASS | `NUXEL_CALL_DEFAULT_ROUTE=speaker` (base unit + live drop-in 98) |
| Live built-in mic health | PASS | raw hw:0,13 peak 4301 / rms 1811 / 0.12% zeros (not silent) |
| nuxel-radiod built == deployed | PASS | b229f96265001400eb1b33591586272c |
| nuxel-ofono-bridge built == deployed | PASS | 43ce38252af22b225d8e1f7719252cf6 |
| Bookplayer CI packaging drift | PASS | deb version derived from tarball (fixes test-and-package) |
| Version bump | PASS | v0.9.45-beta → v0.9.46-beta (repo + /usr/share/nuxel/VERSION) |

### Remaining PENDING (owner-supervised physical only)
- Four carrier voicemail round trips (2 GNOME Calls + 2 Nuxel Phone).
- GNOME Calls Speaker/Mute physical button verification.
- Nuxel Phone Dial timing feel.
- Authorized post-deploy reboot (unlock PIN re-entry).
No unattended carrier calls were made. No private numbers/recordings committed.

## v0.9.62-beta — ID-specific call verbs + Wonky ringtone (2026-12-09, autonomous checkpoint)

Offline + native-build checkpoint; owner physical acceptance still required.

| Gate | Status | Evidence |
|---|---|---|
| Phantom self-call mis-selection | FIXED (code) | DialWithId/AnswerCallById/HangupCallById live on radiod + Radio1Control |
| oFono atomic Dial | FIXED (code) | DialWithId returns real call id; no `/nuxel0/voicecall00` heuristic |
| Dialer/lockscreen per-leg answer/hangup | FIXED (code) | exact call id + separate waiting-offer id; stale ids refused |
| Wonky WAV shipped | PASS (asset) | sha256 ce0822…f631, committed + release-gated; physical ring PENDING |
| Native aarch64 build | PASS | radiod/ofono/radio-bridge/dialer rc=0 (`-Werror`) |
| Host test suite | PASS | 11 VoLTE scenarios + full-duplex + RTP/RTCP + DTMF + jitter endurance |
| Release-asset gate | PASS | pwnage90000 0 failures |
| Deployed live | PASS | radiod 42d7d7e9, ofono 47007cb2, radio-bridge c12cf879, dialer 3798579b, lock_controls 389b2ceb, incoming-call-watch 3a6e1a31 (Wonky-enabled), Wonky WAV ce0822…f631 (present at /usr/share/nuxel/assets/), /usr/share/nuxel/VERSION=v0.9.62-beta; LTE registered + IMS re-registered |
| Version | PASS | v0.9.62-beta lockstep (VERSION/manifests/APKBUILD/meson/About/OTA/VM) + PWA cache token repair |
| 4 carrier calls / 2 round trips | PENDING | owner must speak/listen/hang up |
| Physical ringtone/incoming | PENDING | owner listening or consenting caller |
| 3 controlled reboots | PENDING | owner authorization required |
| Both apps physical independence | PENDING | owner live test |

Safety ledger unchanged: 0 unauthorized calls, 0 SMS, 0 reboots this checkpoint.


### 2026-12-09 deployment reconciliation (Wonky ringtone + v0.9.60 on device)

The initial autonomous checkpoint listed ID-specific verbs as deployed but did
NOT actually deploy the Wonky ringtone watcher or bump the on-device VERSION;
`/usr/share/nuxel/assets/nuxel-wonky-ringtone.wav` and
`/usr/share/nuxel/VERSION` were still at v0.9.47-beta with a pre-Wonky watcher
(416-line 425-Hz-only source, binary eb049d9c). Closed this gap:

| Item | Before | After |
|---|---|---|
| incoming-call-watch binary | eb049d9c (425 Hz cadence only) | 3a6e1a31 (Wonky WAV + pw-play + 425 Hz fallback, 444-line source 0dad3d64) |
| On-device Wonky WAV | absent | ce082252…f631 at /usr/share/nuxel/assets/nuxel-wonky-ringtone.wav |
| /usr/share/nuxel/VERSION | v0.9.47-beta | v0.9.62-beta |
| /etc/nuxel/bridge-version.json host_version | 0.9.47-beta | 0.9.62-beta |

Native aarch64 rebuild on device (gcc 15.3.1, gio-2.0 + libpulse-simple) rc=0,
`-Werror -Wall -Wextra`. Watcher service restarted cleanly (`ready` → `armed`),
running exe hash verified via /proc/PID/exe == 3a6e1a31. No active call
(oFono GetCalls=0) before restart; no other nuxel service restarted.
Rollback backup at /var/backups/nuxel/wonky-v0960-20261209T203035Z.
Full host regression re-run green: test_volte_call (15 scenarios), test_dtmf,
test_rtp_jb, test_audio_call, test_ims_*, test_volte_*, RFS/SMS/NV/FMT/OES suites,
pwnage90000 release-asset gate 0 failures.

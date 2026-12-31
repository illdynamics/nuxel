# Incoming telephony final acceptance — 2026-12-24

## R6 disposition, 2026-12-31

DEFERRED_OWNER_CALL. With later owner authorization, receive a real call in
Nuxel Phone. Verify one presentation, answer, canonical PCMA/PT8 when
negotiated, consistent SIP transaction and dialog identity, matching ACK
before ACTIVE and no premature ACTIVE on a mismatch. Confirm intelligible
speech both ways, top receiver with silent bottom speaker, explicit speaker
and return, volume, mute and unmute. Test local and remote hangup, idle
cleanup, multimedia restoration, repeated calls and locked-screen answer,
reject and hangup without unlocking unrelated content. Record only sanitized
events and owner verdicts. No carrier acceptance was attempted in R6.

See the [R5/R6 ledger and rollback procedure](docs/telephony/PWN-TEL-IN-FINAL-RECOVERY.md).


Owner-reported last live result: incoming call appeared immediately; manual Answer remained Connecting. This is not a completed call. No new physical test was performed in this offline update.

## Integration order
Preserve local work and reconcile current main before deployment. Prefer qualified earpiece support first, but do not block SIP debugging on receiver hardware. Keep route selection independent of call state. Default to earpiece when qualified; speaker is explicit; restore prior media routing on termination. Do not silently route private calls to loudspeaker. For controlled testing only, explicitly select speaker if receiver is unavailable.

## Diagnostic gates
- Verify SIM, IMS registration, running binary hashes, root Radio1 bus and system bridge/control interfaces; capture authoritative GetCalls snapshots.
- Correlate inbound INVITE, answer request by call ID, SIP response, ACK, SDP negotiation, RTP in both directions and call-manager state. Distinguish transport acceptance from actual connected state. Never fabricate ACTIVE or retry ambiguous mutations blindly.
- Validate native dialer and lockscreen independently; reject stale call IDs, handle CANCEL, decline, remote BYE, timeout and duplicate events. Preserve authentication boundaries.
- Use canonical full radiod build, not SMS-only build; verify compiler failure propagation, package contents, installed hashes and rollback copies. Prefer SSH userspace deployment; flash only for demonstrated kernel dependency with recovery plan.

## Physical acceptance (all pending unless new evidence exists)
- Real consenting caller, manual answer, connected on both ends, intelligible two-way audio for 5–10 minutes; test qualified earpiece and explicit speaker switching, mute and volume.
- Locked/unlocked, screen off, decline, caller cancellation, remote/local hangup, missed-call notification and history, repeated calls, stale state cleanup.
- Nuxel Phone sole call presenter; remove GNOME Calls only after native replacement is verified. Outgoing voice, SMS, data and SSH regression checks.
- Reboot once after rollback preparation; verify services, routing defaults and repeat inbound/outbound calls.
- Record redacted evidence and exact build hashes. Keep PR draft until gates pass. No Android userspace, fake success, or unrelated hardware changes.

## R3 live deployment gate (2026-12-31)

Live deployment and idle registration were rechecked after deploying the
PCMA SDP repair (`fe23108d` over EAR `2025f7fb`).  `GetCalls` is empty and
`GetVoiceStatus` reports registered/available/idle with the existing EAR
`1200` guard and earpiece default.  No physical call was performed in this
run; all acoustic and signalling gates remain pending until the owner answers
a real test call.

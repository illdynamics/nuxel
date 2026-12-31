# Operation PWN TEL IN FINAL — implementation plan & live progress

## R6 disposition, 2026-12-31

Source and synthetic gates complete. M18B must reconcile the shared PWA
host with BOOTAGEDDON, obtain handset ownership, rehearse rollback, install
the matched set and verify idle recovery before and after reboot. Use only
Nuxel Phone. Keep physical acceptance separate from the engineering merge.

See the [R5/R6 ledger and rollback procedure](docs/telephony/PWN-TEL-IN-FINAL-RECOVERY.md).


## Root cause (PROVEN live, call id=3, 2026-12-14 01:10)
KPN inbound INVITE offers AMR-NB/AMR-WB WITHOUT `octet-align=1` (RFC 4867
bandwidth-efficient), and PCMA/PT8 FIRST.  Our prior answer forced
octet-align=1; the Lucent MGW rejected the framing mismatch by never ACKing the
200 OK, so radiod timed out (~32 s) with 408.

## Selected fix: Option 1 — PCMA/G.711 A-law answer (DONE)
G.711 A-law has no octet-align/framing semantics, so answering PCMA (the codec
KPN offers first) sidesteps the entire AMR bandwidth-efficient complexity.  A-law
is ~30 lines of canonical companding + SDP/RTP plumbing; media rate stays 8 kHz
so the existing 48k->8k path is reused unchanged.

### Implementation (committed to working tree)
1. `sdp.{c,h}`: SDP_CODEC_PCMA enum + static PT 8 acceptance; pick_codecs()
   PREFERS PCMA; chosen_codec field.
2. `pcm_codec.{c,h}` (new): canonical G.711 A-law + full-frame helpers.
3. `rtp_media.{h,c}`: RTP_CODEC_PCMA; stateless TX (linear->A-law raw 160B) and
   RX (A-law->linear); no codec object for PCMA.
4. `call_manager.c`: media_open maps PCMA->RTP_CODEC_PCMA.
5. build scripts + regression tests (SDP PCMA-first, PCMA round-trip, PCMA-only
   200-answer, OPUS-only 488).

### Verification (offline, all PASS)
- test_ims_voice, test_volte_call (all scenarios), test_volte_rx, test_dtmf,
  test_rtp_jb, test_audio_call.

### Deployed
- Device aarch64 build rc=0; binary deployed + nuxel-radiod restarted + IMS
  re-registered (voice_codecs amr_nb:true amr_wb:false).

## Next: live owner-authorized test
1. Prepare synchronized diagnostics (journal + D-Bus + SDP dump + tcpdump ESP).
2. Owner (or authorized Mac control) triggers "Call Me" once.
3. Owner manually answers on Nuxel Phone.
4. Observe: 200 OK (PCMA) -> MGW ACK -> RTP -> ACTIVE + timer + two-way audio.
5. Verify hangup (local + remote) and subsequent calls.

Do NOT merge to main until owner verifies a real call reaches ACTIVE with
two-way audio.


## R2 (2026-12-27)
Implementation and offline gate evidence are now in
`TELEPHONAGEDDON-R2-RESURRECTAGEDDON.md`. The remaining executable gates are
handset presentation, manual answer/ACK/ACTIVE, acoustic duplex, locked/suspend
and registration-recovery qualification, all requiring owner authorization.
Do not merge PR #133 or deploy the historical x86-64 diagnostic binary.

## R3 online deployment (2026-12-31)

The EAR branch deployment base `2025f7fb` was preserved and the telephony
repair `fe23108d` was integrated as a source overlay.  Target-side tests and
the strict AArch64 production build passed; only `nuxel-radiod` was replaced
atomically and restarted.  The live handset is idle, registered and ready for
the owner-triggered physical test.  Physical acceptance and reboot persistence
remain pending.  See `TELEPHONAGEDDON-R3-ONLINE.md` for exact evidence, hashes
and rollback.

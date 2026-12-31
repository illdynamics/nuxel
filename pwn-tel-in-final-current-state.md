# Operation PWN TEL IN FINAL — current state (Final Boss)

## R6 disposition, 2026-12-31

Engineering and synthetic regression PASS. EAR #132 (8df90764) retains
independent NSRC1 capture during full-duplex receiver playback, bottom
speaker isolation, explicit speaker selection, mute and volume. TEL clears
route ownership before restoring multimedia. Physical audio remains unverified.
Live deployment and reboot DEFERRED under BOOTAGEDDON-R7 ownership.
Physical acceptance DEFERRED_OWNER_CALL. Older entries below are historical.

See the [R5/R6 ledger and rollback procedure](docs/telephony/PWN-TEL-IN-FINAL-RECOVERY.md).

Date: 2026-12-14. Branch: cs/pwn-tel-in-final. Target: S10+ beyond2lte, native Linux, zero Android userspace.

## R3 ONLINE — PCMA SDP repair deployed (2026-12-31)

- Source fix: `fe23108d` (explicit `a=rtpmap:8 PCMA/8000`, flexible fmtp
  whitespace, canonical answer spelling).  EAR deployment base remains
  `2025f7fb`; shared EAR userspace and its `1200` guard were preserved.
- Isolated target-side tests: `test_ims_voice` PASS; focused `test_volte_call`
  scenarios (`kpn-pt`, `pcma-only`, `codec-488`, `answer-timeout`,
  `ack-identity`, `duplicate-answered`, `hangup-noack`, `answer`,
  `established`) PASS.
- Live deployed `nuxel-radiod` is AArch64 ELF64 with SHA256
  `a89960e505c669de5b366b071ddaa7619926373712778f3093bbfeb0414239d6`
  (build ID `8f67a05a0155ddd6bafecbcfa5155cecc0004ae7`).  The prior EAR
  candidate is backed up at `/var/tmp/telin-backup.mAtcIp/ear-radiod.tar`.
- Post-restart state: all eight telephony/audio units and `nuxel-wayland`
  active; IMS registered, VoLTE available, `GetCalls` empty, calls idle,
  route earpiece, `NUXEL_EAR_TEST=1` active.  No call was attempted by this
  run.
- Physical qualification remains **PENDING**/`UNVERIFIED` for the full owner
  call matrix; keep PR #133 draft and do not merge.  See
  `TELEPHONAGEDDON-R3-ONLINE.md` for evidence and rollback.


## FINAL BOSS — PCMA/G.711 A-law answer implemented (Option 1)
Status: offline implementation and host/ARM64 build verification reconstructed;
physical handset test remains pending. Earlier notes below about a handset
deployment are historical and are not a claim of current physical acceptance.

### Root cause (proven, call id=3, 2026-12-14 01:10)
KPN/Lucent IMS inbound INVITE offers AMR-NB (PT 100) and AMR-WB (PT 96)
**without `octet-align=1`** => RFC 4867 bandwidth-efficient framing, plus PCMA/8
FIRST.  Our previous answer forced `octet-align=1` (octet-aligned).  The Lucent
MGW treated that framing mismatch as non-conformant and never ACKed the 200 OK,
so radiod timed out after ~32 s ("no network ACK after answer", 408).

### Fix implemented (Option 1: PCMA/G.711 A-law)
- `sdp.c/sdp.h`: added `SDP_CODEC_PCMA` (static PT 8).  Parser now accepts
  static PT 8 and identifies `PCMA/8000`; `pick_codecs()` PREFERS PCMA over
  AMR whenever the offer carries it (KPN lists it first).  `chosen_codec` added
  to `sdp_neg_result`.
- New `pcm_codec.c/h`: canonical ITU-T G.711 A-law linear<->A-law companding
  (Sun g711.c reference), plus 160-sample full-frame helpers.  Verified against
  canonical vectors (0xD5->8, 0xAA->32256, etc.).
- `rtp_media.h/c`: added `RTP_CODEC_PCMA`.  PCMA TX = linear->A-law (raw 160
  bytes/packet, no CMR/ToC/framing); PCMA RX = A-law->linear.  PCMA has no
  AMR codec object (stateless codec), reuses the 8 kHz / 160-sample path
  identical to AMR-NB (so the existing 48k->8k resampler is unchanged).
- `call_manager.c`: `media_open()` maps `SDP_CODEC_PCMA` -> `RTP_CODEC_PCMA`.
- Build scripts (`build-radiod.sh`, `build.sh`) include `pcm_codec.c`.

### Offline evidence (all green)
- `test_ims_voice` (SDP + PCMA A-law vectors): PASS.
- `test_volte_call`: outgoing/multi/answer/established/reject/busy/cancel/
  emergency/duplicate/gate/pai/ack-deadline + new kpn-pt/pcma-only/codec-488: PASS.
- `test_volte_rx`, `test_dtmf`, `test_rtp_jb`, `test_audio_call`: PASS.
- Two NEW regression tests: PCMA-only offer now 200-answers; OPUS-only offer
  still 488s. `kpn-pt` (real KPN-shaped offer) now answers `m=audio .. RTP/AVP 8`
  + `a=rtpmap:8 PCMA/8000` (no invented AMR PT, no bogus fmtp).

### Deployed
- `/usr/libexec/nuxel/nuxel-radiod` rebuilt aarch64 on device (build rc=0), PCMA
  symbols present (`pcm_linear_to_alaw` etc.).  Previous binary backed up as
  `nuxel-radiod.pre-pcma-deploy-*`.
- `nuxel-radiod` restarted; IMS re-registered cleanly:
  `voice_codecs amr_nb:true amr_wb:false`, `ims_state:registered`.

### Next concrete step
- Owner-authorized live test: Telesign "Call Me" -> answer -> expect MGW to ACK
  the PCMA 200 OK -> RTP -> ACTIVE + timer + two-way audible audio.

Evidence dir (previous AMR analysis): docs/telephony/pwn-tel-in-final/evidence/finalboss-v3/


## R2 RESURRECTAGEDDON status
Date: 2026-12-27. Source checkpoints: `17a77f26`, `3607a1e5`, `ad6b5804`,
`476e29d4`, `9ad171bb`.
- Full `build.sh` host suite, focused call matrix, watcher/receiver and Python
  presentation/lock checks pass in this reconstruction.
- Genuine AArch64 radiod artifact built with the strict builder:
  SHA256 `77fba13ecca7976e2a9c2d42e3044c9e1c762410df986be679bc8732574ea730`;
  ELF64 AArch64, target-only NEEDED list. Not deployed.
- `TELEPHONAGEDDON-R2-RESURRECTAGEDDON.md` carries the complete evidence,
  temporary three-way AUDIOGEDDON reconciliation, physical finisher and
  remaining gate classification.
- Handset access in this R2 mission: NO. Real calls: NO. Physical incoming
  qualification: PENDING/OWNER_CONFIRMATION_REQUIRED.

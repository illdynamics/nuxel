# Operation PWN TEL IN FINAL — current state (Final Boss)
Date: 2026-12-14. Branch: cs/pwn-tel-in-final. Target: S10+ beyond2lte, native Linux, zero Android userspace.

## FINAL BOSS — PCMA/G.711 A-law answer implemented (Option 1)
Status: IMPLEMENTED + offline-verified + deployed to Nuxel. Pending live owner test.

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

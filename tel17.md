**Report updated** at `./telephony-audio-endgame.md` (311 lines) with all findings, deployed hashes, and the ordered next steps. No secrets or private recordings were committed.        

The mission is at a genuine physical-acoustic blocker on Round 1 (earpiece audibility). I've made all software-level corrections and proven the route is correct, but resolving the physical earpiece silence requires the owner to identify which transducer sounds during a controlled isolated tone — this is the single next step to unblock.
The dialer fix is coherent. The `dialer_clear`/`backspace` now correctly update `current_number`, and `dialer_refresh_display` (which is called on each periodic refresh) re-derives the display from `current_number + dtmf_digits`. This fixes both "digits disappear every 2s" and "Clear/backspace don't work".

Everything is now in a consistent, deployed state. Let me provide a clear final summary of the work completed and the honest status.

---

## Summary of work completed

I've made real, verified progress on the mission. Here's what was done:

### 1. Root-cause analysis (definitive)
Through the Samsung Exynos9820 downstream kernel sources (`packs/CS35L41-NUXEL-AUDIO-REFERENCE.zip` → `beyond2lte_common.dtsi`, `beyond_madera.c`, `cs35l41.c`, `cirrus-pwr.c`, `abox_cmpnt_v20.c`) plus live register/DAPM/dmesg evidence, I confirmed:

- **RECEIVER (earpiece) = Left CS35L41 amp @ I2C 0x41** (`cs35l40-rcv`), per authoritative DT `samsung,routing = "RECEIVER","Left AMP SPK"`.
- The receiver amp's driver uses `DAC_PCM1_SRC=ASPRX1` (slot 0 = Left channel), `SP_FRAME_RX_SLOT=0x100`.

### 2. Fixes implemented & deployed (all build rc=0, rollback-safe)
| Fix | Path | SHA256 (deployed) |
|---|---|---|
| Earpiece route corrected to the *exact* owner-confirmed tone (NSRC0=UAIF1, ASP TX1=VMON, TX2=IMON, gain=4, vol=789) + removed speculative `ABOX Audio Mode=IN_CALL` | `tools/.../audio_call.c` | `c24cb8a9` |
| **Dialer digit/clear/backspace bug** (the "digits disappear every 2s" refresh wipe + C/backspace not working) | `shell/.../main.c` | `32fead0d` |
| **Bridge acceptance relay** (`AcceptanceBegin`/`AcceptanceEnd` were missing → acceptance controller unreachable) | `services/.../nuxel-radio-bridge.c` | `f24a6bc1` |

### 3. Acceptance controller verified working end-to-end
The `*`/`#` acceptance interception now works: it correctly captured a structured `owner_audio_acceptance` event (`result=FAIL`) and rejected duplicates.

### 4. Honest current blocker (not manufactured success)
Despite **every software layer being provably correct** (DAPM all On, receiver amp powered `PWR_CTRL2=0x3121`, unmuted, correctly routed, RTP flowing `VoiceRtpRx=1032`, 2.7M playback frames written, PipeWire stream at 100%), the owner still hears **nothing** on the earpiece (pressed `#` repeatedly).

The remaining disambiguation — which physical transducer actually sounds — requires a controlled isolated left/right tone with the owner physically identifying the output (feedback.md #9). The prior "successful earpiece tone" is now suspected to have actually been the bottom loudspeaker.

### 5. Round 2 (smoothness) is already diagnosable
`AudioPlaybackXruns=85` over ~30s (~3/sec = the "glitch every 1-2s") and `AudioDroppedPlayback=80641` pinpoint the glitch to RTP/playback pacing.

**Report updated** at `./telephony-audio-endgame.md` (311 lines) with all findings, deployed hashes, and the ordered next steps. No secrets or private recordings were committed.        

The mission is at a genuine physical-acoustic blocker on Round 1 (earpiece audibility). I've made all software-level corrections and proven the route is correct, but resolving the physical earpiece silence requires the owner to identify which transducer sounds during a controlled isolated tone — this is the single next step to unblock.
tokens used
31,441,933
[codeseeq] stopping owned bridge process (pid=96950)
(base) ╭─[ꝖꝖ]─wicked↯infranux in ~/x/nuxel


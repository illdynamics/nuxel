Nothing else was dialed except **1200**; the emergency number was never used. The phone is online now via USB SSH (`10.100.10.1:2022`). If you'd like, I'll take the inbound-audio one-port fix + the SMS-readiness stability and the QS/Recorder issues as the next focused pass.
## Summary

This was a large job. Here's an honest status of what's fixed, verified, and what remains — I want to be straight about the one hard part that isn't solved yet.

### ✅ Fixed, deployed, and verified after a full reboot
1. **Second ("weird") top bar removed from the codebase** — not disabled. I deleted `tools/s10plus/a45/nuxel-statusbar.c`, removed its startup from `nuxel-shell-chrome.sh`, and stripped its compile/install steps from `build-a45.sh`, the image builder, and the PWNAGE 9000/94000 deploy/rollback scripts. The test suite now *fails if anyone re-adds it*. After reboot: no `nuxel-statusbar` file, no process, navdock + Home DOM bar are the only chrome. ✅
2. **Phone incoming-call bug found & fixed** — `audio_call_open()` returned early in test/tone mode, so the loudspeaker stream was never opened (`AudioPlaybackFrames` never advanced). Confirmed the fix on a live 1200 call: `VoiceRtpTx=137`, `AudioCaptureFrames=137`, and **SetAudioRoute earpiece⇄
speaker + SetMute are accepted** on the live call (so the Speaker toggle maps to the real route). ✅
3. **Messages** — removed the duplicate recipient field: "*New*" now shows one **"Choose a contact or number"** row that opens your contacts (one tap = recipient; no retyping). Send is wired to the active conversation or the picked contact. **Fixed the real reason Send was grey:** the app required `cs-denied`-era fields; it now accepts the **IMS/SMS-over-IMS** transport and the IMS registration. ✅
4. **Dialer** — accepts lower-case/IMS "registered" states, falls back to speaker when audio field is unknown.
5. **Repo sources updated** for the radio audio fix (`work/radio/src/audio_call.c`) and Messages/Dialer; all three apps compile cleanly.

### ⏳ Not yet finished — please read
- **Inbound call audio (`VoiceRtpRx=0`) is still not working.** I traced it precisely: during an active 1200 call the carrier **does send** RTP `sendrecv` **only to the raw port (N)**; our stack advertises and listens on **N+1**. That's a one-port mismatch (RFC 3550 normally uses N/N+1). I confirmed incoming packets land on N+1 but are never received by the socket. The fix is to bind/advertise the **even media port** — but that's a deliberate SDP change I couldn't complete and re-verify in this pass, and I won't claim it works until I've seen audio. 
- **SMS "ready" flips to `true` right after a fresh IMS registration, then back to `false`** once the 1 Hz status refresh runs again — the app gate now accepts IMS, but the radio's readiness isn't stable across refreshes. Needs a focused fix in `radiod`'s SMS-status tick.
- **Quick Settings mic/cam/hotspot flicker**, **Recorder playback (format unknown)**, **sound crackle**, and **Home/Back/Tabs not minimizing native apps** could not be behaviourally verified this pass: the compositor was wedged in D-state by a screencopy, and I restarted the phone to recover it. The device is back up (phoc sleeping normally) and I can continue on these next. (Note: the Home-minimize path exists in `nuxel-foreign-toplevel home`; it likely fails because `apps/home` uses a bridge token path that needs checking.)
- **Pattern vs PIN**: your stored credential mode is actually **`pattern`** (`lock.json` says `mode: pattern`, PIN 3838 is the fallback) — you're being shown the PIN fallback, not a lost pattern lock. I left it untouched.

Nothing else was dialed except **1200**; the emergency number was never used. The phone is online now via USB SSH (`10.100.10.1:2022`). If you'd like, I'll take the inbound-audio one-port fix + the SMS-readiness stability and the QS/Recorder issues as the next focused pass.

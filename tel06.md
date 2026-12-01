# 2026-11-30 (fourth pass) — live fixes on the handset

Phone: USB SSH `root@10.100.10.1:2022` (backups in `/var/backups/nuxel/qsfix-20261130T143628Z/`).
All changes are userspace; repo sources were updated and deployed to the device.

## Verified live
- **SMS sends now.** Root cause was the leftover safety file
  `/var/lib/nuxel/sms-submit.hold` (every SendSms stayed `queued`). Removed it;
  the queued items flushed over IMS. A test SMS to **+31 6 48444066** went
  `sending → submitted` (SIP MESSAGE → SC) and the self-copy arrived as an
  inbound SMS (ids 22 out/submitted, 25 in/received).
- **Dial no longer errors.** `nuxel-radio-bridge` now exports the control object
  at `/nl/nuxel/Radio1Control` (the Dialer was calling that path) and relays
  `CallStateChanged` with the correct `(u,s)` signature. The real Dialer dialed
  **1200**: SIP `100 → 200 → active`. A live call is left up for the audio check.
- **Icons are green with real quality.** `phone/status` now returns Wi-Fi
  `wifi_strength` (NM AP Strength) and a `cellular` block from radiod; the bar
  draws 1–4 green Wi-Fi arcs and 1–4 green cellular bars when CS **or IMS** is
  registered (LTE denies CS, voice/SMS ride IMS), red cross only when truly
  unregistered. Native overlay bar draws four Wi-Fi arcs keyed to the level.
- **Hotspot icon**: blue when on, green when a client is associated (helper now
  reports a real `clients` count from hostapd), muted when off.
- **Quick Settings** `system.indicators` 540 ms → ~25 ms (remote-desktop probes
  TTL-cached), concurrent HTTP server, cached first paint on open, privacy poll
  can no longer flash Mic/Cam during a Wi-Fi toggle.
- **Triple buttons** (Messages/Phone/Contacts): touching the bottom grabber now
  reveals the dock immediately (drag-up within 300 ms still scrolls the app).

## Still needs the owner / a UI reload
- The Home page is a long-lived WebView. The new `js/qs.js`, `js/status-bar.js`
  and `css/status-bar.css` are deployed with `sw.js` cache `v103-icons`; they
  load on the next launcher reload (restarting `nuxel-wayland.service` does it,
  but it re-locks the phone). Reopen/relaunch the launcher to see the new icons
  and the cached-first Quick Settings.
- **Call audio is the existing open item**: on a live 1200 call `VoiceRtpTx`,
  `VoiceRtpRx`/`AudioPlaybackFrames` are the diagnostics to watch; inbound RTP
  (`VoiceRtpRx=0`) is still the known one-port media issue from the previous
  pass, not touched here.

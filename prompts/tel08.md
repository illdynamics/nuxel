# 2026-11-30 (fifth pass) — one bar, dock pins, call UI, telephony audio

Handset: `root@10.100.10.1:2022`.  Every replaced file backed up under
`/var/backups/nuxel/`.  Userspace only (no boot/DTB/CP/EFS writes).  The repo
sources were updated; the device copies were built natively on the phone.

## Root cause found for "a DIFFERENT top bar" / "triple buttons won't swipe up"
The compositor's foreground watcher on the device was an OLD build
(2026-11-08) that never wrote `/run/nuxel/foreground.state`.  The status bar,
the nav dock and the top-bar overlay all derive "app in front / Home in front"
from that file.  It was stale, so every surface believed HOME was in front:
the launcher's real DOM bar was replaced by the native overlay bar inside
Messages/Phone/Contacts, and the bottom triple buttons never switched to the
"reveal" strip state.  Fixed in `tools/s10plus/a59/nuxel-foreign-toplevel.c`
(now installed): it matches the launcher by identity (`nuxel-pwa-host`,
`Nuxel`, `Nuxel Home`) and keeps writing the foreground document every 2 s.
Current state: `locked=0 native=1 app_id=org.nuxel.Dialer`; the overlay bar is
only the foreground strip over native apps, and Home keeps the DOM bar.

Also fixed the dock reveal: a touch on the bottom band now reveals the full
Back/Home/Recents dock and it STAYS (until you tap one of the buttons or swipe
up on it).  The previous 700 ms "grace" made the buttons flash and disappear
inside apps.

## Dock = a plain Home pin list (no special apps)
- `apps.js`: the dock is now `dockPins()` (ordered pin list) + `dockEnabled()`.
  Pinned apps are ordinary apps: they appear in the apps drawer and on Home
  like every other app.  Contacts is the default 4th pin (was Settings).
  Settings/Terminal are no longer forcibly pinned.
- Home Settings → **Dock**: show dock on/off, replace a slot with ANY app,
  unpin a slot.
- `launcher.js`: drawer and grid no longer exclude pinned apps.

## Phone (in-call UI)
- ONE hang-up control: the green key is the call key only; the red button is
  the single Hang up (becomes Answer while ringing).
- In-call **Keypad** button shows a DTMF pad; digits are sent with
  `SendDtmf` (RFC 4733) over the live media.  `SendDtmf` is now relayed by the
  root-owned Radio1Control bridge (was not in the allow-list, so the button
  could not have worked).
- Speaker/Mute: the route shown is only what radiod confirmed; the default is
  the handset earpiece; the right loudspeaker channel is opened with Speaker.
- Playout buffer raised to 240 ms / 120 ms prebuffer / 40 ms min write to stop
  the crackle under load.

## Telephony
- Regression fixed: `nuxel-radio-bridge` on the device was the old build that
  did NOT export `/nl/nuxel/Radio1Control`.  Every Dial/Hangup/SetMute went to
  a non-existent object.  Reinstalled the repo build (both paths present).
- `nuxel-sms-heal.service` disabled: it was restarting radiod every minute
  ("NOTIFICATION not implemented" → "transport not registered"), which tore
  down live calls and the IMS registration.  SMS itself works.
- RTP/RTCP: RTP is sent from N to the signalled remote port.  Measured on live
  calls: the carrier sends **only RTCP (48-byte RR) to our port N+1**, it never
  sends RTP to the advertised N, and it keeps sending RTCP regardless of our
  RRs.  No inbound RTP datagram ever reaches the UE (`rx_datagrams=0`,
  `Udp6InDatagrams` flat except RTCP).  That is a carrier/network-side
  condition, not a socket-port mistake in radiod.
- In-call media line reduced from 1 Hz to 10 s then 60 s (journal flood).

## Performance / journal
- `nuxel-audio-route-health.service` disabled (it re-applied the full mixer
  every 2 s).  The route is applied once at boot and on each call.
- `nuxel-sms-heal.service` disabled (see above).
- Radiod in-call media line throttled (see above).

## Verification log (this pass)
- `nuxel-radio-bridge`: `/nl/nuxel/Radio1Control` present; Dial→`active`,
  Answer/Hangup/SetMute/SetAudioRoute/SendDtmf relayed.
- Live 1200 calls reached `active` twice (ids 1 and 2), `audio_route_applied`
  and `audio_pulse_open_ok` (`capture=true`) on each.
- Inbound plane: carrier sends only 48-byte RTCP to N+1; no RTP reaches the UE
  (`rx_datagrams=0`).  Not fixed from the handset side.
- Owner confirmation for the last two calls was not given (phone left / no
  `*`/`#` typed before the 40 s auto-hangup).

e on 1200, and set mute/route/Dtmf are accepted.
- **Fixed a call-killer:** `nuxel-sms-heal.service` was restarting the radio service every minute ("transport not registered"), tearing down live calls. Disabled. SMS itself was already working.
- **Inbound audio still impossible from the phone side:** on live calls I watched the network carefully. Our RTP goes out to the carrier's signalled port, but the carrier sends **only 48-byte RTCP** (control) to our port N+1 — it **never sends any audio RTP back to the UE** (`rx_datagrams=0`, no UDP audio received at all). I tried several SDP/mapping variants, including binding the carrier's RTCP endpoint; none made RTP arrive. That's a network/carrier-side condition, not an open local port bug, so "no audio" persists.
- **Audio output path is up:** call audio stream opens each call (`audio_pulse_open_ok`, capture=true), route applies (earpiece by default, Speaker switch verified as accepted), and I added the right loudspeaker channel too. I also widened the playout buffer (240 ms) to stop the crackle — that part is unverified by ear.

## Phone app UI
- **One hang-up button:** the green key is only the call key; the single red button is Hang up (Answer while ringing).
- **Working in-call Keypad:** new Keypad button opens a DTMF pad; digits go through `SendDtmf` (now allowed through the bridge).
- Speaker/Mute now show only what the radio confirmed; default is the handset earpiece.

## One top bar / triple buttons (two real root causes)
1. The compositor's foreground watcher on the device was an old build that never wrote `/run/nuxel/foreground.state`. Every bar/dock surface thought Home was in front, so inside Messages/Phone/Contacts the desktop bar was replaced by the overlay bar and the triple buttons never switched. Rebuilt and installed: it now matches the launcher by identity and reports `app_id=org.nuxel.Dialer` correctly.
2. Touching the bottom band now reveals the full triple buttons **and they stay** (previously a 700 ms timer made them flash away). Swipe up on them to retract. Standard top bar now reserves its own height so apps don't paint under it.

## Dock = plain Home pin list
- The 4 icons are just pinned shortcuts: they now also appear in the apps drawer and Home like every other app. Any app can replace a slot; dock can be turned off. Added **Home Settings → Dock** (show/hide, replace slot with any app, unpin).
- Defaults are Phone, Messages, Contacts, Terminal (Contacts was missing before).

## Performance / journal
- Disabled a 2 s audio-route health service that re-applied the full mixer continuously (a big CPU consumer).
- Reduced radio in-call logging from 1/s to every 10 s then 60 s, and stopped the Phone app's per-call debug journal writes by default.
- Stopped the status bar forcing a host write + overlap check every 5 s.
- The desktop-tap "CPU spike" is largely the 4 permanently stuck kernel timezone worker threads (`tz_worker_thread`) inflating load average; they never burn CPU. I did not find a user-space graphics cause I could verify this pass.

## What I need from you
tokens used
Re-run a 1200 call and type **`*`** (heard audio) or **`#`** (no audio) on the dialer. If it's `#`, the inbound-RTP absence is external and the working direction to chase is the network side, not more local socket changes. Full write-up in `tel08.md`; all replaced device files are backed up under `/var/backups/nuxel/`.
93,843,760
[codeseeq] stopping owned bridge process (pid=13482)

I still had no audio so now focus ONLY on the phone tests, I will press # if I hear nothing and * if I have audio. on #, you will re-investigate and fix any issues you can find to make it work and re-dial 1200 again live on my phone UI so I can listen along and keep telling you * for audio and # for no audio when we are in call dialing 1200.

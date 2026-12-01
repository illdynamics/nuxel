# Telephony round: Clear/backspace crash, call progress tones, incoming-offer audio

Deployed 2026-12-01 ~15:15 CET on nuxel-s10 (S10+ aarch64, KPN VoLTE via native IMS).

## Owner-visible fixes

| Symptom | Root cause | Fix |
|---|---|---|
| Phone app dies instantly when tapping **Clear** or **←** | Both buttons were connected `"clicked" -> dialer_clear/backspace(NuxelDialer*)`, but GTK passes the **button** as the first argument, so the dialer pointer was a `GtkButton*` and `dialer_ready()` dereferenced it as a label/struct -> SIGSEGV (`#0 dialer_ready <- #1 dialer_clear/backspace`, core dump 14:30:57 and 15:07:06). | Added `on_clear_clicked` / `on_backspace_clicked` wrappers with the correct `(GtkButton*, gpointer)` contract; `dialer_ready()` now also validates the window/label GTK types. |
| No ringback tone when dialling out | Call manager never started any local tone. | `audio_call` tone engine (425 Hz sine, fades) + `cm`/`ops.set_ringback`: 1 s on / 3 s off while our outgoing call is `ringing`; carrier in-band audio still wins once it plays. |
| No ring tone on incoming call | `cm` set `set_ring` **before** `audio_open()` (flag could be dropped while the media streams re-initialised) and `audio_call` only stored the flag without generating audio. | Ring tone generated on the call sink while a call is offered; set_ring moved after audio open. |
| Incoming leg while already in a call: silence, "connecting", speaker toggling back and forth | Accept path dropped the last leg (`cm_hangup` never released `CM_INCOMING`), the offer was never `180`-ed, early media was not played, and a failed `SetAudioRoute` rolled the speaker button back. | `cm_hangup` now rejects offered calls (486) when no other leg is live; `ims_dialog_notify_ringing()` sent on offer; pacer runs for early media; dialer rollback path no longer fights the toggle. |
| No double beep when someone calls during a call | No call-waiting tone. | `notify_waiting` -> two 425 Hz beeps (200 ms on / 200 ms off) over the running call; fired only for an offer while another call is ACTIVE/HELD. |
| Incoming caller name never shown | `cm` wrote display name then overwrote `name` with the parsed number. | Name kept, number parsed into `number` only. |

Removed the oversized **"Tone on speaker"** toggle that had been added to the Phone app; it was not requested and the in-call **Spkr** button is the single, confirmed earpiece/speaker control (ring/ringback/call-waiting tones follow that route).

## Deployment / rollback

- Source of truth: `/root/fix-20261201/` on the device (radiod src + dialer-main.c); local copy `work/fix-20261201/`, dialer committed to `shell/nuxel-shell/nuxel-dialer/main.c`.
- Built on device: radiod `gcc -Werror` rc=0 (447704 B) with the same flags as `work/build_radiod.sh`; dialer gcc gtk4/libadwaita/json-glib rc=0 (150560 B).
- Installed: `/usr/bin/nuxel-dialer` md5 `8b6cdc1663e7d9e0878ff07dc41de61b`, `/usr/libexec/nuxel/nuxel-radiod` md5 `66e8396601feb6b58cbdd119c18bb81b`; radiod restarted, IMS `native-sip-200-ok` in ~9 s, `voice_stack_ready`.
- Rollbacks on device: `/root/nuxel-dialer.bak-clearfix-20261201T151500Z`, `/root/nuxel-radiod.bak-tones-20261201T151500Z`, `/usr/libexec/nuxel/nuxel-radiod.prev-inst`, `/usr/libexec/nuxel/nuxel-radiod.bak.routing-20261201T150054`.
- Live smoke: `/usr/bin/nuxel-dialer` launches and builds all widgets (DialerProbe), no SEGV; synthetic GTK repro (`dialer_ready` crash path) passes with the new wrapper.

## Not done / open

- Offline no-answer tone: not added (carrier usually sends in-band busy/announcements once the call is cut; keep honest if not verified live).
- Call waiting voice path: the offered leg is presented; the Phone app shows an explicit
  **"Answer waiting"** button in the in-call row (AnswerCall targets the offered leg; the running
  call stays up).  Switching the live media leg to the newly answered call while an older call is
  still ACTIVE is not verified on-air yet.
- GetCalls now picks the leg the UI acts on by state rank (active/held → outgoing in-progress →
  offered) instead of blindly the first entry, so Speaker/Mute/Hangup follow the connected call and
  the status no longer flips between "incoming" and "active".

## Incoming calls while the Phone app is closed (added same round)

The owner reported an incoming call never rang when the Phone app was not open. Nothing
consumed `IncomingCall` in that case, and radiod's ring tone plays on the call sink, which is
only up during an IMS dialog.

- New `nuxel-incoming-call-watch` (`services/nuxel-incoming-call-watch.c`, installed at
  `/usr/libexec/nuxel/nuxel-incoming-call-watch`, unit `nuxel-incoming-call-watch.service`,
  enabled): listens to `IncomingCall`/`CallStateChanged` on the system bus via the radio bridge,
  rings a 425 Hz 1 s/3 s cadence on the loudspeaker PCM (`alsa_output.hw_0_1`), posts a
  freedesktop notification, and starts `nuxel-phone-launch.service`.
- `services/nuxel-phone-launch.sh` (installed at `/usr/libexec/nuxel/`, unit
  `nuxel-phone-launch.service`): launches the Phone app as uid 1000 in the Nuxel session.
- Verified on device: self-test ring opens the sink and stops cleanly (`ring_audio_open` →
  `ring_stop`); daemon active after a DBus reload.
- Note: this device's system-bus policy refuses well-known-name ownership for new services even
  as root (probed with a minimal RequestName), so the Ring/Stop control methods are not exposed
  as a bus service; behaviour is driven by radio signals only.

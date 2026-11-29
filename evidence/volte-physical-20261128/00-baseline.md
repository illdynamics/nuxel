# VoLTE physical endgame — baseline & checkpoint ledger (2026-11-28)

## Device connectivity
- Reached at ZeroTier `10.11.12.99` (SSH key ~/.ssh/wicked_wqn_id_rsa). USB 10.100.10.1 up.
- LAN 192.168.178.167: SSH refused; ZeroTier is the working management path.
- kernel `4.14.253-gf7194c1d15ed-dirty`; hostname `2001-1c00-...-4128`.

## Live state (baseline)
- CP `modem_state=ONLINE`; LTE data ACTIVE (`rat=LTE`, `registration=REGISTERED_HOME`, baseband G975FXXSEFUJ2).
- XFRM state = 0 (no IPsec SA) -> IMS NOT registered.
- `nuxel-radiod` LIVE sha 1dd05e04..., radio-bridge LIVE sha 7ffd683a..., dialer 49c5fed2..., contacts e0c6a7be..., messages 5f9ec35c...
- Audio cards: beyondmadera(0), abox_vdma(1), abox_dump(2). Only nuxel-audio-session active; pipewire/wireplumber inactive.

## DEFECT D-PHYS-01 (blocking radio API)
- radiod starts 16:53:47, wayland bus socket appears 17:50:40 (After nuxel-wayland 17:50:14).
- radiod logs session_bus_unavailable x6 then never retries; IMS/SMS/voice Radio1 vtable
  is NOT on any bus. Only mobile_vtable (GetSimState/GetDataSessionState/Start/StopDataSession)
  is on the system bus. radio-bridge relays to /run/nuxel-wayland/bus -> "connection closed".
- radiod unit has NO After/Wants nuxel-wayland -> structural race, repeats each boot.

## Source-tree integration defect (D-SRC-01)
- volte/voice-engine-20261128 is based on `main`; `cs/mob-round35-stage06` is NOT an ancestor.
- 279 mobile commits missing from voice branch (rounds 30..34.5: IMS/IPsec/SMS/Messages/Contacts).
- True latest line: feature/sms34.5-sim-import-checked (279 over cs35, 9 over main, v0.9.5).
- Device native_radio.py matches cs/mob-round35-stage06 exactly (7b70c6ec); bridge.py/api.py have
  on-device local edits (match neither branch).

## Status
- IN PROGRESS: source integration strategy; fix D-PHYS-01; then build/deploy voice plane.
## CHECKPOINT (physical endgame)
- Device reachable via ZeroTier 10.11.12.99 (key wicked_wqn_id_rsa). LTE PS REGISTERED_HOME, IMS PDN up (2 P-CSCF), baseband G975FXXSEFUJ2.
- Source integration DONE: branch volte/physical-integration-20261128 = voice(cs35-radio+voice) + feature/sms34.5 app layer + owner WIP.
- Production AArch64 build OK: ALSA + AMR-NB(enc/dec) + AMR-WB(enc via vo-amrwbenc, dec) enabled.
- radiod deployed: sha 64b8b22f... running matches installed. Full voice API live on session bus.
- FIXED: session-bus reconnect; hold re-arm storm on 480; bounded retry backstop (ims_sip_tr_retry_now); WB truthful advertisement; GCC15 build.
- IMS registration: P-CSCF returns 480 Temporarily Unavailable (Retry-After 180s) on initial secure REGISTER. Earlier today (old binary, ts 1795892627) SAME device/network reached native 401->AKA->200 OK.
- 480 is persistent across new binary -> investigating network vs request delta.
- NEXT: radio-bridge deploy, nuxel-bridge app deploy, dialer/messages/contacts deploy; audio topology; then re-test registration; SMS regression.

## Milestones achieved (2026-11-28 evening)
- Branch volte/physical-integration-20261128. Commits: integration merge, AMR-WB, retry fix, GTK portability, Pulse audio.
- Production radiod deployed sha 64b8b22f... (then rebuilt with PULSE). ALSA+PULSE+AMR-NB+AMR-WB enabled.
- Full voice API live on session + system bus via Radio1Bridge (Dial/Answer/Hangup/Reject/Hold/Resume/SendDtmf/SetMute/SetAudioRoute/GetCalls/GetVoiceStatus).
- SAFETY LIVE: Dial(0123456789)->refused "IMS registration is not authoritative; no call was placed"; Dial(112)->refused NotSupported; zero INVITEs; ZERO emergency/unauthorized calls.
- Phone/Messages/Contacts built & deployed (shas 80ecc902/53870b6e/2c523e42). Dialer launches in wayland session (stayed running).
- AUDIO: pipewire exclusively owns ABOX PCMs (hw:0,1 EBUSY for direct ALSA). Added libpulse-simple backend. Standalone duplex probe (same API as audio_call): DUPLEX_OK cap_frames=16000 play_frames=2000 mic_peak=4789 -- simultaneous mic capture + playback on physical ABOX via PipeWire. Pulse socket reachable from radiod ns (/proc/PID/root/run/nuxel-wayland/pulse/native).
- IMS: persistent P-CSCF 480 Temporarily Unavailable (see D-PHYS-03).

## Pre-reboot state (2026-11-28 ~20:30)
- SMS store: 17 messages intact (sms.sqlite3), GetSms/ListSms via bridge OK.
- Contacts: contacts.json (1 imported contact) intact.
- radiod: ALSA+PULSE+AMR-NB+AMR-WB, sha updated; env PULSE_SERVER + IMS_VOICE=1.
- radio-bridge: full voice vtable sha 5e0e148f.
- apps deployed: dialer 80ecc902, messages 53870b6e, contacts 2c523e42.
- IMS 480 persistent (D-PHYS-03, external network).
- About to perform guarded NORMAL reboot (no flash) to test persistence.

## Reboot #1 result (2026-11-28 20:31)
- Normal boot OK (~45s), kernel 4.14.253, NOT TWRP.
- radiod/radio-bridge/nuxel-bridge/wayland active. LTE REGISTERED_HOME, DNS OK.
- radiod bus race self-healed (session_bus_unavailable x4 -> dbus_ready).
- FOUND: radio-bridge started before wayland bus -> "root session bus not connected"; fixed with lazy/2s reconnect (sha 38d20ed7).
- Audio-session active; post-reboot duplex DUPLEX_OK cap=16000 play=2000 peak=4672.
- SMS 17 rows + contact persisted.

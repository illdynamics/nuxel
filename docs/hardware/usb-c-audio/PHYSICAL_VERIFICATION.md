# Acceptance record

No owner confirmation has been fabricated or reused. No existing private Notes
were inspected. A dedicated empty mp3-1 test note was created. No microphone
recording or live telephone call occurred.

## Attempt MP3-preflight-1

- Test type: actual supplied MP3 opened in installed Nuxel Amp via MPRIS.
- Accessory: Samsung USB C Earphones 04e8:a05e.
- Playback: alsa_output.usb-Earphones-0 / plughw:Earphones,0.
- Capture: alsa_input.usb-Earphones-0 (discovered, not recorded).
- Configuration: feature/usb-c-audio userspace; original running kernel.
- State: Amp Playing, position stuck at zero; ALSA RUNNING, hw_ptr zero,
  appl_ptr 2560 stationary; USB packet size and momentary rate zero.
- Owner response: none requested; the stream-progress gate failed before window.
- Result: FAIL (preflight), not a physical yes/no acceptance attempt.
- Correction: routing moved to USB at 20%; deeper Samsung offload path identified.
- Next action: validate/authorize native-transfer kernel candidate, then fresh test.
- Cleanup: Amp paused. Internal output temporarily selected while USB is blocked.

MP3 acceptance windows: 0. WAV attempts: 0. Telephony attempts: 0.
Telephony # failures: 0. Final yes/* confirmations: none.
Headset mic isolation, hotplug and remote intelligibility: NOT_RUN.

| Test | Status | Evidence |
|---|---|---|
| USB accessory detection | PASS | Real USB device/driver enumeration |
| Playback endpoint existence | PASS | Real ALSA and Pulse endpoint |
| Capture endpoint existence | PASS | Real ALSA and Pulse endpoint; capture not validated |
| Automatic output switching | PASS | Live default changed from internal to USB under automatic policy |
| Automatic input switching | NOT_RUN | USB was already default at baseline |
| Amp MP3 physical | BLOCKED | PCM progress failed before confirmation window |
| Amp WAV physical | BLOCKED | MP3 gate not passed |
| Background playback | NOT_RUN | No progressing headset playback |
| Internal speaker isolation | NOT_RUN | Physical confirmation missing |
| Headset microphone | NOT_RUN | No capture/isolation test |
| Hotplug during media | NOT_RUN | Owner physical cycles pending |
| Unplug during media | NOT_RUN | Safe timing not verified |
| Reconnect/five cycles | NOT_RUN | No physical cycles |
| Call to 1200 | NOT_RUN | Media gates unmet |
| Call downlink | NOT_RUN | No owner * |
| Call mic/uplink path | NOT_RUN | Radio candidate not installed |
| Remote intelligibility | NOT_RUN | Separate end-to-end evidence required |
| Hotplug during call | NOT_RUN | No call |
| Unplug during call | NOT_RUN | No call |
| Reboot persistence | NOT_RUN | No reboot or flash |
| Internal audio regression | NOT_RUN | Physical confirmation missing |
| Existing telephony regression | NOT_RUN | No call |
| Build integration | NOT_RUN | Components compiled; full fresh-rootfs build not run |
| Lockscreen controls physical | NOT_RUN | HTTP/mocked checks only |
| Lockscreen escape regression | NOT_RUN | No full physical interaction test |

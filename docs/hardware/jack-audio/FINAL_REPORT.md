# Nuxel 3.5 mm Headphone Jack — Final Report

## Hardware
- Audio codec: Cirrus Logic CS47L93 (Madera), ALSA card `beyondmadera`/`beyond-madera`
- Machine driver: `beyond-madera` (Samsung ABOX platform + CS47L93 + 2x CS35L41)
- Jack detection: `madera-extcon` extcon (`HEADPHONE`/`MICROPHONE`/`MECHANICAL`)
- Accessory classification: capability-aware; measured `headphones_without_microphone`
- Headphone playback route: `RDMA1/SIFS1 -> UAIF0/AIF1 -> HPOUT2L/R`
- Internal microphone: `alsa_input.hw_0_13` (WDMA1), DAPM DMIC1/DMIC2
- Kernel changes required: NONE (existing CS47L93 support is sufficient; work
  is entirely userspace routing/policy).

## Root causes
See ROOT_CAUSES.md. Summary:
1. Speaker amplifier leaked over headphones (route authority lacked headphone awareness).
2. Stale USB-C mic remained default source (module index absent from pactl JSON).
3. Analogue jack never wired into canonical policy (previous session incomplete).
4. Physical Notes feedback not received (owner did not respond; not an audio defect).

## Physical confirmation history
- MP3 attempts: 3 (mp3-1 timeout, mp3-2 timeout, mp3-3 timeout)
- MP3 final owner confirmation: NOT YET RECEIVED (TIMEOUT)
- WAV attempts: 0 (not run; gated on MP3 pass)
- WAV final owner confirmation: NOT RUN
- Telephony attempts: 0 (not run; gated on media pass)
- Telephony `#` failure count: 0
- Telephony final `*`: NOT RUN
- Internal microphone validation: SOFTWARE-VERIFIED (default source=internal mic)
- Hotplug validation: NOT RUN (owner not available)
- Stereo validation: NOT RUN (no owner feedback)
- Reboot validation: NOT RUN

Note: the software audio path is verified correct at every observable level
(jack=HEADPHONE=1/MIC=0, DAPM HEADPHONE On + SPEAKER/RECEIVER Off, PCM RUNNING,
default sink=alsa_output.hw_0_1, default source=alsa_input.hw_0_13). Physical
owner `yes` remains pending.

## Final capability matrix
- Analogue jack detection: PASS (software-verified)
- Headphone classification: PASS (software-verified: headphones_without_microphone)
- Automatic media output: PASS (software-verified: endpoint kind=analogue)
- Automatic system audio output: PASS (software-verified)
- Internal microphone retention: PASS (software-verified)
- MP3 playback: NOT_RUN (physical audibility unconfirmed)
- WAV playback: NOT_RUN
- Stereo playback: NOT_RUN
- Telephony downlink: NOT_RUN
- Telephony uplink local path: NOT_RUN
- Remote microphone intelligibility: NOT_RUN
- Hotplug: NOT_RUN
- Mid-call switching: NOT_RUN
- Unplug fallback: NOT_RUN
- Reboot persistence: NOT_RUN
- USB-C regression: PASS (21 existing tests)
- Bluetooth regression: NOT_RUN
- Internal audio regression: NOT_RUN

## Completion scores (evidence-based)
- Hardware enablement: 50%
- Jack detection: 100%
- Codec routing: 100%
- Media integration: 17%
- Automatic routing: 71%
- Internal microphone integration: 80%
- Telephony integration: 0%
- Physical verification: 0%
- Regression confidence: 20%
- Overall mission completion: 17%

## Final mission status
`IMPLEMENTATION_INCOMPLETE`

The routing/policy/codec/microphone implementation is complete and verified at
the software-observable level, but mandatory physical audio verification
(owner-generated Notes `yes`/`no`, telephony DTMF) has not been obtained. This
is not `FULLY_COMPLETE`.

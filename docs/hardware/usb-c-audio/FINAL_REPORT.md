# HW-USBC-AUDIO-01 status

Mission status: BLOCKED. Branch feature/usb-c-audio, based on ccccd2a.
Userspace changes are implemented and deployed, but the complete mission is not
finished. No physical media or call confirmation has been received.

## Hardware and blocker

Samsung digital USB C Earphones 04e8:a05e, snd-usb-audio, stable ALSA identity
Earphones, duplex plughw:Earphones,0. Actual endpoints exist. Playback stalls with
zero hardware-pointer progress under CONFIG_SND_EXYNOS_USB_AUDIO=y. The Samsung
path bypasses native endpoint startup in favor of ABOX offload. A candidate disables
that option, but nothing has been flashed.

The exact running-kernel source path /Volumes/kernelbuild/src is unavailable.
The available handset source tree predates the running build. Its successful isolated build
is a feasibility test, not permission to replace a working kernel with an older
source baseline. Exact source/provenance and an approved rollback-backed kernel
deployment are required before physical acceptance can resume.

## Delivered and validated

- Stable USB discovery, duplex endpoint properties and automatic output priority.
- Initial USB volume capped at20%; existing explicit output override retained.
- Event-driven USB helper, source migration and unplug pause request.
- Restricted Home lockscreen play/pause/answer/end, launcher-bound identity;
  no app launch, URI, dial or unlock capability added.
- Native incoming watcher pauses Amp and follows selected output for ringtone;
  a separate bounded-lifetime ring process keeps stalled audio out of its control loop.
- Read-only diagnostics, deployment hashes/backups and rollback utility.
- Rootfs integration, documentation and tests in the authoritative repository.
- 55 automated checks passed. Live HTTP status/denial checks passed. Native watcher
  compiled with warnings-as-errors; isolated radio candidate fully linked.

See ROOT_CAUSES.md for previous behavior, corrections and evidence per issue.
Source patches, syntax checks and mocked tests do not establish physical security
or audio behavior. Mid-call codec fallback, complete hotplug privacy timing,
unlocked incoming presentation and full fresh-rootfs build remain incomplete.

## Physical history

One MP3 preflight failed before the owner response window because PCM did not
advance. MP3 acceptance windows0; WAV attempts0; calls0; DTMF # failures0;
owner yes/* confirmations none. Microphone and hotplug tests NOT_RUN. Both supplied
files decoded and transferred with matching SHA256; original filenames preserved.
No recording, private note inspection, call or automatic redial was performed.
Amp is paused. Internal output is temporarily selected at20% while USB is blocked.

## Capability matrix

| Capability | Status |
|---|---|
| USB detection | PASS |
| Automatic media output selection | PASS (route selection only) |
| Automatic microphone switching | NOT_RUN |
| MP3 audible playback | BLOCKED |
| WAV audible playback | BLOCKED |
| USB system audio | BLOCKED |
| Telephony downlink | NOT_RUN |
| Telephony uplink local path | NOT_RUN |
| Remote microphone intelligibility | NOT_RUN |
| Hotplug | NOT_RUN |
| Mid-call switching | NOT_RUN |
| Unplug safe fallback | NOT_RUN |
| Reboot persistence | NOT_RUN |
| Internal audio regression | NOT_RUN |

## Completion scores

Scores below count completed milestones, not estimated audio quality or statistical
confidence. Hardware: enumeration/playback endpoint/capture endpoint3 of6 (remaining:
functional transfer, duplex, persistence). Media: source-file validation1 of6 (remaining:
MP3, WAV, background, isolation, volume). Routing: observed default change1 of7
(remaining input transition, connect, disconnect, reconnect, override hardware,
call switching). Microphone: endpoint1 of5. Telephony:0 of6 live gates.
Regression: software suite1 of5 (remaining internal audio, calls, hotplug, persistence).
Physical/overall uses the original mandatory matrix:4 of23 rows have passed.

| Score | Value |
|---|---:|
| Hardware enablement | 50% |
| Media integration | 17% |
| Automatic routing | 14% |
| Microphone integration | 20% |
| Telephony integration | 0% |
| Physical verification | 17% |
| Regression confidence (milestone coverage) | 20% |
| Overall mission completion (mandatory gates) | 17% |

Next step: restore or identify the exact running-kernel source, finish candidate
validation and obtain the separately required kernel-install authorization. Then
resume fresh MP3/WAV Notes windows before microphone and 1200 DTMF testing. Do not
claim FULLY_COMPLETE while the matrix remains unverified.

## Kernel build evidence

Kernel feasibility build completed with exit0 (Image and modules). Host copy:
work/usbc-artifacts/Image.usbc-candidate, SHA256
619f197af0193497cb249b0b4e1bce1df830671825f833afe490223db7db4282.
It is a raw ARM64 Image. All54 required live-kernel configuration checks PASS;
config differs from the running kernel only by SND_EXYNOS_USB_AUDIO y->n.
The rebuilt pcm.o references native snd_usb_endpoint_start/set_params, unlike
the disabled native-start path in the running configuration. This establishes
compilation, not hardware success. No kernel module was installed.

Candidate source provenance remains unresolved: available prepared tree commit
73727632c8637ddd5027598e78dc0472e2dd27d7 plus existing sensorhub/regulator changes
and the repository compiler-compatibility transform. The exact recorded source
volume is absent. Candidate is not packaged or approved for flashing.

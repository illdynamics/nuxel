# Test results

Automated: 55 passed, combining tests/hardware/usb-c-audio,
tests/pwnage102000/test_hdmi_audio_routing.py and tests/v086/test_lock_security.py.
These are mocked/software tests, not hardware acceptance. Dedicated coverage
includes stable identities/card renumbering, duplex/playback-only discovery,
USB priority, manual overrides, fallback, exact feedback parsing, restricted
control verbs, call-state guards, stale/ambiguous call rejection, private caller
omission and launcher-token classification.

Live HTTP: authenticated Home status returns Paused/no calls; unlock verb refused;
wrong app identity HTTP403; no token HTTP401. evidence/lock-http-check.json.
Native watcher compiled on target with -Wall -Wextra -Werror. Radio candidate
full link completed build_rc=0 in /root/usbc-radio-candidate; not installed.
Python and JavaScript syntax checks passed. Rootfs shell syntax passed.

Both original owner files fully decoded with ffmpeg, metadata inspected, SHA256
matched after transfer. This does not constitute audible playback verification.
MP3 hardware preflight failed: hw_ptr did not advance. See PHYSICAL_VERIFICATION.md.

Uncovered mandatory tests remain NOT_RUN: physical hotplug, rapid cycles, reboot,
suspend/resume, full duplex, actual call transport/conversion/drift, stale Notes
window/timeout integration, owner/remote DTMF isolation, complete lock escape and
full fresh-rootfs packaging. Do not equate 55 passing software tests with mission
completion.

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

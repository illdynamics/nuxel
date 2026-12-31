# Handset receiver qualification handoff

**2026-12-31** · [R6 physical evidence](docs/ear-r6/physical-qualification.md) · The Fedora 43 candidate was built on the handset. The live speaker override remains in effect. No calls were placed.

2026-12-27 · SM-G975F · beyond2lte rev 26 · offline candidate only

Branch cs/pwn-ear-final started at bd7948c45c2d59e043657b34758a40065c68b234. Implementation 9ae567c99e5523ccf1b2572f54f8dc1bb106ac94. This handoff is a separate documentation commit.

## Changed files

The follow-up to 1520a5235c930ef33128c821811bf95f7905e766 renames this branch’s pwn-cam-final-current-state.md to pwn-ear-final-current-state.md and updates references in pwn-ear-final.md and pwn-ear-final-implementation-plan.md. The unrelated main ledger stays intact. The updated historical prompt omits device unlock and connection details.

- tools/s10plus/s5000ap-05/src/audio_call.c
- tools/s10plus/s5000ap-05/tests/test_audio_call.c
- services/nuxel-s10/bin/nuxel-audio-route.sh
- services/nuxel-sound/nuxel-soundd.py
- services/nuxel-callaudio-bridge/nuxel-callaudio-bridge.py
- tools/s10plus/s5000ap-05/src/radiod.c
- tools/s10plus/s5000ap-05/src/call_manager.c
- tools/s10plus/s5000ap-05/build-radiod.sh
- tools/s10plus/s5000ap-05/tests/test_receiver.sh
- AUDIOGEDDON-EAR.md

## Evidence and implementation

Userspace candidate for beyond2lte. No kernel, DT, boot image or TWRP change required for first qualification. Historical topology is beyond-madera, RDMA1 → SPUS IN1/OUT1 → SIFS1 → UAIF1 → SPKDAT1. Left CS35L40/41-family amp at 0x41 feeds the receiver, right at 0x40 feeds the bottom speaker. Confirm on revision 26 before enabling playback. No speculative register writes or gain boost. The receiver retains 4/789, with a new initial digital level of 20%. The old direct 0 dB override and unused power cycle are removed.

The service publishes an atomic PID and monotonic marker in its existing writable RuntimeDirectory before mixer work. Deploy the new marker consumers together. The multimedia one-shot shares a directory lock with the mixer writer. Both amps mute before profile changes, the opposite amp is isolated, every channel must match readback and only the selected amp unmutes after shared controls pass. Failed writes leave playback gated. Pulse pins the stream, flushes queued playback on explicit changes and invalidates verification on disconnect. Teardown waits for pending opens and resets mic, volume, route and media ownership. Call mute affects uplink. The GNOME relay checks live state. Fixed a broken C comment and invalid sd-bus dictionary call that prevented compilation. The builder now reports compiler failure even with an older binary present. No G.711 dependency was needed in the linked source list.

## Contract for incoming telephony

- Use existing Radio1Control on /nl/nuxel/Radio1Control, interface nl.nuxel.Radio1. Ringing alone must not open the receiver. AnswerCallById(u) chooses the offered leg. After a successful incoming answer the manager starts audio. Hold or rejecting another offer must not reroute the active call. HangupCallById(u) terminates only the selected leg.
- SetAudioRoute(s) accepts earpiece or speaker. Require a single eligible call and true return. Confirm calls=active, audio_route and audio_route_verified=true through GetVoiceStatus before displaying success. A rejected or ambiguous request must never trigger automatic speaker fallback. Refresh after errors and service restarts. Relay the new guarded SetCallVolume(u) → b for 0–100 software attenuation through the authorized UI path if needed. SetMute(b) affects the microphone. Do not change global media volume. Existing deployments may require D-Bus policy and proxy updates for the new method.
- Keep hw:0,13 direct ALSA capture and alsa_output.hw_0_1 pinned playback. Defer media moves while /run/nuxel-radio/call-audio.state names a live owner. Resume the prior media route after teardown. No USB/BT call path is advertised. Test media interruption, jack changes and call waiting. A failed audio server during a call requires a controlled retry or call restart. Seamless mid-call reconnection is unproven.
- Critical unresolved hardware dependency: NSRC0=9 (UAIF1) for receiver feedback conflicts with NSRC0=8 (UAIF0) for WDMA1 mic capture. Speaker and teardown restore UAIF0. Prove simultaneous speech and feedback before acceptance. If silent, trace DAPM, firmware and supported SRC options. Never time-slice the mux or guess gain values.

## Offline verification and build

The full build-radiod.sh source list linked with -O2 -Wall -Wextra -Werror on x86-64 using temporary upstream development headers and host ALSA, Pulse, systemd, SQLite, OpenCORE AMR NB/WB and vo-amrwbenc libraries. Host SHA256 df0db6d38d74fb2d8393107cd784f81c6fe755569bec266992482568e40bf1e9 is diagnostic only. Never install this host binary. Compile natively on ARM64 or with the matched sysroot. Six Python acceptance cases, mocked receiver routing including bad readback, missing controls and lock contention, call service lifecycle, audio duplex/loopback/resampler, shell syntax, Python compilation and diff whitespace passed. ASan/UBSan passed on the host audio test with leak detection disabled because LeakSanitizer cannot run under ptrace here.

~~~sh
python3 -m unittest discover -s tools/telephony/audio-acceptance
cd tools/s10plus/s5000ap-05
bash tests/test_receiver.sh
gcc -Wall -Wextra -Werror -D_GNU_SOURCE -DNUXEL_AMR_STUB -DNUXEL_AUDIO_RESAMPLE_TEST -Isrc tests/test_audio_call.c src/{audio_call,rtp_media,amr_codec}.c -o test_audio_call -pthread -lm
./test_audio_call
gcc -Wall -Wextra -Werror -D_GNU_SOURCE -Isrc tests/test_call_service.c src/{call_service,fmt_call,fmt_tx}.c -o test_call_service
./test_call_service
# Target build in an isolated matching source tree
pkg-config --exists alsa libpulse-simple libsystemd sqlite3 && bash build-radiod.sh && file nuxel-radiod && sha256sum nuxel-radiod
~~~

## First audible test

1. Run common preflight. Compare all installed radio sources to this branch and preserve newer telephony fixes. Require amixer, timeout, flock, pactl and the ALSA, Pulse, systemd, SQLite and AMR development packages for the build. Back up /usr/libexec/nuxel/nuxel-radiod, the actual unit and overrides, /usr/lib/nuxel/nuxel-audio-route.sh, installed soundd and CallAudio bridge. Stage the matching ARM64 binary, earpiece-first unit and updated consumers as one set. Verify unit paths, root access to the private runtime directory and effective default. Keep the existing sandbox. Restart while idle and verify registration before testing.
2. Run these checks at idle, during the call, after each switch and after hangup. Do not publish raw logs.

~~~sh
systemd-analyze verify nuxel-radiod.service nuxel-audio-route.service nuxel-soundd.service
systemctl show -p Environment nuxel-radiod | grep -o 'NUXEL_CALL_DEFAULT_ROUTE=[^ "]*'
cat /proc/asound/card0/id
amixer -c 0 controls | grep -E 'AMP|SPKDAT1|HPOUT|NSRC0|RDMA1|WDMA1'
for id in 642 662 1019 1027 629 627 386 383 384 1031; do amixer -c 0 cget numid=$id; done
amixer -c 0 cget name='ABOX NSRC0'
cat /run/nuxel-radio/call-audio.state
cat /proc/asound/card0/pcm{1p,13c}/sub0/status
pactl list sink-inputs
journalctl -b -u nuxel-radiod --no-pager | grep -E 'audio_route|audio_media|audio_io|audio_alsa' | tail -40
grep -HE 'SPKDAT|UAIF|AMP|SIFS' /sys/kernel/debug/asoc/*/dapm/* 2>/dev/null | head -80
~~~

3. Confirm beyondmadera, control names, ranges and amp mapping first. Disconnect externals, hold phone away from the ear and use confirmed carrier voicemail only. Follow section 8 of pwn-ear-final-implementation-plan.md from repository root. Start the controller before dialing from the named GUI. Require active verified receiver, left on and unmuted, right muted and disabled, HPOUT off, advancing playback, top audible and bottom silent. Stop immediately for loudness, leakage, misrouting or protection faults. For silent output separate decoding, Pulse targeting, RDMA progress and DSP feedback. Confirm intelligible uplink with a consenting peer separately. Test switches, mute, low volume, three sessions, incoming answer/reject, waiting, concurrent media and USB/BT hotplug, service restarts while idle, suspend and coordinated reboot. Verify marker gone after hangup and no stranded streams.

## CLI finisher prompt

Work only on cs/pwn-ear-final after CAMAGEDDON releases the device. Read this handoff, pwn-ear-final-qualification.md and pwn-ear-final-implementation-plan.md. Reconcile installed sources, acquire exclusive ownership, back up, build and verify ARM64, deploy only the matched userspace set and follow the first audible procedure. With explicit owner readiness and verified 1200 voicemail, run the section 8 controller separately for Nuxel Phone and GNOME Calls. Owner presses * for clear isolated receiver audio or # for failure within 30 seconds. Timeout, wrong leg or missing verification fails. Never generate keys or call autonomously. Check NSRC0 duplex, transitions, cleanup, incoming and reboot. Record sanitized outputs and hashes. Repair, retest, push only this branch and update draft PR #132. No flash, merge or release.

## Coordination and rollback

Use an exclusive device window after CAMAGEDDON. This review used main 432526f051b211a0d670d5e04b3ecc59ff437115 and incoming telephony 26709b360bbee65c196f17f22ff9b38a2c4fad6a as references. Neither was merged. Integrate camera #126 first. Preserve camera's kernel builder, capability fragments, DT and nuxel-audio-session.sh. Port only the native UAC opt-in block to that builder after olddefconfig. Preserve the existing main and camera ledgers at pwn-cam-final-current-state.md and use pwn-ear-final-current-state.md for the #132 receiver ledger. Integrate #133's signalling and presentation before #132, then #131. #133 owns the radio proxy, dialer, incoming watcher, lock controls and packaging. Its changed file list had no direct overlap with these new commits. Keep its call-ID semantics. Both audio changes touch services/nuxel-s10/bin/nuxel-audio-route.sh in separate hunks. A local three-way merge and sh -n passed for that file. Retain both the call lock and external sink checks. Validate the integrated tree before deployment. No whole-tree merge was tested.

On the handset, as root with the owner present and no live call, identify the installed units and paths first. Do not copy a partial checkout over newer phone sources. Keep logs local and redact subscriber data.

~~~sh
uname -a
cat /proc/sys/kernel/random/boot_id /proc/asound/cards /proc/asound/pcm
export XDG_RUNTIME_DIR=/run/nuxel-wayland PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native
pactl info
pactl list short sinks
pactl list short sources
pactl list short sink-inputs
wpctl status
systemctl cat nuxel-radiod nuxel-soundd nuxel-audio-route nuxel-usb-audio
systemctl show -p FragmentPath -p DropInPaths -p ExecStart nuxel-radiod nuxel-soundd nuxel-usb-audio
~~~

Back up every confirmed target including units and drop-ins before replacing files. From /, set "$@" to their verified relative paths. Use a fresh private directory and preserve metadata. Record which services were active. Stage files beside their destinations with matching owner, modes and labels. Compare sha256sum to the build, then rename in place. Stop on any mismatch. Run systemctl daemon-reload for unit edits and restart only affected units while idle.

~~~sh
umask 077
backup=$(mktemp -d /var/tmp/nuxel-audio.XXXXXXXX)
test "$#" -gt 0 && tar --xattrs --selinux -C / -cpf "$backup/original.tar" -- "$@" &&
  tar -tf "$backup/original.tar"
alsactl -f "$backup/mixer" store
~~~

On regression, end only the test call, stop affected services, restore with tar --xattrs --selinux -C / -xpf "$backup/original.tar", remove only files newly created by this installation, reload units and restart previously active services. Reapply the known-good route and compare to the saved mixer. Never blindly replay a mixer snapshot after card renumbering. No audio-only TWRP requirement. One coordinated boot image is reasonable only if the current baseline reproduces a transport fault and the reconciled kernel preserves camera, DTB/DTBO, modules, networking and rollback. Verify exact hardware, image format, boot mapping, hashes, backups, battery and recovery access first. Use the owner's established recovery flow with separate approval. Restore the matching known-good boot image and modules on failure. No partition writes are part of this handoff.

Local limits include unavailable ARM64 toolchain and handset, no full patched kernel checkout, and systemd-analyze verify failing before unit parsing with “Failed to setup working directory”. Verify installed units and dependencies on the target. No acoustic, duplex, suspend, reboot or camera coexistence pass is claimed.

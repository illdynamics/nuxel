# Digital USB-C audio qualification handoff

2026-12-27 · SM-G975F · beyond2lte rev 26 · offline candidate only

Branch cs/pwn-usbc-final started at e3b5822f72e0b040b8cb03ed000fb1ba3f0b6b03. Implementation cb408737a55cde755c32f5f895be8f23e15f1992. This handoff is a separate documentation commit.

## Changed files

The follow-up to 715af74df9ce0ddedf3b4be135014b1ae1296506 integrates main’s Bluetooth priority and transition cap in nuxel_audio_outputs.py and adds test_native.py coverage for fallback and preserving explicit zero levels.

- kernel/s10plus/build-kernel.sh
- tools/hardware/usb-c-audio/build-kernel-candidate.sh
- services/nuxel-sound/nuxel-usb-audio
- services/nuxel-sound/nuxel_audio_outputs.py
- tests/hardware/usb-c-audio/test_lock_controls.py
- services/nuxel-s10/bin/nuxel-audio-route.sh
- services/nuxel-bridge/src/api.py
- tests/hardware/usb-c-audio/test_native.py
- AUDIOGEDDON-USBC.md

## Evidence and implementation

Digital USB Audio Class only. The historical Samsung 04e8:a05e card enumerated with zero hw_ptr progress and later EIO. Linux4/android_kernel_samsung_exynos9820 f7194c1d15eded1c2a1a4dc63825b26103435cc0 enables both UAC and Exynos offload in exynos9820-beyond2lte_defconfig. sound/usb/pcm.c excludes configure_endpoint under offload and uses Exynos buffer and interface calls. This supports a controlled A/B experiment. It does not identify the live fault conclusively. Passive analog accessories have no validated path here.

Repaired both syntactically broken builders, removed duplicated build tails and gated host, dual role, gadget and UAC configuration. No new kernel patch, DT change or general PM change. The normal builder retains its patch ordering and parity checks. Static internal PipeWire nodes and WirePlumber remain in place. The helper validates USB IDs, deduplicates per card/PCM/direction, excludes monitors, creates plughw nodes at 48 kHz S16, and requires an explicit microphone source_name preference before moving capture from the former default. It leaves unrelated recordings alone. New USB sessions cap at 20% and check every channel. Previous non-USB fallback is preserved. Media health skips USB and Bluetooth defaults. Radio markers defer policy changes. Amp pause remains best effort on removal. Server auto-routing can precede userspace notification, so privacy timing still needs live testing. The launcher token gate now includes lock-controls and its fixture uses exact leg IDs.

Passed 22 unittest cases and nine standalone Python test functions, including temporary Notes fixtures, authority and cleanup. pytest was unavailable so those functions ran directly. Both builders passed bash -n, the route script passed sh -n, Python compilation and diff whitespace checks passed. Config fixtures tested missing host support, missing/modular UAC and enabled/modular offload. No kernel compilation or actual downstream patch application here.

~~~sh
python3 -m pytest -q tests/hardware/usb-c-audio
bash -n kernel/s10plus/build-kernel.sh
bash -n tools/hardware/usb-c-audio/build-kernel-candidate.sh
# Only in an isolated reconciled build checkout with matching compiler and firmware
NUXEL_USBC_NATIVE=1 bash kernel/s10plus/build-kernel.sh --jobs 4
grep -E 'SND_(EXYNOS_)?USB_AUDIO|USB_(XHCI|DWC3|GADGET)' kernel/s10plus/.build/out/.config
sha256sum kernel/s10plus/.build/out/arch/arm64/boot/Image.gz
~~~

## Physical sequence

1. Run the common preflight. Compare current source, dirty patches, module ABI, camera baseline and live config. Back up /usr/lib/nuxel/nuxel_audio_outputs.py, /usr/libexec/nuxel/nuxel-usb-audio, /usr/lib/nuxel/nuxel-audio-route.sh and /usr/lib/nuxel/nuxel-bridge/api.py after confirming paths. Apply the single namespace change to the matching live bridge. Avoid overwriting a newer bridge or using the broad historical deploy payload. Install policy before helper. Verify nuxel-usb-audio.service, nuxel-soundd.service and nuxel-http-bridge.service. Restart only when idle.
2. With the headset off-ear, identify stable ID and PCM from descriptors. For the historical headset only, confirm the following names before use. Release the USB PCM from Pulse by suspending only the corresponding nodes and verify no other owner with fuser. Resume them even after failure. Choose an owner-approved quiet stereo 48 kHz S16 WAV with low sample amplitude. Direct ALSA bypasses software volume. Keep capture private and discard it.

~~~sh
lsusb -t
cat /proc/asound/card*/usbid /proc/asound/card*/stream*
zcat /proc/config.gz | grep -E 'SND_(EXYNOS_)?USB_AUDIO|USB_(XHCI|DWC3)'
cat /sys/class/usb_role/*/role /sys/class/typec/port*/data_role
journalctl -k -b | grep -Ei 'xhci|dwc3|usb.audio|urb|abox' | tail -100
pactl list short modules
cat /run/nuxel/usb-audio.json
(
set -e
sink=alsa_output.usb-Earphones-0
src=alsa_input.usb-Earphones-0
trap 'pactl suspend-source "$src" 0; pactl suspend-sink "$sink" 0' EXIT
pactl suspend-sink "$sink" 1
pactl suspend-source "$src" 1
timeout 15 aplay -D plughw:Earphones,0 quiet.wav
arecord -D plughw:Earphones,0 -t raw -f S16_LE -r 48000 -c 2 -d 8 >/dev/null &
rec=$!
timeout 15 aplay -D plughw:Earphones,0 quiet.wav
wait "$rec"
)
# In another terminal during playback
watch -n .5 'cat /proc/asound/Earphones/pcm0*/sub0/status /proc/asound/Earphones/stream0'
~~~

3. Expect advancing hw_ptr, nonzero packet rate and no EIO or recurring xruns. If absent, distinguish role or VBUS failure, missing driver, PCM contention, runtime suspend and stalled URBs. Collect device-specific usbmon completion metadata without audio payloads. Compare baseline and native candidate only if justified. A kernel config change requires a rebuild and coordinated boot deployment. If native transport already works, skip flashing.
4. Check single sink/source, verified low volume and mute, Settings selection and microphone opt-in, Amp MP3/WAV progress plus audible stereo, browser/Flatpak, manual Bluetooth, jack, HDMI, two DACs, detach/reconnect, pause before speaker leakage, service restart, suspend, reboot, charging/data/networking and calls. Test with explicit owner consent. Confirm real microphone intelligibility separately. USB media must defer to handheld calls. Radio1 exposes no verified USB duplex route. Do not substitute default Pulse endpoints or route private speech to the media default.

## CLI finisher prompt

Work only on cs/pwn-usbc-final. Read this handoff, pwn-usbc-final-implementation-plan.md and FINAL-EXECUTION-GATES.md. After camera releases the phone, acquire exclusive ownership and follow the common rollback and physical sequence. Diagnose direct ALSA before changing the kernel. No flash without a separate approved recovery window. For each listening attempt run python3 tools/hardware/usb-c-audio/notes-feedback.py prepare UNIQUE and then wait with the same ID as the Notes owner on the handset. Announce playback only after the listener starts. Require a fresh owner yes within 30 seconds. Record no, timeout or stale input as failure. Repair and rerun with a fresh ID. Verify every regression gate, record sanitized evidence and hashes, push only this branch and update draft PR #131. No release or merge.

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

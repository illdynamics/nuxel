# PWN-USBC-FINAL — exact current state (USB-C earphones, not camera)
Snapshot: 2026-12-13; source main 122f48d1cfc6ac2787bf14fdcdfb71334e24bf6f; VERSION v0.9.73-beta. First preparation commit 2eb17abb38a69058ee824d100d88cdca7d8e1ee1. The filename pwn-usbc-final-current-state.md is retained exactly as requested; contents are exclusively USB-C. Coordinate a rename to pwn-usbc-final-current-state.md before merging if another mission uses the same path.

## Scope and evidence levels
Target Samsung Galaxy S10+ SM-G975F beyond2lte Exynos 9820, native Linux, no Android userspace/HAL dependencies. Owner reports USB-C earphones currently plugged in; accessory identity and current kernel must be re-measured. No device SSH, live playback, kernel compilation, flash, reboot or physical verification was performed in this review. Historical documents describe older live state, not the current phone. Distinguish SOURCE_REVIEWED, OFFLINE_TESTED, BUILT, DEPLOYED, LIVE_MEASURED, OWNER_CONFIRMED, FAIL, BLOCKED and NOT_RUN. No automatic PASS from enumeration or playback process exit.

## Branch provenance and reconciliation
Main pinned above. Two pages of refs and open PR list inspected; 25k-path recursive tree was not truncated. Explicitly audio-named refs compared:
- feature/usb-c-audio at f56bd548bcd844e558fd08d2a839b3d945a06b32, same tip as backup/pre-restore-20261202: 11 ahead/464 behind; 74 files in merge-base diff. Main already contains USB helper, soundd policy, candidate fragment, feedback and deployment tooling. Divergent changes are predominantly Amp, PWA/lockscreen, firewall, radio status and stabilization. Do NOT merge wholesale; could resurrect older networking/launcher/radio behavior. Preserved original historical ARCHITECTURE, BASELINE, ROOT_CAUSES, AUDIO_REGRESSION_PROTECTION in docs/hardware/usb-c-audio/history; the historical 3.5 mm R15 prompt is also preserved. Its 2 ahead/683 behind changes were only PROMPT-R15.md. R14 likewise only its speaker prompt. Main already has split MPRIS bus fix; do not graft old visualizer controls/security semantics. Old feature's tests use old AnswerCall/HangupCall API and single fake bus; not blindly imported.
- cs/telephony-audio (0 ahead/443 behind), cs/media-penguin-final-stabilization (0/128), cs/bookplayer-live-audio-finalization (0/129), fix/volume-and-amp (0/318), nuxel/a77-usb-detach-icons-v0.6.6-beta (0/615), cs/perf20-silent-penguin (0/112), cs/mobile-stage06-speaker-endgame (0/33): ancestral, no commits to transplant.
- nuxel/p08-live-userspace-hardware-integration 3 ahead/683 behind, one changed file not matching audio/USB. No other open PR on USB audio in initial list (camera/GNSS/sensors/release only). Not a proof that every unrelated-named historical branch has no relevant line; agent must finish full ref audit locally with git log/pathspec and patch equivalence before final integration.

## Historical facts
Sources: docs/hardware/usb-c-audio/{FINAL_REPORT,PHYSICAL_VERIFICATION,ROOT_CAUSES,ARCHITECTURE,TEST_RESULTS,IMPLEMENTATION,TELEPHONY_AUDIO}.md, archived 2026-12-02 branch documents above.
- Samsung USB C Earphones VID:PID 04e8:a05e, digital UAC duplex, USB host role through CCIC/DWC3/xhci-hcd.10.auto, snd-usb-audio, ALSA stable ID Earphones, plughw:Earphones,0. Card3 was historical only. Playback stereo S16_LE/S24_3LE/S32_LE 48/96 kHz; capture stereo S16_LE 48 kHz. Verify descriptors on current unit.
- Historical internal ALSA cards beyond-madera, abox_vdma, abox_dump. PipeWire 1.4.11, WirePlumber, pipewire-pulse, runtime /run/nuxel-wayland, pulse socket /run/nuxel-wayland/pulse/native. USB sink alsa_output.usb-Earphones-0, source alsa_input.usb-Earphones-0; internal sink alsa_output.hw_0_1 and mic alsa_input.hw_0_13 at that time.
- MP3 preflight: Amp Playing but position zero; ALSA RUNNING, hw_ptr=0, appl_ptr=2560 stationary, USB packet size/rate zero. Later historical direct aplay EIO and PCM closed. This is a kernel transport failure despite correct enumeration and selected sink, not just routing. No owner listening window occurred; WAV/calls/mic/hotplug/reboot not verified.
- Strong source-level hypothesis: CONFIG_SND_EXYNOS_USB_AUDIO=y diverts native endpoint startup through Samsung ABOX offload. Candidate disables this only while retaining CONFIG_SND_USB_AUDIO and controller support. Historical candidate Image SHA256 619f197af0193497cb249b0b4e1bce1df830671825f833afe490223db7db4282 built Image/modules, reported 54 config gates and native snd_usb_endpoint_start/set_params references. That is feasibility evidence, not proof on present firmware or permission to flash.
- Main's older report says exact /Volumes/kernelbuild/src unavailable, candidate prepared tree 73727632c8637ddd5027598e78dc0472e2dd27d7 plus local changes. Divergent Dec 2 report says source resolved at /root/kbuild-clean, claimed 73727632c matches running gf7194c1d15ed and historical authorization. These SHAs differ; require reproducible mapping and current actual build identity, dirty patch set, DT/DTBO, modules, config, compiler and rollback. Later branch commit f52296857b17ce0519d5ffe7eb5b4a260ee5ab4a says kernel restored to gf7194c1d15ed-dirty pre-USB-C; don't assume candidate is now installed. Old boot raw ARM64 Image in v1 Android-format boot container on sda14, rootfs sda31, historical only; verify before any writes. Android-format boot container does not imply Android userspace.
- Historical report: 55 mocked/offline checks passed, watcher compiled -Werror, isolated radio candidate linked but not deployed. Historical matrix 4/23 gates passed (17%); not a current completion estimate.
- Telephony uses native IMS/VoLTE Radio1, not assumed CS. Historical audio_call.c explicitly selected internal Pulse endpoints; tools/hardware/usb-c-audio/telephony-default-endpoints.patch changes two arguments to NULL against a newer installed source, not a full mid-call implementation. Preserve current jitter/drift, call leg IDs and speaker/mute/record behavior. Reconcile current tracked tools/s10plus/s5000ap-05/src/audio_call.c against device/build sources rather than overwrite. No verified USB call audio.

## Source ownership / implementation map
- services/nuxel-sound/nuxel-usb-audio + .service: discovery from card*/usbid, id, PCM dirs; dynamic ALSA module creation, uevent + Pulse subscribe, fallback reconcile 30s/2s retry; microphone prefs and source-output migration; no server restart. Current code assumes fixed user bus UID1000; confirm live. Needs robust multi-interface PCM identity, ownership and missing/invalid prefs behavior, unplug privacy race, duplicate nodes under WirePlumber, capture opt-in, source migration and suspend validation.
- services/nuxel-sound/nuxel_audio_outputs.py + nuxel-soundd.py: authoritative output manager, auto USB > analogue > HDMI then fallback (read actual implementation; legacy docs/audio-output-routing-102000.md describes earlier HDMI-first policy). Manual overrides persist stable IDs. USB cap at transition, default readback, sink input moves, settings status. Review fallback/manual/current target order, volume/mute atomicity and privacy on unexpected remove.
- configs/s10plus/{alsa-ucm,alsa,pipewire,wireplumber,udev}, configs/nuxel/audio/, configs/pipewire and configs/wireplumber: retain internal codec/speaker/3.5 mm/HDMI/Bluetooth settings. Do not copy Pixel analog USB-C UCM.
- kernel/s10plus/configs/nuxel-usbc-native.fragment, kernel/s10plus/build-kernel.sh, tools/hardware/usb-c-audio/build-kernel-candidate.sh: opt-in native transfer experiment. Main builder ignored commented Kconfig unset syntax and accepted one primary fragment; new flag NUXEL_USBC_NATIVE=1 composes experiment with existing GPU/NFC/etc config, verifies native UAC remains enabled and offload absent. Existing build parity checks still run. Do not use standalone USB fragment instead of the primary capability fragment. No default production config changed. Standalone candidate builder also checks resulting config. Need actual source inspect and compile, check branch-specific build wrappers, packaging and raw Image provenance.
- tools/hardware/usb-c-audio/{audio-status.py,collect-diagnostics.sh,verify.sh,deploy.py,rollback.py,notes-feedback.py}: deploy dry-run default, backups and manifest; no flashing. Check current deployed paths, hashes and rootfs install coverage, regenerate stale manifests if needed.
- services/nuxel-incoming-call/incoming-call-watch.c, services/nuxel-bridge/src/lock_controls.py: call interruption/ring worker, restricted Home play/pause/answer/end; Amp MPRIS per-user /run/user/1000/bus, Radio1 compositor /run/nuxel-wayland/bus. Old helper used wrong bus on removal. Do not broaden lock authority or revert modern call ID semantics.
- pwa/nuxel-apps/notes/js/notes.js uses notes/list and notes/save bridge with 1s autosave; services/nuxel-bridge/src/pwa_store.py implements JSON file per note in files_root/Notes, atomic save. Default live expected /home/nuxel/Notes; confirm actual before use. Dedicated attempt note only, never inspect unrelated notes. Local cache or failed autosave isn't confirmation.
- tests/hardware/usb-c-audio/{test_policy,test_feedback,test_authority,test_lock_controls,test_unplug_cleanup}.py and neighboring jack/HDMI suites. New changes not yet executed in this session.

## First preparation commit
1. Exact owned module name match, numeric zero index preserved, correct per-user MPRIS bus for unplug pause; failed or timed-out pause no longer prevents endpoint cleanup. Added tests for those cases.
2. USB route refuses transition if first low-volume setting fails, even when prior sink missing; zero-percent target not treated as missing. Existing policy and protected paths unchanged otherwise. Need test readback, initial server-side auto fallback and stream privacy races; this is not complete.
3. Notes feedback unique bounded ASCII attempt ID, reject nonblank stale note and symlink, result FAIL on 30s timeout with distinct outcome TIMEOUT (not a fabricated no). Updated existing tests. Start listener before announcing listening prompt, so early input can't be lost. UI storage and full integration still need live testing.
4. Opt-in native kernel experiment and archived historical branch-specific evidence; no blind cherry-pick or unrelated rollback.

## Gate matrix (current review)
USB connected OWNER_REPORTED; identity, role, endpoints current NOT_RUN (historical PASS). Native config/transport SOURCE_REVIEWED, historical failure; candidate current NOT_BUILT. Direct ALSA playback/capture/duplex NOT_RUN. System audio, Amp MP3/WAV, browser, Flatpak, background, channel balance and privacy NOT_RUN. Auto output/input transition/manual restore/hotplug/suspend/reboot NOT_RUN. Headset microphone and buttons NOT_RUN. Telephony downlink/uplink, call route switching and regression NOT_RUN. Existing internal speaker/jack/HDMI/BT, connectivity, boot, lockscreen and rootfs release regression NOT_RUN. No physical completion claim.

See pwn-usbc-final-implementation-plan.md for executable agent instructions and acceptance criteria.

## USBAGEDDON R2 offline update (2026-12-27)

Branch cs/pwn-usbc-final. See USBAGEDDON-R2-OFFLINE-EXTERMINATOR.md for the full
ledger. Summary of newly verified offline facts:
- Real ARM64 compilation performed in an isolated checkout of the pinned
  Samsung 4.14.253 source (f7194c1d15ed) with the full Nuxel patch series and
  CAM v4l2 driver staged, using aarch64-linux-gnu-gcc 15.2.0.
- Baseline kernel (SND_EXYNOS_USB_AUDIO=y) built: Image/Image.gz/dtbs/modules,
  EXIT=0; Image sha256 df7f700e... .
- Native-UAC candidate (SND_USB_AUDIO=y, offload disabled) built from the same
  source/env: EXIT=0; Image sha256 c502e057...; System.map has 0
  exynos_usb_audio symbols (baseline 15) and keeps snd_usb_endpoint_start +
  configure_endpoint; `scripts/diffconfig` shows the ONLY difference is
  SND_EXYNOS_USB_AUDIO y -> n; dtbs identical; release
  4.14.253-g73727632c863-dirty matches the handset.
- Source finding: under offload, start_endpoints() is compiled out of
  snd_usb_pcm_prepare and the playback trigger never starts URBs; disabling the
  offload restores configure_endpoint + URB submission.
- Offline USB regression now 48 tests (was 31). Added route-script HDMI
  deferral fix (external_media_sink covers alsa_output.nuxel_hdmi).
- No handset access; physical reproduction/flash/audible gates remain PENDING.

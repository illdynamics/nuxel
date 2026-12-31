# OPERATION USBAGEDDON R3 — execution ledger (in progress)

Mission start: 2026-12-29 (Europe/Amsterdam). Branch `cs/pwn-usbc-final`.
Handset: Samsung Galaxy S10+ SM-G975F beyond2lte, already in TWRP at start.
SSH target `ssh nux` -> 10.11.12.99 over ZeroTier.

## Artifact / baseline discovery

- Current installed boot (sda14) pulled via TWRP to
  `~/x/nuxel-recovery/beyond2lte/usbc-r3/rollback-installed-boot-20261229.img`
  size 57671680, sha256 `a9697b31c8feb7110eec4882ea50fdf434dc851379db13d6f116ede7d229d4ad`.
- That hash is byte-identical to the camera mission's verified
  `~/x/nuxel-recovery/beyond2lte/m22b-r9d/20261229T093146Z/boot-r9d-native-verified.img`
  (kernel sha256 `b82f4a96077c4656c18c24aa6090e5f9a54147add786cfc3bb4e9ce56f1a190a`,
  release `4.14.253-g73727632c863-dirty`, build `#2 SMP PREEMPT Tue Dec 29 11:34:37 CET 2026`).
- That build was compiled with the camera builder which already disables
  `CONFIG_SND_EXYNOS_USB_AUDIO`; the camera r9d config parity record and the
  pre-r9 live config confirm `# CONFIG_SND_EXYNOS_USB_AUDIO is not set`.
- No reflash performed: the validated camera-kernel + native-UAC image was
  already installed and verified (`r9d-native-boot-verification.txt` PASS).
- Rollback copy retained on host and pushed to `/tmp/rollback-usbc-r3-boot.img`
  on the handset (hash verified there).

## Handset boot

- Rebooted TWRP -> Nuxel with `adb reboot`. Boot ID `a9ebfd7c-...`.
- `uname -a`: `4.14.253-g73727632c863-dirty #2 SMP PREEMPT Tue Dec 29 11:34:37 CET 2026`.
- `/proc/config.gz`: `CONFIG_SND_USB_AUDIO=y`, `# CONFIG_SND_EXYNOS_USB_AUDIO
  is not set`, `CONFIG_USB_XHCI_HCD=y`, `CONFIG_USB_DWC3_DUAL_ROLE=y`.
- Kernel `snd-usb-audio` probe on card3: `snd_card_new: card3`, `UAC VERSION 0`.

## ZeroTier SSH independence

- `ssh nux` -> user root, hostname 10.11.12.99, key ~/.ssh/wicked_wqn_id_rsa.
- Phone addresses: wlan0 192.168.178.167/24 (Wi-Fi, connected to Nuxel Ziggo5501109),
  ztly5zthnf 10.11.12.99/24, usb0 10.100.10.1/24 (unmanaged).
- Incoming sshd sessions: 10.11.12.88 -> 10.11.12.99:22 over ztly5zthnf.
- Default route: via 192.168.178.1 dev wlan0. ZeroTier network 0cccb752f72ecf52 OK,
  direct peer path 35.208.49.147/32166. ZeroTier underlay is Wi-Fi, not USB.
- NetworkManager active; Wi-Fi connected.

## Userspace deployment (targeted, rollback-backed)

Backup: `/var/backups/nuxel/usbc-r3-20261229T191343Z` on handset.
Deployed (branch cs/pwn-usbc-final):
- `/usr/lib/nuxel/nuxel_audio_outputs.py` sha256 790dd907d8168590... (USB safe-volume,
  readback confirmation, call deferral, zero-volume preservation, stable IDs).
- `/usr/libexec/nuxel/nuxel-usb-audio` sha256 26029e80c0ab4b53... (per-PCM matching,
  module cleanup readback, call deferral, unplug Amp pause).
- `/usr/lib/nuxel/nuxel-audio-route.sh` sha256 1fb0c247e839c3ae... (USB/HDMI/BT
  external_media_sink deferral so the speaker route never steals USB).
Not overwritten: newer camera/telephony bridge api.py, lock_controls.py, soundd,
service units (verified already containing USB output verbs).
Routing mode set to `automatic` via `/run/nuxel/soundd.sock` set-routing.

## Pre-handoff safety

- No active media; only soundd persistent cue stream (kept alive with silence).
- Speaker fallback sink `alsa_output.hw_0_1` lowered to 5%.
- USB policy caps newly connected USB sink at min(prior volume, 20%) and verifies
  readback; on failure mutes and refuses.
- Monitor armed: `/root/usbc-monitor.sh` -> `/root/usbc-r3-monitor.log` (bounded).

## Live plug event (already connected at 20:15:59 CET)

- Card3 usbid `04e8:a05e` (Samsung USB C Earphones), xHCI `xhci-hcd.10.auto-1`
  full speed. ALSA sink `alsa_output.usb-Earphones-0` + source
  `alsa_input.usb-Earphones-0` created by nuxel-usb-audio.
- Auto routing: default sink switched from `alsa_output.hw_0_1` to
  `alsa_output.usb-Earphones-0` within ~2 s, at inherited safe volume 5%.
- Native transport: pcm0p sub0 RUNNING, negotiated S16_LE 2ch 48000 Hz,
  packet 288, endpoint 3 OUT (SYNC); `hw_ptr` and `appl_ptr` advance at 48 kHz
  (603168 -> 4,375,824 frames); xHCI IRQ advancing ~190/s; no USB audio errors.
- Historical failure (hw_ptr stuck 0, USB packet rate 0, EIO) NOT reproduced.
- CAUTION: owner pressed volume buttons (nuxel-button-manager) during window,
  raising USB sink to 80%. Mitigated: sink set back to 3% and MUTED.

## Gate status so far

- Kernel build: PASS (existing verified camera+native-UAC build reused).
- TWRP flash: NOT_NEEDED (already installed identical verified image; rollback kept).
- Boot: PASS.
- ZeroTier SSH: PASS (independent of USB).
- Native UAC enumeration: PASS.
- Native PCM transport: PASS.
- Automatic USB-C output selection (Auto): PASS (first cycle).
- Safe volume: PARTIAL — policy working; owner button interaction raised level,
  re-muted at 3%; awaiting controlled Amp test.
- Amp MP3/WAV, owner audible confirmation, hotplug cycles, mic/duplex,
  telephony, suspend/reboot persistence, regressions: PENDING.
- Offline tests: 48 passed (tests/hardware/usb-c-audio).

## Next action

Owner interaction: confirm earphones are OUTSIDE ears, then run Nuxel Amp
(MP3 + WAV) at 1-5% software volume with sink unmuted; require owner "yes".

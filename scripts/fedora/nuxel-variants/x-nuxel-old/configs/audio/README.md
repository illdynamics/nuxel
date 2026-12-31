# Nuxel Audio Configuration

Configuration assets for the Nuxel phone OS audio stack targeting the
Google Pixel 10 Pro XL (mustang) **Cirrus Logic CS42L43** audio codec and
**CS35L45** (x2, stereo) speaker amplifiers.

## Layout

```
configs/audio/
├── ucm2/                         ALSA Use Case Manager profiles
│   └── CS42L43/
│       ├── CS42L43.conf          UCM2 card manifest (Syntax 6)
│       ├── HiFi.conf             Default HiFi profile (speaker/headset)
│       └── VoiceCall.conf        Call-routing profile
├── pipewire/
│   └── pipewire.conf.d/
│       └── 20-nuxel-cs42l43.conf PipeWire backend/device preference
└── wireplumber/
    └── wireplumber.conf.d/
        └── 20-nuxel-cs42l43.conf WirePlumber default policy priority
```

## Status

> ⚠️ **Hardware bring-up pending.** These are *initial, syntactically valid*
> stub profiles that define the intended control surface and device naming
> for the CS42L43 (headset/codec) and CS35L45 (speaker amp) parts. They DO
> NOT claim working audio. Full verification requires a physical mustang
> device, signed vendor DSP firmware (`cs42l43/cs35l45` .bin files), and
> on-device ALSA/UCM tuning once the codecs probe correctly.

The mixer control names referenced here follow the mainline Linux driver
interface for these parts. Actual control names / presence must be verified
against a booted device with `amixer -c <card> controls` before the profiles
are relied on for routing.

## Install

Copy (or symlink, via the build/rootfs stage) into the target rootfs:

```sh
# ALSA UCM — install the card manifest and use-case profiles into the
# ALSA UCM search path
install -d /usr/share/alsa/ucm2/CS42L43
install -m 0644 ucm2/CS42L43/CS42L43.conf      /usr/share/alsa/ucm2/CS42L43/
install -m 0644 ucm2/CS42L43/HiFi.conf         /usr/share/alsa/ucm2/CS42L43/
install -m 0644 ucm2/CS42L43/VoiceCall.conf    /usr/share/alsa/ucm2/CS42L43/

# PipeWire config drop
install -d /etc/pipewire/pipewire.conf.d
install -m 0644 pipewire/pipewire.conf.d/20-nuxel-cs42l43.conf \
    /etc/pipewire/pipewire.conf.d/

# WirePlumber policy drop
install -d /etc/wireplumber/wireplumber.conf.d
install -m 0644 wireplumber/wireplumber.conf.d/20-nuxel-cs42l43.conf \
    /etc/wireplumber/wireplumber.conf.d/
```

## Notes

- The UCM card directory name (`CS42L43`) is the default ALSA card name
  emitted by the `cs42l43` codec driver. If the mustang DTS / machine driver
  names the card differently on hardware, rename the directory to match the
  actual `snd_ctl_card_info` `id` reported by `cat /proc/asound/cards`.
- The Pixel's modem call path (voice call routing) is modeled in
  `VoiceCall.conf` as an initial route; real call audio depends on
  ModemManager/ADSP linkage, which is out of scope for the config assets
  present here.

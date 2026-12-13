# HW-USBC-AUDIO-01 baseline (Phase 00, refreshed)

Baseline date 2026-12-02, branch `feature/usb-c-audio`, base commit `ccccd2a`
(main), HEAD `c06d648` ("fix(home): register Nuxel Amp in launcher registry").
VERSION v0.9.7-beta. Working tree clean apart from owner untracked media/scratch.

## Live target

- SSH root@10.11.12.99 (key ~/.ssh/wicked_wqn_id_rsa).
- Hostname spam `WIN-CLIENT`, real board `Samsung BEYOND2LTE EUR OPEN 26`
  (Exynos 9820, SM-G975F). Kernel `4.14.253-gf7194c1d15ed-dirty`.
- Rootfs on UFS `/dev/sda31` (`userdata`, ext4, 110.9 GiB). Boot container on
  `/dev/sda14` (`boot`, 57,671,680 bytes), a v1 Android boot image with
  `nuxel-s10plus` name, page_size 2048, load addrs
  kernel=0x10008000 ramdisk=0x11000000 tags=0x10000100, header_version=1.
- Boot chain: S-Boot -> boot.img (raw arm64 Image + LZMA initramfs) on UFS `boot`
  partition; no appended DTB in boot.img (DTBO idx 9 supplies overlays).

## Audio stack

PipeWire 1.4.11 + WirePlumber + pipewire-pulse, owned by
`nuxel-audio-session.service`, runtime dir `/run/nuxel-wayland`. `wpctl`/`pw-cli`
require `XDG_RUNTIME_DIR=/run/nuxel-wayland`. ALSA cards:
0 beyond-madera (internal codec), 1 abox_vdma, 2 abox_dump, 3 Earphones
(Samsung USB C Earphones, USB-Audio duplex, `plughw:Earphones,0`).

## USB-C accessory

Type A digital USB Audio Class: Samsung USB C Earphones, vid/pid 04e8:a05e,
`snd-usb-audio`, stable ALSA id `Earphones`, duplex (playback + capture), full
speed on `usb-xhci-hcd.10.auto-1`. Enumerates correctly.

## Kernel config (running)

`CONFIG_SND_USB_AUDIO=y`, `CONFIG_SND_PCM=y`, `CONFIG_USB_XHCI_HCD=y`,
`CONFIG_USB_DWC3=y`, `CONFIG_USB_DWC3_DUAL_ROLE=y`,
`CONFIG_SND_EXYNOS_USB_AUDIO=y` (the offload stall root cause).

## Blocking defect

Direct ALSA playback to `plughw:Earphones,0` returns EIO on first write;
`/proc/asound/card3/pcm0p/sub0/status` stays `closed`. Samsung's
`CONFIG_SND_EXYNOS_USB_AUDIO` path bypasses native `snd_usb_endpoint_start` in
favour of ABOX offload, which never drives the isochronous endpoint.

## Prior state

Userspace routing (soundd USB priority, event helper, lockscreen controls,
incoming-call watcher, diagnostics) is implemented and deployed; physical
acceptance was BLOCKED solely on the kernel transfer path. Candidate kernel
built at `/root/usbc-kernel-candidate` with `CONFIG_SND_EXYNOS_USB_AUDIO` unset.

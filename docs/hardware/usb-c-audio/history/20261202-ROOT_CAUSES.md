# Root causes (verified)

| # | Cause | Evidence | Correction |
|---|---|---|---|
| 1 | `CONFIG_SND_EXYNOS_USB_AUDIO=y` routes Samsung USB-C earphones through ABOX offload, which never calls native `snd_usb_endpoint_start` | `aplay -D plughw:Earphones,0` -> `write error: Input/output error`; `/proc/asound/card3/pcm0p/sub0/status` stays `closed` | Rebuild kernel with `CONFIG_SND_EXYNOS_USB_AUDIO` unset; keep `CONFIG_SND_USB_AUDIO=y` |
| 2 | Default sink remained `alsa_output.hw_0_1` (internal speaker) | `wpctl status` shows `*` on speaker, USB sink at 0.20 | Set USB headset default when present (sources already default to USB mic) |
| 3 | Telephony uses fixed internal Pulse endpoints | `ROOT_CAUSES` prior report; default media sink change does not move call audio | Patch telephony default endpoints to server default (candidate) |
| 4 | Prior blocker was provenance/flash authorization | FINAL_REPORT:BLOCKED | Source resolved at `/root/kbuild-clean` commit `73727632c` (matches running 4.14.253-gf7194c1d15ed); owner authorized live deploy |

## Resolution order

1. Deploy corrected kernel (root cause #1) — unblocks all physical gates.
2. Confirm ALSA pointer advances on `plughw:Earphones,0` (PCM RUNNING, nonzero
   hw_ptr).
3. Fix default sink policy (#2) so USB is authoritative default.
4. Wire telephony (#3) and verify call downlink/uplink.

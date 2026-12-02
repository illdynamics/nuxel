# HW-USBC-AUDIO-01 baseline

Baseline before implementation, 2026-12-02. Original branch main, commit
ccccd2a3cab1c7270c3040efbf99fe398a55200c, VERSION v0.9.7-beta.
Feature branch: feature/usb-c-audio. Tracked tree initially clean; owner untracked
files (including music and work/) preserved. See evidence/worktree-before.txt.

Live target root@10.11.12.99: aarch64, Samsung beyond-madera,
4.14.253-gf7194c1d15ed-dirty. USB headset already connected.
CONFIG_SND_USB_AUDIO=y, SND_PCM=y, USB_XHCI_HCD=y, USB_XHCI_PLATFORM=y,
USB_DWC3=y, USB_DWC3_DUAL_ROLE=y, USB_DWC3_EXYNOS=y.
No kernel correction currently justified.

PipeWire 1.4.11 with WirePlumber and pipewire-pulse, owned by
nuxel-audio-session.service at /run/nuxel-wayland. Existing nuxel-usb-audio
helper discovers USB ALSA endpoints. Soundd owns output policy.
Initial default sink alsa_output.hw_0_1; default source
alsa_input.usb-Earphones-0. USB sink present but suspended at 100% volume;
internal sink running at 50%. No playback acceptance has occurred.

Amp 0.2.0 is installed Python GTK4/GStreamer playbin3 with MPRIS, no fixed
sink. Its optional call adapter requires a boolean property not provided by
Radio1. Notes is the existing autosaving PWA backed by individual JSON notes.
Only a new dedicated test note may be observed.

Follow-up: the initial statement about kernel changes above predates PCM
progress testing. The later offload finding is documented in HARDWARE_DETECTION.md
and ROOT_CAUSES.md; kernel support exists but its native transfer path is disabled.

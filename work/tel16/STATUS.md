# Receiver investigation — 2026-12-01

No listening round has passed. Do not release, commit, or claim success yet.

User requires 1200 calls, `*` pass / `#` fail, three ordered rounds:
receiver audibility; speaker smoothness; receiver smoothness. Then persistence,
v0.9.6-beta documentation/version, cs/telephony-audio PR merge, trigger main
release build without monitoring it.

## Verified sources

- Phone SSH root@10.11.12.99 (also nuxel-s10), session bus
  unix:path=/run/nuxel-wayland/bus, nl.nuxel.Radio1 /nl/nuxel/Radio1.
- Original firmware is **../packs**, not ./packs.
- Extracted Samsung vendor.img using simg2img, debugfs into this directory.
- stock-mixer_paths.xml dev-handset: Left PCM Source ASP, Left Boost Enable
  Disabled, Left AMP Enable on. Left ASP TX1 ASPRX1, TX2 VMON, TX3/4 Zero.
- Live DT: RECEIVER = Left AMP SPK = 11-0041; SPEAKER = Right AMP SPK =
  11-0040. tel14's HPOUT1 theory was wrong. HPOUT2 is headphones.
- Receiver firmware and bin match extracted stock SHA256 exactly.
- Existing work/radio/src/audio_call.c already routes via left/right gates,
  shared RDMA1/SIFS1/UAIF1. It is not the obsolete HPOUT1 version.
- Local working tree has MANY pre-existing unrelated changes/deletions;
  current branch fix/lockscreen-pattern-and-pin. Do not indiscriminately add.

## Trials (all failed with #, except call 13 ended before feedback)

Calls 6–15, live journal event dialer_dtmf_pressed. Tried stock receiver boost
Disabled and gain 10; receiver RX1 slot switched 0 to 1 (restored 0);
DSP PCM source (restored ASP); full PLL relock; explicit DSP->ASP transition;
PLL reference LRCLK 48k (restored SCLK 1.536MHz 0x370); disable noise gates
(restored 0x6808=0x3f26, 0x12004/8=0x10206); restart audio session.
Receiver was enabled/unmuted and bottom speaker disabled during trials.
User sometimes toggles speaker to check it, then returns to earpiece.

Attempted receiver digital return capture UAIF1 -> NSRC3 -> WDMA4 hw:0,16:
arecord failed EIO, no samples, so **no conclusion** about receiver input.
Restored NSRC3 RESERVED and WDMA4_EN Off.

Stock gain file differs from Lineage: gain-media-handset Left gain=4,
digital volume=761. Existing daemon forcibly writes both amps digital 0dB.
Current gain returned to 12 when general route script ran.

Runtime raw clock writes differ from driver cache: raw PLL 0x370 and SP_RATE
0x1b; cache PLL 0x510 and SP_RATE 0x01000028. Existing route script does raw
clock patch. Receiver raw source 0x4c00=8 for ASP. During DSP trial raw source
was 0 although mixer selected DSP. Do not call mixer state proof of audibility.

## Latest state (00:58 CET)

Reboot succeeded after manually satisfying pending ABOX firmware sysfs loads
(calliope_sram.bin and _2.bin) from /lib/firmware. A persistent boot fix remains
necessary: keepawake had blocked waiting for firmware requested before rootfs.
Current boot 5ec93f74-0d98-41fe-98cc-c4931fe2938f.

User explicitly reports an earlier diagnostic tone DID play from top earpiece.
Do not conclude hardware failure from the IMON measurements. Latest candidate
was 1000 Hz, volume 0.1, stereo 48 kHz pulsesink, receiver boost enabled/gain4,
NSRC0 UAIF1 and WDMA1 stereo capture, TX1 VMON/TX2 IMON. Captures stored here.

Call5 with that feedback path active failed #. Changed work/radio/src/audio_call.c
to explicit stereo playback (duplicate mono samples), built successfully with
/root/tel16-build-radiod.sh using /root/nx-radio-build/src and deployed atomically.
Backup /root/tel16-radiod-before-stereo. Restarted radiod; IMS registered again.
Call1 after restart with stereo failed # twice. No rounds passed.

Replayed exact receiver tone after hanging up; first capture busy, second capture
worked /tmp/tel16-repeat-tone.wav. Async user question pending whether top/bottom/
silent. Raw receiver global1 power0x3121 ASP source8 RXslot0 TXVMON/IMON;
bottom global0 power0x20. Restored NSRC0 UAIF0, left TX1ASPRX1 TX2VMON,
left boost disabled. No call active. Await user tone identification, continue.
Latest listener session91226 watches DTMF since /tmp/tel16-round-start.

IMPORTANT /root/build_radiod.sh is DIFFERENT older nx-radio-full build; do not
use it. It was inadvertently run but its output /tmp/nuxel-radiod-new was never
deployed. Local work/build_radiod.sh copied to /root/tel16-build-radiod.sh is right.
No version/release changes or git commits yet.

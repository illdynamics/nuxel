# tel15 — earpiece (receiver) definitive findings

## Ground truth (verified live 2026-12-01)

### Device tree (DECISIVE)
/proc/device-tree/sound/samsung,routing:
  RECEIVER  -> Left AMP SPK     (earpiece = Left CS35L40)
  SPEAKER   -> Right AMP SPK    (loudspeaker = Right CS35L40)
  HEADPHONE -> HPOUT2L/HPOUT2R  (3.5mm jack)

DT overlay labels:
  cs35l40@40 = "cs35l40-bot" (bottom loudspeaker)  + cirrus,right-channel-amp
  cs35l40@41 = "cs35l40-rcv" (receiver/earpiece)

### DAPM mapping (verified via dmesg main_amp_event)
  "Left AMP Enable Switch"  -> cs35l41 11-0041 (0x41 = rcv = RECEIVER)
  "Right AMP Enable Switch" -> cs35l41 11-0040 (0x40 = bot = SPEAKER)
  Left AMP SPK  -> out "static" "RECEIVER"
  Right AMP SPK -> out "static" "SPEAKER"

### CONCLUSION on prior tel13/tel14
BOTH tel13 (HPOUT2) and tel14 (HPOUT1) used the WRONG path.  The earpiece is
the LEFT CS35L40 amp, NOT HPOUT1 or HPOUT2.  HPOUT1/2 are line-out/headphone.
The current route_apply Left/Right amp model is CORRECT.

## Verified state (during live earpiece call to 1200)
- route_apply correctly gates: Left(rcv) Enable=on, Right(bot) Enable=off
- Right Main AMP: Off  (speaker powers down — confirmed DAPM)
- Left(rcv): PWR_CTRL1(GLOBAL_EN)=0x1, PWR_CTRL2(SPK_CTL)=0x21 (SPK_EN bit0 set)
- Left Digital PCM Volume=817(0dB), Left AMP PCM Gain=12, unmuted
- Both amps DSP1 firmware: Protection(9), booted=Y running=Y
- Register diff receiver vs speaker:
    0x2014 PWR_CTRL1: rcv=0x1 (GLOBAL_EN), bot=0x0
    0x2240:           rcv=0x1, bot=0x0   (receiver-mode flag, set by DSP fw)
    0x2248:           rcv=0x0, bot=0x2   (class-D mode, set by DSP fw)
    0x4820 SP slot:   rcv=0x100 (RX2=1), bot=0x1 (RX1=1)

## REMAINING PROBLEM
Everything software-level is correct, yet the receiver (Left/rcv amp) is not
audibly driven while the speaker (Right/bot) is.  The routing+gating is
CONFIRMED correct; the receiver amp is fully enabled (GLOBAL_EN=1, SPK_EN=1,
0dB, unmuted, active playback stream) but silent.

## Next hypotheses to test (iterative, owner-supervised)
1. Receiver class-D needs DSP1 (PCM Source=DSP) routing, not ASP direct.
2. Receiver needs higher analog gain (Left AMP PCM Gain > 12).
3. Receiver class-D mode register 0x2248 must match a driving config.
4. Physical receiver wiring differs from DT (unlikely; DT is authoritative).

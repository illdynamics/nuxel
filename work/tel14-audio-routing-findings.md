# Telephony audio routing findings (earpiece vs speaker)

## Ground truth (verified live on 10.11.12.99, 2026-11-30)

Two physical sound transducers on the S10+:
- LOUDSPEAKER: dual CS35L41 external amps, I2C 0x40 ("Left AMP") + 0x41 ("Right AMP"),
  fed from ABOX RDMA1 -> SPUS -> SIFS1 -> UAIF1 -> SPKDAT1 -> HPOUT1L "NG SPKDAT1L".
- EARPIECE (receiver): CS47L92 internal HPOUT1L/R (OUT1L/OUT1R), fed from
  ABOX RDMA1 -> SPUS OUT1 -> SIFS0 -> UAIF0 -> codec AIF1RX1 -> "HPOUT1L Input 1" (item 20 = AIF1RX1).

NOT the earpiece:
- HPOUT2L/R -> "HEADPHONE" widget = 3.5mm jack (verified via DAPM widget).
- CS35L41 "Left/Right AMP SPK" are BOTH loudspeakers (verified via DAPM widget
  "Left Main AMP out static Left AMP SPK" / "Right Main AMP out static Right AMP SPK").

## Control numids (verified live)
- 451  HPOUT1L NG SPKDAT1L Switch   (BOOLEAN)  speaker crossbar
- 445  HPOUT1L NG HPOUT1L Switch    (BOOLEAN)  earpiece crossbar
- 386  SPKDAT1 Digital Switch       (BOOLEAN, 2ch)
- 1031 ABOX RDMA1_EN                (ENUM Off/On)
- ABOX SPKAMP_EN                    (ENUM Off/On) speaker amp gate
- ABOX SPUS IN0/IN1 = RDMA(0)
- ABOX SPUS OUT0/OUT1 items: 0=SIFS1, 1=SIFS0, 2=SIFS2 ...
- ABOX SIFS0/SIFS1 = SPUS OUT0..11
- ABOX UAIF0 SPK / UAIF1 SPK: item 0 RESERVED, 1 SIFS0, 2 SIFS1 ...
- HPOUT1L Input 1: item 20 = AIF1RX1 (earpiece feed), currently values=0 (None)
- HPOUT1L NG HPOUT1L Switch currently = on
- HPOUT1L NG SPKDAT1L Switch currently = off

## Current speaker chain (working)
RDMA1 -> SPUS IN1=RDMA -> SPUS OUT1=SIFS1 -> SIFS1=SPUS OUT1 -> UAIF1 SPK=SIFS1 -> CS35L41

## Correct earpiece chain
RDMA1 -> SPUS IN1=RDMA -> SPUS OUT1=SIFS0 -> SIFS0=SPUS OUT1 -> UAIF0 SPK=SIFS0
     -> codec AIF1 Playback (ABOX UAIF0 Playback) -> AIF1RX1 -> HPOUT1L Input1=20
     -> HPOUT1L NG HPOUT1L=on -> HPOUT1L -> OUT1L -> receiver

## Bug in current (tel14) code
route_apply() treats "earpiece" as "mute the Right CS35L41 amp, unmute Left CS35L41",
but BOTH CS35L41 amps are loudspeakers.  Muting one still plays the call on the
other loudspeaker.  This is exactly the owner's report: "speaker and earpiece are
same, playing audio over speaker both."

## Fix
Rewrite route_apply() to switch the ABOX SPUS/SIFS/UAIF output between the
speaker (SIFS1/UAIF1/SPKAMP) and the receiver (SIFS0/UAIF0/AIF1/HPOUT1), and
gate SPKAMP_EN + per-amp mutes so only the selected transducer sounds.

## Round 2 findings (after deploying HPOUT1 routing + ABOX Audio Mode=IN_CALL)

All mixer controls and DAPM widgets now verify On during an active 1200 earpiece call:
- ABOX Audio Mode=IN_CALL(2), SPUS OUT1=SIFS0(1), SPUS IN1=RDMA(0)
- SIFS0 OUT=on, UAIF0 SPK=SIFS0(1), UAIF0 Rate=48000/16/2, UAIF0 Switch=on
- SPKAMP_EN=0, SPKDAT1 Digital=off, HPOUT1 Digital=on,on
- HPOUT1L Input1=20(AIF1RX1), HPOUT1R Input1=20, both volumes=48
- HPOUT1L NG HPOUT1L(445)=on, HPOUT1R NG HPOUT1R(446)=on
- HPOUT1L NG SPKDAT1L(451)=off
- DAPM: RDMA1->UAIF0 (earpiece BE), AIF1 Playback=On, AIF1RX1=On,
  HPOUT1L=On, OUT1L=On, OUT1R=On, ABOX UAIF0 Playback=On
- nuxel-call sink input (1ch mono) connected, uncorked, 100% volume

Yet owner still reports no audible earpiece audio (# pressed 4 times).

Remaining hypotheses to test next:
1. The receiver transducer may need a separate "receiver mode"/low-power
   register write (CS47L92 has receiver vs line-out modes).
2. RDMA1 FE flips back to UAIF1 (speaker) after ~12s (observed), which would
   cut earpiece audio.  Cause not yet isolated (nuxel-soundd pw-cat stream?).
3. HPOUT1 may not be the physical earpiece; OUT1 wiring needs DT confirmation.

# Nuxel 3.5 mm Headphone Jack — Codec Routing

## Headphone route (media, verified)
```
amixer -c beyondmadera
  HPOUT2 Digital Switch = off,off        # first, avoid pop
  ABOX UAIF1 SPK = RESERVED              # speaker UAIF1 off
  ABOX SPKAMP_EN = Off                   # speaker amps off
  ABOX UAIF0 Rate = 48000 / Width 16 / Channel 2
  HPOUT2 Digital Volume = 80,80          # -24 dB conservative
  HPOUT2L Input 1 = AIF1RX1
  HPOUT2R Input 1 = AIF1RX2
  ABOX UAIF0 SPK = SIFS1                 # route SIFS1 -> UAIF0 -> HPOUT
  HPOUT2 Digital Switch = on,on          # last, enable
```
DAPM result: `HEADPHONE: On (HPOUT2L/R)`, `SPEAKER: Off`, `RECEIVER: Off`.

## Speaker route (restore on unplug)
```
  HPOUT2 Digital Switch = off,off
  HPOUT2L/R Input 1 = None
  ABOX UAIF0 SPK = RESERVED
  ABOX UAIF1 SPK = SIFS1
  ABOX SPKAMP_EN = On
```
The full speaker DSP/amplifier set is owned by `nuxel-audio-route.sh`.

## Internal microphone (unchanged by jack)
- `alsa_input.hw_0_13` (WDMA1) is the internal microphone.
- DAPM `DMIC1`/`DMIC2` are the internal mics; `HEADSETMIC` (IN1BL/MICBIAS2A)
  stays Off for mic-free headphones.

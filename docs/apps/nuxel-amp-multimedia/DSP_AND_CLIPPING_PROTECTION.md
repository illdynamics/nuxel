# DSP and clipping protection

Signal chain (all inside the `amp-dsp` GstBin, float through gain/limiter):

```
decoded media (any format)
   -> audioconvert (F32LE interleaved)
   -> EQ (equalizer-nbands 10) + panorama
   -> volume "boost" (1.0..2.0, extended range only)
   -> audiodynamic soft-knee limiter (mode=compressor, ratio=20, threshold=0.85)
   -> audioconvert (negotiate with sink)
   -> tee -> queue -> audio sink
```

- F32 intermediate processing preserves headroom; there is no integer overflow
  in the gain/limiter region.
- Soft-knee + high ratio acts as a red-limited peak limiter; gain reduction is
  smooth (no hard clip, no stereo-image shift, no look-ahead but ~constant
  20x ratio keeps overshoot small).
- At 0..100% the `boost` gain is exactly 1.0 and the limiter threshold is above
  full-scale music, so normal playback is effectively transparent (no permanent
  compression pump at normal levels).
- The `audiodynamic` element was confirmed present on-device (gst-plugins-good
  1.26.11) before it was added.
- Digital clipping acceptance: no uncontrolled clip; output ceiling ~0.85 FS
  (-1.4 dBFS).  Analogue THD was NOT measured (no measurement hardware); the
  owner must confirm clean listening at a comfortable increased level.

## Offline validation target (not yet run on device)
tests/apps/nuxel-amp-multimedia/ covers volume mapping and consent; a full-scale
offline PCM/true-peak DSP measurement requires a synthetic-WAV harness and is
documented as NOT_RUN pending owner equipment.

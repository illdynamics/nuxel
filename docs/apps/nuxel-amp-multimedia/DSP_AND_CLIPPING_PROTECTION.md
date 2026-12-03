# DSP and clipping protection

## Shipped chain (Nuxel Amp, GStreamer 1.26 on the handset)
```
audioconvert → volume(EQ pre, existing) → equalizer-nbands → audiopanorama
→ volume(BOOST, 1.0..2.0, volume-transition) → audioecho(2 ms look-ahead, dry=1/wet=0)
→ audiodynamic(mode=LIMITER, ratio 20, threshold 0.89 ≈ −1 dBFS) → spectrum
→ tee → queue → playbin sink
```
- At ≤100% the boost element is exactly 1.0 and the limiter is transparent.
- The `audiodynamic` stage is **sample-peak**, not true-peak; not advertised
  otherwise. `audioecho` gives a 2 ms delay so the limiter responds ahead.
- Removed: the old `audiodynamic mode=0` (expander) that previous notes called a
  limiter; the redundant always-1.0 `postboost`/`boostmatrix`/`gain_trim`.

## Offline-verified reference limiter (`nuxelamp/limiter.py`, `LimiterCore`)
- Stereo-linked, 2 ms look-ahead (96 frames @48k), 5 ms attack / 120 ms release,
  smoothed safety clamp, −1 dBFS (0.8913) ceiling, NaN/inf sanitised.
- Measurements (tests/apps/nuxel-amp-multimedia/test_limiter_dsp.py):
  full-scale boosted sine → peak **0.891250938** (= ceiling exactly);
  isolated transient → ceiling; quiet −1 dBFS sine → 0 limited frames;
  latency 96 frames; L/R ratio preserved.
- The **native GstBase element wrapper was shelved**: it segfaulted in this
  GStreamer build in a plain pipeline (evidence kept). The native chain uses
  stock elements above.

## Not verified
No analogue THD, no true-peak meter, and the device PCM tap under playbin3 was
silent (see FINAL_REPORT). No claim of distortion-free 200% for every recording.

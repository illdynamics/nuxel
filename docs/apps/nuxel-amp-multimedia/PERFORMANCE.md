# Performance and power efficiency

- Lockscreen visualization renders only while the lock screen is visible,
  display-on, and Amp is playing (bounded `active()` guard).  Frame polls at
  110ms while visible; 1500ms fallback otherwise.  Lease expires after 1.2s with
  no requests.  No rendering while display-off or QS closed.
- Shared PCM analysis uses one appsink tap (F32 mono 48k, drop-when-behind) and
  the pure-python 24-band FFT (`PCMAnalyzer`).  No duplicate decode; no mic capture.
- Volume path: `wpctl`/`pactl` only on actual change; no per-frame subprocess.
  The boost limiter is in-GStreamer (no fork-per-buffer).
- Screen-off efficiency: the player requests only the SUSPEND inhibitor, never
  IDLE/LOCK; the media card and lockscreen canvas are not kept alive by timers
  when hidden.
- CPU measurement before/after was NOT performed on-device with instrumentation
  (requires a controlled soak under owner supervision); documented as NOT_RUN.

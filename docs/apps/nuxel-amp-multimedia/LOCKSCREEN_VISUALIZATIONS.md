# Lockscreen visualizations

## Modes (compact, lockscreen)
- Spectrum (classic segmented cyan bars)
- Oscilloscope (waveform)
- Off

The full 14 Studio presets remain selectable inside Nuxel Amp; the lockscreen
uses the compact, low-CPU renderer driven by the shared 24-band FFT + 128-sample
waveform.

## Enablement
- Amp MENU -> Options -> "Lock-screen visualizer (Nuxel OS patch)" (opt-in).
- Default off; persists in `~/.local/share/nuxel-amp/state.json` as
  `lock_visual_enabled`.

## Behavior
- Appears automatically when Amp has an active session, device is locked, display
  on, and the preset is not "Off".
- Settles/stops on pause; resumes on play.
- No rendering while display-off; resumes on wake without restarting playback.
- The card is placed below the clock (`.lockscreen-meta`), does NOT overlap the
  PIN/pattern/emergency controls, and does not consume an unlock gesture.

## Verified (programmatic)
- MPRIS `org.nuxel.Amp.Visualizer1.GetFrame` returned `available=True`, 24 levels,
  128 waveform samples while playing the supplied MP3 (live device).
- `lock_controls.frame` returns the validated payload to the bridge.
- Physical "owner sees the visuals on a locked screen" confirmation is PENDING
  (needs the 30-second owner feedback window).

# Lockscreen media control + visualizer integration

The lock overlay (`#lockscreen`) contains a `#lockscreen-controls` group that is
rendered only while genuinely locked. It exposes an explicit verb allowlist:

- `status` — playback state, metadata (title/artist/album), spectrum levels, calls.
- `play`, `pause` — locked playback control.
- `answer`, `hangup` — in-call control (single active incoming call only).
- `set-visualization` — enable/disable the read-only spectrum data stream.

Security: the widget never exposes launch, URI, filesystem, settings or unlock
operations. Calls and lock authentication remain untouched. Metadata is treated
as text only (never rendered as HTML) and spectrum is bounded to 24 floats.

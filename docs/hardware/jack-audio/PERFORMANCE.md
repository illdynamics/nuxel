# Nuxel 3.5 mm Headphone Jack — Performance

## No new polling
- Jack detection reuses the existing 2 s reconcile interval plus uevent wake.
- No busy loop, no repeated codec reconfiguration (CodecRoute is idempotent).

## Resource notes
- `CodecRoute.apply()` is no-op when the target route already applied.
- uevent listener wakes on extcon/jack markers only.
- No second audio server, daemon, or session manager introduced.
- Measurement targets (latency, CPU, wakeups) not physically measured yet; not
  invented.

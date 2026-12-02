# Nuxel Amp v0.2.0 build report

Compared both supplied recommendation documents and all four SVG schematic references.
Recovered 17,579 local-header entries from the old Nuxel archive (central directory
missing; final large boot artifact truncated). The full source cannot be audited
from this copy. Verified recovered documents: docs/app-store.md,
docs/audio-output-routing-102000.md, NUXEL-TELEPHONY-AUDIO-SMOOTHNESS.md and
docs/secure-data/BASELINE.md. Nuxel soundd owns output policy. The player does
not change that policy or write hardware state.

## Verification
- 11/11 Python model/call-state/FTS migration and capacity tests passed.
- 20,000 distinct synthetic tracks indexed, queried and deduplicated.
- All Python source parsed with ast.
- RPM archive generated with existing portable builder; separate extraction check below.
- No GTK4 introspection, Rust, rpmbuild or physical device available.

## Alignment
Implemented in source: GTK4, custom responsive stacked/pane layout, seven-segment
clock, virtualized playlist, SQLite FTS5, incremental tag scan, event-driven
configurable call-state observer, manual cancellation of resume, runtime codec
diagnostics and inactive display timer suppression. Existing GStreamer DSP,
MPRIS and playlist functions retained. All are native code bindings, not a PWA.

Partial: Python remains in place of requested Rust; no Rust binary. Actual
Nuxel call-state service contract could not be verified and is not preconfigured.
Spectrum messages/rendering stop while inactive, but internal analysis may continue.
No CPU/battery/startup timing claimed. Native manifest is a draft, not signed.
Flatpak is a follow-up plan. No runtime, DNF or screenshot verification performed.
No radio streaming, album artwork cache, filesystem watcher, detachable windows,
interchangeable skins, or supplied startup voiceover implemented.

Independent libarchive RPM extraction verified all 24 payload entries byte-for-byte against the build inputs.

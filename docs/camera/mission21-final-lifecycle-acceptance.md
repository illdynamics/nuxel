# Mission 21 — final accelerated lifecycle acceptance

Status: pending exclusive handset qualification.

Historical evidence retained in the accelerated pipeline and 60 FPS
investigation documents: 20 direct start/stop cycles, 10 forced consumer
reconnect cycles, five-sensor smoke and a 60-second full-rate rear-ultrawide
direct run. These results precede the final-finisher buffer correction.

Current source corrections awaiting deployment: MemFd fallback RAW ownership,
EGL fence retirement after context binding, and integrity worker join before
RAW map teardown. Teardown now finishes submitted GPU work and destroys
remaining fences on the owning EGL context before releasing RAW imports. It
unmaps the actual exported buffer length. The idle V4L2 recycle path cannot
reuse the old RAW DMA-BUF exports and EGL imports after REQBUFS; the candidate
exits that generation for the provider's bounded restart instead of rendering
stale storage. Seamless accelerated idle reacquisition remains BLOCKED until
fresh export/import renewal and physical consumer tests pass.

Application close/reopen, recording cycles, 20 directed lens edges, ten idle
reacquisitions, five 60-second streams, 600-second sustained load and privacy
regression are pending on the updated artifact. No revised-scope PASS is
claimed.

## Second-pass gate review

| Gate | State | Evidence still needed |
| --- | --- | --- |
| 01 GPU acceleration | PASS (historical artifact) | New build parity |
| 02 Native RAW export | PASS (historical artifact) | New build parity |
| 03 RAW CPU-copy elimination | PASS (historical artifact) | New build counters |
| 04 Rear-wide application 60 FPS | BLOCKED | Graphical consumer progression and idle recycle |
| 05 GTK acceleration | PENDING | Visible preview, copies, photo, recording |
| 06 PWA acceleration | PENDING | Visible preview, bridge copies, photo, recording |
| 07 Snapshot negotiation | PENDING | Actual negotiated buffer type and graphical result |
| 08 Five sensors | PENDING | Five 60-second updated-artifact streams |
| 09 Application lifecycle | PENDING | Close/reopen and reconnect cycles |
| 10 Recording lifecycle | PENDING | Ten record cycles and resource audit |
| 11 Lens switching | PENDING | Twenty directed edges |
| 12 Idle STREAMOFF | BLOCKED | Export/import renewal and ten reacquisitions |
| 13 Sustained performance | PENDING | 600-second load and metrics |
| 14 Privacy and ownership | PENDING | Revocation and resource audit on new artifact |
| 15 CPU/MemFd fallback | PENDING | Live regression after source correction |
| 16 Durable parity | PENDING | Build, install, hashes and source parity |
| 17 Regression tests | PENDING | C build and live ownership tests |
| 18 Scope transfer | PASS | Transfers recorded in mission brief and plan |

Revised scope verdict: `MISSION_21_BLOCKED`. Original broader contract:
`MISSION_21_IMPLEMENTATION_COMPLETE_PENDING_FINAL_QUALIFICATION` remains
historical, pending the transferred missions. `MISSION_22_READY=NO` until
the idle RAW import lifecycle and application starvation are qualified.

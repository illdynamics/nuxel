# Receiver finishing and inbound integration gates

**2026-12-31** · [R6 physical evidence](docs/ear-r6/physical-qualification.md) · The ARM64 build, idle preflight and private file restore rehearsal passed. Matched ARM64 userspace is live; both GUI verdicts, network duplex and persistence remain open.

Status: R4 ARM64 candidate deployed; no physical PASS implied. PR #132 remains draft.

## Preflight
- Fetch main and inspect divergence; reconcile conflicts without dropping receiver changes or unrelated working device fixes. Preserve local changes. Inspect build-radiod.sh and build.sh; pcm_codec.c is present but not listed in their explicit source lists. Determine whether it is an unused unrelated addition or a required dependency before changing build inputs. Do not introduce IMS changes for this receiver mission.
- Build native radiod and run audio_call and call-service tests plus the Python audio acceptance tests. Record exact candidate commit and binary hashes. Snapshot installed binaries, units, mixer state and rollback commands. Acquire exclusive device/audio ownership; coordinate with camera/GNSS/fingerprint agents.

## Qualification matrix (all pending until measured)
| Gate | Required evidence |
|---|---|
| Receiver isolation | Low-volume real call, upper receiver audible, bottom speaker silent; mixer readback and owner confirmation |
| Full duplex | Remote party confirms intelligible microphone while receiver active; inspect NSRC0 contention and capture/playback counters |
| Switching | Receiver -> speaker -> receiver, mute/unmute and volume, no stale UI state or unintended simultaneous output |
| Nuxel Phone | GUI-originated 1200 call, existing local acceptance controller, explicit owner * within 30 seconds; # or timeout fails |
| GNOME Calls | Independent GUI-originated 1200 call with same criteria; compatibility only, no requirement to retain app in final product |
| Inbound handoff | Incoming call ringing does not preemptively unmute receiver; on answer select receiver by default, verified route published to UI; hangup/reject restore idle audio |
| Persistence | Controlled reboot after coordinating other agents, repeat receiver and microphone checks, verify installed unit defaults |
| Regression | Media, loudspeaker, existing call paths and available headset routes remain at baseline; document untested hardware |

## Route contract
Native radiod owns route state; bridge and frontends reflect confirmed state rather than optimistic requests. Route failure must be visible and must not silently activate the loudspeaker. Serialize route changes and call teardown. Never use raw maximum receiver gain or unverified amplifier writes. No Android userspace dependencies.

## Flash policy
Userspace first. Only consider kernel/DT changes when reproducible evidence demonstrates a missing or defective kernel interface. Before any flash verify device identity, image/partition mapping, battery, backup and recovery path; coordinate exclusive access. No flash solely for persistence testing.

## Completion
Record actual results, logs, owner acoustic verdict and remaining blockers in the existing ledger. Commit and push verified changes to this branch. Do not merge PR #132 or trigger a release before qualification. Inbound signalling fixes belong to their own mission; share the verified audio contract and repeat the inbound matrix there if inbound signalling is not yet functional.

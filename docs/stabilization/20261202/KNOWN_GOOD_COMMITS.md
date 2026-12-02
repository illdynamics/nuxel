# Recovery candidates and provenance

These are historical candidates, not newly physically verified revisions. Inspected all-branch history for 2026-12-01 00:00 CET through 2026-12-02 12:00 CET, plus reflog and relevant blame. Do not revert whole files or the repository.

| Component | Candidate/reference | Introducing commit evidence | Finding / proposed recovery |
|---|---|---|---|
| Authentication | 8a863049 morning UI | 8a8e5bbb introduced PIN-on-unanswered-status in November | Use neutral pending method and authoritative persisted mode; startup delay still needs measurement |
| Edge FX | 8914cb07, 8a863049 | Not established | Current source and deployed JS match; morning implementation remains present; investigate event and compositor visibility |
| Phone | December 1 working period, exact revision unproven | 9f464543 added org.nuxel.Dialer frontend identity | Trace registry/launch alias mismatch; preserve native validation |
| Mobile icon | 08f5e001 and 82ba17dd | Not established | Canonical model mobile=unknown while mobile_data=true; repair provider mapping after tracing source |
| Wi-Fi icon | 82ba17dd | Not established | Actual signal exists; appearance requires physical check |
| Hotspot persistence | 1cfe1736, c4de7fcc, c279aa5f, 2e58d941 | Not established | Boot NO_UPLINK; live helper contains changes absent from repository; preserve them |
| Firewall | 4705305a, 812e53bb, f31d332b, f5229685 are recent repair attempts, not known-good proof | 4705305a added non-atomic delete-before-load path | Atomic scoped replacement and rollback required; kernel NAT blocker prevents mandatory architecture |
| Amp lockscreen | 0a90b4a1 session-bus repair, 8cc47a4b widget | 8cc47a4b visibility predicate ignores auth state | Gate visibility, interaction and rendering on initial lockscreen plus display state |
| Jack audio | 63aede16 and owner baseline | No new regression established | Preserve deployed audio; require fresh listening test |

Merged/squashed histories and deployment drift prevent assigning a single regression commit to every issue. Repository history alone is insufficient to identify the runtime transition that exposed older defects.

## Continuation causality

No entire historical file was restored. Exact Phone registry mismatch and media/auth state defects were patched locally. The December 1–2 filtered history was inspected; several defects predate that period, so recent firewall work is not assigned causality for them. The 4705305a loader change introduced separate table deletes before replacement. Read-only Radio1 status forwarding and parsing repairs address independently reproduced runtime failures. See FINAL_REPORT.md for verified actions and unresolved candidates.

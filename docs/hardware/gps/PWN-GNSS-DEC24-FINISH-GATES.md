# December 24 GNSS continuation gates

Reviewed branch checkpoint a7e24881. E28 script exists, but its final physical outcome is not established by the script or current-state document. Recover device-local e28-out.log and evidence before any new experiment. Do not replay E28 blindly.

## First blocker

E27 script evidence describes SETUP reporting current=1, IDLE returning 0x8000 GPS BB not responding, and RESET potentially clearing the receiver object. Treat the latter as a hypothesis to confirm against matched firmware control flow. A bridge restart is not proof of fresh receiver state. Receipt ACK, peer byte counts and uncorrelated RPC-4 are not baseband acceptance.

## Offline audit before another trial

- Compare actual vendor startup branch selection, endpoint routing, object construction and power/clock prerequisites against the matched device artifacts. Do not assume either raw BRI blob is valid on the current MCU-facing endpoint.
- Audit E28's CONFIG_GET, SW_UPLOAD and AIDING payloads against the exact dispatcher contracts; Add records are not interchangeable with arbitrary upload payloads. Do not transmit unverified memory writes or upload records.
- E15's 8-second windows are shorter than the observed 20–25-second delayed assertion. Use isolated generations and passive observation exceeding the known failure latency; record delayed errors before attributing success.
- E28 sensors_streaming checks nonzero values, not freshness or both sensors. Require independently timestamped fresh accelerometer AND gyroscope samples and verify movement when feasible.
- Keep separate packet, reliable, MEIF and inner sequence state; distinguish provisional reports from terminal state. Verify capture provenance before interpreting any peer traffic.
- Review raw diagnostic paths for production exclusion, explicit authorization, bounds and single-owner serialization. Preserve local owner work.

## Acceptance order

1. Recover E28 result, reconcile deployed hashes and restore healthy shared ownership.
2. Recover first missing baseband event and exact vendor prerequisites in hardware-denied harness; execute one bounded evidence-supported trial. Stop traffic and recover on assertion, sensor loss or reset.
3. Genuine baseband response and confirmed operational state; receiver configuration and acquisition acceptance.
4. Genuine satellite IDs, tracking, C/N0, measurement epochs and navigation data; outdoor standalone fix with network positioning and assistance disabled. No replay or fabricated fix.
5. Native provider/GeoClue/Flatpak, Nuxel Maps, GNOME Maps, Weather, independent supported source controls, GPS tile and permission revocation. Test real foreground clients, stale-result rejection and shared leases.
6. Acquisition-load stability, suspend/resume, controlled reboot, packaging and regression tests. No Android userspace dependencies. Preserve other hardware functions.

No new physical results or test execution are claimed by this document. No boot flash unless a proven built-in kernel/DT blocker requires it and a verified rollback is available. Keep PR draft until acceptance; reconcile main without overwriting local work. Do not publish private coordinates, credentials or proprietary binaries.

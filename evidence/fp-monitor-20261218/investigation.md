# Recognition monitoring investigation — 2026-12-18

Branch: cs/pwn-finger-breakthrough. Existing enrollment and credential untouched.

The user reports a terminal Settings error around 16:23 CET. finger3-run.log confirms the previous direct recognition-status request received HTTP 403. Process absence was not evidence of no interaction.

Read-only phone journal inspection found FINGERPRINT command 1 and Gatekeeper version messages at 16:22:54–56, followed by FINGERPRINT command 12 returning 0 at 16:22:56. No identify-init reply or reliable throttle duration was recovered by the targeted filter. These records alone do not prove physical acquisition or a match. See historical-sanitized.txt.

The HTTP service imports fingerprint_provider and invokes it locally for fingerprint RPCs; the separate D-Bus service is not the executor of that RPC path. Both services started after the installed Python source timestamps (15:46:41); a stale import is not established by this evidence.

Confirmed UI defect: deployed Settings line 1003 only renders r.error and drops diagnostic detail. Local correction adds a numeric allowlisted diagnostic object through native backend, provider and UI. Arbitrary native stdout is not rendered.

Local observability draft: private append-only fsynced metadata file, generated operation IDs, timestamps, authorization/init/acquisition/completion stages, numeric exit code and allowlisted reply words. recognition-status includes operation ID and timestamps. Authentication and app identity gates are unchanged. This draft does not yet record the initial pre-credential button click, has no monitor runner, and is not deployed. Further hardening needed for unexpected exceptions, restart recovery, retention and telemetry-write failures before live use.

Validation: 54 targeted Python tests passed; Settings Node behavioral suite passed, including diagnostic rendering and rejection of arbitrary detail. Offline regression confirms a terminal operation completed between polls persists in the event file after provider destruction.

One authorized screenshot via /usr/lib/nuxel/nuxel-screenshot succeeded at approximately 16:29 CET. It showed the Settings launcher card, not the fingerprint result. Continuous monitoring and credential-entry capture suppression are not verified. The user's historical screenshot was not attached in this conversation or located in the scoped repository search.

No new authentication attempted, no service restarted, no deployment, no production unlock enabled. No cooldown duration established. Next physical attempt remains blocked pending completed observability, verified Settings transitions and recognition-readiness diagnosis.

16:51 CET follow-up: deployed fingerprint_events.py, fingerprint_provider.py,
native_tee_backend.py and Settings JS after 13 focused Python tests and the Node
UI suite passed. Device Python compilation passed. All four SHA256 hashes match
local sources; nuxel-bridge and nuxel-http-bridge restarted and report active.
Backups: /var/lib/nuxel/fp-monitor-backup-20261218 (new events module had no
previous installed version). Exception completion, fail-closed submission when
telemetry fails, and conservative restart stop-state recovery added. History is
append-only, without automatic deletion. Initial pre-credential click telemetry,
credential-safe continuous runner and live event-path verification remain unfinished.
Screenshot helper succeeded at 16:51 and showed the home launcher, not Settings.
No authorization, authentication, enrollment, cooldown reset or unlock enablement
was performed. Recognition readiness and actual in-process event execution remain
unverified; active services and matching disk files alone do not prove these.

Final continuation: corrected restart recovery so a durable matched completion
permits future recognition; failed/ambiguous operations remain stopped. Click
and monitor-probe observations do not replace recovered security state. Added
pre-credential Verify click telemetry via the existing protected recognition-status
RPC. Deployed the three changed files with backups in
/var/lib/nuxel/fp-monitor-backup-final; both bridges active. 15 focused Python
tests and Settings behavioral suite pass. Added metadata-only live-monitor.py;
o screenshots or credential reads. Offline completed-between-polls replay and
credential exclusion passed. Actual HTTP backend, authenticated using the
supported launcher-bound nuxel-settings identity, accepted monitor_probe; the
running monitor observed its durable event. No authentication was submitted.
Live status: enrolled=true, ready=true, unlock_supported=false, recognition
inactive and not stopped. Runtime service active. Storage window was closed;
opened the existing bounded owner-storage-window.sh workflow (600 seconds),
without credential verification. Awaiting owner's actual Settings page confirmation.
No supported independent cooldown query found in inspected backend/runtime code;
remaining duration unknown. Added events module to explicit a43 packaging list;
canonical live installer maps all bridge src files. Full qualification remains pending.

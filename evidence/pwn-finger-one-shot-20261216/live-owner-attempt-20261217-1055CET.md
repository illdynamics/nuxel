# Owner-authorized attempt — 2026-12-17 10:55 CET

Resumed local a3c0ad8a on cs/pwn-finger-breakthrough. No regression tests, deployment, bridge restart, credential reset, counter edits, or reboot performed.

Runtime and bridge active with NRestarts=0; their current start timestamps were approximately 00:29 CET, after yesterday's attempt. Initial authenticated Settings recognition-status was idle, active=false, stopped=false. That process-local state does not establish natural throttle clearance.

Explicitly authorized 600-second storage window opened under nuxel-fp-owner-window-20261217.service, with independent ExecStopPost cleanup and RuntimeMaxSec=610. Admission marker removal scheduled after 150 seconds to reserve time for the configured operation bounds. Owner invited to privately enter the existing credential once, with 120 seconds to act. Read-only monitor remained connected. Agent submitted no credential.

At 10:55:43 status showed authorization active. At 10:55:46 it showed stopped=true, active=false, stage=gatekeeper_verification_failed, detail=gk_verify failed result=0xffff0000 origin=4.

Kernel secure-world messages for the invocation:

```
[37620.947727] SW> gatekeeper [ERR] (gk_check_throttle:79) timeout-diff = 47428550
[37620.947747] SW> gatekeeper [ERR] (gk_ver_curr_pwd:87) throttle remaining_time = 47428550
```

Authentication did not succeed. Throttling is confirmed; approximately 13h 10m 28.55s reported remaining at the attempt. This does not establish credential correctness, natural counter clearance, or whether a new cooldown was created. Do not project a reliable wall-clock expiry from this result. The discrepancy with yesterday's reported duration remains unresolved.

No additional attempt. No fingerprint recognition. Window stopped; host EFS and runtime bind independently confirmed ro,nosuid,nodev,noexec. Marker absent; no gk-tool/fp-tool process observed. Admission timer stopped. Runtime and bridge remain active with zero automatic restarts.

Credential handle remains 58 bytes, mode 0600, mtime 2026-12-15 02:08:40 CET. Enrollment marker remains 274 bytes, mode 0600, mtime 2026-12-15 03:59:43 CET. These metadata checks are preservation evidence, not a byte-for-byte integrity proof.

Do not clear the stopped guard, restart services, or reboot to permit another attempt. Production unlocking remains unqualified: checkpoint security_provider.unlock_biometric returns secure_provider_unavailable. No production enablement or lockscreen/reboot acceptance performed.

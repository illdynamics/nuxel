# OPERATION WoNQ — ONE-SHOT AUTHORIZATION FAILURE RECOVERY

Resume immediately in `~/x/nuxel-pwn-finger-final` on branch `cs/pwn-finger-breakthrough`, PR #134.

The owner just physically opened Settings → Security → Fingerprint → Verify finger, entered his existing credential privately, and received:

"Recognition stopped: authorization_failed. No authentication was granted. Do not retry."

The previously enrolled fingerprint remains visible.

## IMMEDIATE PRIORITY

Determine precisely whether the credential verification reached Samsung Gatekeeper or was rejected by a Nuxel prerequisite before reaching Secure World.

DO NOT perform another authentication attempt.

DO NOT assume the credential is incorrect.

## 1. Investigate the existing failed operation

Inspect the existing sanitized logs and current runtime state without issuing any new authentication commands.

Establish:

- Exact timestamp of the failed recognition operation.
- Whether the owner-storage authorization window was active at that timestamp.
- Whether the backend returned `owner_storage_window_closed`.
- Whether challenge preparation succeeded.
- Whether the Gatekeeper verification process was actually invoked.
- Whether Secure World returned an authentication result.
- Whether a genuine renewed throttle was reported.
- Whether any protected-storage mutation occurred.
- Whether the existing credential handle and enrollment remain preserved.

Distinguish confirmed evidence from assumptions. Missing logs do not prove that an authentication attempt did not occur.

## 2. Investigate the generic error mapping

JC Denton inspected the current feature branch and identified that `native_tee_backend.py` and `fingerprint_provider.py` collapse multiple distinct authorization failures into `authorization_failed`.

In particular, `owner_storage_window_closed` can be returned before Gatekeeper verification is invoked.

Inspect this error propagation and correct the implementation so the Settings UI reports the precise sanitized underlying failure.

Add offline regression tests for distinct prerequisite failures, secure-world failures, throttling and ambiguous responses.

Never expose credentials, tokens or biometric data.

## 3. Preserve security

Do not:

- Retry the credential.
- Guess alternative credentials.
- Reset the Gatekeeper credential.
- Delete the existing fingerprint.
- Modify failure counters.
- Manipulate clocks.
- Bypass the cooldown.
- Clear a security guard merely to permit another attempt.
- Modify protected authentication records.
- Fabricate successful authorization.

Preserve PIN and pattern fallback, nuxel-permd, trusted storage and all existing security controls.

## 4. Resolve recoverable implementation defects

If the operation failed before reaching Gatekeeper, fix the confirmed prerequisite or implementation defect using the legitimate supported workflow.

Review the existing storage-window lifecycle and its cleanup guarantees.

Ensure the UI cannot invite the owner to submit a credential when the necessary authorization prerequisites are unavailable.

Perform all necessary offline tests without consuming a live authentication attempt.

If Gatekeeper actually rejected the credential, preserve its state and investigate legitimate credential recovery options instead of guessing.

## 5. Report before another physical attempt

Report:

- Did the credential reach Gatekeeper? YES / NO / UNKNOWN.
- Exact underlying error.
- Was an authentication attempt consumed?
- Was another cooldown triggered?
- Is the existing enrollment preserved?
- Was an implementation defect identified?
- What has been corrected?
- Is another legitimate physical attempt justified?

Only after the cause has been established and the prerequisites are genuinely satisfied may the owner explicitly authorize another attempt.

Continue towards genuine fingerprint recognition and secure lockscreen integration after successful legitimate authorization.

Do not restart the entire project. Do not flash TWRP. Do not re-enroll the fingerprint.

**DARK FORCE WoNQ — FIND THE ACTUAL ERROR, NOT ANOTHER 24-HOUR COOLDOWN.**

the fallback pin and GATEKE one are both 3838 (dont worry we change it later when all is confirmed working)
please connect to nuxel over SSH over zerotier via ssh root@10.11.12.99 using key ~wicked/.ssh/wicked_wqn_id_rsa
ignore the fact the host might look like windows thats spoofing.

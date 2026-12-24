# Enrollment lifecycle + Done button fix — live verification (2026-12-15)

Target: SM-G975F beyond2lte / QBT2000 / TEEGris 3.1.0.0 via ZeroTier SSH
`root@10.11.12.99`. Worktree `cs/pwn-finger-breakthrough`, no commit/version bump.

## 1. Live evidence before the fix (02:54 CET session)

- Secure-World trace: `FINGERPRINT commandId 12 (Control pre-enroll) -> 2
  (Enroll_Init) -> 3 (Enroll_Do) -> 4 (Enroll_Final)` at 02:54:13–16, clean
  session close. -> a genuine secure-world enrollment sequence ran.
- The 02:54:13 storage write went ONLY to the GATEKE store
  (`/mnt/vendor/efs/tee/srt/...-474154454b45/2147483648/547fd956`) — no
  FINGERPRINT (FINGE) template file exists in EFS; the TA's store is internal.
- UI reported "Enrollment complete / 100%" (from the driver's genuine
  ENROLL_SUCCESS) but then Cancel called `fingerprint cancel` -> `BAuth_Cancel`
  and rewrote the screen to "Enrollment cancelled. Nothing was enrolled."
  -> completion was being discarded/misrepresented by the Cancel path.
- `fingerprint status` hardcoded `enrolled: false`, so Settings stayed stale.
- Layout: the old Cancel button sat at y≈622 (inside the sensor oval, which is
  centred at 88% of viewport height, top edge at 78%).

## 2. Fixes

- Provider (`fingerprint_provider.py`):
  - explicit terminal states (`succeeded/failed/cancelled/timed_out`); a
    late/duplicate event can never rewrite a terminal job;
  - `cancel()` after a completed job is a no-op (`already_completed: true`,
    `cancelled: false`) and issues NO `BAuth_Cancel`;
  - `start_enrollment` guards; `_mark_enrolled()` writes a verified status
    marker **only** after a genuine `ENROLL_SUCCESS` (no template data);
  - `status()` reports `enrolled`/`enrolled_at`/`enrollment_record_verified`
    from that secure-world-derived marker (only while the backend is ready);
  - non-unlocking diagnostic `test(unlock=False)` via the TA; `unlock=True` is
    always refused (production unlock stays disabled).
- Security provider (`security_provider.py`): `biometric_status()` overlays the
  fingerprint provider's authoritative enrolled flag.
- Settings frontend (`pwange45000-settings.js`, `index.html`, `settings.css`):
  - explicit state machine (authorizing → starting_sensor → awaiting_touch →
    acquiring → reposition → finalizing → complete | cancelled | failed |
    timed_out);
  - after completion: Cancel hidden, prominent **Done** button; Back/Escape and
    Done all route to `fpCloseCompleted()` (never the cancel RPC);
  - stale poll responses / late callbacks dropped; timeout path honest;
  - footer reserves the bottom 24dvh so Done/Cancel sit ABOVE the sensor oval;
    success badge + 100% progress; scanner guide fades after completion.
- PWA cache version bumped (`mobile-endgame-offline-4-settings-fp-enroll-done`)
  and asset query-busters updated.

## 3. Live verification after deploy (03:07–03:10 CET)

- Bridge restarted on the new provider; Settings/Home reloaded (SW cache v4).
- 03:08:25–28 + 03:09:38 CET physical enrollments with the new backend: the
  verified marker was written
  (`/var/lib/nuxel/security/fingerprint-enrolled-state.json`, source
  `secure_world_enroll_success`, job `2-d50ccdd4dfcd7f3600912306`).
- **Done button verified live**: touch trace `id=fp-enroll-done` at (188,455)
  — above the sensor oval — closed the overlay with no cancel RPC; Settings
  showed `enrolled: true` and the success line.
- Persistence: bridge restart + Settings reopen still show `enrolled: true`
  (`Re-enroll fingerprint`), `provider.ready=true`, `unlock_supported=false`.
- Invariants: EFS still rw (enrollment window open), `biometric-unlock.json`
  enabled:false, PIN/pattern fallback intact, gatekeeper handle (58B) intact.

## 4. Open item — non-unlocking recognition

`bauth_identify_init` currently returns TA `status2=0x33` (bad params): the
vendor `BAuth_Identify_Init` (libbauthtzcommon.so) also carries a 69-byte
`hw_auth_token_t` at TCI 0x64518 plus user/set_id fields at 0x64110/0x64114 —
our identify wrapper only passes a challenge/empty payload. A genuine
non-unlocking recognition needs that contract (same Gatekeeper-token
authorization as enrollment). Not fabricated: the recognition path returns a
truthful negative until then.

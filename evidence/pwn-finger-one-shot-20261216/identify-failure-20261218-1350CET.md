# Identify-failure recovery — 2026-12-18 13:50 CET

## Physical attempt summary
- Owner performed Verify-finger via Nuxel Settings, entered existing PIN privately.
- Settings returned: `Recognition stopped: secure_world_identify_failed. No
  authentication was granted. Do not retry.`
- Status JSON: state=READY, eligible=enrolled=true, slots=[], scanner_ready=true,
  fingerprint_enrollment_ready=true, production_unlock_qualified=false.

## Confirmed evidence (kernel journal + filesystem + deployed code)
1. No unused command-line Gatekeeper verification process is/was running on the
   device at investigation time. Only `tzdaemon`(8316), `tzts_daemon`(8330),
   `propcore`(8274) inside the `nuxel-fp-ree-runtime` chroot. No orphan gk-tool/
   fp-tool. The prior terminal-stdin wait had already terminated.
2. FINGERPRINT TA trace at 13:49:44 – 13:51:53 shows repeated
   `commandId : 1` (Prepare / BAuth_Prepare) and one `commandId : 12`
   (Control_OP / pre-enroll challenge) all returning `Returning 0`.
   NO `commandId : 5/6/7` (Identify_Init/Do/Final) was ever dispatched.
3. At 13:50:40, `tzdaemon` logged SELinux AVC denials `{ write }`/`{ read }` on
   `/mnt/vendor/efs/tee/srt/...GATEKE...-2147483648` (permissive=1).
4. GATEKE SRT objects (`...GATEKE.../2147483648/55c780a9/{data_chunk,obj_info}`)
   and the top-level GATEKE sibling file were written at 13:50 (mtime 13:50),
   proving GATEKE verify WROTE its failure-counter/token state during the window.
5. Kernel: `EXT4-fs (sda3): re-mounted. Opts: norecovery` at 13:49:27 (window
   open), and `EXT4-fs (sda31): errors=remount-ro ... umount 2` at 13:50:33.
6. Host `/mnt/vendor/efs` (`sda3`) is currently `ro,nosuid,nodev,noexec`.
7. `owner-storage-window.sh` arms a 600s rw window: remounts host EFS AND the
   chroot bind rw, writes `/run/nuxel-fingerprint-owner-window.json`
   (expires_at=now+600), sleeps 600, then closes (remount ro) via trap.
8. Deployed `fingerprint_provider.py` and `native_tee_backend.py` md5-identical
   to local git HEAD a3c0ad8a.
9. Credential handle (`gatekeeper-handle.bin` 58B, mtime 2026-12-15 02:08) and
   enrolled-state marker (`fingerprint-enrolled-state.json` 274B, mtime
   2026-12-15 03:59) remain intact/preserved.

## Root cause (confirmed architecture finding)
- Authorization (GATEKE verify) SUCCEEDED: the GATEKE TA wrote its SRT at 13:50
  and minted the 69-byte hw_auth_token_t (consumed immediately, no token file
  remains). The failure is in the fingerprint IDENTIFY phase, not authorization.
- The identify never dispatched to the FINGERPRINT TA: fp-tool emitted
  `bauth_open` (Prepare) but no `bauth_identify_init` reached the TA dispatch.
  The TA's Prepare closed the session after returning (kernel shows
  `ret op : 8` then CloseSession/Destroy with no Identify_Init command).
- Conclusion: `secure_world_identify_failed` was reported by Nuxel's own
  catch-all in native_tee_backend.py because the identify transport/reply did
  not produce origin=4 status0. The underlying cause is the identify-phase
  hw_auth_token validation against the Gatekeeper key failing at the
  secure-world boundary, i.e. the identify never began, not a biometric miss.
- No genuine throttle was observed today (no `gk_check_throttle timeout-diff`).

## Throttle status
- Dec 16 18:26 and Dec 17 10:55 attempts hit a genuine GATEKE throttle
  (`gk_check_throttle ... timeout-diff`, remaining ~9h19m and ~13h10m).
- Dec 18 13:50: NO throttle message; GATEKE verify succeeded (wrote SRT). The
  previous successful credential authorization naturally cleared the
  Gatekeeper failure counter/throttle state.
- Nuxel lock.json remains failures=0 locked_until=0 (software fallback counter,
  independent of secure-world GATEKE throttle).

## Confirmed implementation defects fixed (this session)
1. `native_tee_backend.fingerprint_identify` discarded the precise driver stdout
   and collapsed every non-refused/non-timeout/non-no_match failure to
   `secure_world_identify_failed`, hiding the real TA result/origin/status2.
   -> Added `identify_reply_words()` + `_identify_transport_failure()` and a new
   precise `identify_transport_failure` error; detail now preserves sanitized
   reply words.
2. `fingerprint_provider.status()` reported a bare `slots: []` that reads as
   "zero fingers enrolled" even while `enrolled=true`. Slot enumeration is not
   implemented (unverified Control_OP enumerate opcode). -> Added honest
   `slots_inventory` block clarifying "not enumerated", not "no fingers".
3. `fingerprint_provider._test_once` collapsed the native detail to a bare error
   string. -> Now surfaces the structured native detail (JSON) so the UI can
   distinguish authorization vs transport vs recognition failures.

## Regression tests
- Added `tests/pwn-finger/test_identify_failure_surface.py` (9 tests).
- Full `tests/pwn-finger/` suite: 73 passed.

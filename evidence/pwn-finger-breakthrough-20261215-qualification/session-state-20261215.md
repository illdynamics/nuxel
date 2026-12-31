# DARK FORCE WoNQ — session state after runtime-init (2026-12-15)

## Verified state (no protected-state change this session)
- EFS /mnt/vendor/efs: /dev/sda3 ro (ro,nosuid,nodev,noexec,relatime,seclabel,norecovery,errors=remount-ro)
- SRT digest (metadata): dafea7a189f788973294ef5e30a8ce85ab3fba84a4998c5ccbea6da6461b4cbe
  6 GATEKE objects: 4 baseline (02e2c2f6 552f6a10 8c509781 9a9641b9) +
  2 experimental (d32544d1 dd70e80d, from the earlier throwaway-uid tests) + journal 353B.
  Full pre-experiment copy: /var/lib/nuxel/security/efs-srt-backup-20261215T001322Z/srt (4 objects, journal 293B)
- boot_id cc2d508c-447a-4f7c-9395-f2318373fed5
- tzdaemon (657994) + tzts_daemon (658015) + propcore (657987) alive in /root/fp-ree-shim chroot
- FINGERPRINT TA 5.1.0.2 session opens; Prepare op1 accepted; GATEKE session opens
- /etc/nuxel/security/biometric-unlock.json enabled:false
- deployed provider fingerprint_provider.py b5d22e62... (fail-closed)

## CRITICAL FINDING — storage boundary not attached
The chroot's /mnt/vendor/efs is an EMPTY directory (no bind mount).
tzdaemon log 23:57:40: "Failed to make directory '/mnt/vendor/efs/tee/srt': No such file or directory".
So the current runtime has NO connection to the real protected store.
Any GATEKE/FINGERPRINT storage operation will fail until EFS is bound/made
writable for the operation (and restored ro afterwards).

## Native fixes this session
- bauth.c/h: corrected TCI reply layout using libbauthtzcommon disassembly:
  reply tag @0x177004 == cmd; Prepare data 0x177014/len 0x181014;
  Enroll_Do data 0x177024/len 0x1db024; Enroll_Init arg2=0 arg3=7;
  Enroll_Init arg0 (0x0c) = caller op (1 for uid-0 default),
- bauth_control_op(): Control_OP(cmd 12) with op in TCI[0x0c], out capacity
  TCI[0x271014]=0x64000, out data 0x177014.
- fp-tool --pre-enroll  => LIVE PASS: TA trace `do_extra_control opcode : 43`
  returns 0, 8-byte challenge; prints raw and swapped.
- gk-tool: added --challenge HEX (64-bit) for gatekeeper verify.
- bauth_token_is_valid: accept version 0..1, only require non-zero HMAC
  (uid, SID may be 0 for the owner uid 0; SID is populated by post_enroll).
- native_tee_backend.py: added fingerprint_pre_enroll(); gatekeeper_verify(pin, uid, challenge)
- Native tests: test_bauth_token PASS, test_gatekeeper_client PASS (built on device).

## Remaining gates (require owner approval for protected-state)
1. Attach the real EFS to the chroot runtime (bind/mount) so trusted storage works.
2. Gatekeeper credential for uid 0 (enroll new, or verify existing) with the
   pre-enroll challenge -> genuine hw_auth_token_t.
3. BAuth Enroll_Init with the token, then Enroll_Do touches + Enroll_Final.
4. Restore provider + Settings UI (masked credential input, not window.prompt).

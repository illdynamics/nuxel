# Gatekeeper enrollment-authorization chain — precise characterization (2026-12-14)

Target: SM-G975F (beyond2lte), QBT2000, TEEGris 3.1.0.0, native aarch64 glibc.
Authorized ZeroTier SSH, non-mutating reverse-engineering + live read-only
reconciliation only. No credential, token, key or biometric material was
collected, logged, minted, replayed or extracted. All RE is against the owner's
own recovered firmware binaries and on-device GPL headers; no Secure-World
component was modified.

## Question this document answers

Priority-2 requires "establish whether the version-compatible original Samsung
authorized biometric stack can be integrated through its supported
owner-authentication interface", and "verify the actual relationship between the
owner credential, supported enrollment authorization and the biometric backend".

This documents that relationship precisely, replacing the earlier vague
"Gatekeeper-backed enrollment authorization" dependency with concrete evidence.

## 1. The enroll entry point and its token contract (measured)

`libbauthserver.so` (the Samsung binder HAL, vendor-extracted) exports:

- `BAuthService::enroll(hw_auth_token_t*, uint32, uint32)` @ +0x3a640
- `BAuthService::update_sid(hw_auth_token_t)`   @ +0x40ba0
- `BAuthService::pre_enroll()`                   @ +0x3b088
- `BAuthService::post_enroll()`                  @ +0x3b258
- `BAuthService::get_auth_id()`                  @ +0x3aeb8

`enroll()` copies a 69-byte AOSP `hw_auth_token_t` (16B @0x10 + 32B @0x20 +
21B @0x30..0x40; the `ldur x8,[x22,#0x3d]` final byte) verbatim into the service
state and from there into BAuth_Enroll_Init. There is no normal-world validation
of the token HMAC in this HAL; the token is passed to the fingerprint TA for
Secure-World validation.

## 2. BAuth_Enroll_Init TCI marshalling (measured, libbauthtzcommon.so)

`BAuth_Enroll_Init(ctx, token, token_len, p1, p2, store_path, out)` @ +0x47e8:

- command id 2 written to tci[0] and tci[4] (= BAuth_Enroll_Init).
- tci[0x0c] = *ctx (user_id / opcode).
- tci[0x110]=w26, tci[0x114]=w25 (two uint32 params).
- token memcpy'd to tci[0x10], bounded to <= 0x100 (256) bytes else error.
- store_path strlen-bounded to <= 0x64 (100) copied to tci[0x118].
- then `tlc_communicate(ctx, 2, tci)` -> TEEC_InvokeCommand(commandId=2).

The 69-byte `hw_auth_token_t` occupies the head of that token buffer and is sent
verbatim into the TEE. The fingerprint TA (SEC-signed, 5.1.0.2) is the authority
that validates the token HMAC and SID against device-bound state.

## 3. The authorization chain (measured, string/symbol evidence)

Strings + symbols in `libbauthserver.so` / `libbauthtzcommon.so` establish:

- `BAuth_GetK_From_KM` and `BAuth_Decap_Key` are empty stubs (return 0) in the
  low-level client; the real key production is in the KeyMaster path.
- `update_sid` calls `BAUTH_OP_CODE_GET_AUTH_ID`, `send_hat_hmackey`,
  `BAuth_Hat_OP`, and `BAuth_GetK_From_KM`; errors log
  `update_sid get_userid is wrong`, `send_hat_hmackey fail`.

Interpretation (hypothesis, flagged): the Owner PIN is verified by Gatekeeper,
whose result is an HMAC'd `hw_auth_token_t` whose `authenticator_id` (SID) binds
the enrollment to a device-bound auth secret. The fingerprint HAL feeds that SID
+ a KeyMaster-derived key back to the fingerprint TA via Hat/HMACKey operations
so the TA can verify the token HMAC in Secure World.

## 4. Gatekeeper realization on this device (measured)

For the version-matched EFUL1 images (owner's own extraction):

- `gatekeeperd` (system/bin) links `libbinder`, `libgatekeeper.so`,
  `android.hardware.gatekeeper@1.0.so`, `libkeystore_aidl/binder`,
  `libhidl*`. It does NOT link `libteecl.so` -> no direct TEE client.
- `libsoftkeymasterdevice.so` links `libkeymaster_messages`, `libkeymaster_portable`,
  `libcrypto`, `libc++` -> software keymaster, no TEE client either.
- `libsec_ode_keymaster.so` -> software ODE keymaster (libsoftkeymasterdevice,
  libkeymaster4support), no TEE.
- The Secure World nonetheless contains Samsung-signed TAs: `GATEKE`
  (474154454b45), `KEYMST` (4b45594d5354 vendor variant), `SKM` (534b4d),
  `VLTKPR` (564c544b5052), `STIMER` (5354494d4552), plus SST/WVDRM/etc drivers.
- Live srt storage owners present (read-only): GATEKE (…474154454b45) and
  VLTKPR (…564c544b5052).

Conclusion: the normal-world Gatekeeper/KeyMaster front-ends in this stock image
are SOFTWARE (AOSP softkeymaster), while the Secure World also carries Gatekeeper
and KeyMaster TAs. The exact binding of the fingerprint TA's token-HMAC secret
(software keystore vs GATEKE TA vs SKM/KEYMST TA) is NOT yet conclusively
established and is the remaining RE target; it must not be guessed or forced.

## 5. What this means for enrollment (unchanged, now precise)

- A genuine fingerprint enrollment requires a genuine HMAC'd `hw_auth_token_t`
  minted after the owner privately verifies their credential (PIN) through a
  legitimate owner-authentication interface.
- The token HMAC key is device-bound and must be genuinely shared between the
  authenticating gatekeeper and the fingerprint TA; it must not be fabricated,
  synthesized, extracted, or replayed.
- Nuxel's independent PIN (scrypt verifier in security_provider.py) does NOT
  automatically supply Samsung hardware-backed authorization; it is a separate
  credential system with no established SID/auth-token-key relationship to the
  fingerprint TA. This must not be assumed to satisfy the TA.

## 6. Non-claims / safety

No token was forged, no PIN collected, no secure-state mutated. This is
characterization only. Physical enrollment, match and unlock remain blocked on
establishing a legitimate owner-authentication token path plus owner interaction;
no diagnostic result is an authentication result.

## 7. Gatekeeper/KeyMaster are Secure-World app TAs, not tzts_daemon drivers

Additional measured fact: the normal-world `tzts_daemon` driver loader only ships
four DRIVER TAs in `/vendor/tee/driver` — SST (00SST\x0b), MST (MSTmst),
Sboxdv, VLTKDV. The Gatekeeper (`GATEKE` 474154454b45), KeyMaster
(`KEYMST` 4b45594d5354 vendor variant) and Secure KeyMaster (`SKM` 534b4d) blobs
are NOT in the driver set; they are Secure-World app TAs (present in
`stock-tee/`) loaded by the TEE OS itself, and any normal-world client would
open them via `libteecl` TEEC session (the same mechanism the native client uses
for FINGE), not via the driver loader.

This does not change the security conclusion; it narrows the integration point:
a legitimate token path would be a Gatekeeper/KeyMaster normal-world client
opening the signed GATEKE/KEYMST TA sessions, OR the stock software gatekeeper
whose `hw_auth_token_t` HMAC key is provisioned through KeyMaster. Either way
the key material is device-bound and must not be extracted or forged.

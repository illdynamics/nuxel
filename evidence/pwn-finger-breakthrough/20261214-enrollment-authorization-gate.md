# Enrollment authorization gate — Secure-World token contract (2026-12-14)

Target: SM-G975F beyond2lte, Exynos9820, QBT2000, TEEGris 3.1.0.0. Read-only,
non-mutating reverse-engineering of the owner's own recovered firmware. No
credential, key, token, or secure-store mutation performed.

## Conclusion

Physical enrollment is gated by a genuine 69-byte AOSP `hw_auth_token_t` whose
HMAC key lives only in the Secure World. The normal world can format the token
buffer but cannot mint a valid token; the FINGERPRINT TA verifies the token's
HMAC + challenge/SID binding via the GATEKE (Gatekeeper) TA.

## Primary evidence (verbatim strings from the FINGERPRINT TA image)

`vendor-extracted/tee_00000000-0000-0000-0000-46494e474502` is a SEC3-wrapped
ELF (not fully encrypted); its diagnostic strings disclose the contract:

- `GetKey Failed to connect to gatekeeper`
- `dev://gatekeeper_driver`
- `CreateAuthToken GetKey fail : %d`
- `CreateAuthToken sid is 0` / `CreateAuthToken authid is 0`
- `AuthToken HMAC Fail!! : %d`
- `IntegrityCheckAuthToken HMAC Fail!! : %d`
- `IntegrityCheckAuthToken memcmp not match`
- `ctx->preEnrollChallenge.challenge != hat->challenge`
- `tl_hat_op_stub IntegrityCheckAuthToken fail`
- `qfp_generate_auth_token` / `verify_auth_token`

## Flow

1. `BAuth_Hat_OP` opens `dev://gatekeeper_driver` in Secure World.
2. `GetKey` on GATEKE yields the token HMAC key (derived from the Gatekeeper
   root of trust, itself bound to the owner credential + hardware secret).
3. `CreateAuthToken` / `IntegrityCheckAuthToken` mint/verify the 69-byte token.
4. `ctx->preEnrollChallenge.challenge != hat->challenge` rejects a token not
   bound to this operation's freshly-minted pre-enroll challenge.

## Non-claims / constraints

- The four existing Gatekeeper SID records
  (`/mnt/vendor/efs/tee/srt/...GATEKE.../2147483648/*`) are a legitimate SID
  anchor; their content was NOT read or interpreted (only names/sizes observed).
- Nuxel's independent scrypt PIN (`fallback_pin*`) is a different credential and
  is not, and must not be, substituted for the Gatekeeper authority.
- No token was forged; no PIN collected; no secure state mutated.

## Smallest actionable next step

Implement the legitimate Gatekeeper normal-world client (libteecl-based
gatekeeperd equivalent) against GATEKE to mint a real `hw_auth_token_t` after a
private owner PIN verification; validate offline; then feed the token to
`BAuth_Enroll_Init` exactly as the recovered `libbauthserver.so` caller does.

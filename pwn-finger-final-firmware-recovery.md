# Firmware-input recovery and next integration gate — 2026-12-14

Reviewed d6700fb8, PR #130, preflight 49258638228 SUCCESS. Prior native context succeeded; preparation returned BUSY/TEE with trusted storage not ready. Current boot was passively verified, but no active diagnostic was repeated. 28 Python tests and 9 subtests, A80/A84, browser, C and packaging passed; historical PERF06 missing fixture still fails on both branches. Production activation and all hardware biometric operations are pending/blocked.

## Resolve the workstation mismatch first

The earlier Mac transcript explicitly recorded /Users/wicked/x/nuxel/packs (also ~/x/nuxel/packs on that Mac), containing:
- SAMFW.COM_SM-G975F_TNL_G975FXXS9DTK9_fac
- fp-extract (original vendor/product/system images and working extraction files)
- fp-fw (owner-extracted fingerprint TA candidate and vendor dump)

The subsequent agent ran in /x/nuxel-pwn-finger-final on dextronux and did not find these Mac-local directories. This is a plausible host mismatch, not proof the files still exist. Have the owner confirm access on the Mac; use the existing authorized workstation connection or move only the necessary lawful firmware input to a local gitignored directory outside the repo. No broad file search, private-key transfer, live userdata, biometric data, EFS or RPMB copies. Do not copy entire workstation directories or commit vendor binaries.

On the Mac, check the exact known location:
```sh
ls -ld "$HOME/x/nuxel/packs" "$HOME/x/nuxel/packs/fp-extract" "$HOME/x/nuxel/packs/fp-fw"
```

Recover only the original firmware source and ordinary vendor artifacts as required. The historical G975FXXS9DTK9 vendor build is older/rebuilt relative to the live Secure OS (3.1.0.0, build 22355051, binary 6b39a86d, 2021-08-12) and bootloader G975FXXSEFUL1. Establish exact compatibility rather than assuming it. Obtain a matching official firmware package if needed, without flashing it.

## Offline artifact comparison

When two authorized firmware packages have been extracted into separate **offline vendor directories**, compare their ordinary integration artifacts with:

```sh
python3 tools/fingerprint/compare-vendor-inputs.py \
  --reference /path/to/extracted-reference/vendor \
  --candidate /path/to/extracted-candidate/vendor
```

The helper hashes an explicit allowlist of vendor build metadata, startup configuration, ordinary daemons/libraries and the public fingerprint TA image candidate. It refuses nonregular files, symlinks at intermediate and final paths, and large/changing files. It does not search recursively, mount images, interact with TEE, run binaries, inspect private storage, extract keys or output raw file contents. Run against offline extracted trees only, never against live partitions. A matching digest is byte identity only, not validation of a signature, supported ABI, authorized service identity, storage format or biometric readiness. An unavailable/missing file is not a mismatch. Do not broaden the allowlist to storage objects or device-specific key material.

Tests: python3 -m pytest -q tests/pwn-finger/test_vendor_inputs.py. CI includes this offline suite. No live execution required.

## New independent research lead

NIST CMVP certificate #4577 (https://csrc.nist.gov/projects/cryptographic-module-validation-program/certificate/4577) names Samsung SCrypto 2.4, both 32-bit and 64-bit TEEGRIS 3.1 on Exynos9820 Galaxy S10+. Prior certificate #3606 (https://csrc.nist.gov/projects/cryptographic-module-validation-program/certificate/3606) covers the same configuration. Both are historical cryptographic-module validations, not current Nuxel certification, authorization, a storage daemon SDK, or exact build compatibility. They corroborate the platform generation and provide a precise public reference for Samsung's integrator team. Samsung overview https://developer.samsung.com/teegris/overview.html documents the architecture but not the missing version-specific service ABI.

Use the existing unsent integration-request.md for the exact authorized service contract/implementation, compatible backing storage/recovery, identity, licensing and trusted enrollment issuer. Include certificate #4577 as context, not proof. Send only if the owner chooses to contact Samsung. No private signing keys requested.

## Concrete execution gates

A. Recover the firmware input on the correct workstation and compare compatible candidates offline. Record provenance, release, hashes, available SDK and legitimate license. Metadata cannot establish ABI or storage compatibility alone.
B. Obtain an authorized firmware-compatible native storage implementation or documented integration contract. If it is unavailable after this new input and legitimate sources are checked, classify BLOCKED_EXTERNAL_DEPENDENCY. Do not repeat unchanged probes, guess private protocol commands, fake readiness, impersonate daemon identity, patch secure checks or reset storage.
C. Only with a supported contract, qualify native service using isolated synthetic fixtures; preserve existing storage, authorization, rollback and recovery. No live storage-affecting procedure without separate owner approval. Do not deploy Android runtime or change firmware.
D. Establish real storage readiness, then accepted fingerprint session and genuine trusted enrollment authorization. Implement the native broker, narrow private fresh lock-epoch-bound result channel, real Settings enrollment/verification/delete and independent PIN fallback only against the legitimate verified backend.
E. Reconcile staged files and production hashes, preserving shared bridge runtime lock state, unrelated live UI and networking. No routine reboot or flash; no service restart until safe rollback and owner recovery verified. Owner-assisted physical enrollment and 60-second normal lockscreen test loop are in pwn-finger-final-implementation-plan.md. Require real non-unlocking verification before enabling, normal PIN recovery after failed test, no blind retries. Ten verified owner unlocks, negative tests and secure deletion/re-enrollment are final acceptance; reboot/persistence only with separate approval and alternate connectivity.

No new hardware result is claimed by this offline change. No merge or release bump.

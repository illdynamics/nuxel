# GATEKE Secure-Object (SRT) read-only inventory — ROUND 3 (2026-12-14)

Read-only inspection of /mnt/vendor/efs/tee/srt/...GATEKE.../2147483648/. Only
file NAMES, SIZES, and the 128-byte obj_info METADATA HEADERS were inspected.
The 16428-byte data_chunk payloads (which hold the encrypted credential /
key material) were NOT read, and nothing was written. No credential byte,
token, or key was derived, logged, or committed.

## Records (4) — names/sizes only

  owner: 00000000-0000-0000-0000-474154454b45 / 2147483648
  02e2c2f6  data_chunk=16428  obj_info=128   (mtime 2024-02-03)
  552f6a10  data_chunk=16428  obj_info=128   (mtime 2023-05-10)
  8c509781  data_chunk=16428  obj_info=128   (mtime 2024-02-03)
  9a9641b9  data_chunk=16428  obj_info=128   (mtime 2020-01-14)

Also present (not inspected for content):
  sibling file  ...GATEKE-2147483648  (293 B, sibling to the dir) = 2024-02-03
  VLTKPR owner dir + its -2147483648 sibling (72 B).

## obj_info metadata header structure (decoded, all 4 identical layout)

  +0x00  d3bd fb02                = SO magic 0xd3bdfb02 (matches tzdaemon
                                  movz #0xfb02; movk #0xd3bd)
  +0x04  32 bytes                 = per-record key/identifier (unique per
                                  record; opaque, not analyzed)
  +0x24  03 00 00 00              = version field 0x03 (matches prior decode)
  +0x28  remaining 104 bytes      = MAC / per-object integrity tag (opaque)

The obj_info header is a MAC'd/encrypted container header; it does NOT expose
an on-disk plaintext object-type tag. The actual object semantics (password
handle vs SID vs throttle counter vs backup) live inside the encrypted
data_chunk and are not inspectable without decrypting Secure-World state,
which is out of scope and forbidden (never extract credential material).

## Interpretation for the verify flow (ARCHITECTURAL FINDING)

In AOSP hardware gatekeeper the "password handle" passed to verify params[1]
is NOT a file one reads back from SRT. It is the OPAQUE BLOB returned by a
prior enroll() call and cached by the normal-world HAL/HIDL client (the
enrolled blob is 58 bytes on this Samsung GATEKE per the TA's params[1].size
== 0x3a validation). The 4 SRT objects are the Secure-World-side persistence
(derived key + SID + fail counter + backup), not a plaintext handle file.

Therefore there is NO legitimate "read the handle out of SRT" step: the
legitimate verify path requires the handler to already hold the enrolled blob
(from its own prior enroll), or to enroll fresh. The 4 records (with old
mtimes 2020-2023/2024) indicate SOME credentials/objects already exist in
GATEKE's store, but their type and whether they are a complete, usable
enrollment cannot be determined from the encrypted on-disk metadata alone and
MUST NOT be assumed.

## Credential-state conclusion (needs owner confirmation)

- GATEKE already has 4 persistent Secure Objects => it has NON-EMPTY state.
- This is most likely a pre-existing enrollment (Samsung ships GATEKE with a
  default/pre-provisioned state, or the owner enrolled one previously).
- We CANNOT establish the exact PIN that satisfies them without asking the
  owner, and we MUST NOT probe/brute-force the fail counter.
- Nuxel's independent lockscreen PIN (3838 fallback) is NOT assumed to equal
  any Gatekeeper credential. The owner must privately supply whatever
  credential GATEKE expects through a legitimate gk_verify, if a verify is
  ever authorized.

## Non-claims
No object was decrypted; no object type was determined; no credential state
was mutated; no fail counter, SID, or handle was read as a value.

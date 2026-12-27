# Route B continuation: list framing and recovery gate

2026-12-14. Fetched origin/cs/pwn-finger-final; local and remote HEAD both
`d4beb963ddeaeb4d66711762aaeb6ac06ef42835`, including requested baseline
927d3494. Existing untracked research was preserved and reused. No repeated
firmware extraction or identical-directory comparison. This review used the
cached tzdaemon disassembly and artifacts inventoried in artifact-inventory.json.
Addresses below are tzdaemon ELF virtual addresses, equal to file offsets in
the reviewed executable segment. No proprietary binary or disassembly added.

## Additional protocol evidence

- WRITE_OBJ_LIST (8): payload starts with owner UUID (16 bytes), storage ID
  at +16, and list record at +20 (0x8790–0x881c). The list writer reads its
  first little-endian u32 as the total bytes to write, starting at that same
  word (0x85a8–0x85b8). Thus the length includes its own word. Remaining
  record fields are not yet fully specified.
- READ_OBJ_LIST (5): input likewise contains UUID and storage ID
  (0x8864–0x88e4). The read destination is the payload start, replacing the
  input UUID. The helper receives the address of header +8 for returned
  length (0x89fc–0x8a14). On a successful read, the handler compares the first
  payload u32 to that returned length (0x8a54–0x8a60), and the second payload
  u32 to **0xd3bdfb02** (0x8a88–0x8a98). Either mismatch produces status 7;
  a matching record produces status 1 (0x8abc–0x8ac8). This identifies a
  list-record marker, not a cryptographic integrity check.
- Missing list semantics need special care: failed initial stat, including
  non-ENOENT errors after logging, and non-regular files converge on zero
  response length and status 1 (0x89a0–0x89f8, 0x8a4c–0x8a50, 0x8ac4).
  Helper return 2 also takes that empty-success path (0x8a40–0x8a48).
  The helper returns 2 for an empty file and zero-byte premature EOF
  (0x9fc4–0x9fc8, 0xa0bc–0xa0c8); a nonzero short read returns 5, which the
  handler maps to status 8. Therefore empty success is not reliable proof
  of an intentionally new, valid store. These are observed stock behaviors,
  not recommendations for a replacement's error policy.
- Unknown class or out-of-range opcode branches reach RESPONSE without
  assigning a new response status in the reviewed dispatch block
  (0x8284–0x828c, 0x82cc–0x82fc, 0x8360–0x8390). A replacement must define
  rejection behavior rather than assume this is a documented error reply.
- The common range helper at 0x7588 tests the computed end against the
  allocation end and payload base. It does not establish a conventional
  complete span check against the declared payload length. Do not copy its
  arithmetic as the native parser's validation contract. Validate every
  field and overflow against both the actual received extent and capacity.

## Consequence for readiness and qualification

The normal-world storage-service hypothesis has concrete instruction evidence.
The sufficient secure-world initialization/recovery exchange remains unproved.
In particular, an empty list response could be generated from an unavailable
store, not just a deliberate fresh store. Testing against an alternate Linux
directory does not resolve what the secure service does with that response.

Phase 4 remains blocked on a complete contract, not on Bionic being inherently
unportable. No native daemon or fake readiness implementation was created.
All requested native fault qualification cases remain NOT RUN. The next
offline work is complete per-opcode framing and libteecl invocation/cancellation
decoding. Before live qualification, obtain evidence of secure-side empty-store
and interrupted-update behavior and a credential-preserving recovery procedure,
or a supported isolated test environment. Owner approval is still required for
the actual live storage test. No such approval is requested on partial results.

## Current passive device check

Authorized key-based ZeroTier SSH on port 22 succeeded. Boot ID remains
`b3993bbd-0911-431e-9763-2dd5c0f40992`; kernel
`4.14.253-g73727632c863-dirty`. NetworkManager and zerotier-one are active;
default IPv4 route is nuxclat metric 2100, MTU 1480; wlan1 is UP/LOWER_UP.
No device node was opened, no credential submitted, and no store, network,
service, boot or production application configuration was changed. Lock state
was not newly queried; this was not a deployment preflight.

Both source pages already reference `/assets/nuxel-fingerprint.png`:
`pwa/nuxel-home/index.html:444` and
`pwa/nuxel-apps/settings/index.html:731`. No image substitution needed.
Earlier live image parity is recorded in native-protocol.md, not remeasured here.

| Milestone | Result |
| --- | --- |
| Baseline fetch / passive SSH | PASS |
| Stock candidates / init contract | PASS, existing static evidence |
| Additional list framing / error-path analysis | PASS, static only |
| Complete readiness and recovery protocol | PENDING |
| Native supplicant / synthetic qualification | BLOCKED / NOT RUN |
| Live storage readiness / fingerprint preparation | BLOCKED; not retried |
| Authorized enrollment / matching / unlock | BLOCKED; zero demonstrated |

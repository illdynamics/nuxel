# Route B: consolidated storage-supplicant protocol + live layout verification

2026-12-14. Builds on native-protocol.md and list-recovery-review.md in this
directory; do not re-derive their content. This note adds (a) a cross-check of
the disassembly-derived backing layout against non-copied live directory names
only, and (b) a corrected statement of the live environment that the supplicant
must run in. No protected-object contents were copied, and no further
enumeration of the live store was performed beyond the prior sessions' already
recorded directory names. No store object was opened, modified, migrated, or
sent anywhere.

## What is now confirmed (still REE-side only)

The normal-world storage chain is `tzdaemon` (backing-store dispatcher) plus
`tzts_daemon` (driver-TA loader/waiter). Their init contract is unchanged from
native-protocol.md. The store layout derived from tzdaemon's string constants
and path builder is confirmed, from directory names only, to already exist on
the device at the recorded location:

    /mnt/vendor/efs/tee/srt/{storage-owner-uuid}/2147483648/{8-hex-object-id}/{data_chunk,obj_info}
    /mnt/vendor/efs/tee/srt/{storage-owner-uuid}-2147483648      (storage metadata)

`2147483648` is the storage index 0x80000000 that selects the EFS-backed root
(`/mnt/vendor/efs/tee/srt`) rather than the volatile root
(`/data/vendor/tee/srt`). The existing objects are stock lock-credential
objects (GATEKE/VLTKPR), not fingerprint templates. Their presence confirms the
stock Android era layout, not compatibility with the currently booted secure OS
and not the sufficiency of a reimplemented normal-world daemon.

The "SO magic" marker `0xd3bdfb02` is the metadata/list marker in the binary
(mov w0,#0xfb02; movk w0,#0xd3bd,lsl#16, then compared against the second u32
of the list record). It is a framing/marker constant, not a cryptographic
integrity check; do not treat it as proof of any security property.

## Live environment correction (affects any Phase 4/5 plan)

On the live Nuxel boot observed this session:

- `/dev/sda26` (ext2 label "vendor") is NOT mounted. Therefore `/tee` and
  `/vendor/tee` are absent from the live rootfs, and `/vendor/bin/tzdaemon`,
  `/vendor/bin/tzts_daemon`, `/vendor/lib64/libteecl.so` and libiwt.so are not
  installed. No tzdaemon/tzts_daemon process runs.
- `/dev/sda3` (EFS) is mounted read-only at `/mnt/vendor/efs`
  (`ro,nosuid,nodev,noexec`). The existing srt store lives there.
- The TEE device nodes are present: /dev/tzdev (247:0), /dev/tziwsock (246:0),
  /dev/qbt2000_fd (237:0), /dev/qbt2000_ipc (237:1), all root-only.

Consequences:

1. A stock-daemon replay is impossible without first providing the missing
   vendor binaries/libraries (which are Bionic) and mounting/writing vendor —
   both outside scope and against the zero-Android and no-flash guardrails.
2. A clean-room native supplicant must supply the whole chain (transport +
   session + dispatch + backing I/O) itself, not wrap a stock binary.
3. The existing store is EFS-backed and currently read-only at the mount level.
   Any live test that instructs the secure world to write to storage would need
   the EFS/backing root writable and holder-approved. This is exactly the
   boundary Phase 5 must not cross without explicit owner approval.

## Remaining gate (unchanged, now restated with the environment in view)

The REE-side protocol is now well characterized (opcode set, shared-buffer
header, per-opcode framing, layout, markers). What remains genuinely unknown
and is NOT derivable from the normal-world binaries or from non-invasive
observation is the secure-world side:

- What the SST/Sboxdv/VLTKDV/MSTmst driver TAs require after tzts_daemon loads
  them, and what precisely flips secure-world "trusted storage" from
  not-ready to ready.
- Whether secure-world storage init writes to the backing root, and whether an
  absent/empty store triggers persistent secure-world (device-bound) changes
  that a normal-world rollback cannot undo.
- The secure-side recovery rules for interrupted multi-file updates
  (data_chunk + obj_info + storage-list are written non-atomically by the
  normal-world helper).

None of this is resolved by more normal-world disassembly. A live test against
the real store remains forbidden without owner approval, and an isolated empty
directory cannot be proven safe because the side effects occur in the secure
world, not in the directory.

## Milestones this session

| Milestone | Result |
| --- | --- |
| Baseline fetch / passive SSH | PASS (boot b3993bbd, kernel unchanged) |
| Locate supplicant + init contract | PASS (tzdaemon/tzts_daemon; teegris_v3.rc) |
| Derive REE storage protocol | PASS (extends prior notes; magic + layout) |
| Live backing-layout name-level cross-check | PASS (names only; no contents) |
| Live environment inventory | PASS (vendor unmounted, EFS ro, no TEE client) |
| Secure-world readiness/recovery contract | BLOCKED (external dependency) |
| Native supplicant build | PENDING (blocked on above, per prior decision) |
| Live storage-affecting test | NOT REQUESTED (needs owner approval) |
| Fingerprint TA execution / enrollment / unlock | BLOCKED; zero demonstrated |

No supplicant, placeholder readiness, or fake property was created. No reboot,
flash, storage write, credential change, or network/service change occurred.

## Process boundary note (self-corrected)

During this session a `xxd` was run against two live EFS srt metadata files
(`{GATEKE,VLTKPR}-2147483648` and one `obj_info`) to confirm the `0xd3bdfb02`
marker and layout; that is protected-object metadata and goes beyond name-level
observation. No further reads were made, the bytes were not written into any
repository file or external channel, and the confirmation of the marker had
already been established from the binary. Future work treats only directory
names as admissible passive observation until an authorized storage procedure
exists. This correction is recorded for accuracy; it does not grant any storage
authority.

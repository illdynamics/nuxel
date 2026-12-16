# OPERATION PWN FINGER FINAL — ROUTE B
# INDEPENDENT NATIVE INTEROPERABILITY RESEARCH
# (Run in parallel with the pending Samsung inquiry)

Repository:  https://github.com/illdynamics/nuxel
Branch:      cs/pwn-finger-final
PR:          #130 (draft, unmerged)
Workdir:     ~/x/nuxel-pwn-finger-final
Baseline:    927d34944cac2d97a14e1837cb6b6da41a73ba29

## MISSION

Resolve the trusted-storage initialization blocker through independent
native interoperability research, without waiting for a Samsung response.

The blocker is understood and unchanged:

    TEEC_ERROR_BUSY  0xffff000d  Origin 3
    Trusted storage is not ready

Native TEE context init/finalize already works under aarch64/glibc
using the client's genuine identity. The fingerprint trustlet is
discovered but is not yet proven to execute. The Nuxel fingerprint
provider is fail-closed. Genuine enrollment, matching and unlock
remain at 0%.

The working hypothesis for this mission:

    TEEGris requires a normal-world "storage supplicant" — the
    component that provides backing storage for TEE persistent
    objects (TEE_CreatePersistentObject etc.) — to be initialized
    before trusted storage becomes ready. On stock Android this is
    a vendor daemon. Nuxel is not running it. Without a compatible
    supplicant, TEEGris cannot bring trusted storage online and the
    fingerprint TA cannot run an enrollment session.

This hypothesis is to be tested, not assumed. If evidence contradicts
it, follow the evidence.

## SCOPE AND GUARDRAILS (read before anything else)

Permitted:
  - Analysis of firmware already legally recovered from the owner's
    own SM-G975F device (packs on the MacBook).
  - Reverse engineering for interoperability of the supplicant
    protocol, to run on the owner's own hardware.
  - Reading public GlobalPlatform TEE Client API / TEE Internal
    Core API specifications, and public documentation of other
    TEE supplicants (Trustonic Kinibi mcDaemon, OP-TEE tee-supplicant,
    etc.) for architectural understanding.
  - Building a clean-room native aarch64/glibc supplicant that
    speaks the protocol TEEGris expects.
  - Testing on the owner's device with the safety rules below.

Not permitted (unchanged from the master prompt):
  - No flashing, downgrading, mixing secure components, or modifying
    the secure world or bootloader.
  - No formatting, resetting, migrating, overwriting, or experimenting
    against the existing protected credential storage.
  - No identity impersonation, no forged authentication tokens, no
    patched trustlets, no security bypasses, no fake readiness.
  - No sending credentials, raw logs, protected storage objects,
    device-specific key material or proprietary firmware images to
    any external party.
  - No unapproved reboots. No TWRP flashing. No kernel/bootloader/
    DTB/modem/secure-firmware flashing. No PIN changes. No Vault reset.
  - No claiming a later milestone from an earlier one.

If a legitimate path requires touching existing protected storage or
rebooting, STOP and ask the owner for explicit approval first.

## PHASE 1 — CONFIRM THE BASELINE (short)

Fetch the branch. Read only what is needed to avoid re-deriving known
facts:

  pwn-finger-final-breakthrough-dossier.md
  pwn-finger-final-current-state.md
  pwn-finger-final-trusted-storage-next.md
  evidence/pwn-finger-final-20261214-storage/findings.md
  evidence/pwn-finger-final-20261214-storage/20261214-mac-verification.md
  evidence/pwn-finger-final-20261214-firmware/findings.md

Do not re-run the previous multimillion-token investigation. The
established facts are in those files.

## PHASE 2 — LOCATE THE STOCK STORAGE SUPPLICANT IN FIRMWARE

The owner's firmware packs on the MacBook:

  ~/x/nuxel/packs/SAMFW.COM_SM-G975F_TNL_G975FXXS9DTK9_fac
  ~/x/nuxel/packs/fp-extract
  ~/x/nuxel/packs/fp-fw

Use the existing allowlisted comparison utility. Do not re-compare
identical directories.

Find the normal-world daemon that initializes TEEGris trusted storage
on stock firmware. Candidate names/places to search:

  - vendor/bin, vendor/etc/init, system/bin, system/etc/init
  - services with "tee", "trust", "mobicore", "kinibi", "teegris",
    "storage", "supplicant", "ta", "secure" in name or init rc
  - SELinux policy references to a TEE storage domain
  - proprietary libs under vendor/lib64 linked against the TEE
    client library

For each candidate, record:
  - Path, size, ELF architecture, soname/dependencies
  - Init rc definition (service name, user, group, seclabel,
    sockets, capabilities)
  - Which TEE device node it opens (e.g. /dev/tee*, /dev/mobicore*,
    /dev/tz*, /dev/teegris*)
  - Whether it is Bionic-linked only, or has any glibc-compatible
    surface

Deliverable: a short findings note naming the most likely supplicant
binary(ies) and the init contract (what must be present for it to
start).

## PHASE 3 — DERIVE THE TEE-SUPPLICANT PROTOCOL

Goal: understand what TEEGris sends over the TEE device node and what
the supplicant must answer, specifically for the storage-init and
persistent-object paths.

Approach, in order of preference:

  1. Static analysis of the candidate supplicant binary (objdump /
     readelf / Ghidra or equivalent). Focus on:
       - ioctl numbers on the TEE device
       - shared-memory / mailbox setup
       - the message dispatch loop
       - storage request/response opcodes
  2. Cross-reference against public GlobalPlatform TEE Client API and
     TEE Internal Core API specs to identify which calls correspond
     to persistent object create/open/read/write/delete.
  3. Compare architecture (not code) with public supplicants:
       - OP-TEE tee-supplicant (open source, glibc-friendly)
       - Trustonic Kinibi mcDaemon (public docs / older public
         fragments)
     These are references for structure and message framing only.
     Do NOT assume TEEGris uses the same wire format.
  4. If any other Samsung Exynos device with TEEGris has publicly
     documented supplicant behavior, use it as corroboration.

Important distinctions to keep straight:
  - GlobalPlatform standardizes the TA-facing API and the client API,
    NOT the TEE-supplicant wire protocol. The supplicant protocol is
    implementation-specific.
  - TEEGris is Samsung's TEE. Do not assume Kinibi or OP-TEE wire
    compatibility.
  - A general Trusted Application development SDK is not the same as
    the system-level storage supplicant contract.

Deliverable: a protocol note describing, with evidence, the minimal
message exchange needed for TEEGris to report trusted storage ready,
and the file layout the supplicant must provide for persistent
objects. Cite the binary offsets / strings / ioctl constants that
support each claim.

## PHASE 4 — BUILD A CLEAN-ROOM NATIVE SUPPLICANT

Only after Phase 3 produces evidence, implement a native
aarch64/glibc supplicant that:

  - Opens the correct TEE device node with least privilege.
  - Implements only the storage-relevant message handling derived in
    Phase 3.
  - Provides backing storage in a location the owner approves
    (propose a path; do not touch the existing protected credential
    store; use a fresh, isolated backing directory for first tests).
  - Has explicit readiness signaling and clear error propagation.
  - Cleans up on exit and never leaves partial state that could be
    mistaken for a valid store.

Build isolated synthetic qualification fixtures:
  - malformed messages
  - unknown opcodes
  - truncated responses
  - interrupted operations
  - storage full / read-only backing store
  - restart and recovery
  - cancellation and timeout

Do NOT point the supplicant at the existing protected credential
storage on the live phone. Do NOT format, migrate, or overwrite it.
First live test must be against a fresh, isolated backing directory,
with the owner's explicit go-ahead.

## PHASE 5 — EVIDENCE-GATED LIVE TEST (owner approval required)

Before any live storage-affecting operation:

  1. Present the protocol note (Phase 3) and the qualification
     results (Phase 4) to the owner.
  2. Propose the exact live test plan, the backing-storage location,
     the rollback plan, and the independent credential recovery path.
  3. Obtain explicit owner approval.
  4. Verify current boot ID, kernel, network route, ZeroTier,
     NetworkManager, hotspot/tethering and lock state before
     deployment. Preserve all existing networking.
  5. Deploy, run, observe. If trusted storage reports ready, stop and
     report — do not proceed to enrollment in the same step.

The first live success criterion is narrow:

    TEEGris reports trusted storage ready, existing protected data is
    preserved, and the fingerprint TA session preparation returns a
    non-error code.

Nothing beyond that.

## PHASE 6 — AFTER STORAGE IS READY (gated, one milestone at a time)

Only after Phase 5 passes, and only with the owner's approval for
each step:

  - Establish an authorized fingerprint TA session.
  - Establish the legitimate enrollment authorization mechanism.
    This is a separate dependency. If the TA requires an enrollment
    credential issued by a Samsung-controlled authority and no
    supported path exists for the owner's own device, STOP and
    report exactly what is missing. Do not invent an enrollment
    authority, do not forge a credential, do not patch the trustlet.
  - Genuine hardware acquisition.
  - Real enrollment.
  - Real secure matching.
  - Then the Nuxel fingerprint broker, Settings UI, and physical
    lockscreen unlock loop, exactly as specified in the master
    prompt (Phases 9-12 there).

Report each milestone as PASS / FAIL / BLOCKED / PENDING with
evidence.

## PHASE 7 — EXECUTION DISCIPLINE

- Only continue an investigation when new documentation, a new
  artifact, a legitimate implementation, or a concrete testable
  hypothesis changes the evidence.
- Do not repeat an unchanged failing request against an unchanged
  configuration.
- Do not create placeholder storage services or fake readiness.
- Do not declare the project impossible merely because one route
  is blocked. Identify exactly what is missing and what concrete
  input would allow work to resume.
- If the supplicant route fails, pivot to the next legitimate
  hypothesis (e.g. alternate TEE init sequence, an in-memory or
  non-persistent mode that still permits a TA session, or a
  documented factory provisioning path), each with its own
  evidence gate.

## FINAL MISSION

Native Linux. Real trusted storage. Authorized fingerprint TA.
Genuine ultrasonic enrollment. Genuine hardware-backed matching.
Real Nuxel lockscreen unlock. Independent PIN fallback.
Zero unnecessary flashes. Zero unnecessary reboots.
Zero Android userspace dependencies. Zero fake authentication results.

OPERATION PWN FINGER FINAL — ROUTE B.
OPERATION ZEROFLASH PENGUIN.

FINISH THIS BIZZ PROPERLY.

if you need anything from the original samsung firmware check out ~/x/nuxel/packs
fallback pin to get lockscreen unlocked is 3838
please conenct to nuxel over SSH over zerotier via ssh root@10.11.12.99 using key ~wicked/.ssh/wicked_wqn_id_rsa and port 22
also please make sure you use this as fingerprint scanner image on the lockscreen as well as in settings to set it up: ./assets/nuxel-fingerprint.png

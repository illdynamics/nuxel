# Native TEEGris investigation — 2026-12-14

## Result

PARTIAL engineering progress; hardware fingerprint acceptance BLOCKED.
The current blocker is **trusted storage not ready**, not a proven requirement
for Samsung private keys or an Android-signed normal-world client.

## Live evidence and safety

Authorized ZeroTier SSH; boot ID `2daacfb3-674c-448d-b8d7-03812a299264`.
Kernel `4.14.253-g73727632c863-dirty #6`, aarch64, glibc 2.42.
NetworkManager and zerotier-one active before/after diagnostics; default route
remains nuxclat, hotspot interface wlan1 UP. No reboot, flash, network restart,
modem change, Vault reset, credential change or secure-storage write performed.
The display timeout naturally locked the device during research; no fingerprint
lock test was started.

The available build tree `/root/usbc-kernel-candidate` has HEAD
`73727632c8637ddd5027598e78dc0472e2dd27d7`. Its entire `drivers/misc/tzdev`
diff against pinned `f7194c1d15eded1c2a1a4dc63825b26103435cc0` is empty.
This reconciles available source, not a byte-for-byte reconstruction of the
running dirty kernel image.

SHA-256 identical in pinned host tree and available device build tree:

| File under drivers/misc/tzdev | SHA-256 |
| --- | --- |
| tzdev.c | 058fd0320da6529fe1821a47663c5246a221e182277864a30837b2d64dd5d9b2 |
| tz_deploy_tzar.c | 973b8742426e66e50ff1be647b946a2e9249e276cb70946df639482d449191e0 |
| tz_cred.c | f7c7a52505f5a75453e83ee95f6539f78462f644df245b6a0db5f4c6cf9c8ab5 |
| startup.tzar | ccda9140d20fcd08e8b43f0d3873849b28dfb8b52dae32eb028eac95035ec496 |

Effective configuration: TZDEV=y, DEPLOY_TZAR=y, QBT2000=y, TZ_BOOT_LOG=y;
NWD_PANIC_ON_CLOSE, SWD_PANIC_IS_CRITICAL and TZ_NWFS all disabled.
Reviewed open/close, userspace socket connect/release and kernel credential
construction before active diagnostics. Client connections use kernel-derived
real process identity; no vendor pathname/UUID impersonation.

## Startup: PASS at the driver-reported deployment boundary

Current-boot kernel journal, 08:27:53:

```
SW> SECUREOS VERSION: Samsung Secure OS Release Version 3.1.0.0 (22355051 22355051) built on: 2021-08-12 13:51:50, binary version: 6b39a86d
TZDEV> ERR tz_deploy_handler(75): [debug] tzar size = 5048986
TZDEV> ERR tz_deploy_handler(135): [debug] Startuploader complete
```

The `ERR` log prefix is also used for successful informational messages.
In the pinned source this completion follows nonnegative socket read and zero
reply result. The driver does not validate exact reply length before printing
completion; therefore report driver-observed completion, not an independent
signature attestation. No wrong-command/failure line appeared in the boot log.

## Native client: PASS for context, BLOCKED for fingerprint preparation

`tools/fingerprint/teegris-context-probe.c` builds on-device with GCC and glibc,
without Bionic, Binder, Android HAL, compatibility runtime or proprietary library.
It implements only source-defined context initialization/finalization and an
optional preparation request for the fixed fingerprint UUID. No TA-specific
command, enrollment, acquisition, match or deletion is implemented or sent.
Ten-second process deadline; no retries; strict reply size, command, serial and
origin checks. It is an explicit root diagnostic, not a bridge health provider.

First context-only execution:

```
stage=initialize_context result=0x00000000 origin=3 fingerprint_ready=false
stage=finalize_context result=0x00000000 origin=3 fingerprint_ready=false
```

Fingerprint preparation, using no image, no credentials and no TA operation:

```
stage=initialize_context result=0x00000000 origin=3 fingerprint_ready=false
stage=prepare_fingerprint result=0xffff000d origin=3 fingerprint_ready=false
stage=finalize_context result=0x00000000 origin=3 fingerprint_ready=false
```

Correlated kernel journal at 08:52:32:

```
SW> ERR: root_task handle_open_session() pid=11: Trusted storage is not ready
SW> ERR: root_task handle_incoming_input() pid=11: Failed to open session. errno: 0
SW> ERR: root_task main() pid=11: Fatal error during process message. sockfd: 5, errno: 0
```

`0xffff000d` is TEEC_ERROR_BUSY in the pinned Samsung header; origin 3 is TEE.
The context finalization succeeded after the failed session preparation. The
fatal-message wording must not be relabeled as a successful fingerprint session.
This is the observed failure; no separate error explicitly named TPP was found.
No blind retry or alternate identity was attempted.

## Storage dependency and lawful integration paths

Owner-provided vendor image `/etc/init/teegris_v3.rc` starts tzdaemon, waits for
vendor.tzdaemon Ready, then starts tzts_daemon and waits for its readiness.
Static inspection of the original binaries identifies:

- tzdaemon: trusted-storage initialization and service, root-task/startup-loader
  sockets, storage paths `/data/vendor/tee/srt` and `/mnt/vendor/efs/tee/srt`.
- tzts_daemon: secure driver loading from `/vendor/tee/driver`, libteecl/libiwt,
  Android liblog/libc and property APIs, and ACSD coordination.
- Kernel `TZ_NWFS` is disabled. Its optional file-service header is not evidence
  of compatibility with the actual daemon's trusted-storage protocol.

No existing storage objects, keys, templates or raw scans were opened/exported.
The original firmware binaries were inspected offline, not executed or patched.
The source-defined TEECS_OpenSession image path exists, but supplying TA bytes
cannot be assumed to fix a storage-readiness gate; it was not attempted after
this failure. The original signed TA remains unchanged.

Read-only vendor inode metadata reports fingerprint candidate size 2,844,141;
SHA-256 `6dde50a963812a230d1d0f11abfa98d960b523461eb6bacd7fd55402d6d028ca`,
identical to the owner's extracted candidate. This proves byte equality, not
secure acceptance, compatibility or a valid signature. Vendor inode time is
2021-10-31; folder naming alone is not reliable firmware provenance.

**Required next integration input:** firmware-compatible Samsung TEEGris 3.1
normal-world trusted-storage service ABI/implementation, including startup,
backing-store compatibility, recovery and authorized service identity. It must
preserve the existing storage and run natively on Linux/glibc. Also required
later: fingerprint TA session/command contract and supported trusted enrollment
credential issuer. Current Nuxel PIN verification is not a hardware auth token.

The public Samsung overview describes architecture but supplies no exact storage
service contract. The available kernel source specifies transport/context/session
messages, not this storage service. No reviewed evidence proves private signing
keys are required. No reviewed material supplies a safe, supported replacement
storage implementation. Do not invent its private commands, reset/recreate the
store, impersonate tzdaemon or clear readiness/integrity checks. A compatible OEM
SDK/service contract is the next concrete dependency, not permission to flash.
No support message has been sent on the owner's behalf.

Sources: [Samsung overview](https://developer.samsung.com/teegris/overview.html),
[GP client API](https://globalplatform.org/specs-library/tee-client-api-specification/),
[pinned transport source](https://github.com/Linux4/android_kernel_samsung_exynos9820/tree/f7194c1d15eded1c2a1a4dc63825b26103435cc0/drivers/misc/tzdev).
The later TEEgris 5.0 security target is architectural reference only, not a 3.1 ABI.

## Product changes and deployment

- Provider no longer claims Android loader impossibility. Missing/unavailable,
  unreadable, invalid-format and candidate TA inventory are distinct; accepted
  remains unknown. File presence never enables authentication.
- Settings removes an existing hardcoded PIN default; stored credentials are
  untouched. Existing source already references the requested scanner artwork.
- Phone initially returned HTTP 404 for the image. Installed the exact
  `assets/nuxel-fingerprint.png` to `/usr/share/nuxel/assets/`; HTTP 200 and SHA-256
  `1ab88d25fd56ef34c586e5dfed7f8ceb14d03d709c92b37202e2c7a88dc53ecd` verified.
  Added this asset to the live payload manifest so future updates retain it.
- Only diagnostic executable and missing artwork deployed. Provider/Settings
  source corrections are not hot-activated. Shared bridge restart has
  RuntimeDirectoryPreserve=no and can remove runtime security state; no restart
  was necessary to establish the blocker or serve the image.
- No production broker or successful biometric channel is claimed. Existing
  public result rejection and independent PIN behavior remain in place.

Rollback: remove only the newly added artwork and
`/root/nuxel-fingerprint-diagnostics/context-probe` if desired; no service unit,
credential, firmware or existing storage was replaced. Temporary probe source and
artwork verification files under /tmp are disposable. No proprietary files in Git.

## Acceptance

| Check | Outcome |
| --- | --- |
| QBT2000/QCOM identity and root-only nodes | PASS, detection only |
| Kernel startup deployment | PASS, driver completion log |
| Native glibc context initialization/finalization | PASS, real secure replies |
| Fingerprint preparation | BLOCKED, trusted storage not ready |
| TA acceptance / fingerprint caller authorization | PENDING behind storage gate |
| Secure enrollment authorization | PENDING; trusted issuer not established |
| Settings enrollment, progress, secure inventory | BLOCKED |
| Owner unlock attempts | BLOCKED; 0 attempted, 0 verified |
| Wrong/no finger, deletion, re-enrollment | BLOCKED |
| Hardware cancel/timeout/replay/crash recovery | BLOCKED; offline refusals are not hardware evidence |
| PIN fallback regression tests | PASS offline; live result recorded separately |
| Exact artwork served by phone | PASS HTTP/hash; visual physical acceptance pending |
| Network continuity / no reboot | PASS at before/after observations |
| Suspend/resume, cold boot, persistence | PENDING, not performed during tethering |
| Background biometric CPU/battery | PENDING; no daemon enabled |
| Android runtime dependencies in diagnostic | PASS, none |

Tests: 20 Python fingerprint/PIN/v086 tests pass; C reply-framing tests pass;
Settings/Home JS syntax pass; release asset/version gate passes. A84 legacy script
passes. A80 had 8 historical failures; two fingerprint assertions were corrected
(they required fake edge enrollment/obsolete metadata fields). Remaining six
are old boot/auth/mode-switch source-text checks and missing jsdom; not a new
fingerprint runtime regression and not reported green. The unittest module-form
v086 invocation failed import on this host; pytest invocation passed 6/6.

Final diagnostic rebuild after reply-origin validation again returned zero for
context initialization and finalization. ELF dynamic dependencies list only
`libc.so.6`. Boot ID and networking remained unchanged. Live payload gate passes
with 796 files after adding the artwork. `git diff --check` passes.

## Final normal credential recovery

The display timeout had locked the phone during research. One authorized PIN
verification through the normal Home-scoped authenticated HTTP security/unlock
flow succeeded with verify_as=pin; subsequent authoritative security/status
reported locked=false and mode=pattern. The existing lock method and credential
were preserved. The credential was supplied privately on stdin, not an argv,
environment variable, source literal or logged request. This is a **PIN fallback
PASS**, not fingerprint acceptance. Normal display-timeout policy remains active.

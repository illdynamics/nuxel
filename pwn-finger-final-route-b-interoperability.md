# Route B — independent native interoperability: source review and next evidence

Date: 2026-12-14. Baseline 927d34944cac2d97a14e1837cb6b6da41a73ba29, PR #130.
Native aarch64/glibc remains the target; no Android runtime exception in this route.
No phone access or firmware packs in this review environment. No protocol implementation,
device access, storage mutation, reboot, flash, or biometric operation was performed.

## 1. Phase 1/2: reuse existing evidence

Read the breakthrough dossier and earlier firmware/TEE findings. The reported normal-world
components are tzdaemon, tzts_daemon and libteecl/libiwt, with storage-related signed TAs.
The owner has recovered the firmware packs on the Mac; the current reviewer cannot access
them. The prior findings name the service candidates and stock init ordering. Do not
rediscover these from scratch. Historical native context success and BUSY/storage-not-ready
failure are not proof of an authorized storage session or TA acceptance. No private wire
contract is established. The production provider remains fail-closed.

## 2. New cross-port evidence

### UBports / Ubuntu Touch, exact beyond2lte

- https://devices.ubuntu-touch.io/device/beyond2lte/release/xenial/
  lists Fingerprint reader with the Working indicator (also labels the port Abandoned
  and Halium 10.0). This is a reported working reference, not a fresh reproduction or
  evidence of zero Android userspace.
- https://gitlab.com/ubports/porting/community-ports/android10/samsung-galaxy-s10/samsung-exynos9820
  is the device adaptation linked by the official device page. Review historical
  Halium-10 branch/release provenance and public documentation from the Mac. The raw
  halium-12 README could not be opened in this review; do not assume the newer branch
  implements the old working fingerprint behavior.
- https://docs.ubports.com/sv/latest/porting/introduction/Intro.html describes Halium
  as a hardware adaptation with Android-derived system components and vendor blobs.
  It is useful as a reference only, not a permissible dependency for Route B.
- Community contact listed by UBports: https://t.me/utbeyondxlte.
  No message sent. Owner can ask for public documentation, known-good versions and
  supported native interoperability work, without requesting security bypasses or secrets.

### Independent S10Plus_Linux / Droidian

Source pin b194b70acf90c0f2d0b9b312aa0f6288cf0a710c, read via GitHub:
- https://github.com/gangg111/S10Plus_Linux/blob/b194b70acf90c0f2d0b9b312aa0f6288cf0a710c/docs/R21-czytnik-palca.md
- https://github.com/gangg111/S10Plus_Linux/blob/b194b70acf90c0f2d0b9b312aa0f6288cf0a710c/droidian/README.md

The first is an independent QBT2000 investigation. It reports secure sensor ownership,
the same vendor trustlet and normal-world service family, and a TEE startup problem
under a different experimental kernel/boot path. The second explicitly says enrollment
fails in the vendor HAL. The root README's partial status is not a successful matcher.
Do not import their kernel changes, flash images, copy device-specific storage, or treat
their conjectures about integrity checks or RPMB as proven on our device. Their secure OS
build date is different and their measurements are not Nuxel measurements. Their
documentation provides a useful negative result and possible collaboration lead, not
a qualified native storage contract.

### Tizen native TEE framework

- https://docs.stg.tizen.org/application/native/api/mobile/6.0/group__CAPI__TEF__MODULE.html
- https://samsung.github.io/TizenFX/API10/api/Tizen.Security.TEEC.html

Samsung's Tizen ecosystem exposes a native GP client API; documentation describes vendor
implementation dependence and partner privilege requirements. This is a new avenue for
locating public or licensed native integration material. It is not proof of a glibc
storage service compatible with Exynos9820 TEEGris 3.1.

### Other references

- https://docs.kernel.org/userspace-api/tee.html describes separate client/supplicant
  roles in generic Linux TEE.
- https://optee.readthedocs.io/en/latest/architecture/secure_storage.html describes the
  architectural distinction between REE backing storage and trusted storage semantics.
  Neither provides Samsung's wire protocol. Do not substitute their ABI.
- https://github.com/LineageOS/android_device_samsung_exynos9820-common/blob/lineage-23.2/proprietary-files.txt
  corroborates the proprietary service family, not a native replacement.
- https://developer.samsung.com/teegris/overview.html documents the general platform.
  No compatible native storage contract located in the reviewed public material.

## 3. Route B qualification boundary

User's proposed clean-room approach requires actual evidence of the supported service
contract before implementation. This review has no owner firmware binaries and therefore
cannot validate binary offsets, command sets, or storage layout. Static imports and
strings are not a complete implementation spec. Do not derive a readiness claim from
a daemon launch or a local test fixture. Avoid speculative private secure-world commands
and any change to access controls. Interoperability must retain genuine process identity,
signed TA acceptance, trusted enrollment authorization and protected storage semantics.

IMPORTANT: a fresh REE backing directory is not an isolated secure-world instance.
A real TEE can retain global state, device-bound keys, secure counters and provisioning
state independent of the Linux path; startup against an empty directory may itself have
side effects. No first live test using an alternate directory until a supported test
mode or isolated development hardware with a documented safe procedure is established.
Owner approval is necessary but does not demonstrate technical isolation. No in-memory
or factory provisioning experiment on production. Do not treat successful session
preparation as readiness or accepted TA execution.

## 4. Prioritized next action

A. On Mac, inspect public UBports historical adaptation documentation and published
supported integration configuration, identify exact firmware and version provenance;
request public native service documentation from community maintainers if owner approves.
Use the known-good Halium report as comparison, not as a deployment plan.
B. Review available Tizen native SDK/source documentation for an authorized,
version-matched platform integration, separating client API from storage service.
C. Reconcile this with the existing Mac firmware inventory, exact target secure OS,
supported licensing and the pending Samsung reply. No new blind device diagnostic.
D. If a valid native service contract is obtained, implement in an isolated offline
fixture environment, verify fault handling and durability, then seek supported isolated
qualification and explicit approval for deployment. If not, record precise missing
evidence and keep the provider fail-closed. No placeholder daemon.
E. After actual secure readiness and authorized TA/issuer, follow existing broker,
foreground enrollment and owner 60-second lockscreen loop; preserve PIN and network.

Status: external reference research PASS; native storage contract BLOCKED;
implementation BLOCKED; physical enrollment and matching BLOCKED; no change to
engineering readiness estimate justified by external reference alone.
Keep PR #130 draft, no merge/release. This document supplements, not replaces,
pwn-finger-final-breakthrough-dossier.md and its qualification gates.

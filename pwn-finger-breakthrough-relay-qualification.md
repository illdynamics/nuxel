# Native storage relay qualification — review of 64de4473

## Implemented offline

- Native C synthetic transaction fixture: bounded opaque objects, transactional
  staging, read isolation, conflict detection, abort and range enforcement.
  This is a fixture, not a persistent service, Samsung protocol or credential
  handler. No file or device access, no runtime service, no biometric authority.
- Actual client implementation: refuse unsupported session-open operations and
  memory references before transport, fix prepare-error registration cleanup
  and origin reporting, invalidate session on malformed invoke reply. Rejection
  test links the actual client. CI compiles the complete experimental loader
  but never runs it.
- Locally verified exact fixture sources with warning-clean C11 and ASan/UBSan.
  Full branch, target and new client validation remain pending CI/agent.

## What the previous work establishes

The kernel client transport and ordinary API structures are characterized.
The full native client and driver loader build on the target according to the
agent evidence, but have not been qualified against the secure world. The
current-state report itself says exact SST command IDs remain unknown.
Storage format markers and observed files do not establish transactional,
ownership or rollback semantics. Static imports do not prove an execution
environment or service identity is authorized. The EFUL1 bootloader does not
prove the currently installed vendor image is EFUL1. Stock rc and earlier
runtime references indicate storage readiness precedes the driver-loader stage;
the newly proposed opposite order needs supported evidence, not a live guess.

## Required before any native storage adapter is attached

1. Obtain a compatible supported storage-service contract or original authorized
   native component, including lifecycle, message semantics, authorization,
   storage preservation, durability and recovery. No guessing on production.
2. Qualify against supported isolated fixtures; a fresh REE directory and a
   filesystem snapshot do not roll back secure-world persistent counters,
   provisioning or device-bound state. Do not copy or inspect production
   credential data to construct fixtures.
3. Independently validate the existing experimental client and loader against
   supported references; compile and layout tests do not prove live behavior.
   Remaining client gaps include memref marshalling, shared-memory ownership,
   cancellation, driver lifecycle/ordering and crypto policy. Do not silently
   ignore missing behavior or force a policy value.
4. Only with a supported safe deployment and explicit owner approval, qualify
   storage readiness and authorized TA/client/enrollment operations. Preserve
   network and PIN, and do not mount/modify production storage as an experiment.
5. Wire an authenticated private broker; real owner enrollment, non-unlocking
   match and physical lockscreen testing. Keep all production biometric gates
   false until actual qualification. No result injection or identity spoofing.

No full tzdaemon port is claimed, no secure-world or device change was made.
Keep PR #134 draft, do not merge #130/main or bump/release. If a compatible
vendor reference is available, qualify it separately; no authorization bypass.

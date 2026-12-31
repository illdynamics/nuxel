# Fingerprint tooling

Recovered source for TEEGris/Gatekeeper diagnostics, native backend integration, authorization-window management, enrollment/verification, and regression tooling.

**Safety:** some tools can interact with trusted applications or a bounded owner-storage window when run on a physical device. The rescue did not execute them. Do not run against protected EFS/RPMB/secure-storage contents, and never copy templates, keys, handles, credentials, or authentication data into Git.

## Tools

- `fingerprint_provider.py` — bridge/provider integration source.
- `native_tee_backend.py` — native TEE backend integration source.
- `r9_monitor.py` — authorization/session monitor; requires explicit owner authorization and review before use.
- `teegris-client.c`, `teegris-client.h` — native TEEGris/Gatekeeper client source.
- `a80-fingerprint-enroll` — owner enrollment wrapper; requires explicit vault unlock and authorization.
- `owner-storage-window.sh`, `launch-tzdaemon.sh`, `launch-tzts.sh`, `nuxel-start-fp-runtime.sh`, `nuxel-start-fp-runtime-service.sh` — bounded runtime helpers with device-specific assumptions.

## Dependencies and limits

Python 3 and native libc/TEE headers are required for a rebuild; runtime deployment needs root/systemd and vendor TEE components on the handset. Verification is offline only in `scripts/manifests/qualification-results.json`; physical qualification is not claimed. Protected security storage and authentication material are intentionally excluded.

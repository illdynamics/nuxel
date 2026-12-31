# Fingerprint tooling

Recovered source for TEEGris/Gatekeeper diagnostics, native backend integration, authorization-window management, enrollment verification, and regression tooling.

**Safety:** tools may open a bounded storage window or interact with trusted applications when run on a device. Rescue did not execute them. Do not run against protected EFS/RPMB/secure-storage contents, and never copy templates, keys, handles, or credentials into Git. Use `owner-storage-window.sh` only under authorized owner supervision with an explicit rollback plan.

## Tools
- `fingerprint_provider.py`, `native_tee_backend.py`: bridge/provider integration source.
- `r9_monitor.py`: authorization/session monitor.
- `teegris-client.c`, `teegris-client.h`: native TEEGris/Gatekeeper client source.
- `a80-fingerprint-enroll`: owner enrollment wrapper; requires explicit vault unlock and authorization.
- `owner-storage-window.sh` and runtime launchers: bounded owner-authorized runtime helpers; fail-closed identity checks.

Dependencies: Python 3, native libc/TEE headers for compilation, root/systemd and device-specific vendor TEE runtime on the handset. Verification: offline syntax/hash captured in `scripts/manifests/qualification-results.json`; physical qualification is not claimed.

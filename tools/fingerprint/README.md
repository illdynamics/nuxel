# TEEGris context diagnostic

This is not a fingerprint backend, health attestation or unlock authority.
It uses Samsung's published pinned kernel ABI, its own real process identity,
and native Linux/glibc. It never invokes a fingerprint TA command or imports an
image. `--prepare-fingerprint` tests the source-defined preparation stage for
only the QBT2000 fingerprint UUID; it can fail before TA acceptance.

Before running, reconcile the live kernel source, effective TZDEV panic/lifecycle
options, startup logs and safe close path. The current-device review and actual
results are in `evidence/pwn-finger-final-20261214/native-teegris-findings.md`.
Do not generalize this safety review to another kernel. Invocation is explicit,
root-only on the tested device, requests process termination after ten seconds,
and has no retries. An uninterruptible kernel wait may delay signal delivery;
the alarm is not a hard completion bound. A timeout does not imply secure-world
cancellation.

Build on aarch64 Linux:

```
cc -std=c11 -O2 -Wall -Wextra -Werror teegris-context-probe.c -o context-probe
./context-probe --context-only
```

After reviewing the context result and platform readiness, the optional
`./context-probe --prepare-fingerprint` reports a preparation response. It does
not open a fingerprint operation. Never connect this executable's output to
provider readiness or accept it as a biometric result. Do not repeatedly retry
a storage/authorization failure; obtain the supported integration contract.

ABI provenance: Linux4/android_kernel_samsung_exynos9820 commit
f7194c1d15eded1c2a1a4dc63825b26103435cc0, drivers/misc/tzdev/tz_common.h,
teec/iw_messages.h, teec/context.c and teec/session.c (GPL-2.0).

## Native normal-world groundwork

`teegris-context.h` owns the bounded context lifecycle, with explicit NEW,
ACTIVE, FINALIZED and UNCERTAIN states. The diagnostic uses this same code;
no additional secure-world requests are introduced. A malformed reply,
transport failure or nonzero result leaves the local context unusable, and
no automatic retry occurs. Each context needs its own transport/lifetime.
This is not a full GP library or a trusted-storage responder. The fixture
suite exercises the exact state code without opening a device.

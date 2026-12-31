# Native memory lifetime regression — follow-up to 212e78c5

The previous round confirmed the stock storage-before-driver startup order and
reported 33 passing Python tests and native C builds. It did not establish
storage-service readiness, a fingerprint session, enrollment or any unlock.

This follow-up corrects the registration range calculation (including the
unaligned prefix before page rounding), checks overflow before device open,
rejects double allocation before altering the original buffer, and tracks
library-owned mappings so release unmaps exactly those mappings while leaving
caller-owned storage untouched. The test links the actual client but wraps all
device opens, ioctls, memory mappings and closes; it cannot reach Secure World.
The exact client and test blobs passed strict C11 and ASan/UBSan locally on
Linux. CI now runs the same test. Device/CI requalification remains pending.

This is generic resource-lifetime hardening, not a new storage protocol,
daemon, enrollment authority or live readiness result. Retain the fail-closed
provider, preserve production credentials, and use only a qualified supported
backend and recovery procedure. No change to device state, no flash/reboot.

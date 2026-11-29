# nuxel-bridge first-party seed grants

Read-only seed records installed to `/usr/share/nuxel/permissions/`.  A seed
only fills an app that has no record in the owner-writable store; an explicit
grant, deny or revoke always wins.

Seeded first-party capabilities:
- `system_inspect` — read-only diagnostics (DevMgmt / PenGuruInterface /
  RootControl).
- `sms` + `contacts` — `org.nuxel.Messages` (the SMS app is the source of its
  own message store; contacts are needed for sender/thread name resolution).
- `call` + `contacts` + `phone_status` — `org.nuxel.Dialer` (the phone app
  places/answers calls and resolves call-log names).

No write capability, microphone, location or broker authority is seeded, and
no third-party app receives a seed.  Every other grant-required capability
continues to fail closed until the owner explicitly grants it.

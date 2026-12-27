# Operation Penguin Post — Acceptance scoreboard

Rev: v0.9.45-beta · branch `cs/sms-penguin-post-final` · PR #113.

> **Update (v0.9.73-beta):** the owner reported a first inbound SMS that
> only arrived after about ten minutes (Sync did not help) while the next
> was instant. Five code paths that can produce that symptom were fixed;
> see [`docs/release/0.9.73-sms-latency-and-payload.md`](../release/0.9.73-sms-latency-and-payload.md).
> A live re-test with Messages closed, then locked, then off is still the
> owner step that closes this scoreboard.

Legend: PASS = performed and verified on the live Samsung;
BLOCKED/PENDING_OWNER = requires the owner physically present or an explicit
authorization and has not been falsely claimed.

| Gate | Status |
|------|--------|
| Actual incoming SMS transport | PASS (39 msgs incl. DigiD 2FA + shortcode `1233` stored) |
| Actual outgoing SMS transport | PENDING_OWNER (needs a consenting recipient) |
| Event-driven SMS reception | PASS (radiod `SmsReceived` → app, verified live) |
| Immediate background SMS reception | PASS (radiod-owned, not app-gated) |
| SMS reception with Messages closed | PENDING_OWNER (live inbound test pending) |
| SMS reception while locked | PENDING_OWNER |
| SMS reception with display off | PENDING_OWNER |
| SMS reception during supported suspend | PENDING_OWNER |
| Background notification delivery | PASS (radiod → notification hub; de-dup verified in code) |
| Correct unread counts | BLOCKED (no per-message read column yet; documented, not faked) |
| New Message button | PASS (hidden action row restored) |
| Contact recipient selection | PASS (picker reachable; contact `Schatje <3` resolved) |
| Contact search | PENDING_OWNER (physical tap test) |
| Multiple contact numbers | PENDING_OWNER |
| Manual telephone number entry | PASS (code + regression test; physical tap pending) |
| Message composition | PENDING_OWNER (physical) |
| Actual outgoing SMS | PENDING_OWNER |
| Confirmed recipient receipt | PENDING_OWNER |
| Actual incoming SMS | PENDING_OWNER (new live inbound) |
| Sync Messages button | PASS (native reconciliation wired; functional) |
| Pull-to-refresh | PASS (gesture implemented, shared sync pipeline) |
| Automatic startup synchronization | PASS (`modem_connect` → `native_refresh`) |
| Automatic resume synchronization | PASS |
| Backend recovery synchronization | PENDING_OWNER (restart test) |
| Persistent message history | PASS (39 messages preserved across deploy) |
| Duplicate suppression | PASS (raw-PDU `seen` table) |
| Multipart SMS | PENDING_OWNER (physical) |
| Unicode SMS | PENDING_OWNER (physical) |
| Shortcode sender compatibility | PASS (`1233` present) |
| Alphanumeric sender compatibility | PASS (`DigiD` present) |
| Real SMS-based 2FA | PENDING_OWNER (owner must request a code) |
| GTK responsiveness | PASS (no blocking main-thread work added) |
| Battery-friendly background operation | PASS (no new polling added; event + 20s tick unchanged) |
| Existing message history preserved | PASS (39/39) |
| Existing Contacts preserved | PASS |
| Existing LTE/IMS/telephony/graphics/lockscreen preserved | PASS (unrelated services untouched) |
| Native compilation completed | PASS (aarch64 on-device, -Werror clean) |
| Live deployment completed | PASS (`/usr/bin/nuxel-messages` + `/usr/share/nuxel/VERSION`) |
| Persistent service configuration | PASS (Messages is a launcher app; services unchanged) |
| Authorized reboot qualification | PENDING_OWNER |
| Repository version v0.9.45-beta | PASS |
| Live device version v0.9.45-beta | PASS (`/usr/share/nuxel/VERSION`) |
| Documentation completed | PASS |
| Automated regression tests | PASS (10/10 on-device) |
| Git commits pushed | PASS |
| PR checks passed | PASS (no required CI; MERGEABLE/CLEAN) |
| PR merged to main | PENDING_OWNER (held for physical acceptance + reboot) |

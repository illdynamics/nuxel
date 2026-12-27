# Operation Penguin Post — Native SMS finalization (v0.9.45-beta)

Status: **code complete + native build + live deployment**, physical
owner-supervised acceptance gates pending (see Final scoreboard).

## 1. Original defect

The owner reported that the Nuxel Messages application appeared to be missing:

- the New Message (compose) action,
- recipient selection from Contacts,
- manual telephone-number entry,
- a manual synchronization option,
- and pull-to-refresh,

and that incoming SMS / SMS-based 2FA did not always appear immediately.

## 2. Actual root cause

The native SMS backend was **already implemented and working**. On the live
Samsung (`beyond2lte`, `SM-G975F`) the deployed `nuxel-radiod` was receiving,
decoding, deduplicating and persisting incoming SMS over the IMS transport and
owning the background desktop notification. At deployment time the native store
held 39 messages, including a DigiD 2FA message and shortcode `1233` messages.

The visible defect was in the **Messages GTK4 UI**: `build_list_page()` created
the action row containing the `New`, `Sync`, and `Import SIM` buttons and then
set it invisible with `gtk_widget_set_visible(head, FALSE)`. That single line
removed the only entry point to compose, the Contacts recipient picker, and
manual number entry — so all of that already-present functionality appeared to
be missing. The "Sync" button that did exist only imported from the SIM mirror;
there was no native reconciliation and no pull-to-refresh.

## 3. Implementation changes (this PR)

- `shell/nuxel-shell/nuxel-messages/main.c`
  - Unhide the conversation-list action row (`New` / `Sync Messages` /
    `Import SIM`).
  - Add `sync_messages_native()`: one reconciliation entry point that runs
    `GetSmsStatus` → `ListSms` → `GetSms` (the authoritative Radio1 snapshot)
    plus the additive SIM-mirror merge, with a `syncing` coalescing guard and
    a truthful last-sync timestamp.
  - Wire a visible "Sync Messages" button to that shared pipeline.
  - Add a native GTK4 pull-to-refresh drag gesture on the conversation list
    that triggers the same pipeline only when the pull begins while already at
    the top and exceeds a 96 px threshold (so ordinary scrolling never fires it
    and no scroll-position jump occurs).
  - Launch/resume auto-sync already ran `native_refresh()`; it now shares the
    same completion path.

The native backend (`tools/s10plus/s5000ap-05/`) is unchanged.

## 4. Native SMS architecture

- **Carrier → Shannon S5000AP modem → SIPC5 / IMS SMS transport → native
  `nuxel-radiod`**. `radiod` is the sole physical modem owner; it decodes
  GSM-7-bit / UCS-2 / multipart PDUs, reassembles concatenated messages,
  deduplicates via a `seen` table keyed on the raw PDU, persists atomically to
  `/var/lib/nuxel-radio/sms.sqlite3` (WAL, `synchronous=FULL`), performs the
  transport acknowledgement, emits the `SmsReceived`/`SmsStateChanged` D-Bus
  signals, and dispatches the background desktop notification with
  de-duplication and burst budgeting.
- **Radio1 D-Bus** (system bus `nl.nuxel.Radio1Bridge`): `SendSms(ss)→u`,
  `ListSms()→au`, `GetSms(u)→a{ss}`, `GetSmsStatus()→a{ss}`, `ResolveSms(us)→b`
  and the `SmsReceived(u)` / `SmsStateChanged(us)` signals. `SendSms` returns a
  durable local message id, not a delivery acknowledgement; only a matching
  TP-ST=0 status report establishes network delivery.
- **Messages app** listens for `SmsReceived` (instant) and also reconciles on a
  20 s tick and on launch/resume/sync, so a message radiod already persisted
  while the app was closed appears on the next render.

## 5. Background / notification behavior

`radiod` owns the one-and-only inbound SMS announcement (radiod → notification
hub). Messages never re-plays notifications on load/refresh/restart, so opening
or reconnecting cannot produce duplicates. Notifications respect the existing
privacy, sound and vibration settings of the notification hub.

## 6. Truthful message states

- `draft`, `sending`, `submitted`, `delivered`, `failed`, `unknown`, plus
  `receiving` / `received` for incoming SMS.
- `SendSms` success means "submitted", never "delivered".
- Ambiguous disconnects are never silently retried.

## 7. Proof on the live device (this run)

- New `nuxel-messages` built natively on the Samsung (aarch64, gcc 15.3.1,
  GTK4/libadwaita/json-glib), no warnings.
- Deployed to `/usr/bin/nuxel-messages`; the previous binary and
  `/var/lib/nuxel-radio/sms.sqlite3` were backed up first.
- Relaunched and verified: `modem_ready=1`, `ready=true`,
  `registration=ims-registered`, `domain=IMS`, `storage=available`; the app
  resolved 8 conversation threads including `Schatje <3`, `DigiD`, and
  shortcode `1233`, and all 39 messages remained intact.

## 8. Remaining limitations / pending owner acceptance

- **Unread counts**: the current native store has no per-message read/unread
  column, so the conversation list does not yet render an unread badge. This is
  recorded as a limitation, not silently faked.
- **Live physical acceptance (LIVE TEST A–I)**: real outbound SMS to a
  consenting recipient, real inbound/2FA reception, locked/display-off
  reception, and the authorized reboot qualification require the owner to be
  physically present and are therefore **PENDING_OWNER**, not marked PASS.
- **Reboot qualification** is **PENDING_OWNER** until one authorized reboot is
  performed and re-verified.

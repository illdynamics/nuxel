# 2026-11-30 (seventh pass) — dialer DTMF crash fixed, IMS/voice/audio status fixed, earpiece default restored

Handset: `root@10.100.10.1:2022` (key `~/.ssh/nuxel-tri-link_ed25519`).

## 1. Dialer crash on `#` / `*` (FOUND and FIXED)

The dialer SIGSEGV'd whenever a DTMF reply arrived. Core dump backtrace
(`core.nuxel-dialer.1000...36699`):

```
#0 0x0000000000000000 in ?? ()
#1 0x406988 complete ()          <- nuxel-radio-client.c
#2 0x406a54 result_ready ()
```

Root cause: `nuxel-radio-client.c` `complete()` unconditionally called
`r->callback(reply,error,r->user)`. In-call DTMF (`on_in_call_digit`) issues
`nuxel_radio_call(..., "SendDtmf", ..., "call:audio", NULL, NULL)` — a NULL
callback. When the SendDtmf reply came back, `complete()` jumped through the
NULL function pointer -> SIGSEGV. This is why pressing `*`/`#` killed the app.

Fix: `complete()` now calls the callback only when non-NULL:
```c
if (r->callback)
    r->callback(reply, error, r->user);
```
Affects `shell/nuxel-phone-data/nuxel-radio-client.c`. Rebuilt `/usr/bin/nuxel-dialer`.

## 2. IMS / voice / audio status shown as "unknown" (FIXED)

`radiod`'s `GetVoiceStatus` returns `a{ss}` with keys:
`registration, call_list, pending, audio_route, ims, volte, calls, ...`

The Dialer read the WRONG keys (`ims_registered`, `voice`, `call_audio`), which
radiod never emits, so the status line always printed `IMS unknown · voice
unknown · audio unknown`. Fixed `native_status()` to read the real keys and map
them to an honest one-line status:

- `ims` ("implemented")  -> "IMS ready"
- `volte` ("available")  -> "VoLTE ready"
- `audio_route`          -> "earpiece"/"speaker"

Also widened the `modem_ready` fallback to accept `ims=implemented` and
`volte=available` (an LTE-only CS-DENIED subscription still has working voice).

## 3. Earpiece default restored in the call manager (FIXED)

`audio_call.c` already defaulted to EARPIECE, but `call_manager.c`
`alloc_call()` still set `c->route = RTP_ROUTE_SPEAKER` (with a stale "no working
earpiece receiver" comment). On every call activation the manager overrode the
earpiece with speaker, so the journal showed `audio_route_applied` churning
earpiece->speaker and `GetVoiceStatus` reported `audio_route: speaker`.

Fixed `alloc_call()` to `RTP_ROUTE_EARPIECE`. Rebuilt + reinstalled
`/usr/libexec/nuxel/nuxel-radiod` (379088 bytes). Live call now stays on
`route:earpiece`, no churn.

## 4. 1200 dial (this pass)

Call reached `active` (id 1). Route held on `earpiece`. Even RTP local port
(32658). `VoiceRtpTx` climbs (177); `VoiceRtpRx=0`, `VoiceRtcpRx=0` — inbound
RTP remains absent (carrier-side condition documented since tel08, not fixable
from the handset). Awaiting owner `*`/`#` confirmation.

## Backups on device
- `/usr/bin/nuxel-dialer.bak-dtmf-<ts>`
- `/usr/libexec/nuxel/nuxel-radiod.bak-route-spkr-<ts>`
- `/root/nx-radio-final/call_manager.c.bak-route-spkr-<ts>`

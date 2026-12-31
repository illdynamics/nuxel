# M23B R14 · 31 December 2026

Branch `cs/pwn-cam-m23` entered at `cffa1104`, equal to live origin.
Boot `88f0728b-1744-4c4e-bef5-2b2ae0afbc0d` continued from
[R13](mission23b-r13-final-acceptance.md). Its [checkpoint](evidence/m23b-r13/checkpoint-ledger.json),
source comparisons, five-sensor reconciliation and DMA-BUF results stand.
All 22 [manifest entries](evidence/m23b-r12/runtime.sha256) matched at entry.

## Chrome startup

Used the [R9 page](evidence/m23b-r9/webrtc.html) and
[R12 loopback server](evidence/m23b-r12/serve.py) at
`http://127.0.0.1:18743/`. The origin started at Ask without a camera
exception. Installed Chrome 157 ran on the UID 1000 Wayland session and
user bus with `--ozone-platform=wayland --disable-gpu` and the normal profile.

At 12:38:37 CET the first launch (329101) exited 139. The system journal
reported SIGSEGV in xkb_state_update_mask. The retry started with the
session keyboard visible, C.UTF-8 locale and explicit Wayland environment.
This establishes recovery only. The cause of the crash remains unconfirmed.

The default Secret Service alias changed from / to the Default Keyring
collection. Locked was false, the prompter was gone, Chrome (331087) had
the M23B title and the server received the page's enumeration at 12:39:37.
Secure context was true with zero camera inputs before consent. No password
was read or entered by the agent.

# Mission 12 experimental qualification artifacts

`qualsensor-rel.py` is recovered from `/root/pw-fix/qualsensor-rel.py`.
Cleanup now matches the exact configured ISP executable and exact marker argument,
including the experimental `nuxel-isp-rel` name. Consumer timeout also executes
worker cleanup. This harness reports measurements; its historical `ok` flag only
means some buffers arrived and MUST NOT be interpreted as Mission 12 acceptance.

`async-ring.experimental.patch` backports the buffer-ID exchange visible in the
recovered PipeWire 1.6.12 source into the existing experimental 1.4.11 tree.
Apply with `patch -p1`; rebuild using `ninja -C /root/pw-fix/build`.
It is NOT a qualified production fix. The base experimental tree already contains
other changes; this patch alone does not reproduce that whole tree.

Client-only test against stock daemon failed: 365 delivered buffers in 60 seconds,
last delivery at 12.13 seconds, while physical capture processed 1829 frames with
zero source gaps. Candidate library SHA-256:
`0c2addfbf9f75f807effb92de64933ceeabad6c9539b997e77b02c8ae5ba7556`.
No busy checks or reference counts were bypassed.

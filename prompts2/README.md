# NUXEL prompt archive — `prompts2`

Recovered from all local branches, remotes, and tags (`git for-each-ref`), not just `main`.
Where the same file existed in several branches, the newest branch/ref version was taken; byte-identical duplicates were collapsed.

## Totals

- Prompt documents: **677** (manifest lists every path, blob SHA, and how many refs contain it)
- Unique contents (blobs): **567**; repeated content remains only when it lives at a genuinely different archive path
- Numbered PWNAGE missions recovered: **104** numeric IDs, from **2000** through **105100** (including the `104A00`/`104B00`/`104C00` letter missions)
- Mission series: `full-pwnage-*`, `pwnage-*`, `snakepwn-*`, plus the `NUXEL-A*` uberprompts and camera/SSP/mobile pack prompts

## Layout

- `prompts/` — the old historical `prompts/` tree (the main lost stash)
- `pwn/`, `pwn-cam/`, `pwn-mob/`, `pwn-ssp/`, `pwn-mobile/`, `pwn-nfc/`, `pwn-finger/` — mission-specific prompt trees
- `nuxel-pwnage/` — older PWNAGE 60000–69000 copies
- `NUXEL-063-BLOCKER-REPAIR-PROMPTS/` — the 31 blocker repair prompts + reference sheets
- `NUXEL_CAMERA_RECOVERY_V2/`, `NUXEL_SSP_CONTINUATION_PACK/`, `NUXEL_SSP_RECOVERY_V2/`, `penguru-squad/`, `packs/` — continuation packs and handoff prompts
- `RECOVERY-MANIFEST.tsv` — every recovered file, blob hash, ref count, and a ref containing it

## Gaps (checked across every ref)

These numbers have no prompt file under any name in any branch, tag, or remote — they are not recoverable from this repo:

`5000`, `6000`, `7000`, `13000`, `48000`, `59000`, `74000`, `75000`, `76000`, `77000`, `78000`, `79000`, `98000`

Notes:
- `48000` exists only as a **report** (`docs/beta-finalization/live/PWNAGE-48000-KBASE-GPU-REPORT.md`); it was copied into `prompts/PWNAGE-48000-KBASE-GPU-REPORT.md`.
- `98000` exists only as `prompts/98000-report.md` (recovered).
- `full-pwnage-104000.md` is **an empty file in every ref** — that was how it was committed. `104100`–`105100` are fully present.
- `13000` exists as `penguin-launcher-fix-13000.md`, alongside the `NUXEL-A65-…14000` uberprompt.
- `5000`/`6000`/`7000` are covered by the `SNAKEPWN-5000/6000/7000` named uberprompts rather than numbered PWNAGE files.
- `59000` exists as `full-pwange-59000.md` (original spelling with the typo).

## Verify

```sh
ls prompts2/prompts | sort -V | tail
column -t -s $'\t' prompts2/RECOVERY-MANIFEST.tsv | less
```

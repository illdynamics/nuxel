# Device-tree utilities

Recovered from `~/.local/bin/` on the Fedora host:

- `bin/dtbdump.py` — dump a DTB as DTS, JSON or DTB.
- `bin/fdtmerge.py` — merge two DTBs/JSON/fs trees.
- `bin/jsonfdtdump.py` — convert JSON device-tree input to DTS/DTB/JSON.

Only the hard-coded `/home/wicked/.asdf/...` interpreter line was changed to
`#!/usr/bin/env python3`. Original hashes are in the tooling manifest.

## Dependency

All three tools import `pyfdt` (captured as pip package `pyfdt 0.3` in the
recovered Python 3.11 environment). Example for a fresh environment:

```bash
python3 -m pip install pyfdt==0.3
```

## Known source issue

`fdtmerge.py` preserves the recovered implementation, which opens direct DTB
inputs without binary mode (`open(args.in_dtb1)`), unlike `dtbdump.py`. This was
not altered during copy-only rescue. Prefer JSON/DTBS inputs or review/fix that
line before relying on direct binary DTB merging.

These utilities are offline file transforms. They do not access hardware and
were not executed as part of the rescue.

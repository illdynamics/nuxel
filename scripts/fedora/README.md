# Fedora R3 recovered tooling

These files were selected from scoped Fedora 43 engineering locations, copied to
the private vault, hashed, sanitized where required, and statically validated.
See [`../tooling-manifest.tsv`](../tooling-manifest.tsv) and
`~/x/nuxel-scavenge-vault/fedora/inventory/fedora-copied-files.jsonl` for exact
provenance.

At the start of Fedora R3 capture, no R1/R2 ledgers or Mac vault were present.
The R1 handset rescue commit `a3b66cfd` arrived on `origin` during delivery and
is now integrated through `scripts/manifests/*.json` and the unified manifest;
no R1 file was modified by R3. The R2 Mac VM/toolchain rescue (`00caae94`) is integrated under `vm/inventory/` and `docs/engineering/`; its raw private vault was not accessible to R3.
Nothing was removed or modified on the Fedora source host.

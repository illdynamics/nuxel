# R3 provenance for historical Nuxel tools

Recovered from the non-Git directory `/x/nuxel-tools` on the Fedora host:

- `README.md`, `SOURCE-AUDIT.md`, `EXECUTION-ORDER.tsv`
- `prompts/01-*.md` through `prompts/31-*.md`
- `run-88-pr-queue.py`

These are historical **v0.6.3-beta** assets. The queue runner expects a
different extraction layout (`data/blockers.tsv`, `data/components.tsv`,
`blocker-prompts/prompts`, and component prompt branches) that was not present
under `/x/nuxel-tools`. It is preserved as history and classified
`REVIEW_REQUIRED`; it was not executed.

A 152 KiB concatenated reference copy (`ALL-31-REPAIR-PROMPTS-REFERENCE.md`)
was retained in the private vault as a near duplicate and not committed.

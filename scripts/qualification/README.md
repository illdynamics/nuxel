# Qualification tools

Recovered and categorized Nuxel qualification engineering material.

Supported target: Galaxy S10+ beyond2lte/SM-G975F (primary, source-backed/physical identity verified); Galaxy S10 beyond1ltexx (secondary, source-backed only).

## Safety
Treat recovered scripts as untrusted engineering source. Inspect before use, select an explicit device, prefer dry-run/preflight, preserve backups, and require confirmation for any destructive or flashing operation. This mission only performed read-only extraction and offline validation.

## Verification
See `scripts/manifests/tooling-inventory.json`, `tooling-provenance.json`, and `qualification-results.json`. Verification level is recorded per tool; no physical qualification is implied by local checks.

## Limitations
Directory scope is bounded by the staged rescue inventory. Device-specific proprietary binaries, secrets, protected storage, large images, and inaccessible vendor stages remain in the restricted local vault and are intentionally excluded from Git.

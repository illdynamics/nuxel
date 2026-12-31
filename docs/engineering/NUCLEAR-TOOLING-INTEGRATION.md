# NUCLEAR release / integration opportunities

This catalog keeps three source classes separate so future autonomous agents can
select the correct implementation instead of flattening newer and historical
variants:

1. **Production repository tools** under `scripts/camera`, `scripts/fingerprint`,
   `scripts/gnss`, `scripts/nfc`, `scripts/audio`, `scripts/telephony`,
   `scripts/gpu`, `scripts/sensors`, `scripts/networking`, `scripts/power`,
   `scripts/diagnostics`, `scripts/qualification`, `scripts/maintenance`, and
   `scripts/boot`.
2. **Platform-specific host tools** under `scripts/fedora/` and
   `scripts/nuxel-adb-flash-pack/` / `scripts/s10plus-debug-pack/`; Fedora
   Linux, macOS host, and Samsung device assumptions are documented in their
   local READMEs and provenance rows.
3. **Historical private vaults** under `~/x/nuxel-scavenge-vault/`; raw
   originals, old variants, and unsafe/unbounded helpers stay outside Git.

For a future NUCLEAR integration use these rules: inspect the provenance and
safety class first; prefer exact SHA-256 matches; preserve source-backed
hardware variants; never replace a qualified current main implementation with
an archival copy; and route device-mutating or service-mutating helpers through
explicit authorization, dry-run, backup, and rollback gates. VM material is
preserved as historical documentation only and is out of scope for SCOOP01B.

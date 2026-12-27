# PWN TEL IN FINAL — recovered audit trail (sanitized)

The historical live telephony evidence transcripts are intentionally not
committed to the feature branch. They contain handset call metadata, raw SIP
frames and subscriber-identifying material that must not be published.

Offline conclusions from those traces are retained in the owning engineering
ledgers.  Evidence classes used by this branch:

- **Source-confirmed**: deterministic host tests exercise the exact production
  parsing, transaction and call-manager code.
- **Loopback-confirmed**: real UDP loopback harness with a synthetic peer; not
  a carrier or handset observation.
- **ARM64-built**: cross-compiled AArch64 ELF verified by file/readelf; not
  deployed or run on the handset.
- **Handset/owner**: pending.  No caller, number, token, credential, raw SIP
  body or private journal is published here.

See `pwn-tel-in-final-current-state.md`,
`pwn-tel-in-final-implementation-plan.md` and
`TELEPHONAGEDDON-R2-RESURRECTAGEDDON.md` for current gates.

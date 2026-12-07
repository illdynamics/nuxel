# Smart AudioBook Player sidecar fixtures

Automatic parsing of `position.sabp.dat` is **disabled** until a genuine,
legally redistributable sample is available and its layout is documented here.

To enable a parser:

1. Place a real sidecar under `tests/fixtures/sabp/<format-name>/position.sabp.dat`
   together with `NOTES.md` describing the app version that wrote it and the
   known listening position (file + timestamp).
2. Write a unit test in `tests/test_migration.py` that asserts the parsed
   values, including the overall-timestamp resolution.
3. Implement the parser in `nuxel_bookplayer/migration.py` and add it to
   `VERIFIED_FORMATS` keyed by the detected kind.
4. Verify the sidecar bytes are unchanged after import (`snapshot_sidecar` /
   `unchanged`).

Until then the migration assistant uses the always-available manual path and
labels automatic import as “not available (manual entry)”.

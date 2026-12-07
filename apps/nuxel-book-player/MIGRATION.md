# Migrating from Smart AudioBook Player

The Android app Smart AudioBook Player stores per-book state in sidecar files
inside the audiobook folder (for example `position.sabp.dat`). Nuxel Book Player
reads those files **read-only** and never modifies them.

## Honest compatibility policy

The `position.sabp.dat` binary layout is not publicly documented. Nuxel Book
Player therefore does **not claim automatic decoding** of it. Instead:

1. The **Migration assistant** (Tools → Migration Assistant, or the overflow
   menu) inspects a sidecar and reports what it can see: size, leading bytes
   (“magic”), and whether it looks like JSON, SQLite, ZIP, text or a small
   integer. This is detection only — no guess is presented as an import.
2. If a format has been verified against a genuine sample file (documented in
   `tests/fixtures/`), it can be imported automatically. At release time no
   verified Smart AudioBook Player fixture was available, so automatic parsing
   is disabled rather than invented (`nuxel_bookplayer/migration.py`,
   `VERIFIED_FORMATS`).
3. **Manual migration is always available**: choose the file and timestamp where
   you stopped (or type an overall audiobook timestamp). Nuxel Book Player
   resolves an overall timestamp to the exact file and position using the
   indexed durations, then stores it in its own database.

## Manual steps

1. Copy the audiobook folders from the phone/SD card to the Linux machine,
   keeping one folder per audiobook (the layout Smart AudioBook Player uses is
   recognised automatically, including `!Smart AudioBook Player Statistics`).
2. In Nuxel Book Player add the root folder and let the scan finish.
3. Open Tools → Migration Assistant → “Browse…” and pick an audiobook folder.
4. Press “Import manual position”, choose the file, enter the position (or the
   overall timestamp), and apply.
5. Repeat per audiobook. A migration record is written to the database and to the
   book’s history so you can see exactly what was imported.

## What is imported

- Current file index and position in that file (manual path).
- Overall audiobook timestamp (resolved to file and position).
- A migration report with one line per field, marked imported/skipped and why.

Bookmarks, characters, listening statistics and per-book speed cannot be
recovered from an undocumented binary sidecar without a verified parser; they
are left untouched and can be entered manually where the app provides the
feature. Sidecar files remain byte-for-byte unchanged (the assistant snapshots
size and modification time before reading).

## Verification

`tests/doc_fixtures/SABP_FIXTURES.md` describes how fixtures are validated. Any
future parser must ship with a legally redistributable, documented sample and a
unit test, and is recorded in `VERIFIED_FORMATS` only after that.

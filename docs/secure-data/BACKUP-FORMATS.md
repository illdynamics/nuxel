# Backup Formats

This mission touched only the un-encrypted legacy stores; it did not change
their on-disk format. This page records what exists so later secure-data work
can migrate it without loss.

| Artifact | Path | Format | Notes |
|---|---|---|---|
| Address book + call log + messages | `~nuxel/.local/share/nuxel-contacts/contacts.json` | JSON (`schema_version: 1`) | Shared by Contacts/Dialer/Messages; now written under an flock with calls/messages preserved |
| SIM phonebook mirror | `.../sim-contacts.json` | JSON (`schema_version: 1`) | NEVER written to the physical SIM |
| SIM SMS mirror | `.../sim-messages.json` | JSON (`schema_version: 1`) | Additive import only |
| vCard export | `.../contacts-export.vcf` | vCard 3.0, UTF-8 | **Plaintext**; explicit "Export vCard" only |
| "Back up all" | `.../backups/*` | Timestamped copies of the two JSON files | Plaintext; explicit user action only |
| Native SMS store | `/var/lib/nuxel-radio/sms.sqlite3` (+ `-wal`, `-shm`) | SQLite (WAL) | Root-only 0600; not modified by this mission |
| Vault / Authenticator | PWA localStorage + keyring | see PWA sources | No Vault/Authenticator ciphertext exists on this device yet (0 keyring collections) |

Rule for this mission: writes are `flock`-serialised + tmp+rename+fsync; the
read-modify-write keeps every record it does not own (calls, messages, records
added by other apps). No automatic plaintext export is created.

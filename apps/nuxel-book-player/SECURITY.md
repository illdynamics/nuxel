# Security and privacy

## Design principles

- **No network by default.** The app never sends telemetry, analytics or usage
  data. Online metadata cover search is disabled and only runs when a user
  explicitly requests it (and only to public services).
- **No accounts, no cloud, no mandatory internet.**
- **No system modification.** The application does not require root, does not
  change PipeWire/PulseAudio/ALSA, kernel, compositor or security configuration,
  and does not install services or boot dependencies.
- **Local data only.** Everything lives under the XDG config/data/cache
  directories with user-only permissions (0700/0600).
- **No hidden shell execution with user data.** External tools are invoked with
  argument lists (no shell string construction) and only for optional features
  (audio device listing via `pactl`, Opus conversion via `ffmpeg`).

## Attack-surface review

| Area | Mitigation |
|------|------------|
| Library paths | Real paths resolved; symlinks are not followed by default and hard loops are prevented by (device, inode) tracking; admin/secret directories pruned. |
| Path traversal | Files are addressed by (book folder, relative path) from the index; no user-supplied path is joined without normalisation. |
| SQL injection | All statements use parameter binding; no string interpolation of values. |
| Malformed media | Decoding happens inside GStreamer sandboxes of the codec plugins; errors are caught and reported without crashing. |
| Malformed images | Cover files/embeds are validated by magic bytes and size-limited (20 MiB); thumbnails are produced by GDK-Pixbuf. |
| Imported backups | Backup JSON is validated (format tag, object shape) before use; restore is transactional per book; unknown fields ignored. |
| Subtitle/transcript files | Parsed defensively, size/line bounded, never executed. |
| Casting server | Binds only while casting; random 32-byte token required; serves exactly one resolved file with Range support; no directory listing; closed on disconnect. |
| AI adapter | Disabled by default; local endpoint only; no automatic uploads. |
| Diagnostics | Report can omit personal paths when “Redact paths” is enabled. |
| Clipboard cover paste | Only image MIME data is read. |

## Secrets and credentials

- No hardcoded credentials, tokens or signing keys exist in the repository.
- `dbus` object registration uses the user's session bus; no privileged bus.

## Dependency hygiene

The application uses system libraries (GTK, libadwaita, GStreamer, SQLite) and
Python's standard library. `dbus-python` is optional and no longer required for
MPRIS (GDBus is used). No third-party Python packages are vendored.

## Verification status

- Database integrity checks: performed through `PRAGMA integrity_check`
  (reported as `ok` in live tests).
- No claim of external security audit or automated CVE scanning is made in this
  report; such scans must be run on the release host before tagging.

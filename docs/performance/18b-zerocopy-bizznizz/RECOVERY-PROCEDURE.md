# RECOVERY-PROCEDURE.md — PERF18B

## Backups created (host)

Recovery directory: `.recovery/perf18b-20261204T184228Z/` (host-local).

| File | Partition | Size | SHA-256 |
|---|---|---|---|
| boot-sda14.img | BOOT (/dev/block/sda14) | 57,671,680 | `da02faee926fd2fa721de841244e192290c94589502937fe554c570ae313d920` |
| dtb-sda12.img | DTB (/dev/block/sda12) | 8,388,608 | `abc9d45d3745866346fd94c7c04028cc2c62ade4dd274b400dbbfec0c2ef4780` |
| dtbo-sda13.img | DTBO (/dev/block/sda13) | 8,388,608 | `de3bc02526c66647992a744608fdf61548823866e822a7400619d74126095c23` |

`BACKUP-MANIFEST.json` records these; `restore-boot.sh` is a guarded BOOT
restore script that validates device identity, partition (sda14), size and
checksum before writing.

## Rollback levels

1. **Restore previous presentation backend (no kernel change):**
   `systemctl start nuxel-wl-fb`  (the original SHM bridge is untouched and
   still installed; `nuxel-zc-present` was only ever run as an isolated
   `/tmp` binary, never installed as a service).

2. **Restore previous userspace generation:** nothing was mutated — the
   graphics binaries (`libwlroots`, `nuxel-wl-fb`, `phoc`) are untouched.

3. **Restore previous kernel/modules:** not required (no kernel was flashed).

4. **Restore original BOOT image (only if a later stage flashes):**
   `bash .recovery/perf18b-20261204T184228Z/restore-boot.sh` (TWRP + ADB).

## Current device state (verified clean after every test)

- `nuxel-wayland`, `nuxel-wl-fb`, `nuxel-egl-guard`: all active
- fb0 owner: `nuxel-wl-fb`
- `systemctl --failed`: 0 failed units
- `decon_pan_failed=0`, `SysMMU fault: 0`

No partition was written during this mission to date. DTB/DTBO untouched.

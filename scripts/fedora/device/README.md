# Device udev rules

- `51-android.rules` — recovered from `/etc/udev/rules.d/51-android.rules`.
  Grants user access for Samsung (`04e8`) and generic ADB (`18d1`) USB devices.
- `60-heimdall.rules` — package-owned rule recovered for provenance from
  `/usr/lib/udev/rules.d/60-heimdall.rules` (Samsung Download Mode IDs
  `6601`, `685d`, `68c3`).

These files are host configuration. Review before installing; nothing was
installed or reloaded during rescue.

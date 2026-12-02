# Nuxel 3.5 mm Headphone Jack — Rollback

- `tools/hardware/jack-audio/deploy.py` creates a timestamped backup under
  `/var/lib/nuxel/rollback/jack-audio-<stamp>/` with per-file sha256 + metadata.
- `tools/hardware/jack-audio/rollback.py <backup>` restores prior files and
  restarts `nuxel-usb-audio` + `nuxel-soundd`.
- The live `nuxel-audio-route.sh` was also backed up to
  `/var/lib/nuxel/rollback/nuxel-audio-route.sh.pre-jack` before patching.
- No kernel/boot/DTB/firmware/module writes; no modem or compositor restart.

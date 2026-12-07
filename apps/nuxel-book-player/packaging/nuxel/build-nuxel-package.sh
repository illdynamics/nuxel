#!/usr/bin/env bash
# Nuxel package: the standard RPM plus the opt-in launcher registration script
# and a post-install hook running it in dry-run (apply is an explicit admin step).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
APP="$(cd "$HERE/../.." && pwd)"
OUT="$APP/dist/nuxel"
mkdir -p "$OUT"
cp "$HERE/register-nuxel-launcher.py" "$OUT/"
cat > "$OUT/nuxel-bookplayer.nuxel.package.json" <<JSON
{
  "package": "nuxel-bookplayer",
  "version": "1.0.0",
  "kind": "native-rpm+launcher-entry",
  "rpm": "nuxel-bookplayer-1.0.0-1.fc43.noarch.rpm",
  "app_id": "org.nuxel.BookPlayer",
  "launcher": {
    "entry": "register-nuxel-launcher.py",
    "registry": "/etc/nuxel/app-registry/app_registry.json",
    "apply_command": "sudo python3 /usr/share/nuxel-bookplayer/register-nuxel-launcher.py --apply"
  },
  "services": "none (no daemon, no boot dependency)",
  "mpris": "org.mpris.MediaPlayer2.NuxelBookPlayer"
}
JSON
echo "Nuxel package metadata written to $OUT/"

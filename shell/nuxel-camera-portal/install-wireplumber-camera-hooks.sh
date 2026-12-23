#!/bin/sh
# Install the Nuxel camera portal WirePlumber integration for the five-eye
# native camera stack (Mission 13).  Root-only.
#
# Deploys, idempotently and reversibly (timestamped backups alongside each
# replaced file):
#   1. scripts/lib/common-utils.lua      - getDefaultNode nil media.type guard
#   2. scripts/lib/linking-utils.lua     - findDefaultLinkable nil def_node_id guard
#   3. scripts/linking/find-best-target.lua - bare-stream (nil media.type) candidates
#   4. scripts/linking/prepare-link.lua  - qualified reference copy
#   5. scripts/linking/find-explicit-target.lua - Hook A explicit target.object /
#      node.target resolution + Hook B org.nuxel.Camera.* fallback for bare
#      portal-handoff capture streams (xdg-desktop-portal OpenPipeWireRemote).
#   6. scripts/client/access-portal.lua  - permission updates plus live teardown
#      of revoked/denied client consumer streams (destroyClientStreams).
#   7. /usr/share/wireplumber/wireplumber.conf inline component entry for
#      linking/find-explicit-target.lua (provides hooks.linking.target.find-explicit).
#   8. /etc/wireplumber/wireplumber.conf.d/25-nuxel-explicit-target.conf makes
#      that feature REQUIRED in main-systemwide (an optional component whose
#      provides is not mentioned by the active profile is never loaded).
#
# Does NOT restart WirePlumber unless --restart is given; the standalone
# nuxel-audio-session supervisor respawns wireplumber within ~1s of a kill,
# and Mission 12's qualified client-node retirement correction covers the blip.
set -eu

SRC_DIR="$(cd "$(dirname "$0")" && pwd)"
WP_SRC="$SRC_DIR/wireplumber"
WP_SCRIPTS="/usr/share/wireplumber/scripts"
WP_CONF="/usr/share/wireplumber/wireplumber.conf"
FRAGMENT_DIR="/etc/wireplumber/wireplumber.conf.d"
STAMP="$(date +%Y%m%dT%H%M%S)"

backup() {
    [ -e "$1" ] || return 0
    cp -a "$1" "$1.bak-wp-hooks-$STAMP"
}

[ -d "$WP_SCRIPTS/linking" ] && [ -d "$WP_SCRIPTS/client" ] && \
    [ -d "$WP_SCRIPTS/lib" ] && [ -f "$WP_CONF" ] || {
    echo "wireplumber camera hooks: $WP_SCRIPTS tree or $WP_CONF not found" >&2
    exit 1
}

for f in common-utils.lua linking-utils.lua; do
    backup "$WP_SCRIPTS/lib/$f"
    install -m 0644 "$WP_SRC/$f" "$WP_SCRIPTS/lib/$f"
done
for f in find-best-target.lua prepare-link.lua find-explicit-target.lua; do
    backup "$WP_SCRIPTS/linking/$f"
    install -m 0644 "$WP_SRC/$f" "$WP_SCRIPTS/linking/$f"
done
backup "$WP_SCRIPTS/client/access-portal.lua"
install -m 0644 "$WP_SRC/access-portal.lua" "$WP_SCRIPTS/client/access-portal.lua"

# Inline component in the main configuration (idempotent).
backup "$WP_CONF"
python3 - "$WP_CONF" <<'PYEOF'
import sys
path = sys.argv[1]
text = open(path).read()
if "find-explicit-target.lua" in text:
    print("wireplumber.conf already carries the find-explicit component")
    sys.exit(0)
lines = text.split("\n")
anchor = None
for i, ln in enumerate(lines):
    if "name = linking/find-default-target.lua" in ln:
        # walk back to the opening brace of this component entry
        j = i - 1
        while j >= 0 and lines[j].strip() != "{":
            j -= 1
        anchor = j
        break
if anchor is None:
    print("wireplumber.conf: find-default-target anchor not found; conf untouched", file=sys.stderr)
    sys.exit(1)
block = [
    "  # Nuxel camera portal: resolve explicit target.object/node.target names for",
    "  # bare GStreamer pipewiresrc clients (all three graphical camera apps).",
    "  {",
    "    name = linking/find-explicit-target.lua, type = script/lua",
    "    provides = hooks.linking.target.find-explicit",
    "  }",
]
lines[anchor:anchor] = block
open(path, "w").write("\n".join(lines))
print("wireplumber.conf: find-explicit component inserted")
PYEOF

# Fragment making the provided feature required in main-systemwide.
mkdir -p "$FRAGMENT_DIR"
backup "$FRAGMENT_DIR/25-nuxel-explicit-target.conf"
install -m 0644 "$WP_SRC/25-nuxel-explicit-target.conf" \
    "$FRAGMENT_DIR/25-nuxel-explicit-target.conf"

if [ "${1:-}" = "--restart" ]; then
    WP_PID="$(pgrep -f 'wireplumber -p main-systemwide' | head -1 || true)"
    if [ -n "$WP_PID" ]; then
        kill "$WP_PID"
        echo "wireplumber (pid $WP_PID) killed; supervisor respawns it within ~1s"
    else
        echo "no running wireplumber found; changes apply on next start" >&2
    fi
fi

echo "nuxel wireplumber camera hooks installed (backup stamp: $STAMP)"

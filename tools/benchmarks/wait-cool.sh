#!/bin/bash
# Wait for the S10+ G3D thermal zone to fall to (or below) the target millidegrees.
# Usage: wait-cool.sh TARGET_TC [MAX_SECONDS]
set -euo pipefail
HOST=${NUXEL_BENCH_HOST:-nuxel-s10}
T=${1:-47000}; M=${2:-600}
ssh "$HOST" "s=\$(date +%s); while :; do g=\$(for z in /sys/class/thermal/thermal_zone*; do if [ \"\$(cat \$z/type 2>/dev/null)\" = G3D ]; then cat \$z/temp; break; fi; done); if [ \"\${g:-99999}\" -le $T ]; then echo G3D=\$g; break; fi; [ \$(( \$(date +%s) - s )) -ge $M ] && { echo TIMEOUT G3D=\$g; break; }; sleep 3; done"

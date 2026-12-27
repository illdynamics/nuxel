#!/bin/bash
# Client-side checkout of trex-campaign.sh: copies the harness to the S10+ and
# launches it detached (nohup) so benchmark runs survive SSH/network blips.
#
# Usage (from the Mac worktree):  tools/benchmarks/trex-campaign-local.sh warmup 1
#                                 tools/benchmarks/trex-campaign-local.sh sustained 6
#                                 tools/benchmarks/trex-campaign-local.sh measured 5
set -euo pipefail
HOST=${NUXEL_BENCH_HOST:-nuxel-s10}
REMOTE=/work/bench20261208/run
PHASE=$1; N=$2
here=$(cd "$(dirname "$0")" && pwd)
"$here"/wait-cool.sh "${COOL_TO:-47000}" "${COOL_MAX_S:-600}" >/dev/null
cat "$here/trex-campaign.sh" | ssh "$HOST" "cat > $REMOTE/trex-campaign.sh && chmod +x $REMOTE/trex-campaign.sh"
out=$REMOTE/trex-official/$PHASE-$(date +%H%M%S)
ssh "$HOST" "nohup setsid bash $REMOTE/trex-campaign.sh $PHASE $N > $REMOTE/$PHASE.log 2>&1 < /dev/null & echo LAUNCHED pid=\$!"
echo "Log: $HOST:$REMOTE/$PHASE.log   Results: $REMOTE/trex-official/"

#!/bin/bash
# SCOOPAGEDDON R3 sanitized adapter from Fedora /x/nuxel-pwnage-runs/.../run-queue.sh.
# REVIEW_REQUIRED: invokes run-one.sh and an autonomous coding agent.
set -u
: "${RUN:?set RUN to the pwnage run directory}"
: "${NUXEL_REPO:?set NUXEL_REPO to the Nuxel checkout}"
cd "$NUXEL_REPO" || exit 99
{ echo "QUEUE RESTART $(date -u +%FT%TZ) pid=$$"; echo "repo=$(pwd) head=$(git rev-parse HEAD) dirty=$(git status --porcelain | wc -l)"; } >> "$RUN/queue.log"
if [ "$#" -gt 0 ]; then missions=("$@"); else missions=(70000 71000); fi
for m in "${missions[@]}"; do
  log="$RUN/missions/$m/worker.log"
  : > "$log"
  echo "MISSION $m START $(date -u +%FT%TZ)" >> "$RUN/queue.log"
  timeout --signal=TERM 21600 /bin/bash "$RUN/run-one.sh" "$m" >"$log" 2>&1
  rc=$?
  echo "$rc" > "$RUN/missions/$m/exit-code"
  echo "MISSION $m END $(date -u +%FT%TZ) rc=$rc bytes=$(wc -c < "$log")" >> "$RUN/queue.log"
done
echo "QUEUE DONE $(date -u +%FT%TZ)" >> "$RUN/queue.log"
touch "$RUN/DONE"
